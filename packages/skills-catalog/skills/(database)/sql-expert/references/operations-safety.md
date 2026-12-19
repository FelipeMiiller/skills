# PostgreSQL Operations Safety

Production rules that complement the design/query references. Diagnose with
the stats views before touching a config knob or an index.

## Diagnose first (read-only)

Run `scripts/pg_diagnose.py` (read-only session, statement timeout) or the
queries it bundles:

- **Slow statements** — `pg_stat_statements` ordered by `total_exec_time`
  (share of total, calls, mean). If the extension is missing, say so and
  explain enabling it (`shared_preload_libraries` + `CREATE EXTENSION`);
  never guess which query is slow.
- **Blocking locks** — `pg_blocking_pids(pid)` chains; name the root
  blocker, flag `idle in transaction` holders. Kill the blocker only with
  explicit approval, never the victims.
- **Unused / invalid / duplicate indexes** — `idx_scan = 0` since the last
  stats reset (state the reset caveat), skipping constraint-backed indexes;
  `INVALID` leftovers from failed concurrent builds.
- **Bloat / vacuum health** — `n_dead_tup` vs live, `last_autovacuum`,
  sessions/slots holding back the xmin horizon, `age(datfrozenxid)`
  wraparound distance.
- **Missing FK indexes, connection pressure, cache hit ratio, sequences
  near exhaustion** — same report, prioritized critical/warn/info.

## EXPLAIN ANALYZE discipline

- `EXPLAIN (ANALYZE, BUFFERS)` on production-sized data; plain `EXPLAIN`
  estimates lie when stats are stale.
- Read three tells: estimated vs actual rows off by orders of magnitude
  (run `ANALYZE`, raise statistics target); huge `Rows Removed by Filter`
  (missing/partial index); high shared-buffer reads (working set > cache).
- Never `EXPLAIN ANALYZE` a write on production without wrapping in a
  transaction you roll back. Prefer planning by `queryid` without
  executing when the statement is unknown.

## Migration safety (live tables)

- Every DDL session: `SET lock_timeout = '5s'` + `statement_timeout`.
  A blocked DDL queues everything behind it (FIFO lock queue).
- `CREATE INDEX CONCURRENTLY` / `DROP INDEX CONCURRENTLY` always on live
  tables; cannot run inside a transaction block; check for `INVALID`
  after failure.
- Expand-and-contract for breaking changes; never rename in place.
  Add nullable → batched backfill (keyset, throttled) → `CHECK ... NOT
  VALID` → `VALIDATE CONSTRAINT` → `SET NOT NULL`. New FKs `NOT VALID`
  first, validate after.
- Idempotent, reversible migrations; backfill with `ON CONFLICT DO
  NOTHING` so re-runs are safe.
- Every migration answer includes the down/rollback path (reverse DDL
  under the same `lock_timeout`, or why rollback is forward-fix only)
  and a verification step (row/null counts, constraint state, app
  error rate, replication lag) — never present the up path alone.

## Pagination

Keyset (cursor) pagination, not deep `OFFSET`:
`WHERE (created_at, id) < ($1, $2) ORDER BY created_at DESC, id DESC
LIMIT n` with a matching composite index. `OFFSET 500000` reads and
discards half a million rows; keyset is O(page). Keep a stable tiebreaker
(`id`) in both the predicate and the `ORDER BY`.

## Autovacuum

Never disable it. Defaults starve large/high-churn tables: lower
`autovacuum_vacuum_scale_factor` per table (e.g. 0.02) and raise
`autovacuum_vacuum_cost_limit`. Long/`idle in transaction` sessions block
cleanup everywhere — set `idle_in_transaction_session_timeout`. Never
`VACUUM FULL` on a live table (exclusive lock); use `pg_repack` for bloat.
Alert on `age(datfrozenxid)` long before wraparound.

## Connection pooling

Connections are expensive; pool before raising `max_connections`.
PgBouncer transaction mode for serverless/many-instance apps (mind
prepared statements and session-level features); session mode when the app
needs them. Size app pools so total active connections stay bounded, and
set per-role `statement_timeout`.

## Backup / PITR check

A backup that was never restored is a hope. Verify: base backups +
continuous WAL archiving, last successful restore drill date, retention
vs RPO, and `pg_stat_archiver` failures. Report the gap; do not claim
recoverability without a tested restore.

## Security: roles and RLS

- Least-privilege roles: app role is not superuser, not table owner;
  separate migration role. `statement_timeout` per role.
- RLS: enable + `FORCE ROW LEVEL SECURITY` (owner bypasses otherwise),
  policies keyed on a session setting (`current_setting('app.tenant_id')`),
  index the policy columns, and test cross-tenant denial explicitly —
  an untested policy is decoration. See also
  `postgresql-as-platform.md` for the multi-tenant pattern.
- Parameterize everything; identifiers through an allowlist, never
  string interpolation.
