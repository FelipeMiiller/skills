# Failure Hypotheses Matrix (stack-agnostic)

For each mapped flow, validate the **happy path** and systematically
select the hypotheses applicable to the layer.

---

## A. Synchronous communication (REST, RPC, GraphQL, WebSockets)

- **Contracts and validation:** malformed payload, missing required
  fields, wrong types, out-of-domain values (negatives, undue zero,
  nulls, giant strings), extra fields rejected or sanitized.
- **Error semantics:** correct status codes (`400` vs `403` vs `404` vs
  `409` vs `422` vs `500`), no stack trace, SQL query or secrets leaking
  in the response.
- **Resilience:** timeout on an external dependency, temporary
  unavailability, partial failure.
- **Edge security:** missing authentication (`401`), missing permission
  or add-on/entitlement (`403`), expired/revoked token, cross-user or
  cross-tenant access (**IDOR / multi-tenancy leak**).

## B. Asynchronous communication, outbox and messaging

- **Idempotency (at-least-once delivery):** deliver the **same message
  two or more times**. Does the consumer ignore it safely, or duplicate a
  charge, notification or stock decrement?
- **Poison pills (malformed messages):** does a corrupted payload go to a
  dead-letter queue / `DEAD` state after a retry limit, or jam the queue
  in an infinite loop?
- **Order and delay:** impact when events arrive out of order (e.g.
  cancellation before creation).
- **Transactional consistency:** database writes but publishing fails (or
  vice versa) — is there transactional atomicity (e.g. outbox in the same
  transaction)?

## C. Persistence, state and concurrency

- **Atomicity:** does a failure mid multi-step operation roll back fully,
  leaving no orphan records?
- **Race conditions:** do two simultaneous requests on the same critical
  resource (last stock unit, balance, coupon, time-slot reservation)
  preserve invariants via lock or constraint?
- **Cache invalidation:** after a mutation or permission/subscription
  change, do subsequent reads reflect real state, with no stale data?

## D. Frontend and user journeys

- **Real journey:** a real interaction on screen fires the real request
  and confirms persistence.
- **UI edge states:** slow loading, `4xx`/`5xx` errors showing clear
  feedback without breaking the screen, connection loss, empty states.
- **Duplicate-action protection:** does a fast double click on critical
  buttons ("Finish", "Pay", "Save") disable resubmission or prevent
  duplicate creation?
- **State synchronization:** does reloading the page after a mutation
  prove real backend persistence (not just local optimistic state that
  failed silently)?

---

## Stack-agnostic conceptual examples

### 1. Integration (messaging/outbox + database + idempotency)

```text
INTEGRATION_TEST "Processes payment and guarantees idempotency":
  create_order_in_db(id: "ORD-123", status: "AWAITING_PAYMENT", amount_cents: 10000)
  event = { order_id: "ORD-123", status: "APPROVED", transaction_id: "TX-999" }

  // Act 1: normal delivery
  publish_event("payments.confirmed", event)
  await_processing(timeout: 5s)

  expect(find_order("ORD-123").status == "PAID")
  expect(count_notifications("ORD-123") == 1)

  // Act 2: duplicate delivery (at-least-once)
  publish_event("payments.confirmed", event)
  await_processing(timeout: 5s)

  expect(count_notifications("ORD-123") == 1)
  expect(dead_letter_queue_empty())
```

### 2. End-to-end (interface → API → persistence)

```text
E2E_TEST "User finishes checkout and the system prevents a duplicate order":
  authenticate_user("customer@test.com")
  add_item_to_cart(product_id: "PROD-1", qty: 1)

  navigate_to("/checkout")
  fill_valid_payment_data()
  double_click_fast(button: "Confirm order")

  expect_url("/order-confirmed")
  expect_visible_text("Order placed successfully")
  reload_page()
  expect(list_user_orders("customer@test.com").length == 1)
```
