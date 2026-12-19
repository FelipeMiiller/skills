#!/usr/bin/env python3
"""Read-only PostgreSQL health diagnosis.

Bundles SELECT-only checks (slow statements, unused/invalid indexes,
dead-tuple bloat, blocking locks, missing FK indexes, wraparound age,
connection pressure) and turns rows into prioritized findings.

Safety: every session sets default_transaction_read_only=on and a
statement timeout; the bundled SQL is validated to contain no writes.
Without a driver/DSN, `--sql` prints the bundle to run manually.

Usage:
  pg_diagnose.py --sql                 # print the read-only SQL bundle
  pg_diagnose.py --dsn "$DATABASE_URL" # run (needs psycopg) and report
  pg_diagnose.py --json --dsn ...      # machine-readable findings
Stdlib only; psycopg imported lazily for live runs.
"""
import argparse, json, re, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

QUERIES = {
    "slow_statements": """
        SELECT queryid, calls, round(mean_exec_time::numeric,1) AS mean_ms,
               round(total_exec_time::numeric,1) AS total_ms,
               round((100*total_exec_time/sum(total_exec_time) OVER ())::numeric,1) AS pct,
               left(regexp_replace(query,'\\s+',' ','g'),160) AS query
        FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 10""",
    "unused_indexes": """
        SELECT schemaname, relname AS table_name, indexrelname AS index_name,
               idx_scan, pg_relation_size(indexrelid) AS bytes
        FROM pg_stat_user_indexes
        WHERE idx_scan = 0
          AND indexrelid NOT IN (SELECT conindid FROM pg_constraint WHERE conindid <> 0)
        ORDER BY pg_relation_size(indexrelid) DESC LIMIT 20""",
    "invalid_indexes": """
        SELECT n.nspname AS schemaname, t.relname AS table_name, i.relname AS index_name
        FROM pg_index x JOIN pg_class i ON i.oid = x.indexrelid
        JOIN pg_class t ON t.oid = x.indrelid
        JOIN pg_namespace n ON n.oid = t.relnamespace
        WHERE NOT x.indisvalid""",
    "bloat": """
        SELECT schemaname, relname AS table_name, n_live_tup, n_dead_tup,
               last_autovacuum::text AS last_autovacuum
        FROM pg_stat_user_tables
        WHERE n_dead_tup > 1000 ORDER BY n_dead_tup DESC LIMIT 20""",
    "blocking_locks": """
        SELECT pid, state, wait_event_type,
               pg_blocking_pids(pid) AS blocked_by,
               round(extract(epoch FROM now()-xact_start))::bigint AS xact_age_s,
               left(query,120) AS query
        FROM pg_stat_activity
        WHERE cardinality(pg_blocking_pids(pid)) > 0 OR state = 'idle in transaction'""",
    "missing_fk_indexes": """
        SELECT c.conrelid::regclass::text AS table_name, c.conname AS constraint_name
        FROM pg_constraint c
        WHERE c.contype = 'f' AND NOT EXISTS (
          SELECT 1 FROM pg_index i WHERE i.indrelid = c.conrelid
            AND i.indkey::int2[] @> c.conkey)""",
    "wraparound": """
        SELECT datname, age(datfrozenxid) AS xid_age FROM pg_database
        ORDER BY age(datfrozenxid) DESC LIMIT 5""",
    "connections": """
        SELECT count(*) AS total,
               count(*) FILTER (WHERE state='active') AS active,
               count(*) FILTER (WHERE state='idle in transaction') AS idle_in_txn,
               current_setting('max_connections')::int AS max_connections
        FROM pg_stat_activity""",
}

WRITE_RE = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|GRANT|REVOKE|VACUUM|REINDEX|COPY)\b", re.I)

def assert_read_only(queries=QUERIES):
    for name, sql in queries.items():
        body = re.sub(r"--[^\n]*", "", sql)
        if WRITE_RE.search(body):
            raise ValueError(f"query {name} is not read-only")
        if not body.strip().upper().startswith("SELECT"):
            raise ValueError(f"query {name} does not start with SELECT")
    return True

