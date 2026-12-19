---
name: create-adr
description: Records significant architectural decisions as Architecture Decision Records (ADRs) and maintains the project's domain glossary alongside them. Use when the user says "write an ADR", "document this decision", "record why we chose X", "add an architecture decision record", or wants project terminology pinned down in a glossary. Do NOT use when the decision has not been made yet (use grilling to stress-test it first), for implementation planning, or for general documentation.
metadata:
  version: 1.0.1
  author: Felipe Miiller
---

# Create ADR

Record *why* a significant decision was made, in a short durable document
future team members can trust — and keep the project's shared language
sharp in a glossary while you do it. Code shows what the system does;
ADRs and the glossary preserve the reasoning and the words, which are
exactly what evaporates first.

## When to use

- A significant technical decision has been made (or is being finalized)
  and the user wants it documented: "write an ADR", "record why we
  chose X", "document this decision".
- Someone asks "why did we do it this way?" and the answer deserves a
  permanent home.
- Project terminology is drifting — the same concept has three names, or
  one name means two concepts — and needs pinning down in `GLOSSARY.md`.

Do NOT use when the decision has not been made yet — stress-test it
first with the `grilling` skill. Do not use for implementation plans,
meeting notes, trivial configuration choices, or general documentation.

## ADR, not RFC

An ADR records a decision already made; an RFC drives a decision not yet
made. ADRs are short (200–500 words), written in the past tense of a
settled choice, and immutable: when the decision changes, you supersede
the ADR with a new one instead of editing history. If the user says "I
need to decide whether to do X", that is grilling/RFC territory. If they
say "we decided X, let me document it", you are in the right skill.

## Is it worth an ADR at all?

Offer or write an ADR only when all three hold:

1. **Hard to reverse** — undoing it later costs meaningful effort.
2. **Surprising without context** — a future reader will look at the
   code and wonder "why on earth this way?".
3. **A real trade-off** — genuine alternatives existed and one was
   picked for specific reasons.

Easy to reverse? Skip it; you will just reverse it. Not surprising?
Skip it. No real alternative? There is nothing to record beyond "we did
the obvious thing". Typical qualifying decisions: architectural shape
(monorepo, event sourcing), integration patterns between contexts,
technology choices with lock-in (database, message bus, auth provider),
boundary and scope decisions including explicit no's, deliberate
deviations from the obvious path, constraints invisible in the code
(compliance, latency budgets), and non-obvious rejections of popular
alternatives.

If the user explicitly asks for an ADR anyway, write it — the bar guides
your suggestions, not their requests.

## Where things live

Most projects have a single bounded context:

```text
/
├── GLOSSARY.md
├── docs/
│   └── adr/
│       ├── 0001-event-sourced-orders.md
│       └── 0002-postgres-for-write-model.md
└── src/
```

If a `GLOSSARY-MAP.md` exists at the root, the project has multiple
contexts, each with its own glossary and `docs/adr/`, plus system-wide
ADRs at the root. Respect an existing ADR directory convention
(`docs/decisions/`, `adr/`) if the project already has one.

Create files lazily: `GLOSSARY.md` when the first term is resolved,
`docs/adr/` when the first ADR is needed. Number ADRs sequentially with
zero padding — scan the folder for the highest existing number and add
one. File names are `NNNN-kebab-case-decision-title.md`.

## Workflow

1. **Gather the decision.** You need: the decision as a noun phrase
   (the title), the date, the status (Proposed / Accepted / Deprecated
   / Superseded), the context as forces and constraints, the options
   genuinely considered, and the consequences — including the honest
   downsides. Pull what you can from the conversation, the code, and
   existing ADRs before asking; ask only for what is missing, in the
   user's language.
