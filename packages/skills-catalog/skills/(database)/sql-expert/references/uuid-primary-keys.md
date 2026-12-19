# UUID Primary Keys: v4 vs v7

Choosing the right primary key type is one of those decisions you live
with for the lifetime of the table. UUIDs have won the
"globally-unique, distributed-inserts-friendly, no-natural-key" debate
over auto-increment for most modern systems — but **which UUID** matters
more than most teams realize.

## UUID v4 is the wrong default for database keys

UUID **v4** (the one everyone uses) is 122 bits of pure randomness:

- Globally unique — fine for distributed inserts.
- Lexicographically **unordered** — every new row lands at a random
  position in a B-tree index.
- Each insert forces the engine to find space in the middle of the
  index, split pages, and write to non-contiguous disk locations. Under
  load this becomes the dominant cost of inserts.
- Cache locality suffers: pages touched for the index are spread across
  RAM and disk.
- Index size grows. No, you don't save space with a "compact" v4.

If your write rate is modest and your table fits in a single B-tree
page, this never matters. The day your table crosses a few hundred
million rows or your write QPS climbs past a few thousand per second,
it absolutely does.

## UUID v7: time-ordered, RFC 9562 (2024)

UUID **v7** fixes the locality problem without giving up the
"globally unique, no coordinator" property:

```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                          unix_ts_ms                           |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|          unix_ts_ms           |  ver  |       rand_a          |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|var|                        rand_b                             |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                            rand_b                             |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

- **48 bits of Unix epoch milliseconds** at the front. Rows created
  one after another have UUIDs that sort in the same order as the
  timestamps.
- **4 bits version** (0111 = v7).
- **12 bits rand_a** (random, per-millisecond uniqueness).
- **2 bits variant** (10, RFC 4122).
- **62 bits rand_b** (random).

Trade-off: 4 fewer bits of randomness than v4 (122 → 118 effective),
still vastly more than enough for uniqueness. Newer rows cluster at the
"high end" of the index, which is exactly where B-trees want new
inserts to land.

## Why v7 beats v4 for database primary keys

| Property | UUID v4 | UUID v7 |
|---|---|---|
| Globally unique | ✓ | ✓ |
| Distributable (no coordinator) | ✓ | ✓ |
| Lexicographic = chronological | ✗ | ✓ |
| B-tree insert locality | poor | good |
| Cache hit rate on range scans | low | high |
| Index size | 16 bytes | 16 bytes |
| Page splits under load | many | few |
| Time-extractable (`uuid_timestamp()`) | ✗ | ✓ |
| Disclosure of creation time | ✗ | ✓ (millisecond precision!) |

The last row is the only meaningful downside. If you don't want
timestamps leaking through the primary key, hash them or use v4. For
internal IDs that the user never sees, the locality win is worth it.

## When to use what

**Use UUID v7 when:**

- You insert from multiple processes/replicas without coordination.
- Your table grows past a few million rows.
- You write at high QPS (thousands/sec sustained).
- You do time-range scans on the primary key (e.g., "all events from
  the last hour").
- You want to extract the creation time without a separate column.

**Stick with auto-increment (`SERIAL`, `IDENTITY`, `AUTO_INCREMENT`)
when:**

- Single-process inserts.
- Sequential IDs are a feature (audit-friendly, easier to read in
  logs).
- You don't need distributed generation.

**Stick with UUID v4 when:**

- Time leakage through the ID is unacceptable (e.g., the ID appears in
  URLs to outside users and timing is sensitive).
- Truly random, no temporal component.

## Generating UUID v7 by dialect

| Engine | Built-in? | Recommended path |
|---|---|---|
| PostgreSQL 17+ (2024) | ✅ `uuidv7()` | `SELECT uuidv7();` |
| PostgreSQL ≤16 | ❌ | `pg_uuidv7` extension: `CREATE EXTENSION pg_uuidv7;` then `uuid_generate_v7()` |
| MySQL 8.0+ | ❌ | Generate in application (`uuid7()` helper) and pass as parameter |
| SQL Server 2016+ | ❌ | Generate in application and pass as parameter |
| SQLite 3.x | ❌ | Generate in application or load `uuid7` extension |
| Application-side | ✅ | Python `uuid.uuid7()` (3.14+) or implement RFC 9562 inline |

**Python before 3.14:** stdlib has no `uuid.uuid7()`. Either:

```bash
pip install uuid-utils        # Rust-backed, very fast
# or
pip install uuid6            # pure Python
# or
# roll your own — see scripts/sql_helper.py in this skill
```

**Python 3.14+:** `import uuid; uuid.uuid7()` works out of the box.

## Schema patterns

### PostgreSQL 17+ (native)

```sql
CREATE TABLE events (
    event_id  UUID PRIMARY KEY DEFAULT uuidv7(),
    payload   JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- created_at is now redundant with the timestamp in event_id;
-- keep it only if you also need UPDATE-modified time.
```

### PostgreSQL ≤16 (extension)

```sql
CREATE EXTENSION IF NOT EXISTS pg_uuidv7;

CREATE TABLE events (
    event_id  UUID PRIMARY KEY DEFAULT uuid_generate_v7(),
    payload   JSONB NOT NULL
);
```

### MySQL (app-generated)

```sql
CREATE TABLE events (
    event_id  BINARY(16) PRIMARY KEY,
    payload   JSON NOT NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
);
-- Store UUID as BINARY(16) (compact) or CHAR(36) (human-readable).
-- Generate UUID v7 in app code and INSERT it.
```

### SQL Server (app-generated)

```sql
CREATE TABLE events (
    event_id  UNIQUEIDENTIFIER PRIMARY KEY
        DEFAULT (CONVERT(uniqueidentifier, '00000000-0000-0000-0000-000000000000')),
    -- ^ default above is a placeholder; override in app
    payload   NVARCHAR(MAX) NOT NULL,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
-- Generate UUID v7 in app code and INSERT.
```

### SQLite (app-generated)

```sql
CREATE TABLE events (
    event_id  BLOB(16) PRIMARY KEY,        -- store as 16 bytes
    -- or
    event_id  TEXT PRIMARY KEY,            -- store as 36-char hex string
    payload   TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
```

## Sorting and ordering

UUID v7 sort order matches chronological order. This unlocks patterns
that fight with v4:

```sql
-- "All events from the last hour" — index-only scan, no created_at needed
SELECT * FROM events
WHERE event_id >= uuidv7_from_timestamp(now() - INTERVAL '1 hour')  -- PG
ORDER BY event_id DESC
LIMIT 100;
```

Most engines need a helper to construct "the UUID for a given
timestamp"; PG's `uuidv7_from_timestamp()` (via extension) or the
equivalent `uuid7(timestamp_ms)` in your app code.

## Storage and display

| Format | Size | Readable | Indexable |
|---|---|---|---|
| `CHAR(36)` / `VARCHAR(36)` | 36 bytes | yes | yes |
| `BINARY(16)` / `BLOB(16)` | 16 bytes | no (decode) | yes |
| `UUID` (PG native) | 16 bytes + 4-byte header | no (cast) | yes |

For internal primary keys, **`BINARY(16)` / `UUID` type** wins:
- Half the index size of `CHAR(36)`.
- Half the I/O for range scans.
- Half the memory footprint for hot indexes.

Keep `CHAR(36)` for IDs that appear in URLs or logs (Stripe-style).

## Migration: from SERIAL to UUID v7

This is a long, painful migration. Plan it:

1. **Add the column** as nullable:
   ```sql
   ALTER TABLE orders ADD COLUMN public_id UUID;
   ```
2. **Backfill** in batches using a script that generates UUID v7
   per row, ordered by id so the writes are index-local:
   ```sql
   UPDATE orders SET public_id = uuidv7()
   WHERE public_id IS NULL
   ORDER BY id LIMIT 50000;
   -- repeat until rows_remaining = 0
   ```
3. **Unify** (have the app write to both `id` and `public_id`).
4. **Make NOT NULL + UNIQUE + add FK references from other tables** to
   `public_id` instead of `id`.
5. **Drop `id`** only after every reference is migrated.

For most apps this is a quarter-long migration. Don't do it on a whim.

## See also

- [`examples/uuid_patterns.sql`](../examples/uuid_patterns.sql) — full
  worked examples for each dialect.
- [`scripts/sql_helper.py`](../scripts/sql_helper.py) — has a
  `uuid7()` helper that works on any Python 3.x.
- [`references/indexes-performance.md`](./indexes-performance.md) —
  B-tree insertion performance numbers behind the v7 vs v4 trade-off.