def analyze(rows):
    """rows: {check_name: [dict,...]} -> [{severity, check, message}] prioritized."""
    f = []
    def add(sev, check, msg): f.append({"severity": sev, "check": check, "message": msg})
    for r in rows.get("slow_statements", []):
        if float(r.get("pct", 0)) >= 25:
            add("warn", "slow_statements",
                f"statement is {r['pct']}% of total DB time (mean {r['mean_ms']}ms, {r['calls']} calls): {r['query']}")
    for r in rows.get("unused_indexes", []):
        add("info", "unused_indexes",
            f"{r['schemaname']}.{r['index_name']} on {r['table_name']}: never scanned since stats reset, {r['bytes']} bytes — drop candidate (verify reset age first)")
    for r in rows.get("invalid_indexes", []):
        add("critical", "invalid_indexes",
            f"INVALID index {r['schemaname']}.{r['index_name']} on {r['table_name']} — failed concurrent build; drop and rebuild CONCURRENTLY")
    for r in rows.get("bloat", []):
        live, dead = int(r["n_live_tup"]), int(r["n_dead_tup"])
        ratio = dead / max(live, 1)
        if ratio >= 0.5:
            add("warn", "bloat",
                f"{r['schemaname']}.{r['table_name']}: {dead} dead vs {live} live tuples ({ratio:.0%}), last autovacuum {r.get('last_autovacuum')}")
    for r in rows.get("blocking_locks", []):
        blocked = r.get("blocked_by") or []
        if blocked:
            add("critical", "blocking_locks",
                f"pid {r['pid']} blocked by {blocked} for {r.get('xact_age_s')}s: {r.get('query','')}")
        elif r.get("state") == "idle in transaction":
            add("warn", "blocking_locks",
                f"pid {r['pid']} idle in transaction {r.get('xact_age_s')}s — holds locks and blocks vacuum")
    for r in rows.get("missing_fk_indexes", []):
        add("warn", "missing_fk_indexes",
            f"foreign key {r['constraint_name']} on {r['table_name']} has no supporting index — parent deletes/updates scan the child")
    for r in rows.get("wraparound", []):
        age = int(r["xid_age"])
        if age > 1_000_000_000:
            add("critical", "wraparound", f"{r['datname']} xid age {age:,} — wraparound risk, vacuum freezing is behind")
        elif age > 200_000_000:
            add("warn", "wraparound", f"{r['datname']} xid age {age:,} — autovacuum freezing falling behind")
    for r in rows.get("connections", []):
        total, mx = int(r["total"]), int(r["max_connections"])
        if mx and total / mx >= 0.8:
            add("warn", "connections",
                f"{total}/{mx} connections in use ({r['active']} active, {r['idle_in_txn']} idle in txn) — pool (PgBouncer) before raising max_connections")
    order = {"critical": 0, "warn": 1, "info": 2}
    return sorted(f, key=lambda x: order[x["severity"]])

def run_live(dsn):
    import psycopg  # lazy: only for live runs
    rows = {}
    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute("SET default_transaction_read_only = on")
            cur.execute("SET statement_timeout = '5s'")
            for name, sql in QUERIES.items():
                try:
                    cur.execute(sql)
                    cols = [d.name for d in cur.description]
                    rows[name] = [dict(zip(cols, r)) for r in cur.fetchall()]
                except Exception as e:  # e.g. pg_stat_statements missing
                    conn.rollback()
                    rows[name] = []
                    rows.setdefault("_errors", []).append({"check": name, "error": str(e).strip()})
    return rows

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dsn", help="PostgreSQL DSN (needs psycopg installed)")
    ap.add_argument("--sql", action="store_true", help="print the read-only SQL bundle and exit")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    assert_read_only()
    if a.sql or not a.dsn:
        for name, sql in QUERIES.items():
            print(f"-- {name}\n{sql.strip()};\n")
        if not a.dsn and not a.sql:
            print("-- pass --dsn to run live (read-only session)", file=sys.stderr)
        return 0
    rows = run_live(a.dsn)
    findings = analyze(rows)
    if a.json:
        print(json.dumps({"findings": findings, "errors": rows.get("_errors", [])}, indent=2, default=str))
    else:
        for e in rows.get("_errors", []):
            print(f"SKIP {e['check']}: {e['error']}")
        for x in findings:
            print(f"{x['severity'].upper():8} {x['check']}: {x['message']}")
        print(f"{len(findings)} finding(s)")
    return 1 if any(x["severity"] == "critical" for x in findings) else 0

if __name__ == "__main__":
    sys.exit(main())
