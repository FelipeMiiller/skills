# Context Map — Relationships Between Bounded Contexts

Load this reference when mapping bounded contexts (Phase 1), designing how
two modules relate (Phase 2), evaluating a split (Phase 6), or when the same
word means different things in different parts of the system.

It builds on the central rule from `SKILL.md`:

- **Module = bounded context** — one business capability, one ubiquitous
  language, its own state, only a public contract exposed.
- **Submodule = dependent capability inside a module** — internal only
  (e.g. `iam/{user,auth,authz,company}`, `catalog/{product,stock}`).
- **No circular dependencies** between modules or submodules.
- **`shared/` carries no domain** — technical infrastructure only.

A context map only maps **modules** (bounded contexts) and external systems.
Submodules never appear on the context map: they have no relationship with the
outside world except through their parent module. If a "submodule" needs a
relationship of its own on the map, it is a module — run the Phase 6 split
test.

## What a Context Map Is

A context map is the explicit diagram + written record of:

1. Every bounded context (module) in the system and the capability it owns.
2. Every external system the monolith integrates with.
3. The **relationship pattern** on each connection, its direction
   (who is upstream, who is downstream), and the contract that crosses it.
4. The translation that happens at each boundary, if any.

It is a living artifact, not a one-time drawing: update it whenever a module
is created, split, merged, or changes its public contract (hand the upkeep to
`living-docs`; record contested changes with `create-adr`).

### Example map

```
                        ┌──────────────────────────────┐
                        │  External: Payment Provider  │
                        └──────────────▲───────────────┘
                                       │ ACL (billing translates
                                       │ provider model → billing model)
┌─────────┐  published   ┌─────────┐   │   ┌──────────────┐
│   IAM   │──language───▶│ Catalog │   └───│   Billing    │
│ user    │  UserRegis-  │ product │       │              │
│ auth    │  tered,      │ stock   │       └──────▲───────┘
│ authz   │  CompanyId   └────┬────┘              │
│ company │                   │ published         │ customer–supplier
└────┬────┘                   │ language          │ (billing is customer,
     │ open-host              │ StockReserved     │  catalog is supplier)
     ▼                        ▼                   │
┌──────────────┐        ┌─────────────────────────┴──┐
│ Notifications│        │           Orders           │
└──────────────┘        └────────────────────────────┘
```

Reading it: submodules are listed inside their module for orientation only;
every arrow starts and ends at a module boundary and is labeled with its
relationship pattern and the contract that crosses it.

## Relationship Patterns

### Anti-Corruption Layer (ACL)

The downstream context builds a translation layer that converts the upstream
(or external) model into its own language, so foreign concepts never leak
into its domain.

- **Use when:** integrating an external/legacy system; the upstream model is
  messy, unstable, or speaks a different language; your context must stay
  clean even if upstream changes.
- **Avoid when:** both contexts are yours, stable, and already share a clean
  published language — a full ACL is then needless ceremony.
- **In NestJS:** an adapter inside the downstream module's infrastructure
  layer (e.g. `billing/infrastructure/payment-provider.acl.ts`) that maps
  provider DTOs/webhooks to billing aggregates and events. The rest of billing
  never imports provider types.
- **Example:** the payment provider's `charge.succeeded` webhook and its
  `customer` object are translated by billing's ACL into billing's
  `InvoicePaid` event and `BillingAccount` reference.

### Shared Kernel

Two contexts deliberately share a small, jointly owned subset of the domain
model. Both teams/contexts must agree on every change to it.

- **Use when:** a tiny concept is genuinely identical in both contexts and
  duplicating it would cause real inconsistency (not just inconvenience).
- **Avoid when:** the "shared" concept is growing, changes for reasons from
  only one side, or is really one context's model being imposed on the other.
  Default answer is **no shared kernel**.
- **Central-rule guardrail:** a shared kernel is domain, so it must never be
  smuggled into `shared/` (which carries no domain). It is an explicit,
  minimal, versioned package owned jointly by the named contexts, adopted via
  an ADR (`create-adr`), with its own tests. If you cannot name its two
  owners and its exact contents, it is not a shared kernel — it is leakage.
- **Example:** `billing` and `catalog` agree a minimal `Money` (amount +
  currency, rounding rules) kernel. `Price`, `Discount`, and `Tax` stay in
  their own contexts; only `Money` is shared.

