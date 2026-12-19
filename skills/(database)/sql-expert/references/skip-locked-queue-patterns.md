# SKIP LOCKED and High-Concurrency Queue Patterns

How to design "last item in stock" or "one worker per job" patterns at
scale, without standing up Redis, Kafka, or a separate coordinator.

The case study is real: during Black Friday 2024, Shopify's checkout
infrastructure sustained **$5.1M of transactions per minute**. They
shipped that scale by **removing** complexity (a Redis layer) rather than
adding it — and leaned on a database feature most engineers never use.

## The problem: contention on the last row

Two users try to buy the last unit of stock at the same time. The naive
implementation runs:

```sql
SELECT stock FROM products WHERE id = 1;
-- app decides stock > 0
UPDATE products SET stock = stock - 1 WHERE id = 1;
```

Both transactions read `stock = 1`. Both compute `stock > 0`. Both write
`stock = 0`. The first commit wins; the second silently oversells.
Whatever you do next (lock, optimistic retry, app-level mutex) costs you
a round-trip or, worse, creates a queue of waiting requests.

At checkout scale this isn't a hypothetical. A wrong answer here means
either the customer pays and doesn't receive the goods (chargeback, legal
risk, reputation damage) or the store loses the sale to a false negative.
Both are unacceptable.

## Why the legacy fix (cache + DB) makes it worse

The traditional fix is to put a fast layer in front:

```
client ─→ app ─→ Redis (reservation) ─→ MySQL (truth)
```

That architecture has a fatal flaw: **dual writes without atomicity**.
You reserve the unit in Redis but the record in MySQL is in a separate
transaction. If MySQL fails after Redis succeeded, the unit is reserved
in cache but not in the database — the *ghost inventory* problem. If
Redis fails after MySQL succeeded, the user sees stock in the app but
the cache pretends it doesn't exist.

Whatever you do to reconcile the two (background reconciliation jobs,
change data capture, distributed transactions) costs you more than the
problem you were trying to solve. This is the "tax of distributed state"
— the operational overhead of monitoring, replicating, and debugging
two systems that can disagree.

Shopify's response: **delete Redis**, model stock at row granularity,
let the database's own locking semantics handle the contention.

## The data-model shift: stock as rows

Stop storing stock as `quantity INT` and decrementing it. Store each
unit as its own row:

```sql
CREATE TABLE stock_units (
    unit_id      BIGSERIAL PRIMARY KEY,  -- PG; AUTO_INCREMENT on MySQL
    product_id   INT NOT NULL,
    location_id  INT NOT NULL,
    state        VARCHAR(16) NOT NULL
                 CHECK (state IN ('available', 'reserved', 'sold')),
    reserved_at  TIMESTAMPTZ,
    order_id     BIGINT,
    UNIQUE (product_id, location_id, unit_id)
);

CREATE INDEX idx_stock_units_pick
    ON stock_units (product_id, location_id, unit_id)
    WHERE state = 'available';
```

Ten units = ten rows. A checkout reserves by moving three rows from
`available` to `reserved`, atomically. The database — single source of
truth, single transaction — handles the contention natively.

## SKIP LOCKED: the actual mechanism

```sql
BEGIN;
    UPDATE stock_units
    SET state = 'reserved', order_id = :order_id, reserved_at = now()
    WHERE unit_id IN (
        SELECT unit_id FROM stock_units
        WHERE product_id = :pid
          AND location_id = :loc
          AND state = 'available'
        ORDER BY unit_id
        LIMIT :qty
        FOR UPDATE SKIP LOCKED
    )
    RETURNING unit_id;
COMMIT;
```

What `SKIP LOCKED` does:

- A normal `SELECT ... FOR UPDATE` blocks waiting for any locked row.
- `SKIP LOCKED` skips rows that are already locked and continues to the
  next available row. The query never queues.

Effect on contention: workers no longer wait on each other. They each
pick a distinct set of rows and proceed in parallel. The system extracts
maximum concurrency from the relational engine without any external
coordinator.

`SKIP LOCKED` is available in **PostgreSQL 9.5+** (2016) and **MySQL 8.0+**
(2018). SQLite does not support it.

