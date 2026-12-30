---
name: qa-backend-integration
description: "Backend specialist skill for integration and API end-to-end tests against real infrastructure, coupled to qa-auditor-core, for NestJS and FastAPI services. Use when the user asks to write, fix or debug backend integration/E2E tests, set up an ephemeral test database, seed and isolate test data, prove tenant isolation or IDOR safety, test stock/balance races, idempotency, double submit, queue consumers, outbox, migrations against existing data, or make a slow/flaky backend suite parallel and trustworthy. Do NOT use for deciding what to test or auditing business rules (use qa-auditor-core), browser/UI tests (use qa-frontend-playwright), unit tests of pure logic, schema/query design (use sql-expert), or implementing the feature itself (use spec-driven)."
metadata:
  version: 1.0.0
  author: Felipe Miiller
---

# QA Backend Integration — Specialist

Level 2/3 specialist skill coupled to `qa-auditor-core`. The core defines
**what** to test and **why**; this skill defines **how** to write, isolate
and debug backend integration/E2E tests for NestJS and FastAPI services.

Philosophy inherited from the core, never overridden here:

- **Integration/E2E first, following the user flow.** Prove the whole real
  path (request → service → database/queue → observable effect). That is
  where the problems live.
- **Anti-tautology.** Assert what the system should do per the source of
  truth (spec, ADR, `AGENTS.md`), not what the endpoint happens to return
  today. A green test that would also pass with the rule broken proves
  nothing.
- **Real infrastructure by default.** Mocking the database, repository or
  queue being integrated invalidates the proof; stub only what the flow
  does not own (uncontrollable paid providers at the extreme edge).
- **Composition precedence:** philosophy, priority or business-rule
  conflicts → `qa-auditor-core` wins; runner API, fixture or stack
  implementation conflicts → this specialist wins.

## Flow inventory: consume it, update it

Tests are not created loose. The core's analysis produces a **flow
inventory** — flow, entities involved, layer, covering test, state
(covered/gap), priority. This skill consumes it:

1. Before writing, name the inventory item(s) this work closes: which
   flow, which gap. No inventory yet → run the core's analysis first
   (entities, relations, user flows crossing them), do not invent tests
   in the dark.
2. A test the user points at ("we still need a test for X") enters the
   inventory first, then gets written like any other item.
3. When done, update the item's state to covered with the test that
   proves it. A gap discovered while writing becomes a new inventory
   item, never a loose note.

## 1. Activation trigger

Load this skill together with `qa-auditor-core` whenever the module or
`AGENTS.md` shows:

- `@nestjs/*` or `fastapi` in the manifest, with HTTP routes, queue
  consumers, cron jobs or CLIs to prove;
- existing integration/E2E suites (`*.e2e-spec.*`, `test_*.py` hitting a
  real database), a test docker-compose, or testcontainers in use;
- a request about test database setup, seeding, tenant isolation, races,
  idempotency, consumers, outbox or migration safety.

## 2. Setup and infrastructure

1. **Check installed versions first** (manifest/lockfile, runner
   `--version`). Never use a test API newer than the installed version;
   if a pattern needs a newer release, say so and propose the upgrade
   instead of writing code that cannot run.
2. **Real ephemeral database.** One container (or schema/database) per
   suite or per parallel worker, created fresh, migrations run from
   zero. Migrations running clean from empty is itself a proof; a suite
   that only works on a hand-prepared database proves nothing about
   deploy.
3. **Never mock the layer being integrated.** No mocked database,
   repository or queue in an integration test. The only stub allowed is
   the extreme edge the flow does not own (payment provider, e-mail,
   third-party API) — and even there, assert the request the system
   *would* send, not just that the stub was called.
4. **Seed through the real boundary or factories.** Arrange data via the
   public API when the flow owns creation; via factories/fixtures writing
   to the real database when it does not. Essential system seed (roles,
   plans, reference data) is re-applied by suite setup, never assumed to
   survive another suite — a truncation by a neighbouring suite must not
   turn this one red.
5. **Isolation between tests.** Each test owns its data: unique tenant/
   user per test or per worker, unique identifiers, cleanup or rollback
   that cannot leak into a parallel neighbour. Serial execution only
   with a named shared constraint, recorded in the project context —
   "tests step on each other" is an isolation bug, not a reason to
   serialize forever.
6. **Determinism where the rule depends on it.** Fixed clock, seeded
   randomness and controlled IDs when the assertion involves dates,
   expiry, ordering or generated codes. Everything else stays real.
7. **Project context file.** Keep one small file with the suite
   (e.g. `.agents/qa-project-context.md`): how auth works, how data is
   seeded/cleaned, which infra runs where, known shared resources.
   Update it when any of these change; do not re-derive them per spec.

Stack detail — load only the reference for the stack in front of you:

- NestJS (Jest/Vitest, supertest, test module wiring):
  [references/nestjs.md](references/nestjs.md) — read before writing or
  fixing a NestJS integration test.
- FastAPI (pytest, httpx/TestClient, async sessions, Alembic):
  [references/fastapi.md](references/fastapi.md) — read before writing
  or fixing a FastAPI integration test.

## 3. Writing patterns

1. **Enter at the real boundary.** HTTP request, published message, cron
   trigger or CLI invocation — the same door production uses. Calling
   the service class directly is a unit test wearing an integration
   costume; it skips guards, validation, serialization and wiring, which
   is where flows break.
2. **Assert the persisted effect, not only the status code.** `201` plus
   the row in the database with the right tenant, amounts and state;
   `200` plus the stock actually decremented; the event actually in the
   outbox. A status-only assertion passes with the rule broken.
