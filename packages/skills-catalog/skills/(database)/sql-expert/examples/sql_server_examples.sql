-- ============================================================================
-- SQL SERVER (T-SQL) EXAMPLES
-- ============================================================================
-- Companion to examples/complex_queries.sql (which is PostgreSQL-flavored).
-- All examples here target Microsoft SQL Server 2016+ unless noted.
-- Run in: SSMS, Azure Data Studio, sqlcmd, or any ODBC client.
-- ============================================================================


-- ============================================================================
-- SECTION 1: TYPES AND IDENTITY
-- ============================================================================

-- 1.1 IDENTITY column vs PostgreSQL SERIAL / MySQL AUTO_INCREMENT
CREATE TABLE products (
    product_id INT IDENTITY(1, 1) PRIMARY KEY,    -- start at 1, increment by 1
    sku        VARCHAR(50) NOT NULL UNIQUE,
    name       NVARCHAR(200) NOT NULL,            -- NVARCHAR for unicode
    price      DECIMAL(10, 2) NOT NULL CHECK (price > 0),
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);

-- 1.2 IDENTITY_INSERT for explicit values during bulk load / migration
SET IDENTITY_INSERT products ON;
INSERT INTO products (product_id, sku, name, price)
VALUES (1001, 'SKU-LEGACY-1', N'Legacy product', 9.99);
SET IDENTITY_INSERT products OFF;

-- 1.3 SEQUENCE (SQL Server 2012+) — like PostgreSQL sequences
CREATE SEQUENCE dbo.order_number_seq AS BIGINT START WITH 100000 INCREMENT BY 1;

CREATE TABLE orders (
    order_id      BIGINT IDENTITY(1, 1) PRIMARY KEY,
    order_number  VARCHAR(30) NOT NULL
                 DEFAULT ('ORD-' + FORMAT(NEXT VALUE FOR dbo.order_number_seq, 'D8')),
    customer_id   INT NOT NULL REFERENCES customers(customer_id),
    total_amount  DECIMAL(12, 2) NOT NULL,
    created_at    DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);


-- ============================================================================
-- SECTION 2: DATE / TIME (DATEADD, DATEDIFF, FORMAT)
-- ============================================================================

-- 2.1 Today, this month, last 30 days
SELECT
    GETDATE()                                        AS local_now,
    SYSUTCDATETIME()                                 AS utc_now,
    DATEADD(DAY, -30, SYSUTCDATETIME())              AS thirty_days_ago,
    EOMONTH(SYSUTCDATETIME())                        AS end_of_month,
    DATEFROMPARTS(YEAR(GETDATE()), MONTH(GETDATE()), 1) AS start_of_month;

-- 2.2 Date math — months / years between two dates
SELECT
    DATEDIFF(DAY,    hire_date, GETDATE()) AS days_since_hire,
    DATEDIFF(MONTH,  hire_date, GETDATE()) AS months_since_hire,
    DATEDIFF(YEAR,   hire_date, GETDATE()) AS years_since_hire
FROM employees;

-- 2.3 Format for display (locale-sensitive, slower than CONVERT)
SELECT FORMAT(order_date, 'yyyy-MM-dd HH:mm:ss') AS iso8601
FROM orders;

-- 2.4 Parse a string to date safely (use style codes for unambiguous formats)
SELECT
    TRY_CONVERT(DATE,        '2024-01-15', 23) AS iso_date,        -- style 23 = yyyy-mm-dd
    TRY_CONVERT(DATETIME2,   '15/01/2024',  103) AS dmy_datetime;   -- 103 = dd/mm/yyyy


-- ============================================================================
-- SECTION 3: QUERYING — TOP, OFFSET-FETCH, PAGINATION
-- ============================================================================

