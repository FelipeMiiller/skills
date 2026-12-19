# Indexes, Performance, and Migrations

Moved verbatim from the original SKILL.md. For production DDL safety rules, also read `operations-safety.md`.

## Indexes and Performance

### Creating Indexes

```sql
-- Single column index
CREATE INDEX idx_users_email ON users(email);

-- Composite index (order matters!)
CREATE INDEX idx_orders_user_date ON orders(user_id, order_date);

-- Unique index
CREATE UNIQUE INDEX idx_users_username ON users(username);

-- Partial index (PostgreSQL)
CREATE INDEX idx_active_users ON users(email) WHERE status = 'active';
```

### ⚠️ Partial indexes + ON CONFLICT (PostgreSQL)

A partial index is the standard soft-delete pattern: uniqueness applies only to
non-deleted rows. `ON CONFLICT` must **repeat the predicate**, or the target will
not be inferred:

```sql
-- Schema
CREATE UNIQUE INDEX idx_products_tenant_slug
  ON products(tenant_id, slug) WHERE deleted_at IS NULL;

-- ❌ FAILS: no unique constraint matching ON CONFLICT
INSERT INTO products (tenant_id, slug) VALUES ($1, $2)
ON CONFLICT (tenant_id, slug) DO NOTHING;

-- ✅ WORKS: predicate repeated
INSERT INTO products (tenant_id, slug) VALUES ($1, $2)
ON CONFLICT (tenant_id, slug) WHERE deleted_at IS NULL DO NOTHING;
```

**Audit query** — find every partial unique index an upsert might miss:

```sql
SELECT tablename, indexname, indexdef
FROM pg_indexes
WHERE schemaname = 'public'
  AND indexdef ILIKE '%UNIQUE%'
  AND indexdef ILIKE '%WHERE%'
ORDER BY tablename;
```

For each table returned, verify the `INSERT ... ON CONFLICT` in your repository
layer declares the same predicate. `pg_indexes` is the source of truth for what
the database actually applied — not the schema files.

> **ORM mapping gotcha (Drizzle):** `onConflictDoUpdate` takes `targetWhere`, but
> `onConflictDoNothing` takes `where`. Passing `targetWhere` to
> `onConflictDoNothing` is **silently ignored** and the bug persists.

### Index Guidelines

**When to create indexes:**
- ✅ Columns used in WHERE clauses
- ✅ Columns used in JOIN conditions
- ✅ Columns used in ORDER BY
- ✅ Foreign key columns

**When NOT to create indexes:**
- ❌ Small tables (< 1000 rows)
- ❌ Columns with low selectivity (boolean fields)
- ❌ Columns frequently updated

For detailed index strategies, see `references/indexes-performance.md`.

---

---

## Migrations

### Safe Migration Pattern

```sql
-- Step 1: Add column as nullable
ALTER TABLE users ADD COLUMN status VARCHAR(20);

-- Step 2: Populate existing rows
UPDATE users SET status = 'active' WHERE status IS NULL;

-- Step 3: Make it NOT NULL
ALTER TABLE users ALTER COLUMN status SET NOT NULL;

-- Step 4: Add default for new rows
ALTER TABLE users ALTER COLUMN status SET DEFAULT 'active';

-- Rollback plan
ALTER TABLE users DROP COLUMN status;
```

### Zero-Downtime Migrations

```sql
-- GOOD: Add column as nullable first, then backfill
ALTER TABLE large_table ADD COLUMN new_column VARCHAR(100);

-- Backfill in batches
UPDATE large_table SET new_column = 'value' WHERE new_column IS NULL LIMIT 1000;
-- Repeat until complete

-- Then make it NOT NULL
ALTER TABLE large_table ALTER COLUMN new_column SET NOT NULL;
```

See `examples/migrations.sql` for more migration patterns.

---
