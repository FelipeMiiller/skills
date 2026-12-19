# ADR Format

ADRs live in `docs/adr/`, numbered sequentially with zero padding:
`0001-use-postgresql-for-primary-storage.md`, `0002-...`, and so on.
Create the folder lazily, when the first ADR is needed. To assign a
number, scan the folder for the highest existing one and add one.

Write in the user's language. Keep it short: 200–500 words.

## Default template (structured)

Use this when alternatives were genuinely weighed — which is most of the
time an ADR is worth writing.

```md
# ADR-NNNN: {Decision as a noun phrase}

- **Date**: YYYY-MM-DD
- **Status**: Proposed | Accepted | Deprecated | Superseded by [ADR-NNNN](link)
- **Deciders**: {who was involved}

## Context

{The forces at play: constraints, pressures, and the situation that
forced this choice. 2–4 sentences. Explain why the obvious alternative
was not obviously right.}

## Decision

{What was decided, in active voice: "We will use X." Include why this
option over the alternatives — the "why not" is half the value.}

## Considered options

- {Option A} — chosen
- {Option B} — rejected because {reason}
- {Option C / do nothing} — rejected because {reason}

## Consequences

- {What becomes easier or better}
- {What becomes harder or worse — be honest}
- {New constraints or follow-up work this creates}

## Links

- {Related ADRs, tickets, or documents}
- Supersedes: [ADR-NNNN](link) (when applicable)
```

## Minimal template

For simple, obvious-in-hindsight decisions that still pass the bar
(hard to reverse, surprising without context, real trade-off), a compact
record beats a padded one. An ADR can be a single paragraph:

```md
# ADR-NNNN: {Decision as a noun phrase}

- **Date**: YYYY-MM-DD
- **Status**: Accepted

{1–3 sentences: the context, what was decided, and why.}
```

Add **Considered options** or **Consequences** sections only when they
carry information a future reader would otherwise lose.

## When a decision changes

ADRs are immutable historical records. Never edit the decision in an old
ADR. Instead:

1. Write a new ADR for the new decision, listing the old approach under
   Considered options ("we did this, and dropped it, because...").
2. Change the old ADR's status to `Superseded by ADR-NNNN` and link to
   the new one. That status line is the only edit an old ADR ever gets.
3. Link back from the new ADR with `Supersedes: ADR-NNNN`.

## When to write one at all

All three must hold:

1. **Hard to reverse** — undoing it later costs meaningful effort.
2. **Surprising without context** — a future reader will ask "why?".
3. **A real trade-off** — genuine alternatives existed.

Easy to reverse? Skip it; you will just reverse it. Not surprising? Skip
it. No real alternative? There is nothing to record beyond "we did the
obvious thing."
