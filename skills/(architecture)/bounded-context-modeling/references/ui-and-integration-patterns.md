# UI and Integration Patterns Across Bounded Contexts

Separating data ownership in the backend fails if the frontend still forces
every domain into one giant CRUD form. Conversely, blindly splitting every
screen without navigation or status cues hurts usability.

Use this guide to align forms, screens, and cross-context workflows with
Bounded Context boundaries.

---

## 1. Choosing the Right UI Pattern

### A. Separate Context Screens (Default for Distinct Operational Domains)
Each Bounded Context owns its own route, menu entry, form, and API calls.

- **Example:**
  - **Catalog → Products/Services:** Name, type, variations, media, descriptions, commercial price, sales channels.
  - **Inventory → Stock & Batches:** Inbound receipt (quantity, lot, expiration, acquisition cost), min/max stock, transfers, adjustments.
  - **Fiscal / Finance → Tax Classification:** NCM, CEST, origin, CFOP, LC 116 / ISS rules, margin & cost reports.
- **How to keep UX smooth:**
  - After saving a new product in Catalog, show contextual next-step actions:
    *"Receive initial stock →"* (deep-links to Inventory inbound pre-filtered by SKU) and
    *"Configure tax profile →"* (deep-links to Fiscal pre-filtered by product).
  - Never hide those operations inside Catalog's `POST /products` payload.

### B. Task-Based UI (Command-Driven Actions)
Replace generic "Edit Everything" forms with intent-revealing actions that map
1-to-1 to a single context's command:

- *"Update Catalog Details"* → Catalog command
- *"Adjust Commercial Price"* → Pricing command
- *"Record Stock Inbound"* → Inventory command (captures quantity + lot + acquisition cost)
- *"Assign Tax Profile"* → Fiscal command

Benefits:
- Clear RBAC: a stock clerk has permission for *"Record Stock Inbound"* without
  touching Catalog or Fiscal.
- Zero lost updates: accounting updating tax codes never overwrites a
  concurrent merchandising edit.

### C. Composite UI (Unified Read, Isolated Writes)
When a user needs a 360° view of an item (e.g., a Product Overview page),
compose **independent read widgets** from each context:

```text
Product Overview (Read Composite)
├── Catalog Header Widget      (Catalog API — editable by merchandising)
├── Stock Summary Widget       (Inventory API — "12 units · Low stock" + [Receive Stock →])
└── Fiscal Readiness Widget    (Fiscal API — "NCM configured" or "Pending" + [Configure →])
```

**Hard rules for Composite UI:**
1. **No cross-context single Save button.** Each widget saves to its own
   context's endpoint independently. If you combine two contexts in one form
   submit, a partial failure leaves inconsistent state and couples the UI to
   both contexts' validation rules.
2. **Graceful degradation.** If the Fiscal or Inventory service is unavailable
   or the tenant does not have that module enabled, the Catalog view still
   renders cleanly.
3. **Readiness badges over blocking fields.** Instead of forcing fiscal fields
   at Catalog creation time, show a lightweight status badge (e.g., *"Fiscal
   pending — required before issuing invoice"*) that links to the Fiscal screen.

---

## 2. Anti-Pattern: The "Convenience" Mega-Wizard

A common trap is adding "just one optional stock field" and "just one optional
NCM field" to the Product creation wizard for convenience:

1. Today it is 2 optional fields (`initialStock`, `ncm`).
2. Next sprint someone asks for `batchCode`, `expirationDate`, `costPrice`,
   `cest`, `origin`, `cfop`, `issRate`.
3. Soon the Catalog service imports Inventory and Fiscal repositories,
   Catalog permissions must be widened to include stock and fiscal writes,
   and every Catalog test must bootstrap Inventory and Fiscal tables.

**Rule of thumb:** If a field is only needed by another context's workflow,
link to that context's task screen rather than tunneling the field through
Catalog's write API.

---

## 3. Event-Driven Onboarding Checklist

When Context A creates an entity that Context B cares about:
1. Context A commits its own transaction and writes an outbox event
   (`catalog.product.created`, `catalog.variant.created`).
2. Context B consumes the event idempotently (deduplicated by `eventId` or
   natural key `variantId`).
3. Context B creates only its own local projection/stub (e.g., `tax_status =
   PENDING` in Fiscal, or zero balance in Inventory for `type = PRODUCT`).
4. Context A never waits synchronously for Context B to succeed before
   confirming creation to the user.
