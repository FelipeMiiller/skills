#!/usr/bin/env python3
"""Fixture tests for pg_diagnose.analyze + read-only bundle. No DB needed."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from pg_diagnose import QUERIES, analyze, assert_read_only

def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    return cond

ok = True
ok &= check("bundle read-only", assert_read_only())
try:
    assert_read_only({"bad": "DELETE FROM t"}); ok &= check("write rejected", False)
except ValueError:
    ok &= check("write rejected", True)

healthy = {"slow_statements": [{"pct": 5, "mean_ms": 2, "calls": 10, "query": "select 1"}],
           "bloat": [{"schemaname": "public", "table_name": "t", "n_live_tup": 100000, "n_dead_tup": 2000, "last_autovacuum": "x"}],
           "wraparound": [{"datname": "app", "xid_age": 10_000_000}],
           "connections": [{"total": 10, "active": 2, "idle_in_txn": 0, "max_connections": 100}]}
ok &= check("healthy fixture: no findings", analyze(healthy) == [])

sick = {
  "slow_statements": [{"pct": 61.0, "mean_ms": 900, "calls": 5000, "query": "SELECT * FROM orders WHERE ..."}],
  "unused_indexes": [{"schemaname": "public", "table_name": "products", "index_name": "idx_name_unused", "idx_scan": 0, "bytes": 16384}],
  "invalid_indexes": [{"schemaname": "public", "table_name": "orders", "index_name": "idx_orders_bad"}],
  "bloat": [{"schemaname": "public", "table_name": "events", "n_live_tup": 1000, "n_dead_tup": 900, "last_autovacuum": None}],
  "blocking_locks": [{"pid": 42, "state": "active", "blocked_by": [7], "xact_age_s": 300, "query": "UPDATE orders..."},
                     {"pid": 7, "state": "idle in transaction", "blocked_by": [], "xact_age_s": 3600, "query": "BEGIN"}],
  "missing_fk_indexes": [{"table_name": "order_items", "constraint_name": "fk_order"}],
  "wraparound": [{"datname": "app", "xid_age": 1_500_000_000}],
  "connections": [{"total": 95, "active": 80, "idle_in_txn": 9, "max_connections": 100}],
}
f = analyze(sick)
checks = {x["check"] for x in f}
ok &= check("sick fixture: all 8 checks fire", checks == set(QUERIES))
ok &= check("critical first", f[0]["severity"] == "critical")
ok &= check("root blocker named", any("blocked by [7]" in x["message"] for x in f))
ok &= check("idle-in-txn flagged", any("idle in transaction" in x["message"] for x in f))
print("ALL PASS" if ok else "FAILURES")
sys.exit(0 if ok else 1)
