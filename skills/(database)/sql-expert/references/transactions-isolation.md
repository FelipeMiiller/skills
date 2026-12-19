# Transactions and Isolation Levels

A quick map of ACID, the four standard isolation levels, how each database
defaults, and how to actually lock rows without deadlocking.

## ACID, in one paragraph

A transaction is `BEGIN; ...; COMMIT` (or `ROLLBACK`). Databases guarantee:

- **Atomicity** — all-or-nothing across the statements in the transaction.
- **Consistency** — constraints (FK, CHECK, UNIQUE) hold before and after.
- **Isolation** — concurrent transactions don't see each other's in-progress writes.
- **Durability** — once committed, the data survives crashes.

## Isolation levels (SQL standard)

| Level | Dirty read | Non-repeatable read | Phantom read | Serialization anomaly |
|---|:-:|:-:|:-:|:-:|
| READ UNCOMMITTED | ✓ | ✓ | ✓ | ✓ |
| READ COMMITTED | ✗ | ✓ | ✓ | ✓ |
| REPEATABLE READ | ✗ | ✗* | ✓ | ✓ |
| SERIALIZABLE | ✗ | ✗ | ✗ | ✗ |

\* Most engines stop there. PostgreSQL's REPEATABLE READ still allows
phantoms within a single statement but blocks phantom-causing writes; use
SERIALIZABLE for full protection. MySQL's REPEATABLE READ uses gap locks
to also block phantoms.

### Defaults by engine

| Engine | Default | Notes |
|---|---|---|
| PostgreSQL | READ COMMITTED | Use SERIALIZABLE (SSI) or explicit locks for money |
| MySQL/InnoDB | REPEATABLE READ | Gap locks do most of the work; READ COMMITTED disables them |
| SQL Server | READ COMMITTED | Has `SNAPSHOT` and `READ_COMMITTED_SNAPSHOT` for MVCC |
| SQLite | SERIALIZABLE | Always; uses a global write lock — keep transactions short |

Set per-transaction:

```sql
-- PostgreSQL
BEGIN ISOLATION LEVEL REPEATABLE READ;
... COMMIT;

-- MySQL
SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;
... COMMIT;     -- or ROLLBACK

-- SQL Server
SET TRANSACTION ISOLATION LEVEL SNAPSHOT;
... COMMIT;
```

## Row-level locking

Default `SELECT` does **not** lock rows. To lock for update:

```sql
-- PostgreSQL / MySQL
SELECT * FROM accounts WHERE id = 1 FOR UPDATE;
SELECT * FROM accounts WHERE id = 1 FOR NO KEY UPDATE;  -- PG: weaker lock
SELECT * FROM accounts WHERE id = 1 FOR SHARE;          -- shared lock

-- Skip rows already locked (great for queue workers)
SELECT * FROM jobs
WHERE status = 'pending'
ORDER BY id
LIMIT 1
FOR UPDATE SKIP LOCKED;

-- Fail fast if the row is locked
SELECT * FROM accounts WHERE id = 1 FOR UPDATE NOWAIT;

-- SQL Server equivalents
SELECT * FROM accounts WITH (UPDLOCK, HOLDLOCK) WHERE id = 1;
SELECT * FROM accounts WITH (ROWLOCK, UPDLOCK, READPAST) WHERE id = 1;
```

## Advisory locks (PostgreSQL only)

Application-managed locks keyed by a bigint or two ints. Useful for
"only one process runs the migration at a time" or "only one cron
sweeper":

```sql
-- Try to acquire; returns true if got it
SELECT pg_try_advisory_lock(42);

-- Block until acquired
SELECT pg_advisory_lock(42);

-- Release
SELECT pg_advisory_unlock(42);
```

Use `pg_try_advisory_xact_lock(...)` to scope the lock to the current
transaction — released automatically on `COMMIT`/`ROLLBACK`.

## Snapshots (PostgreSQL / SQL Server)

MVCC means readers don't block writers and vice-versa. PostgreSQL takes
a per-transaction snapshot at first statement. SQL Server needs
`ALLOW_SNAPSHOT_ISOLATION` or `READ_COMMITTED_SNAPSHOT` enabled at the
database level before `SNAPSHOT` is usable.

## Deadlock prevention

Most production deadlocks come from one of three patterns:

1. **Inconsistent lock order.** Two transactions touch A then B vs B then A.
   Always acquire locks in the same global order (e.g. always the lower id first).
2. **Long-running transactions.** They hold locks while doing unrelated work.
   Keep transactions as short as possible — fetch inputs, BEGIN, write, COMMIT.
3. **Lock escalation surprises.** A small statement that suddenly touches
   many rows. Use row-level locks (`SELECT ... FOR UPDATE LIMIT n`) and
   batch.

PostgreSQL detects deadlocks and aborts one transaction with
`40P01 (deadlock_detected)`. Always have a retry loop around such code:

```python
for attempt in range(3):
    try:
        with db.connection() as conn:
            conn.execute(text("UPDATE ... FOR UPDATE"))
            conn.commit()
        break
    except OperationalError as e:
        if "deadlock" in str(e).lower():
            time.sleep(0.05 * (2 ** attempt))
            continue
        raise
```

## Practical patterns

### Money transfer

```sql
BEGIN;
    -- Lock in stable order to avoid deadlocks
    SELECT balance FROM accounts WHERE id = :lowest_id FOR UPDATE;
    SELECT balance FROM accounts WHERE id = :highest_id FOR UPDATE;
    UPDATE accounts SET balance = balance - :amount WHERE id = :from_id;
    UPDATE accounts SET balance = balance + :amount WHERE id = :to_id;
    INSERT INTO transfers (from_id, to_id, amount) VALUES (:from_id, :to_id, :amount);
COMMIT;
```

### Queue worker

```sql
-- Worker pulls one pending job without blocking other workers
BEGIN;
SELECT id, payload
FROM jobs
WHERE status = 'pending'
ORDER BY id
LIMIT 1
FOR UPDATE SKIP LOCKED;

UPDATE jobs SET status = 'running', started_at = now() WHERE id = :id;
COMMIT;
```

### Idempotent migration lock

```sql
-- Run once across the cluster; harmless if you re-run
SELECT pg_advisory_xact_lock(hashtext('migration_2025_01_add_orders_status'));
-- proceed with migration
```

### Optimistic concurrency (no SELECT FOR UPDATE)

Add a `version INT NOT NULL DEFAULT 0` column and check on update:

```sql
UPDATE orders
SET status = 'shipped', version = version + 1
WHERE id = :id AND version = :expected_version;

-- affected_rows == 1 -> success
-- affected_rows == 0 -> someone else updated; reload + retry
```

### Read-your-writes after a write in another session

After committing in service A, service B should still see the new row.
With READ COMMITTED this works fine for a fresh transaction; if you use
SERIALIZABLE / REPEATABLE READ, ensure the read transaction started
*after* the write committed (or use a snapshot at statement-level).

## Common mistakes

- Wrapping a single statement in `BEGIN/COMMIT` "just in case" — adds
  round trips with no benefit on most engines.
- Using `SERIALIZABLE` everywhere because "it's safest". You'll get
  serialization-failure retries; prefer lower isolation + explicit locks.
- Forgetting `FOR UPDATE` on a row you then `UPDATE` — another
  transaction can change it between SELECT and UPDATE.
- Holding a transaction across an HTTP call. Lock TTL is real; the row
  waits and other transactions queue.
- Doing reports in a SERIALIZABLE transaction. Reports don't need it and
  pay the cost.