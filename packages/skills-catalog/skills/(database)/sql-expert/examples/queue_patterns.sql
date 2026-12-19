-- ============================================================================
-- QUEUE / CHECKOUT PATTERNS WITH SKIP LOCKED
-- ============================================================================
-- Worked SQL for the patterns described in
-- references/skip-locked-queue-patterns.md.
--
-- Covers:
--   1. Stock units (reservable items as rows)
--   2. Worker pickup (PG and MySQL with SKIP LOCKED)
--   3. Pool refill
--   4. Idempotent reservation
--   5. Cleanup of abandoned reservations
--   6. Job queue (the classic use case)
--
-- Engine notes:
--   * PostgreSQL 9.5+ has SKIP LOCKED (since 2016).
--   * MySQL 8.0+ has SKIP LOCKED (since 2018).
--   * SQLite: no SKIP LOCKED — would need busy-wait or app-level retry.
-- ============================================================================


-- ============================================================================
-- SECTION 1: STOCK UNITS SCHEMA
-- ============================================================================
-- Each unit of stock is one row. State machine:
--   available  -> reserved  -> sold
--                 reserved  -> available   (cancellation / timeout)

-- PostgreSQL flavor
CREATE TABLE stock_units (
    unit_id      BIGSERIAL PRIMARY KEY,
    product_id   INT NOT NULL,
    location_id  INT NOT NULL,
    state        VARCHAR(16) NOT NULL DEFAULT 'available'
                 CHECK (state IN ('available', 'reserved', 'sold')),
    reserved_at  TIMESTAMPTZ,
    order_id     BIGINT,
    sold_at      TIMESTAMPTZ,
    UNIQUE (product_id, location_id, unit_id)
);

-- Partial index keeps the hot path (available units) tiny
CREATE INDEX idx_stock_units_pick
    ON stock_units (product_id, location_id, unit_id)
    WHERE state = 'available';

CREATE INDEX idx_stock_units_order
    ON stock_units (order_id)
    WHERE order_id IS NOT NULL;

CREATE INDEX idx_stock_units_expiry
    ON stock_units (reserved_at)
    WHERE state = 'reserved';

-- MySQL flavor (run with InnoDB, MySQL 8.0+)
-- CREATE TABLE stock_units (
--     unit_id      BIGINT AUTO_INCREMENT PRIMARY KEY,
--     product_id   INT NOT NULL,
--     location_id  INT NOT NULL,
--     state        VARCHAR(16) NOT NULL DEFAULT 'available'
--                  CHECK (state IN ('available','reserved','sold')),
--     reserved_at  DATETIME(6),
--     order_id     BIGINT,
--     sold_at      DATETIME(6),
--     UNIQUE KEY uq_unit (product_id, location_id, unit_id),
--     KEY idx_pick (product_id, location_id, unit_id),
--     KEY idx_order (order_id),
--     KEY idx_expiry (reserved_at)
-- ) ENGINE=InnoDB;


-- ============================================================================
-- SECTION 2: RESERVE N UNITS FOR AN ORDER (the heart of SKIP LOCKED)
-- ============================================================================

-- 2.1 PostgreSQL — reserve 3 units for an order, picking any 3 available
--     SKIP LOCKED ensures concurrent reservations never collide on the same row.
BEGIN;

WITH picked AS (
    SELECT unit_id
    FROM stock_units
    WHERE product_id = :product_id
      AND location_id = :location_id
      AND state = 'available'
    ORDER BY unit_id          -- deterministic order = fewer deadlocks on MySQL
    LIMIT :qty
    FOR UPDATE SKIP LOCKED
)
UPDATE stock_units su
SET state       = 'reserved',
    order_id    = :order_id,
    reserved_at = now()
FROM picked
WHERE su.unit_id = picked.unit_id
RETURNING su.unit_id;

-- If RETURNING returned fewer rows than :qty, the pool ran out.
-- Roll back and tell the customer the item is unavailable.
COMMIT;


-- 2.2 MySQL — same pattern (MySQL 8.0+)
--     Two statements because UPDATE ... ORDER BY ... LIMIT was only added
--     in MySQL 8.0, but UPDATE ... JOIN is portable. SKIP LOCKED works in 8.0+.
START TRANSACTION;