## Pool sizing: don't grow the table forever

If you let stock units accumulate forever, the table grows by one row
per sale, forever. That's not acceptable.

The pattern is a bounded pool:

```
master stock count: 1000 units of "Product X" at "Warehouse Y"
pool table holds:   a fixed-size window of available rows, say 200
refill job:         when pool dips below a threshold, copy more rows
                    from a master inventory table into the pool
```

A pool of a few hundred rows per (product, location) is enough to give
checkout real parallelism without growing the table per sale. The pool
table is the only hot surface; everything else is bulk-loaded.

## MySQL's gap locking gotcha

`SKIP LOCKED` works in both engines, but MySQL's default isolation
(REPEATABLE READ) brings **gap locking** into the picture. When InnoDB
locks a row to satisfy `FOR UPDATE`, it also locks the gap around it —
preventing inserts into that range. Under heavy concurrent reservations,
those gap locks form a chain and you get spurious deadlocks.

Two practical responses:

1. **Switch the session to READ COMMITTED** for queue/checkout workloads.
   MySQL disables gap locking under READ COMMITTED, so each row lock
   is exactly the row and nothing else. Contention collapses. Cost:
   you lose the consistency guarantees of REPEATABLE READ, which you
   don't actually need for a reservation queue.

   ```sql
   SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
   ```

2. **Lock in a deterministic order.** If workers always pick rows by
   ascending `unit_id` (or some other stable order), two workers can
   never lock the same row, and gap locks never overlap. Adding
   `ORDER BY unit_id LIMIT 1` to every pickup query does this.

Shopify spent real time tuning primary keys and operation order to make
SKIP LOCKED effective on MySQL. The gap-locking behavior was the
hardest part.

## Beyond the query: connection holding time

The Shopify SREs found that the bottleneck wasn't query speed or CPU —
it was **how long each connection held a slot in the pool**. Some
checkout code path was grabbing a connection, doing a slow external API
call, and only releasing the pool slot on its way out. New checkout
workers sat idle waiting for a connection.

Once they instrumented every SQL call with tags and traced where each
connection was held:

- 50% fewer reads against the database
- 33% fewer total transactions
- CPU stayed under 50% even at peak

This is the lesson for SREs: **diagnose where resources are spent, not
where you assume they are**. The slow query that you'd have spent a week
optimizing wasn't the problem. The neighboring service hogging
connections was.

## Other patterns where SKIP LOCKED shines

- **Job queues:** workers each pull a distinct pending job without
  stepping on each other (see `references/transactions-isolation.md`).
- **Cron sweepers:** multiple instances of a job run safely, each
  picking different rows.
- **Distributed rate limiting:** count actions per user without
  serializing all workers on one row.
- **Multi-tenant workers:** each worker grabs its next assigned task
  without coordinator overhead.

## Patterns that look similar but aren't

- `SELECT ... FOR UPDATE` without `SKIP LOCKED` — works, but workers
  queue. At checkout scale, queueing IS the outage.
- `SELECT ... FOR UPDATE NOWAIT` — fail fast if the row is locked,
  don't skip it. Good for "I need this exact row", bad for "I need any
  one of these".
- Advisory locks (PG) — application-level locking on a numeric key.
  Right for "one process runs the migration", wrong for "one process
  per row".

## Quick checklist before reaching for SKIP LOCKED

1. Can the rows be processed in any order, by any worker? If yes,
   SKIP LOCKED is on the table.
2. Do you have a steady, predictable upper bound on the working set?
   If the table grows without bound, you have a different problem.
3. Are you on the right isolation level? PG: default READ COMMITTED is
   fine. MySQL: switch to READ COMMITTED or order your picks
   deterministically.
4. Are your connections released promptly? SKIP LOCKED can't help if
   the worker holds its connection for ten seconds doing other work.

## See also

- [`examples/queue_patterns.sql`](../examples/queue_patterns.sql) — full
  worked queries for PostgreSQL and MySQL.
- [`references/transactions-isolation.md`](./transactions-isolation.md)
  — the lock primitives SKIP LOCKED is built on.