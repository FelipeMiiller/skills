---
name: sql-expert
description: "SQL and PostgreSQL expert: query writing, optimization, schema design, indexes, migrations, and read-only production diagnosis. Use when the user says \"slow query\", \"why is Postgres slow\", \"design this schema\", \"add an index\", \"write a migration\", \"EXPLAIN this\", asks about JSONB, RLS, queues with SKIP LOCKED, full-text search, pgvector/RAG, partitioning, or PgBouncer. Do NOT use for planning a feature end to end (use spec-driven), auditing a delivery (use qa-auditor-core), or frontend E2E tests (use qa-frontend-playwright)."
metadata:
  version: 1.1.0
  author: Felipe Miiller
---

# SQL Expert

Decision index for SQL work across PostgreSQL (primary), MySQL, SQLite,
and SQL Server. Detail lives in `references/` and `examples/` — load only
the file the task needs. Diagnose before changing: stats views and plans
first, config knobs and indexes second.

## Route by task

| Task | Load |
|---|---|
| Write/fix a query, JOINs, CTEs, window functions | `references/query-writing.md`, `examples/complex_queries.sql` |
| Slow query, EXPLAIN, rewrites | `references/query-optimization.md` + EXPLAIN discipline in `references/operations-safety.md` |
| Production health: slow statements, bloat, locks, unused indexes | `scripts/pg_diagnose.py` (read-only) + `references/operations-safety.md` |
| Schema design, normalization, patterns | `references/schema-design.md`, `examples/schema_examples.sql` |
| Indexes (incl. partial + `ON CONFLICT` predicate trap) | `references/indexes-and-migrations.md`, `references/indexes-performance.md` |
| Migrations, zero-downtime DDL | `references/indexes-and-migrations.md`, `examples/migrations.sql`, safety rules in `references/operations-safety.md` |
| UPSERT, recursive CTEs, pivot, bulk ops | `references/advanced-patterns-quickref.md`, `references/advanced-patterns.md` |
| JSON/JSONB | `references/json-operations.md` |
| Transactions, isolation, deadlocks | `references/transactions-isolation.md` |
| Queues / checkout concurrency | `references/skip-locked-queue-patterns.md`, `examples/queue_patterns.sql` |
| Full-text search | `references/full-text-search.md` |
| Primary keys SERIAL vs UUID v7 | `references/uuid-primary-keys.md`, `examples/uuid_patterns.sql` |
| Postgres as platform: PostGIS, pgvector/RAG, RLS, PgBouncer, partitioning, pg_cron, LISTEN/NOTIFY, PITR | `references/postgresql-as-platform.md` |
| Pagination, autovacuum, pooling, backup/PITR, roles/RLS security | `references/operations-safety.md` |
| Dialect setup, T-SQL, resource map | `references/dialects-and-resources.md`, `examples/sql_server_examples.sql` |
| Programmatic access, uuid7() | `scripts/sql_helper.py` (SQLAlchemy; see `requirements.txt`) |

## Non-negotiables

1. **Parameterize every query.** Never interpolate user input; identifiers
   through an allowlist.
2. **Constraints are the last line of defense** — PK, FK, NOT NULL, CHECK,
   UNIQUE in the database, not only in app code.
3. **Index foreign keys.** An unindexed FK makes parent deletes scan the
   child and invites deadlocks.
4. **Right types:** `DECIMAL` for money (never `FLOAT`), `TIMESTAMP` for
   moments, `DATE` for calendar days, no blanket `VARCHAR(255)`.
5. **No `SELECT *`** in application queries; name the columns.
6. **Production DDL is guarded:** `lock_timeout` set, indexes
   `CONCURRENTLY`, expand-and-contract, `NOT VALID` → validate. Full rules
   in `references/operations-safety.md`.
7. **Read-only diagnosis first.** Never guess the slow query, never kill
   lock victims, never `VACUUM FULL` a live table.
8. **Unique constraints with nullable columns:** Standard `UNIQUE (tenant_id, key)`
   allows duplicate rows when `tenant_id IS NULL` (`NULL != NULL`); use
   `UNIQUE NULLS NOT DISTINCT` (PostgreSQL 15+) or a partial unique index
   (`WHERE tenant_id IS NULL`).
9. **Test `FORCE ROW LEVEL SECURITY` under a non-superuser (`NOBYPASSRLS`) role:**
   Running integration tests only as a DB superuser silently masks missing
   transaction tenant context (`SET LOCAL app.tenant_id`) in background or
   outbox workers, which fails in production with SQLSTATE `42501`.

Full 18-point guide: `references/best-practices.md`. Twenty pitfalls with
fixes (N+1, missing LIMIT, implicit casts, `= NULL`, DISTINCT band-aids,
functions on indexed columns…): `references/common-pitfalls.md`.

## Workflow

1. Understand the data and access patterns before schema or query shape.
2. Design schema (normalization, types, constraints), index FKs and hot
   filter/join/order columns.
3. Write the query simple; prove it with `EXPLAIN (ANALYZE, BUFFERS)` on
   production-sized data.
4. Migrations: plan, up + down, test on a copy, backup verified,
   low-traffic window, verify integrity after.
5. Document non-obvious query intent in the living docs, not in stale
   code comments.

## Examples

- "Why is Postgres slow since yesterday?" → run
  `scripts/pg_diagnose.py --dsn …` (read-only), report prioritized
  findings: dominant statement share, blocking root pid, bloat ratio.
  No index or kill without approval.
- "Paginate this feed" → keyset cursor on `(created_at, id)` with the
  matching composite index, not deep `OFFSET`
  (`references/operations-safety.md`).
- "Add a NOT NULL column to a 50M-row table" → nullable add, keyset
  backfill in batches, `CHECK … NOT VALID`, validate, `SET NOT NULL`,
  all under `lock_timeout`; always ship the down/rollback path and a
  verification step (null count = 0, column definition, app errors).

## Error handling

- `pg_stat_statements` missing → say so, explain enabling it, fall back
  to `pg_stat_activity` + plans; never invent the culprit query.
- No DB access / no driver → `pg_diagnose.py --sql` prints the read-only
  bundle for the user to run; work from pasted output.
- Plan estimates vs actuals wildly off → stale stats: `ANALYZE` first,
  re-plan, only then recommend indexes.
- Migration lock timeout → retry in a quiet window with backoff; never
  remove the timeout to "force it through".
- Unknown dialect/version → ask or detect (`SELECT version()`); do not
  emit Postgres-only syntax for MySQL/SQLite/SQL Server targets.