UPDATE stock_units su
JOIN (
    SELECT unit_id
    FROM stock_units
    WHERE product_id = ?              -- :product_id
      AND location_id = ?             -- :location_id
      AND state = 'available'
    ORDER BY unit_id
    LIMIT ?                            -- :qty
    FOR UPDATE SKIP LOCKED
) AS picked ON su.unit_id = picked.unit_id
SET su.state       = 'reserved',
    su.order_id    = ?,               -- :order_id
    su.reserved_at = NOW(6);

-- affected_rows == :qty  -> success
-- affected_rows <  :qty  -> pool exhausted; ROLLBACK and report
COMMIT;


-- 2.3 MySQL — why you want READ COMMITTED for this workload
--     MySQL's default REPEATABLE READ does gap locking around each locked
--     row, which creates spurious deadlocks under SKIP LOCKED contention.
--     Switch the session to READ COMMITTED before starting:
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;

START TRANSACTION;
-- ... the UPDATE above ...
COMMIT;


-- ============================================================================
-- SECTION 3: COMMIT A RESERVATION (reserved -> sold)
-- ============================================================================
-- Once payment has cleared, flip the units to 'sold'. This is the same
-- pattern but with a stronger lock because money has changed hands.

BEGIN;

WITH finalized AS (
    SELECT unit_id
    FROM stock_units
    WHERE order_id = :order_id
      AND state = 'reserved'
    FOR UPDATE                   -- no SKIP here; we want a hard lock
)
UPDATE stock_units su
SET state   = 'sold',
    sold_at = now()
FROM finalized
WHERE su.unit_id = finalized.unit_id
RETURNING su.unit_id;

COMMIT;


-- ============================================================================
-- SECTION 4: CANCEL A RESERVATION (reserved -> available)
-- ============================================================================

BEGIN;
UPDATE stock_units
SET state = 'available',
    order_id = NULL,
    reserved_at = NULL
WHERE order_id = :order_id
  AND state = 'reserved';
COMMIT;


-- ============================================================================
-- SECTION 5: POOL REFILL (replenish available rows from a master table)
-- ============================================================================
-- Real shops keep a master inventory table that's updated by upstream
-- systems (warehouses, POs, returns). The pool table is a working
-- window; this job copies rows in when the window gets thin.

-- 5.1 PostgreSQL: refill to N available rows for a (product, location)
INSERT INTO stock_units (product_id, location_id, state)
SELECT :product_id, :location_id, 'available'
FROM generate_series(1, :needed)
WHERE (
    SELECT count(*) FROM stock_units
    WHERE product_id = :product_id
      AND location_id = :location_id
      AND state = 'available'
) < :target
ON CONFLICT DO NOTHING;        -- if pool already full


-- 5.2 MySQL: same idea, loop in stored procedure
DELIMITER //
CREATE PROCEDURE refill_stock_pool(
    IN p_product_id  INT,
    IN p_location_id INT,
    IN p_target      INT
)
BEGIN
    DECLARE v_have INT;
    DECLARE v_need INT;

    SELECT COUNT(*) INTO v_have
    FROM stock_units
    WHERE product_id = p_product_id
      AND location_id = p_location_id
      AND state = 'available';

    SET v_need = GREATEST(p_target - v_have, 0);

    WHILE v_need > 0 DO
        INSERT INTO stock_units (product_id, location_id, state)
        VALUES (p_product_id, p_location_id, 'available');
        SET v_need = v_need - 1;
    END WHILE;
END //
DELIMITER ;


-- ============================================================================
-- SECTION 6: CLEAN UP ABANDONED RESERVATIONS
-- ============================================================================
-- A user reserves and walks away. After a timeout (e.g. 15 minutes),
-- release the units. Run as a periodic batch.

-- 6.1 PostgreSQL: SKIP LOCKED lets multiple workers sweep in parallel
UPDATE stock_units
SET state = 'available',
    order_id = NULL,
    reserved_at = NULL
WHERE unit_id IN (
    SELECT unit_id
    FROM stock_units
    WHERE state = 'reserved'
      AND reserved_at < now() - INTERVAL '15 minutes'
    ORDER BY unit_id
    LIMIT 1000
    FOR UPDATE SKIP LOCKED
);

