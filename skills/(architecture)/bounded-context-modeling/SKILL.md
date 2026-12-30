---
name: bounded-context-modeling
description: Stack-agnostic DDD Bounded Context modeling — decomposing polysemic entities (Product, Customer, Order) so each context owns only its own data, language, write forms, and lifecycle, preventing God Entities and monolithic CRUD screens. Use when deciding which context owns a field or form (stock, cost, tax/fiscal codes, catalog attributes), splitting bloated entities or screens across contexts, mapping cross-context integration (IDs, events, ACL), or when the user mentions "bounded context", "polyseme", "data ownership", or Martin Fowler's Bounded Context. Do NOT use for NestJS module scaffolding (use nestjs-modular-monolith), frontend folder structure (use frontend-architecture), SQL tuning (use sql-expert), or recording settled decisions (use create-adr).
metadata:
  version: 1.0.0
  author: Felipe Miiller
---

# Bounded Context Modeling

Design domain models, database schemas, APIs, and registration UIs around
**Bounded Contexts** (Martin Fowler / Eric Evans). Reject the illusion of a
single enterprise-wide "God Entity": the same real-world noun (such as
*Product*, *Customer*, or *Order*) is a **polyseme** whose meaning,
attributes, invariants, and write owners change across contexts.

## Core Principles

1. **One noun, multiple models (Polysemy):** "Product" in Catalog (name,
   photos, categories, descriptions, sales channels) is a different model
   from "Product" in Inventory (SKU, stock balance, batches, reorder level,
   inbound cost) and from "Product" in Fiscal/Finance (tax codes, origin,
   rates, accounting cost, margin). Never force them into one table or one
   monolithic write form.
2. **Each context registers only what it owns:** A write screen or command
   in Context A must only capture and validate attributes owned by Context A.
   If a field is enforced by another department's rules, cadence, or
   permissions (e.g., tax classification owned by accounting, or physical
   stock owned by warehouse), it belongs in that context's own screen and
   command — not bolted onto Context A's creation form.
3. **Link by stable identity, never by shared write tables:** Contexts
   reference each other through an opaque identifier (e.g., `productId`,
   `variantId`, `sku`) and synchronize via **Domain/Integration Events**
   (e.g., `catalog.product.created`) or an **Anti-Corruption Layer (ACL)**.
   Read-only projections or links may display context B's status inside
   context A, without letting context A mutate context B's state.
4. **Separate write ownership from read convenience:** Users may need a
   unified view (read), while writes remain isolated per context (separate
   screens, task-based commands, or composite UI widgets with independent
   transactions).

## The 4-Step Field Ownership Test

Before adding any field to an entity, table, DTO, or registration screen,
run these four checks:

1. **Who changes it and how often?** Catalog marketing copy changes rarely
   by merchandising; stock quantities change every sale/receipt by
   warehouse; tax codes change with legislation by accounting. Different
   actors or cadences signal different Bounded Contexts.
2. **What invariant protects it?** If a field participates in another
   context's invariant (e.g., stock cannot go negative; tax code must match
   legal regime), moving it out of its owning context breaks consistency.
3. **Does it apply to every subtype?** If a field only makes sense for
   physical goods (weight, dimensions, stock batches) and is meaningless
   for services, it belongs in Logistics/Inventory — not in a generic
   Catalog root.
4. **Can the entity exist without it?** A product can be cataloged before
   it has stock, inbound cost, or tax classification. Optional cross-domain
   attributes are almost always separate contexts' responsibilities, not
   nullable columns on the root entity.

## Decision Matrix — Where Does Each Concern Live?

| Question / Concern | Owning Context | Wrong Place (Anti-Pattern) |
|---|---|---|
| Merchandising name, slug, description, media, categories, variations, sales channels | **Catalog** | Inventory, Orders, or Fiscal |
| Physical quantities, lots/expiration, inbound receipt cost, min/max stock, bin location, transfers | **Inventory / Logistics** | Product creation form in Catalog |
| Commercial list price, promotional price, price model (`FIXED` / `STARTING_AT` / `ON_REQUEST`) | **Catalog / Pricing** (or dedicated Pricing context when complex) | Inventory or Fiscal |
| Tax classification (NCM, HS code, CEST, origin, ISS/VAT/sales tax codes), statutory rules | **Fiscal / Tax** | Catalog product table/form |
| Weighted average cost, margin/P&L, ledger accounts, receivables, payables, commissions | **Finance / Accounting** | Catalog or Checkout |
| Auth credentials, roles, permissions, tenant membership | **Identity & Access (IAM)** | CRM Customer or HR Employee |

