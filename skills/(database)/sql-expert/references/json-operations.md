# JSON Operations Across Dialects

JSON storage and querying has converged on a common shape across modern
databases, but the syntax still differs. This reference shows the
operators and functions you actually use day-to-day.

## PostgreSQL: `JSON` vs `JSONB`

Use **`JSONB`** unless you need to preserve exact whitespace or key order.
`JSONB` is parsed, binary, supports indexing, and is faster for reads.

```sql
-- Operators (JSONB)
data->>'name'              -- extract text  (text)
data->'address'->>'city'   -- nested
data @> '{"tags": ["vip"]}'  -- contains
data ? 'email'             -- key exists
data ?| array['a','b']     -- any key
data ?& array['a','b']     -- all keys
data #> '{a,b}'            -- path -> JSONB
data #>> '{a,b}'           -- path -> text

-- Aggregating rows into JSON
SELECT
    department,
    jsonb_agg(jsonb_build_object(
        'id', id, 'name', name, 'salary', salary
    )) AS employees
FROM employees
GROUP BY department;

-- Nested array of last 3 orders
SELECT
    c.name,
    jsonb_build_object(
        'recent', (
            SELECT jsonb_agg(o ORDER BY o.ordered_at DESC)
            FROM (
                SELECT * FROM orders o
                WHERE o.customer_id = c.id
                ORDER BY o.ordered_at DESC LIMIT 3
            ) o
        )
    ) AS payload
FROM customers c;
```

### Indexing JSONB

```sql
-- GIN for general containment queries
CREATE INDEX idx_events_payload ON events USING GIN (payload jsonb_path_ops);
-- jsonb_path_ops supports @> only (smaller/faster than default `jsonb_ops`)

-- Expression index for a specific key
CREATE INDEX idx_events_user_id ON events ((payload->>'user_id'));
```

### Updating

```sql
UPDATE users
SET prefs = jsonb_set(prefs, '{theme}', '"dark"', true)  -- 4th arg = create_missing
WHERE id = 123;

UPDATE users
SET prefs = prefs || jsonb_build_object('vip', true)
WHERE id = 123;

UPDATE users
SET prefs = prefs #- '{tags,0}'  -- remove array element at index 0
WHERE id = 123;
```

## MySQL 5.7+

```sql
-- Storage: JSON type (stored as binary internally)
CREATE TABLE events (id INT PRIMARY KEY, payload JSON);

-- Extraction
SELECT payload->>'$.user.name'       AS user_name,
       JSON_EXTRACT(payload, '$.qty') AS qty
FROM events;

-- Modification
UPDATE events
SET payload = JSON_SET(payload, '$.status', 'shipped')
WHERE id = 1;

UPDATE events
SET payload = JSON_REMOVE(payload, '$.temp_field')
WHERE id = 1;

-- Aggregation
SELECT JSON_OBJECTAGG(k, v) FROM (VALUES (1,'a'),(2,'b')) AS x(k,v);

-- Indexing (MySQL 8.0+): create an expression index on a generated column
ALTER TABLE events
    ADD COLUMN user_id INT AS (payload->>'$.user.id') STORED,
    ADD INDEX idx_user (user_id);
```

## SQL Server 2016+

No native JSON column type — store as `NVARCHAR(MAX)` and validate.

```sql
-- Extraction
SELECT JSON_VALUE(payload, '$.user.name')        AS user_name,
       JSON_QUERY(payload, '$.line_items')       AS line_items
FROM events;

-- Modification
UPDATE events
SET payload = JSON_MODIFY(payload, '$.status', 'shipped')
WHERE id = 1;

UPDATE events
SET payload = JSON_MODIFY(payload, '$.tags[0]', NULL)  -- remove array[0]
WHERE id = 1;

-- Build JSON from rows
SELECT id, name, salary
FROM employees
FOR JSON PATH, ROOT('employees'), INCLUDE_NULL_VALUES;

-- Aggregate into a JSON array per group
SELECT department,
       (SELECT name, salary
        FROM employees e2
        WHERE e2.department = e1.department
        FOR JSON AUTO) AS employees
FROM employees e1
GROUP BY department;
```

### Indexing SQL Server JSON

SQL Server has no functional JSON index. For selective JSON queries,
add a computed column and index it:

```sql
ALTER TABLE events
    ADD user_id AS JSON_VALUE(payload, '$.user.id') PERSISTED;
CREATE INDEX idx_events_user_id ON events(user_id);
```

## SQLite 3.38+

```sql
-- Type affinity is TEXT under the hood, with JSON1 extension (built-in since 3.38)
SELECT json_extract(payload, '$.user.name')         AS user_name,
       json_extract(payload, '$.line_items[0].sku') AS first_sku
FROM events;

-- Modification
UPDATE events
SET payload = json_set(payload, '$.status', 'shipped')
WHERE id = 1;

UPDATE events
SET payload = json_remove(payload, '$.temp_field')
WHERE id = 1;

-- Build from rows
SELECT json_group_array(json_object('id', id, 'name', name)) AS employees
FROM employees
GROUP BY department;

-- Index: same trick as MySQL — generated column
ALTER TABLE events
    ADD COLUMN user_id TEXT GENERATED ALWAYS AS (json_extract(payload, '$.user.id'));
CREATE INDEX idx_events_user_id ON events(user_id);
```

## Patterns and anti-patterns

**Good use cases:**

- Settings/preferences (`user.prefs.theme`)
- Event metadata (`event.payload.source`)
- Audit trail (`log.changes[].field`)
- Sparse attributes where adding columns is overkill

**Bad use cases:**

- Anything you query with a fixed set of predicates — make it a column
- Numeric aggregations you do often — JSON is slow vs typed columns
- Anything that needs referential integrity to other tables
- Large blobs you only read whole — use a `bytea`/`VARBINARY` column

**Cross-dialect cheatsheet:**

| Operation | PostgreSQL | MySQL | SQL Server | SQLite |
|---|---|---|---|---|
| Extract text | `->>` | `->>` (path) or `JSON_UNQUOTE(JSON_EXTRACT(...))` | `JSON_VALUE` | `json_extract(...,'$.x')` |
| Extract JSON | `->` | `->>` returns JSON here | `JSON_QUERY` | `json_extract` |
| Modify | `jsonb_set`, `\|\|`, `#-` | `JSON_SET`, `JSON_REPLACE`, `JSON_REMOVE` | `JSON_MODIFY` | `json_set`, `json_remove` |
| Containment | `@>` | `JSON_CONTAINS` | `EXISTS (SELECT 1 FROM OPENJSON(...))` | `json_each` + check |
| Aggregate | `jsonb_agg`, `jsonb_object_agg` | `JSON_ARRAYAGG`, `JSON_OBJECTAGG` | `FOR JSON AUTO/PATH` | `json_group_array`, `json_group_object` |
| Index | `GIN (...)` | expression / generated col | computed col | generated col |