### Customer–Supplier

The downstream context (customer) depends on the upstream context (supplier),
and the supplier takes the customer's needs into account when evolving its
contract — typically with agreed tests (contract tests) protecting the
customer.

- **Use when:** both contexts are yours, the dependency is real and one-way,
  and the supplier can commit to not breaking the customer silently.
- **Avoid when:** the supplier cannot or will not prioritize the customer
  (then the customer protects itself with an ACL), or the dependency would
  create a cycle (then one side must publish events instead).
- **In NestJS:** supplier exposes a public facade/published DTOs; customer
  imports only that contract; contract tests run in the supplier's CI.
- **Example:** `billing` (customer) reads product pricing through catalog's
  public contract; `catalog` (supplier) runs billing's contract tests before
  changing `CatalogFacade`.

### Published Language

The upstream context publishes a well-documented, versioned language — DTOs
and/or events — that downstream contexts consume. The published language is
the contract; the upstream's internal model is not.

- **Use when:** several downstream contexts consume the same facts; you want
  downstream decoupled from upstream internals; events cross the boundary.
- **Avoid when:** there is exactly one consumer with bespoke needs
  (customer–supplier may be simpler).
- **In NestJS:** versioned event/DTO types exported from the module's public
  contract (e.g. `UserRegisteredV1`, `StockReservedV1`), documented in the
  module README; breaking changes ship as a new version, never in place.
- **Example:** `iam` publishes `UserRegistered`, `CompanyCreated`, and
  `CompanyId`; `catalog`, `billing`, and `notifications` consume them without
  importing anything from `iam/user` or `iam/company`.

### Conformist

The downstream context simply adopts the upstream model as-is, with no
translation, because it has no power or no reason to resist it.

- **Use when:** the upstream is an external standard you must follow anyway,
  or the downstream context is thin and the upstream model is good enough.
- **Avoid when:** the upstream model would distort your domain language or
  change under you — that is exactly what an ACL is for. Conformist is a
  conscious trade-off, never a default born of laziness.
- **In NestJS:** downstream uses upstream DTOs/types directly at its boundary
  and accepts upstream naming inside the affected area; document the decision
  and its blast radius in the context map.
- **Example:** a reporting module conforms to the tax authority's invoice
  schema instead of translating it into its own model.

### Open-Host Service

The upstream context offers a general, documented protocol/API designed for
many consumers, rather than a bespoke integration per consumer.

- **Use when:** many present/future consumers need the same capability;
  the context is a platform capability (identity, notifications, files).
- **Avoid when:** there is one consumer (customer–supplier is cheaper) or the
  "general" API would expose internals/submodules.
- **In NestJS:** a stable public facade + published language (events/DTOs),
  versioned, with usage documented in the module README/`docs/`; consumers
  integrate against the protocol, never against submodules.
- **Example:** `iam` is an open host for identity: any module may verify a
  principal and read published identity facts through the IAM contract, while
  `user`/`auth`/`authz`/`company` stay internal.

### Also worth naming

- **Partnership:** two contexts succeed or fail together and coordinate every
  change. Powerful but expensive; in a monolith, ask whether they are really
  one context with two submodules.
- **Separate Ways:** no integration at all — duplication is cheaper than
  coupling. A legitimate, explicit choice; record it so nobody "fixes" it.
- **Big Ball of Mud:** no boundaries, everything imports everything. If the
  map looks like this, name it honestly and plan extraction context by
  context; state isolation violations found here are P0.

## Ubiquitous Language and Glossary per Context

Each bounded context owns a **ubiquitous language**: the exact terms its code,
tests, APIs, events, and conversations use, with one meaning inside that
context. The glossary is where that language is written down — one glossary
per module, kept with the module (README or `docs/`), never a single global
glossary that pretends words mean the same thing everywhere.

Rules:

- The same word may mean different things in different contexts. That is
  normal and is often the clearest signal of where a boundary belongs.
- Inside a context, a term has exactly one meaning. Synonyms for the same
  concept, or one name for two concepts, are defects to fix in code and docs
  together.
- Entity/type names carry the context where ambiguity is possible
  (`BillingAccount`, `CatalogProduct`) — never bare `Account`, `Product`,
  `User` exported across boundaries.