For full worked decompositions of *Product*, *Customer*, and *Order*, read
[`references/polyseme-decomposition-examples.md`](references/polyseme-decomposition-examples.md)
before modeling a multi-context domain.

## UI & Registration Strategy Across Contexts

Never build a 60-field CRUD form that crosses 4 Bounded Contexts in one
submit. Pick the UI pattern that preserves write boundaries:

| Pattern | When to Use | Write Boundary Rule |
|---|---|---|
| **Separate Context Screens** *(default for distinct operational domains)* | Catalog, Inventory, and Fiscal/Finance are operated by different roles or at different moments | Each screen writes only to its own context's API; provide deep links between contexts (e.g., *"Manage Stock →"*, *"Configure Tax →"*) |
| **Task-Based UI** | User performs a concrete business action (e.g., *"Receive Stock Batch"*, *"Adjust Retail Price"*, *"Classify Tax Profile"*) | One focused modal/flow maps 1-to-1 to one command in one context |
| **Composite UI (Read + Independent Widgets)** | User needs a unified detail screen (e.g., Product Overview showing catalog info + live stock badge + tax status) | Read aggregation is allowed; each embedded widget mutates only its own context independently (no cross-context distributed transaction) |

Read [`references/ui-and-integration-patterns.md`](references/ui-and-integration-patterns.md)
before designing screens, wizards, or cross-context workflows.

## Output Format (When Asked to Decompose a Domain or Screen)

Always deliver:
1. **Context Ownership Table:** Entity/Polyseme name per context, owned
   attributes, explicitly excluded attributes, and primary actor.
2. **Integration Contract:** Shared identifier (`id`/`sku`), events
   emitted on creation/change, and how downstream contexts react (e.g.,
   creating a pending tax profile or initializing zero-balance stock).
3. **UI Registration Split:** Which fields stay in the primary registration
   form vs. which move to their owning context's screen/task, plus navigation
   links or readiness indicators (e.g., *"Pending tax classification"*).

## Examples

**Example 1 — Splitting a monolithic Product form:**
Input: "Where should stock quantity, acquisition cost, NCM tax code, and product photos be registered?"
Output: Context Ownership Table placing photos/name/variations/channels in **Catalog**, stock/batches/inbound cost in **Inventory**, and NCM/tax rules in **Fiscal/Finance**; integration via `productId`/`variantId` + `catalog.product.created` event; separate context screens with contextual next-step deep links.

**Example 2 — Unified overview without write coupling:**
Input: "Store managers want to see photos, stock balance, and fiscal status on one page."
Output: **Composite UI** with read-only Inventory and Fiscal summary widgets alongside Catalog details, each linking to its owning context's task screen with zero shared Save transactions.

## Error handling

- **Context boundaries are still ambiguous:** Escalate the open ownership trade-off via `grilling` instead of guessing a split.
- **User insists on a single mega-form for convenience:** Explain the coupling, RBAC collision, and partial-failure cost; offer a **Task-Based Wizard** or **Composite UI** with independent per-context commits as the safe alternative.
- **Request is framework/scaffolding-specific:** Route NestJS module structure to `nestjs-modular-monolith`, frontend folder layout to `frontend-architecture`, and SQL schema/index tuning to `sql-expert`.

## Reference Files

- [`references/polyseme-decomposition-examples.md`](references/polyseme-decomposition-examples.md) — Load when decomposing *Product*, *Customer*, or *Order* across Catalog, Inventory, Pricing, Fiscal, Finance, and IAM.
- [`references/ui-and-integration-patterns.md`](references/ui-and-integration-patterns.md) — Load when deciding how forms, wizards, composite views, and event-driven cross-context onboarding should work.
