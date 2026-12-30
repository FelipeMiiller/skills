# Backend hypothesis recipes

Load before writing a security, concurrency, messaging or migration
test. Each recipe: arrange at the real boundary, act, assert the
persisted effect. Happy path for the flow must already exist (see
`../SKILL.md` §4); these prove the rule under attack, not the feature.

## IDOR / multi-tenant leakage

1. Create tenant A and tenant B, each with its own user and a record of
   the flow's entity (product, order, document).
2. As B, read, update and delete A's record by id; list with filters
   that would match A's data; try bulk/export endpoints too.
3. Assert `403` or `404` (whichever the source of truth defines — never
   `200` with A's data, never `500`), A's record unchanged in the
   database, and B's lists contain only B's rows.
4. Repeat for the unauthenticated case (`401`) and wrong-role case
   (`403`) on the same routes.

## Stock / balance race

1. Arrange the scarce resource at the boundary value: stock `1`, balance
   exactly one purchase, one coupon, one time slot.
2. Fire two (or N) concurrent real requests competing for it.
3. Assert exactly one succeeds, the rest get a clean conflict/business
   error, and the persisted invariant holds (stock `0`, never negative;
   balance never below zero; exactly one order/charge row).
4. A sequential version of this test proves nothing about the race —
   concurrency must be real (parallel requests, independent
   connections/sessions).

## At-least-once idempotency (consumer and request)

1. Deliver the same event (same idempotency/transaction id) twice, then
   a third time after a delay.
2. Poll persisted state after each delivery.
3. Assert the effect happened exactly once: one charge, one stock
   decrement, one notification, order state correct, dead-letter empty.
4. Same shape for HTTP creates with an idempotency key: replay returns
   the original result, no second record.

## Double submit

1. Fire the same create twice concurrently without an idempotency key
   (double click, client retry, gateway replay).
2. Assert the business rule's answer: one record (unique constraint /
   deduplication) or a documented, intentional two — whichever the
   source of truth says. "Whatever happened" is not an assertion.

## Poison pill

1. Publish a malformed message (missing fields, wrong types, unknown
   version) followed by a valid one.
2. Assert the malformed message lands in dead-letter/`DEAD` after the
   retry limit, the valid message still processes, and the consumer
   does not loop or crash the worker.
3. Assert the dead-letter record carries enough context to diagnose
   (payload, error, attempts).

## Outbox / partial transaction

1. Arrange a flow that writes state and publishes an event.
2. Inject failure at each seam: after DB commit before publish; during
   publish; consumer down then recovering.
3. Assert no orphan state (order without event, event without order),
   and eventual exactly-once *effect* after recovery — duplicates in
   delivery are fine, duplicates in effect are not (see idempotency).

## Migration on existing data

1. Build the database at the previous release's schema, seed
   representative rows including edge values (nulls where allowed,
   boundary amounts, old enum values, large-ish volume for the hot
   table).
2. Run the new migration; assert data intact and transformed as
   specified, new constraints hold, and the application boots and
   serves the critical flow against the migrated database.
3. State the rollback path (down migration or forward-fix) in the
   report; an untested down migration is a gap, say so.

## N+1 / long locks

1. Seed a realistic list size across two tenants; call the hot list/flow
   endpoint with query counting enabled (ORM logging/counter).
2. Assert query count is bounded independent of page size, and response
   contains only the caller's tenant.
3. For lock risk: hold the contended row in one transaction, prove the
   critical write either waits within its timeout or fails cleanly —
   never corrupts, never hangs the suite.

## Contract and validation

- Malformed JSON, missing required fields, wrong types, negatives,
  undue zero, giant strings, extra fields: clean `4xx` with the
  documented error shape, nothing persisted, no stack trace/SQL/secret
  in the body.
- Boundary values the rule names (min, max, exactly-at-limit) on both
  sides: at-limit passes, one past it fails cleanly.
