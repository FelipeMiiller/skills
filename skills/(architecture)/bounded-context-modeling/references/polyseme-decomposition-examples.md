# Polyseme Decomposition Examples

In Domain-Driven Design, a **polyseme** is a single business term that carries
different meanings, attributes, and invariants in different Bounded Contexts
(Martin Fowler, *Bounded Context*).

Use these worked examples to resist the "God Entity" anti-pattern and assign
each attribute to its true owning context.

---

## 1. "Product" / "Item" Across Contexts

A retail, ERP, or service platform often tries to store everything about a
product inside one `products` table and one mega-form. Split it instead:

| Bounded Context | Ubiquitous Name | Owned Attributes & Behavior | Explicitly Excluded |
|---|---|---|---|
| **Catalog** | `CatalogItem` / `Product` / `Variant` | Name, slug, type (`PRODUCT` / `SERVICE`), brand, line, categories, tags, rich description, specifications, media (promotional vs. variant photos), attributes/options, SKU, commercial barcodes, commercial unit, sales-channel visibility (`POS` / `Storefront`), service duration & delivery mode | Physical stock count, batches, inbound cost, tax codes, ledger accounts |
| **Pricing** *(may start inside Catalog if simple)* | `Offer` / `PriceEntry` | List price, promotional price, price model (`FIXED` / `STARTING_AT` / `ON_REQUEST`), store-specific price overrides, price-override permission at checkout | Acquisition cost (Inventory/Finance), tax rates (Fiscal) |
| **Inventory / Logistics** | `StockItem` / `InventoryBatch` | Physical on-hand quantity, reserved quantity, batches/lots & expiration (FEFO/FIFO), inbound acquisition cost per receipt, min/max stock & reorder point, warehouse/store location, transfers, stock waitlist, shipping weight & package dimensions | Marketing descriptions, SEO slug, customer-facing photos, tax codes |
| **Fiscal / Tax** | `TaxableItem` / `FiscalProfile` | Tax classification codes (e.g., HS/NCM, CEST, municipal service code), origin, tax regime rules (VAT/ICMS/ISS/PIS/COFINS), exemptions, invoice description override | Marketing copy, stock balances, promotional banners |
| **Finance / Accounting** | `CostCenterItem` / `LedgerMapping` | Weighted average cost (CMP), gross margin / P&L reporting, revenue & COGS chart-of-accounts mapping, provider/seller commission rules | Media, barcodes, warehouse bins |

### Cross-Context Integration Flow for Product Onboarding
1. User creates the item in **Catalog** (`POST /catalog/products`) with only
   catalog attributes.
2. **Catalog** emits `catalog.product.created` / `catalog.variant.created`
   carrying `{ productId, variantId, sku, type }`.
3. **Inventory** listens only when `type === 'PRODUCT'`: initializes a
   zero-balance stock record or lets the warehouse record the first inbound
   receipt (with lot, expiration, and acquisition cost). Services are ignored
   by Inventory.
4. **Fiscal** listens and marks the item as *"Pending fiscal classification"*
   (or assigns a default tenant tax profile) so accounting can review NCM/ISS
   in the Fiscal screen without blocking catalog creation.

---

## 2. "Customer" Across Contexts

| Bounded Context | Ubiquitous Name | Owned Attributes & Behavior | Explicitly Excluded |
|---|---|---|---|
| **Identity (IAM)** | `Account` / `Principal` | Email/phone login, password hash, MFA, sessions, realm, auth status | Loyalty points, credit limit, shipping addresses |
| **CRM / Sales** | `CustomerProfile` | Display name, contact preferences, tags, segments, purchase history projection, marketing opt-in | Password hashes, accounting ledger balance |
| **Fulfillment / Logistics** | `Recipient` | Delivery addresses, delivery instructions, pickup preferences | Credit score, auth tokens |
| **Billing / Finance** | `BillingParty` / `Debtor` | Tax ID (SSN/CPF/CNPJ), billing address, payment methods/tokens, credit limit, receivables, invoices | Auth sessions, marketing tags |

---

## 3. "Order" Across Contexts

| Bounded Context | Ubiquitous Name | Owned Attributes & Behavior | Explicitly Excluded |
|---|---|---|---|
| **Checkout / Sales** | `Order` | Line items (snapshotted name/SKU/unit price), discounts, coupons, sales channel, order status | Warehouse picking routes, double-entry ledger lines |
| **Fulfillment / Inventory** | `Shipment` / `StockAllocation` | Reserved batches (FEFO), picking/packing status, carrier tracking, delivery proof | Payment gateway tokens, tax journal entries |
| **Payments / Finance** | `PaymentIntent` / `JournalEntry` | Payment captures, refunds, settlement fees, double-entry ledger postings, reconciliation | Product photos, shipping box dimensions |
| **Fiscal** | `TaxDocument` / `Invoice` | Issued invoice XML/number, tax breakdown per line, cancellation/credit note status | Cart abandonment state, courier GPS |

---

## Smells That Reveal a Broken Boundary

- **Nullable-column avalanche:** Half the columns in `products` are `NULL`
  for services or for tenants who do not use fiscal invoicing yet.
- **Permission collision:** A store clerk who should only edit product photos
  can accidentally overwrite NCM tax codes or acquisition costs because they
  live on the same `PATCH /products/:id` endpoint.
- **Migration blast radius:** Changing a tax regulation forces a migration
  and redeployment of the Catalog module.
- **Cross-department lock-in:** Merchandising cannot publish a new product
  until accounting fills in fiscal fields, or warehouse cannot receive stock
  until marketing finishes writing SEO copy.
