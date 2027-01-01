# Flow inventory method

Load this reference before **Step 2 (Domain & flow analysis)** or when
reconciling or updating a **Living Flow Inventory** in Audit mode. Skip
it in Closeout-only mode (unless flow mapping is requested) and on
negative triggers.

Entry-point lists catch isolated routes, not broken business journeys.
Analyzing the domain first reveals cross-entity invariants, lifecycle
transitions, and multi-step user processes that raw endpoint enumeration
misses.

## 1. Four-step domain & flow analysis

Perform these four steps before writing any test:

1. **Entities:** list the core domain entities in scope, their states
   (draft, active, archived, reserved, etc.), and their primary
   identifiers.
2. **Relationships & cross-entity invariants:** map cardinality and
   coupling between entities (1:1, 1:N, N:M) and the rules that span
   them (e.g., deleting a parent with active child balances is blocked;
   available stock never drops below zero across concurrent orders).
3. **End-to-end user/process journeys + boundary entry points:** derive
   complete journeys across those entities — triggered by users, jobs,
   webhooks, or batch imports/exports — and attach the concrete boundary
   entry points (UI screens, HTTP/RPC routes, async consumers, CLIs).
   List raw entry points only as anchors for journeys, never as the
   whole test plan.
4. **Cross-context ownership check (optional handoff):** when it is
   unclear which context owns writes to an entity or attribute (for
   example, catalog attributes vs. warehouse stock vs. tax codes), do
   not duplicate DDD modeling inside QA. Flag the ambiguity and consult
   `bounded-context-modeling` (and record `[DOC-DRIFT]` if docs disagree).

## 2. Prioritization rubric (`business risk × user frequency`)

Score each mapped flow using business risk (financial loss, data
corruption, security/isolation breach, irreversible action) multiplied
by how often users or automated processes execute it:

| Priority | When to assign | Examples |
| :--- | :--- | :--- |
| **P0** | High risk × high/medium frequency, or critical security/data-loss/money invariant even if rare | Auth/tenant isolation, stock reservation concurrency, payment/webhook idempotency, destructive delete guards |
| **P1** | Medium risk × high frequency, or high risk × low frequency | Bulk CSV import/export round-trips, multi-step edit lifecycles, async retry/poison-pill handling |
| **P2** | Low risk or cosmetic behavior; rare secondary edge paths | Optional filters, secondary sort orders, non-critical formatting helpers |

Choose the lowest-cost layer that genuinely proves the invariant under
the testing trophy: **Integration** for persistence/messaging/locks,
**E2E** for complete user journeys, and surgical **Unit** only for pure,
I/O-free logic.

## 3. Living Flow Inventory template

Store the inventory where the repo keeps QA/spec records — by default:
- Module or repo scope: `.specs/qa/flow-inventory.md`
- Single feature scope: `.specs/features/<feature>/flow-inventory.md`

```markdown
# Flow inventory — <module or feature>

Updated: <date> | Source of truth: <AGENTS.md, README, ADR/spec>

| Flow ID | User / Process Flow | Entities & Rules | Layer | Priority | Covering Test(s) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| FLOW-01 | <Actor does X -> observable outcome Y> | <Entities + invariant / rule> | Integration / E2E / Unit | P0 / P1 / P2 | <path/to/test::case or —> | gap / covered / deferred |
```

## 4. Strict status rules

| Status | Required criteria |
| :--- | :--- |
| `covered` | Linked to a concrete test file and case name (`path/to/test::case`) inside the repository's **permanent test suite** (runnable via the official suite command — never a loose or temporary script), **plus** execution evidence at the current code state against an **isolated test DB** (fail-closed against dev/staging/prod) with **zero orphaned records** after teardown, proving the invariant without tautology or mocking the integrated layer. |
| `gap` | Default for every mapped or newly discovered flow without qualifying proof. Open work item driving Step 4. |
| `deferred` | Allowed **only** with an explicit user decision and recorded reason (e.g., `deferred (user decision YYYY-MM-DD: <reason>)`). Never defer silently to shrink the backlog. |