2. **Check the glossary — and say so.** Use the project's canonical terms
   in the ADR. If the decision introduces or renames a domain concept,
   update `GLOSSARY.md` in the same pass (see below). Report the check
   result explicitly in your reply even when nothing changes ("glossary
   checked: no new canonical term — 'queue'/'job' are general
   vocabulary"), so the check is never silently skipped.
3. **Pick the format.** Default to the structured template in
   `references/adr-format.md`. Use the minimal template when the
   decision is simple and the alternatives carry no information worth
   keeping. A one-paragraph record that exists beats a padded one.
4. **Write in the user's language.** Match the language of the request;
   keep established technical terms (ADR, API, microservices) as they
   are.
5. **Assign the number and save.** Next sequential number, kebab-case
   file name, in the project's ADR folder. If you cannot write files,
   present the full ADR text and the suggested path.
6. **Link relations.** If this ADR supersedes an older one, say so in
   both documents: `Supersedes` here, and update only the status line
   of the old ADR to `Superseded by ADR-NNNN` with a link. Link related
   ADRs, tickets, and documents.
7. **Hand off to `living-docs` at delivery closeout.** An ADR is an
   ephemeral execution artifact: when the delivery it guided is done,
   the `living-docs` skill (kit neighbor, called by name) folds its
   rationale into the living docs' Decisions and Trade-offs — with zero
   ADR citations there — and its absorption ledger decides whether the
   ADR is fully absorbed. Never delete the ADR yourself; removal waits
   for the ledger plus explicit user confirmation. Conversely, when
   `living-docs` reports code contradicting an accepted ADR, it comes
   back here for a superseding ADR.

## ADR quality bar

- **Title is the decision**, as a noun phrase: "Use PostgreSQL for
  primary storage", never a question ("Should we use PostgreSQL?") or a
  vague label ("Database choice").
- **Context explains the forces**, not just the situation: constraints,
  pressures, team skills, compliance, scale. The reader should see why
  the obvious alternative was not obviously right.
- **Decision in active voice**, with the "why not" included: why this
  option over the others is half the value of the record.
- **Consequences are honest.** What becomes easier, what becomes
  harder, what new constraints appear. A one-sided ADR loses
  credibility the first time a reader hits an unmentioned downside.
- **Short.** 200–500 words. Detail that does not serve the decision
  belongs in a linked design doc, not in the ADR.
- **Dated and statused.** Context ages; an undated decision is a rumor.
- **Immutable.** Never edit a decision after the fact. Supersede it.

Before saving, verify: title is a noun phrase, date and status present,
context shows forces, decision tied to context, consequences include
trade-offs, at least the real alternatives named, supersede links in
place, file name and number follow the convention, and the glossary
check result stated explicitly.

## Maintaining the glossary

`GLOSSARY.md` is the project's shared language — one canonical term per
domain concept, defined in a sentence or two. It is a glossary and
nothing else: no implementation details, no specs, no decision records.
Format and rules are in `references/glossary-format.md`.

While writing or discussing decisions, actively keep it sharp:

- **Challenge conflicts.** When the user uses a term against its
  glossary definition, call it out: "The glossary defines
  'cancellation' as X, but you seem to mean Y. Which is it?"
- **Sharpen fuzzy language.** When a word is vague or overloaded,
  propose the precise canonical term and list the losers under
  `_Avoid_`.
- **Test with scenarios.** Invent edge cases that force precision about
  where one concept ends and another begins.
- **Cross-reference the code.** If the user describes behavior the code
  contradicts, surface the contradiction instead of documenting either
  version silently.
- **Update inline.** Write the term down the moment it settles, not in
  a batch at the end.

Only domain concepts belong in the glossary. General programming
vocabulary (timeout, cache, retry) stays out, however heavily the
project uses it.

## Examples

- Input: "Write an ADR: we chose Kafka over RabbitMQ for order events
  because we need replay."
  Output: `docs/adr/0007-use-kafka-for-order-events.md` with context
  (replay requirement, ordering, team experience), both options with
  the rejection reason, and consequences including operational cost.
- Input: "Document why sessions live in Redis, and add 'session' to the
  glossary — people keep saying 'login token'."
  Output: the ADR plus a `Session` entry in `GLOSSARY.md` with
  `_Avoid_: login token, auth cookie`.

## Error handling

- **Decision not actually made yet:** do not write a fictional ADR.
  Offer to stress-test it with the `grilling` skill, or record it as
  `Status: Proposed` if the user wants the open decision captured.
- **Missing context or consequences:** ask targeted questions rather
  than inventing forces or trade-offs. Never fabricate alternatives
  that were not considered; if none were, say so in the ADR or use the
  minimal template.
- **No ADR folder or glossary exists:** create them lazily at the
  conventional paths and tell the user where things went.
- **Numbering collision or messy folder:** scan again, take the highest
  number plus one, and flag duplicates instead of silently renumbering
  history.
- **User wants an old ADR edited to match new reality:** explain
  superseding, write the new ADR, and update only the old one's status
  line.

## Anti-patterns

- Title as a question, or context that says only "we needed a database".
- Consequences listing only positives.
- Editing an old decision instead of superseding it.
- ADRs for trivial, easily reversed choices — noise that buries the
  records that matter.
- Glossary entries that are specs, implementation notes, or general
  programming terms.
- Batching glossary updates for "later"; later never comes.

## Credits

Adapted and rewritten by Felipe Miiller from Tech Leads Club's
`create-adr` skill (CC-BY-4.0) and Matt Pocock's `domain-modeling`
skill (MIT). See `NOTICE.md` in this folder.

Deterministic check: `python3 scripts/lint-adr.py <adr-dir>` (Windows: `py -3 scripts/lint-adr.py <adr-dir>`) after writing or superseding an ADR.
