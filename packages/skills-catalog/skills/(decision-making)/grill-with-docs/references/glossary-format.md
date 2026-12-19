# Glossary Format

`GLOSSARY.md` records the project's shared language — the canonical term
for each domain concept, defined tightly. It is a glossary and nothing
else: no implementation details, no specs, no decision records.

## Structure

```md
# {Context Name}

{One or two sentences: what this context is and why it exists.}

## Language

**Order**:
{A one or two sentence definition of what the term IS.}
_Avoid_: Purchase, transaction

**Invoice**:
{A request for payment for an **Order**, sent to its **Customer** after
delivery.}
_Avoid_: Bill, payment request

**Customer**:
{A person or organization that places an **Order**.}
_Avoid_: Client, buyer, account
```

## Rules

- **Be opinionated.** When several words compete for one concept, pick the
  best one as canonical and list the losers under `_Avoid_`.
- **Keep definitions tight.** One or two sentences. Define what the term
  IS, not what it does or how it is implemented.
- **Bold related terms** inside a definition (`**Order**`) and let the
  sentence show how the concepts relate.
- **Domain terms only.** Concepts unique to this project's context belong
  here; general programming vocabulary (timeout, cache, retry) does not,
  even if the project uses it heavily.
- **Group under subheadings** when natural clusters emerge; a flat list
  is fine for a single cohesive area.
- **Update inline.** Write the term down the moment it settles during a
  session, not in a batch at the end.

## Single vs multiple contexts

**Single context (most projects):** one `GLOSSARY.md` at the repo root,
with ADRs in `docs/adr/`.

**Multiple contexts:** a `GLOSSARY-MAP.md` at the root lists each bounded
context, where its glossary and ADRs live, and how contexts relate:

```md
# Glossary Map

## Contexts

- [Ordering](./src/ordering/GLOSSARY.md): receives and tracks customer orders
- [Billing](./src/billing/GLOSSARY.md): generates invoices and processes payments

## Relationships

- **Ordering → Billing**: Ordering emits `OrderPlaced` events; Billing consumes them
```

Infer the structure from what exists: a `GLOSSARY-MAP.md` means multiple
contexts; a lone root `GLOSSARY.md` means one; neither means create the
root glossary lazily when the first term is resolved. When multiple
contexts exist and the current topic's context is unclear, ask.