## 5. User-identified & ad-hoc test intake

Whenever the user points out a missing test or you uncover an unmapped
scenario mid-session:

1. **Register first:** add a new row to the Living Flow Inventory with a
   unique `Flow ID`, the entities and rules involved, target layer,
   priority, and `Status: gap` **before** writing the test.
2. **Never leave it loose in chat:** a verbal note or chat promise is
   not coverage tracking.
3. **Close with evidence:** after implementing the test and running it
   against real/ephemeral infrastructure (for Integration/E2E), attach
   the exact test file/case reference and transition the row to
   `covered`.

## 6. Gap-reconciliation cycle checklist

Run this check after every batch of tests (Step 5):

- [ ] Every mapped flow has a row in the Living Flow Inventory.
- [ ] Every `covered` row cites an existing test file and case name
  inside the repository's permanent suite (runnable via the official
  command — never an ad-hoc/temporary script), verified with real
  execution output against an isolated test DB (fail-closed against
  dev/staging/prod) and zero orphaned records after teardown.
- [ ] **Flag weak coverage honestly:** a unit-only test (e.g., SKU
  string formatting) or a tautological/mocked test does **not** make a
  persistence, concurrency, or end-to-end flow `covered` — keep that
  row as `gap` and note what existing partial test exists.
- [ ] Newly discovered edge flows or failure paths from test runs are
  added as new `gap` rows.
- [ ] Any `deferred` row cites the explicit user decision and reason.
- [ ] Open `gap` rows remaining? **State the loop explicitly in the
  reconciliation output:** reconcile → pick highest-priority open gap
  (`P0` → `P1` → `P2`) → write and run test → reconcile again until open
  gaps reach zero or the user explicitly marks rows `deferred` or stops.

## 7. Worked example (generic catalog)

Entities & relationships: `Product` 1:N `Variant`; `Variant` 1:1/1:N
`StockBalance` (owned by Inventory if separated — consult
`bounded-context-modeling` when write ownership is ambiguous);
`Product`/`Variant` 1:N `Media`.

Key cross-entity invariants:
- Available stock cannot go negative under concurrent reservations.
- A variant with active stock balance cannot be hard-deleted.
- CSV export/import round-trips special delimiters and quotes without
  corrupting fields or duplicating SKUs.
- SKU formatting is a pure helper (surgical unit test only, never a
  substitute for lifecycle or DB constraints).

| Flow ID | User / Process Flow | Entities & Rules | Layer | Priority | Covering Test(s) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| CAT-01 | Merchant creates product with variants and media, then views persisted detail | `Product`, `Variant`, `Media`; unique SKU per tenant | E2E | P0 | `e2e/catalog/create-product.spec.ts::creates product with variants and media` | covered |
| CAT-02 | Concurrent orders reserve the last units of a variant | `Variant`, `StockBalance`; no negative balance, atomic lock | Integration | P0 | — | gap |
| CAT-03 | Merchant attempts to delete a variant that still holds active stock | `Variant`, `StockBalance`; deletion rejected, state unchanged | Integration | P0 | — | gap |
| CAT-04 | Bulk CSV export escapes delimiters/quotes and survives re-import without corruption | `Product`, `Variant`; lossless round-trip, idempotent SKU upsert | Integration | P1 | — | gap |
| CAT-05 | SKU normalizer strips whitespace and uppercases input | Pure string helper; format rule only | Unit | P2 | `unit/sku.test.ts::normalizes sku` | covered |

Reconciliation takeaway: `CAT-05` passing does **not** cover catalog
persistence or variant invariants. Only `CAT-01` (E2E) and `CAT-05`
(Unit) are `covered`; `CAT-02`, `CAT-03`, and `CAT-04` remain open
`gap` rows driving the next test-creation cycle.