-- 3.1 TOP N (SQL Server's LIMIT alternative)
SELECT TOP 10 customer_id, total_amount
FROM orders
ORDER BY total_amount DESC;

-- 3.2 TOP with ties
SELECT TOP 10 WITH TIES customer_id, total_amount
FROM orders
ORDER BY total_amount DESC;

-- 3.3 OFFSET / FETCH (SQL Server 2012+) — standard SQL pagination
SELECT order_id, order_date, total_amount
FROM orders
ORDER BY order_date DESC, order_id DESC
OFFSET 50 ROWS FETCH NEXT 25 ROWS ONLY;

-- 3.4 Keyset pagination (faster than OFFSET for large tables)
DECLARE @last_order_date DATETIME2 = '2024-06-15 10:23:45';
DECLARE @last_order_id   BIGINT     = 12345;

SELECT TOP 25 order_id, order_date, total_amount
FROM orders
WHERE order_date < @last_order_date
   OR (order_date = @last_order_date AND order_id < @last_order_id)
ORDER BY order_date DESC, order_id DESC;


-- ============================================================================
-- SECTION 4: STRING FUNCTIONS
-- ============================================================================

-- 4.1 Split a CSV into rows (SQL Server 2016+)
SELECT value
FROM STRING_SPLIT('apple,banana,cherry', ',');

-- 4.2 Split with ordinal + remove empty entries
SELECT ordinal, value
FROM STRING_SPLIT('a,,b,c', ',')
WHERE LTRIM(RTRIM(value)) <> '';

-- 4.3 String aggregate (SQL Server 2017+)
SELECT
    department,
    STRING_AGG(name, ', ') WITHIN GROUP (ORDER BY name) AS names
FROM employees
GROUP BY department;

-- 4.4 String aggregate without WITHIN GROUP (any order)
SELECT department, STRING_AGG(name, '; ') AS names_csv
FROM employees
GROUP BY department;


-- ============================================================================
-- SECTION 5: NULL HANDLING — ISNULL vs COALESCE
-- ============================================================================

-- 5.1 ISNULL(a, b): exactly two args, returns b's type. Faster, ANSI-off.
-- 5.2 COALESCE(a, b, c, ...): variable args, returns first non-NULL, ANSI.
-- Use ISNULL when you only have two values and want the speed; COALESCE otherwise.

SELECT
    ISNULL(phone, 'N/A')                                AS phone_or_na,
    COALESCE(mobile, home_phone, work_phone, 'unknown') AS best_phone
FROM customers;


-- ============================================================================
-- SECTION 6: WINDOW FUNCTIONS
-- ============================================================================

-- 6.1 Standard window functions (mostly identical to PostgreSQL/MySQL)
SELECT
    name,
    department,
    salary,
    ROW_NUMBER() OVER (PARTITION BY department ORDER BY salary DESC) AS rn,
    RANK()       OVER (PARTITION BY department ORDER BY salary DESC) AS rnk,
    DENSE_RANK() OVER (PARTITION BY department ORDER BY salary DESC) AS drnk,
    NTILE(4)     OVER (ORDER BY salary DESC)                       AS quartile
FROM employees;

-- 6.2 Running total with frame clause
SELECT
    order_date,
    total_amount,
    SUM(total_amount) OVER (
        ORDER BY order_date
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS running_total
FROM orders;

-- 6.3 FIRST_VALUE / LAST_VALUE (note the frame trap on LAST_VALUE)
SELECT
    department,
    name,
    salary,
    FIRST_VALUE(name) OVER (PARTITION BY department ORDER BY salary DESC) AS top_earner,
    LAST_VALUE(name)  OVER (PARTITION BY department
                            ORDER BY salary DESC
                            ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS lowest_earner
FROM employees;


-- ============================================================================
-- SECTION 7: GROUPING SETS, ROLLUP, CUBE
-- ============================================================================

-- 7.1 ROLLUP for hierarchical subtotals (year > quarter > month)
SELECT
    YEAR(order_date)  AS yr,
    DATEPART(QUARTER, order_date) AS qtr,
    MONTH(order_date) AS mo,
    SUM(total_amount) AS revenue
FROM orders
GROUP BY ROLLUP (
    YEAR(order_date),
    DATEPART(QUARTER, order_date),
    MONTH(order_date)
);

-- 7.2 CUBE for all combinations
SELECT region, product_category, SUM(sales) AS total
FROM sales
GROUP BY CUBE (region, product_category);

-- 7.3 GROUPING SETS for explicit combinations
SELECT region, product_category, SUM(sales) AS total
FROM sales
GROUP BY GROUPING SETS (
    (region, product_category),
    (region),
    (product_category),
    ()
);

-- 7.4 Detect which row is a subtotal using GROUPING_ID
SELECT
    CASE GROUPING_ID(region, product_category)
        WHEN 3 THEN 'Grand Total'
        WHEN 1 THEN 'Region Total'
        WHEN 2 THEN 'Category Total'
        ELSE 'Detail'
    END AS row_type,
    region, product_category, SUM(sales) AS total
FROM sales
GROUP BY ROLLUP (region, product_category);


-- ============================================================================
-- SECTION 8: PIVOT AND UNPIVOT
-- ============================================================================

-- 8.1 PIVOT — rows to columns
SELECT *
FROM (
    SELECT region, quarter, sales FROM sales_by_quarter
) AS src
PIVOT (
    SUM(sales)
    FOR quarter IN ([Q1], [Q2], [Q3], [Q4])
) AS pvt;

-- 8.2 PIVOT with multiple aggregates (use a window trick)
-- Standard PIVOT supports only one aggregate; for two, build two PIVOTs and join.

-- 8.3 UNPIVOT — columns back to rows
SELECT region, quarter, sales
FROM pivoted_sales
UNPIVOT (
    sales FOR quarter IN ([Q1], [Q2], [Q3], [Q4])
) AS u;


-- ============================================================================
-- SECTION 9: APPLY (CROSS APPLY / OUTER APPLY)
-- ============================================================================

-- 9.1 CROSS APPLY — like INNER JOIN to a table-valued function per outer row
SELECT c.customer_id, c.name, recent.order_id, recent.order_date
FROM customers c
CROSS APPLY (
    SELECT TOP 3 order_id, order_date, total_amount
    FROM orders o
    WHERE o.customer_id = c.customer_id
    ORDER BY order_date DESC
) AS recent;

-- 9.2 OUTER APPLY — like LEFT JOIN (keeps outer rows with no match)
SELECT c.customer_id, c.name, recent.*
FROM customers c
OUTER APPLY (
    SELECT TOP 1 * FROM orders o
    WHERE o.customer_id = c.customer_id
    ORDER BY order_date DESC
) AS recent;


-- ============================================================================
-- SECTION 10: CTEs AND RECURSION
-- ============================================================================

-- 10.1 Standard CTE
WITH high_value_customers AS (
    SELECT customer_id, SUM(total_amount) AS lifetime_value
    FROM orders
    GROUP BY customer_id
    HAVING SUM(total_amount) > 1000
)
SELECT c.name, hvc.lifetime_value
FROM customers c
INNER JOIN high_value_customers hvc ON c.id = hvc.customer_id;

-- 10.2 Recursive CTE — employee hierarchy
WITH org_chart AS (
    -- Anchor: top-level
    SELECT employee_id, name, manager_id, 0 AS level,
           CAST(name AS NVARCHAR(MAX)) AS path
    FROM employees
    WHERE manager_id IS NULL

    UNION ALL

    -- Recursive: children
    SELECT e.employee_id, e.name, e.manager_id, oc.level + 1,
           oc.path + N' > ' + e.name
    FROM employees e
    INNER JOIN org_chart oc ON e.manager_id = oc.employee_id
    WHERE oc.level < 20   -- guard against runaway recursion
)
SELECT * FROM org_chart
ORDER BY path;


-- ============================================================================
-- SECTION 11: JSON (SQL Server 2016+)
-- ============================================================================

CREATE TABLE events (
    id      INT IDENTITY PRIMARY KEY,
    payload NVARCHAR(MAX) CHECK (ISJSON(payload) = 1)   -- enforce valid JSON
);

-- 11.1 Extract scalar
SELECT
    JSON_VALUE(payload, '$.user.name')        AS user_name,
    JSON_VALUE(payload, '$.quantity')         AS qty,
    JSON_QUERY(payload, '$.line_items')       AS items_array
FROM events
WHERE JSON_VALUE(payload, '$.user.id') = '42';

-- 11.2 Modify JSON
UPDATE events
SET payload = JSON_MODIFY(payload, '$.status', 'shipped')
WHERE id = 1;

UPDATE events
SET payload = JSON_MODIFY(payload, '$.tags[0]', NULL)   -- delete array[0]
WHERE id = 1;

-- 11.3 Build JSON from a query (FOR JSON PATH)
SELECT id, name, salary
FROM employees
WHERE department = 'engineering'
FOR JSON PATH, ROOT('employees'), INCLUDE_NULL_VALUES;

-- 11.4 Index on a JSON path — add a computed column
ALTER TABLE events
    ADD user_id AS JSON_VALUE(payload, '$.user.id') PERSISTED;
CREATE INDEX idx_events_user_id ON events(user_id);


-- ============================================================================
-- SECTION 12: UPSERT (MERGE)
-- ============================================================================

-- 12.1 MERGE — the canonical upsert in T-SQL
MERGE INTO product_inventory AS target
USING (VALUES
    (101, 1, 50),
    (102, 1, 30)
) AS src (product_id, warehouse_id, quantity)
ON  target.product_id   = src.product_id
AND target.warehouse_id = src.warehouse_id

WHEN MATCHED THEN
    UPDATE SET target.quantity = target.quantity + src.quantity,
               target.last_updated = SYSUTCDATETIME()

WHEN NOT MATCHED BY TARGET THEN
    INSERT (product_id, warehouse_id, quantity, last_updated)
    VALUES (src.product_id, src.warehouse_id, src.quantity, SYSUTCDATETIME())

WHEN NOT MATCHED BY SOURCE
      AND target.warehouse_id = 1 THEN
    DELETE;

-- 12.2 MERGE gotcha: trailing semicolon required
-- MERGE must be terminated by `;` or you get error 10713.


-- ============================================================================
-- SECTION 13: ERROR HANDLING — TRY / CATCH / THROW
-- ============================================================================

-- 13.1 Pattern: retry on deadlock
DECLARE @attempts INT = 0, @max INT = 5;

WHILE @attempts < @max
BEGIN
    SET @attempts += 1;
    BEGIN TRY
        BEGIN TRANSACTION;
            UPDATE accounts SET balance = balance - 100 WHERE id = 1;
            UPDATE accounts SET balance = balance + 100 WHERE id = 2;
        COMMIT;
        BREAK;   -- success
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK;

        IF ERROR_NUMBER() = 1205   -- deadlock
        BEGIN
            WAITFOR DELAY '00:00:00.05';
            CONTINUE;
        END;

        ;THROW;   -- re-raise
    END CATCH
END;

-- 13.2 Throw a custom error
IF NOT EXISTS (SELECT 1 FROM customers WHERE id = @customer_id)
    ;THROW 50001, 'Customer not found', 1;


-- ============================================================================
-- SECTION 14: TABLE VARIABLES vs TEMP TABLES vs CTEs
-- ============================================================================

-- 14.1 Table variable — small, scope-bound, no statistics (often bad for plans)
DECLARE @top_customers TABLE (
    customer_id INT PRIMARY KEY,
    total       DECIMAL(12, 2)
);
INSERT INTO @top_customers
SELECT customer_id, SUM(total_amount)
FROM orders
GROUP BY customer_id;

-- 14.2 Temp table — bigger, real statistics, persists for session
CREATE TABLE #top_customers (
    customer_id INT PRIMARY KEY,
    total       DECIMAL(12, 2),
    INDEX idx_total NONCLUSTERED (total DESC)
);

-- Rule of thumb:
--   < ~100 rows OR called once: table variable or CTE.
--   > ~1000 rows, reused, needs indexes / statistics: temp table.

-- 14.3 Indexed temp table for query plan stability
CREATE TABLE #work (
    id INT IDENTITY PRIMARY KEY,
    payload NVARCHAR(MAX),
    INDEX idx_payload (payload)
);


-- ============================================================================
-- SECTION 15: TRANSACTIONS AND LOCKING
-- ============================================================================

-- 15.1 Explicit transaction with isolation level
SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;
BEGIN TRANSACTION;
    SELECT * FROM accounts WHERE id = 1;
    UPDATE accounts SET balance = balance - 100 WHERE id = 1;
COMMIT;

-- 15.2 ROWLOCK + UPDLOCK + READPAST — non-blocking queue worker
BEGIN TRANSACTION;
    SELECT TOP 1 @job_id = job_id, @payload = payload
    FROM jobs WITH (ROWLOCK, UPDLOCK, READPAST)
    WHERE status = 'pending'
    ORDER BY job_id;
    UPDATE jobs SET status = 'running' WHERE job_id = @job_id;
COMMIT;

-- 15.3 SNAPSHOT isolation (requires database-level opt-in)
-- ALTER DATABASE MyDb SET ALLOW_SNAPSHOT_ISOLATION ON;
SET TRANSACTION ISOLATION LEVEL SNAPSHOT;
BEGIN TRANSACTION;
    SELECT * FROM accounts WHERE id = 1;   -- sees last committed version
COMMIT;


-- ============================================================================
-- SECTION 16: MIGRATIONS — ALTER TABLE GOTCHAS
-- ============================================================================

-- 16.1 Adding a NOT NULL column with a default — fast in modern SQL Server
ALTER TABLE products
    ADD is_active BIT NOT NULL DEFAULT 1;

-- 16.2 Adding a NOT NULL column without a default — backfill in batches first
ALTER TABLE products ADD status VARCHAR(20) NULL;
UPDATE products SET status = 'active' WHERE status IS NULL;
ALTER TABLE products ALTER COLUMN status VARCHAR(20) NOT NULL;

-- 16.3 Drop a column in SQL Server — no IF EXISTS until 2016+; wrap in try/catch
BEGIN TRY
    ALTER TABLE products DROP COLUMN obsolete_col;
END TRY
BEGIN CATCH
    PRINT 'Column did not exist';
END CATCH

-- 16.4 Rename a column (no downtime pattern = add new, dual-write, swap)
ALTER TABLE users ADD employment_status VARCHAR(20) NULL;
UPDATE users SET employment_status = status;
-- (after app deploy: drop status, rename employment_status -> status)