-- ============================================================================
-- UUID V7 PATTERNS BY DIALECT
-- ============================================================================
-- Worked SQL for time-ordered UUID primary keys. See
-- references/uuid-primary-keys.md for the rationale.
--
-- Each section creates the same `events` table with a UUID v7 primary key,
-- inserts a few rows, and reads them back ordered by `event_id` (which
-- equals chronological order).
-- ============================================================================


-- ============================================================================
-- SECTION 1: POSTGRESQL 17+ (native uuidv7())
-- ============================================================================
-- uuidv7() has been in PostgreSQL since the 2024-09 release.

CREATE TABLE events (
    event_id   UUID PRIMARY KEY DEFAULT uuidv7(),
    payload    JSONB NOT NULL,
    inserted_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Insert a row and let the database assign the UUID
INSERT INTO events (payload) VALUES ('{"kind": "page_view"}') RETURNING event_id;

-- Bulk insert, app provides UUIDs (optional — DB can generate too)
INSERT INTO events (event_id, payload)
VALUES
    (uuidv7(), '{"kind": "signup"}'::jsonb),
    (uuidv7(), '{"kind": "purchase"}'::jsonb)
RETURNING event_id;

-- Range scan by UUID (chronological) — uses primary key index
SELECT event_id, payload
FROM events
WHERE event_id >= uuidv7() - INTERVAL '1 hour'   -- naive: subtract 3600000 ms
ORDER BY event_id DESC
LIMIT 100;

-- For exact "since timestamp T" queries, convert T to a UUIDv7 prefix
-- (requires the pg_uuidv7 extension or app-side helper):
--   SELECT * FROM events
--   WHERE event_id >= uuidv7_from_timestamp(now() - INTERVAL '1 hour')
--   ORDER BY event_id DESC;


-- ============================================================================
-- SECTION 2: POSTGRESQL <=16 (pg_uuidv7 extension)
-- ============================================================================
-- pg_uuidv7 is the community extension published before native support
-- landed. Install once per database.

CREATE EXTENSION IF NOT EXISTS pg_uuidv7;

CREATE TABLE events (
    event_id   UUID PRIMARY KEY DEFAULT uuid_generate_v7(),
    payload    JSONB NOT NULL,
    inserted_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO events (payload) VALUES ('{"kind": "page_view"}') RETURNING event_id;

-- Generate a UUID for a specific timestamp (useful for time-range filters)
-- SELECT uuidv7_from_timestamp(now() - INTERVAL '1 hour');


-- ============================================================================
-- SECTION 3: POSTGRESQL — backward compat with UUID v4
-- ============================================================================
-- If you're mid-migration and have existing UUID v4 primary keys, you can
-- keep using DEFAULT gen_random_uuid() until you migrate to v7.

CREATE EXTENSION IF NOT EXISTS pgcrypto;        -- for gen_random_uuid()

CREATE TABLE legacy_events (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    payload  JSONB NOT NULL
);

-- Compare two adjacent inserts — note the random ordering vs v7's time order.
INSERT INTO legacy_events (payload) VALUES ('{"i": 1}'), ('{"i": 2}') RETURNING event_id;


-- ============================================================================
-- SECTION 4: MYSQL 8.0+ (no native UUID v7)
-- ============================================================================
-- MySQL doesn't generate UUID v7. Generate in the application and pass it
-- as a BINARY(16) parameter. The example below assumes the app does it.

-- 4.1 Schema: BINARY(16) primary key (compact) + JSON payload
CREATE TABLE events (
    event_id   BINARY(16) PRIMARY KEY,
    payload    JSON NOT NULL,
    inserted_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
);

-- 4.2 Insert with UUID generated in app, converted to bytes:
--   In Python:
--     import uuid
--     event_id = uuid.uuid7().bytes   # 16 bytes
--   In Node:
--     Buffer.from(crypto.randomUUID().replace(/-/g, ''), 'hex')
--
--   sql = "INSERT INTO events (event_id, payload) VALUES (%s, %s)"
--   cursor.execute(sql, (event_id_bytes, json_payload))

-- 4.3 Readable view for humans (decode for display)
CREATE VIEW events_readable AS
SELECT
    LOWER(HEX(event_id)) AS event_id_hex,
    LOWER(CONCAT_WS('-',
        SUBSTR(HEX(event_id), 1, 8),
        SUBSTR(HEX(event_id), 9, 4),
        SUBSTR(HEX(event_id), 13, 4),
        SUBSTR(HEX(event_id), 17, 4),
        SUBSTR(HEX(event_id), 21, 12)
    )) AS event_id_uuid,
    payload,
    inserted_at
FROM events;

-- 4.4 If you really want CHAR(36) (human-readable, larger indexes)
CREATE TABLE events_text (
    event_id   CHAR(36) PRIMARY KEY,
    payload    JSON NOT NULL,
    inserted_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
);


-- ============================================================================
-- SECTION 5: SQL SERVER (no native UUID v7)
-- ============================================================================
-- Same pattern as MySQL: generate in the app, pass as UNIQUEIDENTIFIER.

CREATE TABLE events (
    event_id   UNIQUEIDENTIFIER PRIMARY KEY,
    payload    NVARCHAR(MAX) NOT NULL CHECK (ISJSON(payload) = 1),
    inserted_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);

-- Insert with UUID generated in app:
--   .NET: Guid.NewGuid() won't be v7. Use a third-party library
--         (e.g. UUIDNext) or the new System.Guid.NewGuidWithDate().
--   Node: generate with crypto.randomUUID() and override the first
--         48 bits with Unix-ms timestamp, or use the uuid library v9+.

-- Range scan by UUID (lexicographic = chronological for v7)
SELECT TOP 100 event_id, payload, inserted_at
FROM events
ORDER BY event_id DESC;

-- Time-range scan: need to construct the lower-bound UUID in app code
-- (since SQL Server has no uuidv7_from_timestamp). Pass as parameter.


-- ============================================================================
-- SECTION 6: SQLITE (no native UUID v7)
-- ============================================================================
-- Same as MySQL/SQL Server: generate in app, store as BLOB(16) or TEXT.

CREATE TABLE events (
    event_id   BLOB(16) PRIMARY KEY,
    payload   TEXT NOT NULL,                 -- use json1 extension to query
    inserted_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Or, if you prefer readable text storage:
-- CREATE TABLE events (
--     event_id   TEXT PRIMARY KEY,           -- 36-char hex string
--     payload    TEXT NOT NULL,
--     inserted_at TEXT NOT NULL DEFAULT (datetime('now'))
-- );

-- The optional uuid7 SQLite extension provides in-database generation:
--   LOAD EXTENSION './uuid7';
--   INSERT INTO events (event_id, payload) VALUES (uuid7(), '...');


-- ============================================================================
-- SECTION 7: TIME-RANGE SCAN PATTERN (any dialect)
-- ============================================================================
-- Demonstrates the UUID v7 advantage: primary-key range queries that are
-- equivalent to time-range queries, no separate `created_at` index needed.

-- 7.1 "All events from the last hour" without a created_at column:
--     (Requires a helper to compute the lower-bound UUID.)
--     PG (with extension):
SELECT *
FROM events
WHERE event_id >= uuidv7_from_timestamp(strftime('%s', 'now') * 1000 - 3600000)
   OR event_id >= (now() - INTERVAL '1 hour')::text::uuid_timestamptz  -- placeholder
ORDER BY event_id DESC
LIMIT 1000;

-- 7.2 Compare: equivalent query using a created_at column + index
SELECT *
FROM events
WHERE inserted_at >= now() - INTERVAL '1 hour'
ORDER BY inserted_at DESC
LIMIT 1000;
-- Both work; the UUID v7 version doesn't need the second index, saving
-- write cost and storage.


-- ============================================================================
-- SECTION 8: BACKFILL FROM UUID v4 (OR NULL) TO UUID v7
-- ============================================================================
-- When you can't do a single ALTER TABLE ADD COLUMN with DEFAULT (legacy
-- PG without DEFAULT optimization), do it in batches. The trick: order by
-- the existing primary key so the writes are index-local.

-- 8.1 Add a nullable UUID v7 column
ALTER TABLE events ADD COLUMN event_id_v7 UUID;

-- 8.2 Backfill in batches. In PG 17+:
DO $$
DECLARE
    v_rows INT;
BEGIN
    LOOP
        UPDATE events
        SET event_id_v7 = uuidv7()
        WHERE event_id_v7 IS NULL
        ORDER BY event_id     -- whatever the existing PK is
        LIMIT 5000;
        GET DIAGNOSTICS v_rows = ROW_COUNT;
        EXIT WHEN v_rows = 0;
        COMMIT;
        PERFORM pg_sleep(0.05);
    END LOOP;
END $$;

-- 8.3 Once backfill is complete, swap columns (see migrations.sql for the
--     detailed add-backfill-swap pattern for switching PKs).


-- ============================================================================
-- SECTION 9: EXTRACTING THE TIMESTAMP FROM A UUID v7
-- ============================================================================
-- The first 48 bits of any UUID v7 are a Unix epoch in milliseconds.
-- This is sometimes useful for "when was this row created?" without a
-- separate created_at column.

-- 9.1 PG: bit-shift extraction
--     SELECT ('x' || replace(event_id::text, '-', ''))::bit(64) >> 16 AS ts_ms;
--     -- then convert with to_timestamp(ts_ms / 1000.0)
--     (works but ugly; prefer keeping a created_at column or the
--     pg_uuidv7 extension helper)

-- 9.2 MySQL: hex-substring extraction
--     SELECT FROM_UNIXTIME(CONV(SUBSTR(HEX(event_id), 1, 12), 16, 10) / 1000)
--     FROM events;

-- 9.3 App side (cleanest): every modern uuid library exposes
--     uuid7().timestamp_ms or similar.
--     Python:    int(uuid_obj.int >> 80)        # raw 48-bit ms timestamp
--                datetime.fromtimestamp(raw / 1000, tz=timezone.utc)
--     Or in the helper from scripts/sql_helper.py:
--                from sql_helper import uuid7_timestamp_ms
--                uuid7_timestamp_ms(uuid_obj)

-- 9.4 Note: only works for UUID v7. v4 returns noise.

-- ============================================================================
-- SECTION 10: COMBINING UUID v7 WITH JSONB FOR EVENT SOURCING
-- ============================================================================
-- A common pattern: events table with UUID v7 PK + JSONB payload =
-- natural append-only log keyed by creation order.

CREATE TABLE domain_events (
    event_id    UUID PRIMARY KEY DEFAULT uuidv7(),
    aggregate   VARCHAR(64) NOT NULL,        -- e.g. "Order", "Invoice"
    aggregate_id UUID NOT NULL,
    event_type  VARCHAR(64) NOT NULL,
    payload     JSONB NOT NULL,
    metadata    JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX idx_domain_events_aggregate
    ON domain_events (aggregate, aggregate_id, event_id);

-- Replay events for a specific aggregate in creation order:
SELECT event_id, event_type, payload, metadata
FROM domain_events
WHERE aggregate = 'Order' AND aggregate_id = :order_id
ORDER BY event_id;     -- = chronological order for v7

-- The (aggregate, aggregate_id, event_id) index supports this query and
-- keeps each aggregate's events contiguous in the index.