3. **Arrange–act–assert with named data.** Factories with explicit
   overrides for the fields the rule cares about; no shared mutable
   fixtures, no test depending on another test's leftovers, no order
   dependence.
4. **Error contract is part of the flow.** Wrong tenant, missing field,
   out-of-domain value, duplicate submit: assert status, error shape and
   that nothing was persisted. No stack trace, SQL or secret in the
   response body.
5. **Lists prove pagination, filter and ordering together** — page 2 of a
   filtered, ordered list with data from two tenants, not an empty list
   returning `200`.
6. **Uploads and files when the flow has them** (product image, import
   CSV): real multipart request, assert stored object/metadata and the
   failure path (wrong type, oversized) persisting nothing.
7. **Await effects, never sleep.** Poll the observable state with a
   timeout (row appears, consumer ack, outbox drained). Fixed sleeps are
   flakiness with a delay; a timeout failure must print the last seen
   state.
8. **One flow, one proof.** A test proves one inventory item; hypotheses
   from §4 become their own tests, named after the rule they defend, so
   a red test reads as a broken rule, not a broken file.

## 4. Hypothesis mapping (core matrix → backend)

For each inventory flow, happy path first, then the applicable rows.
Full recipes: [references/hypotheses.md](references/hypotheses.md) —
read before writing a security, concurrency, messaging or migration
test.

| Hypothesis | Backend proof |
| :--- | :--- |
| IDOR / multi-tenant leak | Tenant B reads/writes tenant A's id → `403`/`404`, nothing persisted, list endpoints never mix tenants |
| Stock/balance race | Two concurrent requests for the last unit/cent → exactly one wins, invariant holds in the database |
| At-least-once idempotency | Same message/request delivered twice → one effect (one charge, one decrement, one notification) |
| Double submit | Same create fired twice concurrently (and with idempotency key when supported) → one record |
| Poison pill | Malformed message → dead-letter/`DEAD` after retry limit, queue keeps flowing |
| Outbox / partial transaction | Failure after DB write, before publish (and vice versa) → no orphan, event eventually published exactly once in effect |
| Migration on existing data | Migrate a database seeded at the previous version → data intact, constraints hold, rollback path stated |
| N+1 / long locks | Query count or lock wait bounded on the hot list/flow; a slow neighbour does not block the critical write |
| Contract & validation | Malformed payload, wrong types, negatives, giant strings → clean `4xx`, nothing persisted, no leak in body |
| Auth edge | No token `401`, wrong role/entitlement `403`, expired/revoked token rejected on the real route |

## 5. Execution and evidence

```bash
# Full integration suite (infra up, migrations from zero)
<project test command from AGENTS.md>

# One file / one inventory item
<runner> <path-to-spec> -t "<flow name>"

# Stability proof for a new or repaired test
<runner> <path-to-spec> --repeat=<n>   # or the stack equivalent
```

- Report the exact command, environment (container versions, database
  version) and result. "Tests pass" without the command is not evidence.
- A new or repaired test proves stability by repeated runs, including
  parallel mode when the suite runs parallel. Flaky is a defect with an
  owner and a deadline, never a reason to weaken the assertion, add a
  sleep, or retry until green in the same run.
- CI runs the same infra recipe as local (same compose/testcontainers
  definition), sharded by file/worker when slow — never a different,
  weaker database engine "for speed".
- On failure, evidence travels with the report: failing assertion,
  persisted state at failure, relevant logs/traces, and the inventory
  item it blocks.

## Examples

**Example 1 — catalog flow with stock race:**
Input: "Test that buying the last unit of a product variation cannot
oversell."
Output: inventory item named (checkout flow, product/variation/stock
entities); arrange product + variation with stock 1 via API/factory in a
fresh tenant; fire two concurrent orders at the real HTTP boundary;
assert exactly one `201`, the other a clean conflict, stock `0` (never
`-1`) and exactly one order row persisted; inventory item marked covered.

**Example 2 — consumer idempotency:**
Input: "Our payment consumer sometimes charges twice."
Output: publish the same confirmed-payment event twice to the real
queue; await processing by polling order state; assert one charge
effect, one notification, empty dead-letter; then a malformed event
proves the poison-pill path without jamming the queue.

## Error handling

- **Suite red only after another suite ran:** shared-state truncation or
  seed assumption — fix isolation/seed re-application, never mock the
  database to make it green.
- **Test passes alone, fails in parallel:** shared tenant/ids/clock —
  isolate per worker/test; serializing is a temporary named constraint,
  not the fix.
- **Migration test needs production-like data:** seed the previous
  schema with representative rows (including edge values) in the
  ephemeral database; never point tests at a shared/staging database.
- **External provider cannot run in test:** stub only that edge, assert
  the outgoing request contract, and record the gap in the inventory —
  the flow is partially covered, say so.
- **Expectation impossible in one turn** (infra missing, credentials,
  long migration): state what blocks, what was proven, and what remains
  a gap. Never fake a pass.

## References on demand

- [references/nestjs.md](references/nestjs.md) — NestJS test module,
  supertest, Jest/Vitest wiring. Load only for NestJS work.
- [references/fastapi.md](references/fastapi.md) — FastAPI pytest, httpx,
  async session and Alembic patterns. Load only for FastAPI work.
- [references/hypotheses.md](references/hypotheses.md) — recipes for
  IDOR/tenant, races, idempotency, poison pill, outbox, migrations.
  Load before writing one of those tests, not for a plain happy path.

## Credits

Original skill by Felipe Miiller; see `NOTICE.md`.