-- 6.2 MySQL: same idea
UPDATE stock_units su
JOIN (
    SELECT unit_id
    FROM stock_units
    WHERE state = 'reserved'
      AND reserved_at < NOW(6) - INTERVAL 15 MINUTE
    ORDER BY unit_id
    LIMIT 1000
    FOR UPDATE SKIP LOCKED
) AS expired ON su.unit_id = expired.unit_id
SET su.state       = 'available',
    su.order_id    = NULL,
    su.reserved_at = NULL;


-- ============================================================================
-- SECTION 7: JOB QUEUE (the classic SKIP LOCKED use case)
-- ============================================================================
-- A simple job queue where workers grab the next pending job without
-- serializing on each other.

CREATE TABLE jobs (
    job_id      BIGSERIAL PRIMARY KEY,         -- PG
    -- job_id    BIGINT AUTO_INCREMENT PRIMARY KEY,    -- MySQL
    payload     JSONB NOT NULL,                -- PG; JSON for MySQL 5.7+
    status      VARCHAR(16) NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending', 'running', 'done', 'failed')),
    attempts    INT NOT NULL DEFAULT 0,
    max_attempts INT NOT NULL DEFAULT 5,
    scheduled_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    started_at   TIMESTAMPTZ,
    finished_at  TIMESTAMPTZ,
    last_error   TEXT
);

CREATE INDEX idx_jobs_pick
    ON jobs (scheduled_at, job_id)
    WHERE status = 'pending';


-- 7.1 PostgreSQL: worker picks the next pending job
BEGIN;

WITH next_job AS (
    SELECT job_id, payload, attempts
    FROM jobs
    WHERE status = 'pending'
      AND attempts < max_attempts
      AND scheduled_at <= now()
    ORDER BY scheduled_at, job_id
    LIMIT 1
    FOR UPDATE SKIP LOCKED
)
UPDATE jobs j
SET status     = 'running',
    started_at = now(),
    attempts   = j.attempts + 1
FROM next_job
WHERE j.job_id = next_job.job_id
RETURNING j.job_id, j.payload, j.attempts;

COMMIT;

-- Use the returned job_id/payload. After processing:
--   UPDATE jobs SET status='done', finished_at=now() WHERE job_id = ?;
-- or on failure:
--   UPDATE jobs
--   SET status     = CASE WHEN attempts >= max_attempts THEN 'failed' ELSE 'pending' END,
--   WHERE job_id = ?;


-- 7.2 MySQL 8.0+: same pattern, statement form
START TRANSACTION;

UPDATE jobs j
JOIN (
    SELECT job_id
    FROM jobs
    WHERE status = 'pending'
      AND attempts < max_attempts
      AND scheduled_at <= NOW(6)
    ORDER BY scheduled_at, job_id
    LIMIT 1
    FOR UPDATE SKIP LOCKED
) AS pick ON j.job_id = pick.job_id
SET j.status     = 'running',
    j.started_at = NOW(6),
    j.attempts   = j.attempts + 1;

SELECT j.job_id, j.payload, j.attempts
FROM jobs j
WHERE j.status = 'running'
ORDER BY j.started_at DESC
LIMIT 1;

COMMIT;


-- ============================================================================
-- SECTION 8: SAFE ALTERNATIVE FOR ENGINES WITHOUT SKIP LOCKED
-- ============================================================================
-- If you're stuck on MySQL 5.7 or older SQLite, you can simulate
-- SKIP LOCKED with NOWAIT + retry. Slower, but correct.

-- 8.1 MySQL 5.7: pick with NOWAIT, retry if blocked
--     (InnoDB supports NOWAIT as a hint; ON UPDATE NOWAIT in 8.0,
--      here using a SELECT ... FOR UPDATE NOWAIT in 8.0 syntax.)
-- For 5.7, fall back to READ COMMITTED + small timeouts + retries:

-- In application code:
--   for attempt in range(3):
--       try: pick_job(); commit; break
--       except OperationalError as e:
--           if "lock wait timeout" in str(e):
--               continue          # someone else got it, retry
--           raise


-- 8.2 SQLite: no SKIP LOCKED at all
--     Use a `claimed_by` column with UPDATE ... WHERE claimed_by IS NULL
--     RETURNING, or use begin immediate + busy_timeout. Document the
--     limitation; SQLite's single-writer model means SKIP LOCKED isn't
--     usually the bottleneck.