- Submodules speak their parent context's language. If a submodule needs its
  own glossary, it is probably its own bounded context (Phase 6).
- `shared/` uses no domain terms at all; its vocabulary is technical
  (pool, logger, cache, token).

### Glossary template (one per module)

| Term | Meaning in this context | Not to be confused with | Example |
|---|---|---|---|
| Account | … | … | … |
| Company | … | … | … |

### Worked example — same word, different contexts

| Term | In `iam` | In `catalog` | In `billing` |
|---|---|---|---|
| User | A login identity with credentials and roles (`iam/user`) | — (catalog does not model users) | — (billing references `CompanyId` only) |
| Company | The tenant/organization a user belongs to (`iam/company`) | The seller whose products are listed, referenced by ID | The payer on an invoice, referenced by ID |
| Product | — | A sellable catalog entry (`catalog/product`) | A line-item description snapshot on an invoice |
| Stock | — | Availability and reservations (`catalog/stock`) | — (billing never reads stock) |

Note how `catalog` and `billing` hold only **references by ID** (plus the
published facts they need), never the other context's entities or tables.
That is state isolation (P0) expressed in language.

## Decision Table — Choosing a Relationship

| Situation | Pattern | Direction | Contract that crosses | Protect with |
|---|---|---|---|---|
| External/legacy system with its own model | ACL | External → your context | Translated events/aggregates inside your context | ACL mapping tests |
| Upstream model is a standard you must follow | Conformist | Upstream → downstream | Upstream schema, adopted as-is | Documented decision + blast radius |
| One internal consumer, supplier can cooperate | Customer–supplier | Supplier → customer | Public facade / published DTOs | Contract tests in supplier CI |
| Many consumers need the same facts | Published language | Publisher → all consumers | Versioned events/DTOs (`…V1`) | Versioning policy, schema tests |
| Platform capability for many/future consumers | Open-host service | Host → any consumer | Stable protocol: facade + published language | Versioned docs, deprecation policy |
| Tiny concept truly identical in two contexts | Shared kernel | Jointly owned | Minimal shared package (never `shared/`) | ADR, joint ownership, own tests |
| Two contexts must change in lockstep | Partnership | Both ways | Coordinated contracts | Joint planning; re-check if it's one context |
| Integration costs more than duplication | Separate ways | None | None (explicit non-relationship) | Recorded decision on the map |
| Consumer needs a submodule directly | **None — redraw** | — | Route via parent public contract, or promote submodule to module (Phase 6) | Boundary linter |
| Relationship would create a cycle | **None — redraw** | One way only | Events / published language from the owner | Boundary linter, cycle check |

## Drawing and Updating the Map — Process

1. List candidate contexts from the domain (capabilities, languages,
   lifecycles). Each becomes a module; dependent capabilities go inside as
   submodules and stay off the map.
2. Add external systems. For every connection, pick a pattern from the
   decision table and write the direction (upstream → downstream) and the
   exact contract (facade, DTO, event + version) on the arrow.
3. Check for cycles. Any cycle is redrawn: one side publishes events/a
   published language, or the contexts merge.
4. Write/refresh each module's glossary; resolve term collisions by renaming
   per context, not by forcing one global meaning.
5. Record contested choices (shared kernel, conformist, separate ways) with
   `create-adr`; keep the map and glossaries current with `living-docs`.
6. Validate in code: public contracts match the map, no submodule imports
   from outside, no domain terms in `shared/` — run
   `python scripts/lint_boundaries.py [ROOT]` (Windows:
   `py -3 scripts/lint_boundaries.py [ROOT]`).

## Anti-Patterns

- ❌ A submodule on the context map, or imported by another module.
- ❌ Domain types/rules parked in `shared/` and called a "shared kernel"
  without joint owners, an ADR, or a version.
- ❌ Conformist by accident: upstream types leaking everywhere because nobody
  chose an ACL.
- ❌ A published language that changes in place, breaking consumers silently.
- ❌ One global glossary forcing `User`/`Company`/`Product` to mean one thing
  across contexts that model them differently.
- ❌ Arrows without direction, pattern, or contract — a box diagram is not a
  context map.
- ❌ Cross-context table reads justified by "it's the same database" —
  state isolation is P0 regardless of deployment.
