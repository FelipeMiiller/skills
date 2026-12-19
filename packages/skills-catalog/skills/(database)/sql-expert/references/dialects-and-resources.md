# Supported Dialects and Resource Map

Moved verbatim from the original SKILL.md.

## Supported Database Systems

### PostgreSQL
**Best for**: Complex queries, JSON data, advanced features, ACID compliance

```bash
pip install psycopg2-binary sqlalchemy
```

### MySQL/MariaDB
**Best for**: Web applications, WordPress, high-read workloads

```bash
pip install mysql-connector-python sqlalchemy
```

### SQLite
**Best for**: Local development, embedded databases, testing

```python
# sqlite3 is part of the Python standard library — no install needed.
# Just `import sqlite3` in your code.
```

### SQL Server
**Best for**: Enterprise applications, Windows environments

```bash
pip install pyodbc sqlalchemy
```

---

---

## Helper Scripts and Examples

### Available Resources

**Helper Scripts** (`scripts/`):
- `sql_helper.py` — utility for schema introspection, index analysis,
  bulk insert and `CREATE TABLE` from sample data. Validates identifiers
  against injection. See top-of-file docstring for the dialect matrix.

**Examples** (`examples/`):
- `complex_queries.sql` — PostgreSQL-flavored advanced queries
  (CTEs, window functions, JSON, UPSERT, full-text search).
- `schema_examples.sql` — full schemas with normalization, constraints,
  indexes, audit.
- `migrations.sql` — safe and zero-downtime migration patterns.
- `sql_server_examples.sql` — T-SQL counterparts (IDENTITY, TOP, MERGE,
  GROUPING SETS, FOR JSON, APPLY, TRY/CATCH).
- `queue_patterns.sql` — `SKIP LOCKED` workers, stock-unit pools, job
  queues for PG and MySQL.
- `uuid_patterns.sql` — UUID v7 primary keys per dialect, time-range
  scans, batched backfill, event-sourcing schema.

**References** (`references/`):
- `query-optimization.md` — EXPLAIN reading and rewrites.
- `indexes-performance.md` — B-tree / GIN / partial / covering indexes,
  bloat, monitoring.
- `advanced-patterns.md` — UPSERT, bulk ops, pivot, recursive, JSON.
- `best-practices.md` — 18-point schema and query guide.
- `common-pitfalls.md` — 20 mistakes and fixes.
- `json-operations.md` — cross-dialect JSON (PG JSONB, MySQL JSON,
  SQL Server JSON_VALUE, SQLite JSON1).
- `transactions-isolation.md` — ACID, isolation levels, locking,
  deadlocks, optimistic concurrency.
- `skip-locked-queue-patterns.md` — high-concurrency checkout and queue
  patterns; case study of removing Redis at scale.
- `full-text-search.md` — `LIKE` vs FTS, PG `tsvector`/`tsquery`,
  MySQL `MATCH ... AGAINST`, performance numbers.
- `uuid-primary-keys.md` — v4 vs v7 trade-offs, dialect matrix for
  generating v7, migration playbook from SERIAL.
- `postgresql-as-platform.md` — PostgreSQL as a unified platform (jobs + `LISTEN`/`NOTIFY` + outbox, cache/rate-limit without Redis, FTS + `pg_trgm`, PostGIS, `pgvector` RAG, PgBouncer, partitioning, `pg_cron`, RLS, advisory locks, PITR, observability).

### Where to go next

1. Writing queries → patterns above.
2. Slow query → `EXPLAIN`, then `references/query-optimization.md`.
3. Schema design → examples above, then `examples/schema_examples.sql`.
4. JSON storage → `references/json-operations.md`.
5. Concurrency issues → `references/transactions-isolation.md`.
6. Checkout / queue / job worker → `examples/queue_patterns.sql` and
   `references/skip-locked-queue-patterns.md`.
7. Search box → `references/full-text-search.md` and the FTS section in
   `examples/complex_queries.sql`.
8. Choosing primary keys (SERIAL vs UUID v7) →
   `references/uuid-primary-keys.md` and `examples/uuid_patterns.sql`.
9. T-SQL specifics → `examples/sql_server_examples.sql`.
10. Programmatic access → `scripts/sql_helper.py` (includes `uuid7()`
    and `DatabaseHelper.generate_uuid7()`).
11. PostgreSQL platform capabilities (PostGIS, `pgvector`/RAG, RLS, PgBouncer, partitioning, `pg_cron`, `LISTEN`/`NOTIFY`, TTL cache, PITR, observability) → `references/postgresql-as-platform.md`.

---
