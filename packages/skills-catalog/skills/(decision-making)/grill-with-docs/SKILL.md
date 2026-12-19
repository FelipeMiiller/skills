---
name: grill-with-docs
description: Relentless interview that stress-tests a plan or design in question rounds while building the project's glossary and recording hard decisions as ADRs. Use when the user says "grill me", "grill this plan", "stress-test this design", "interview me about this", or wants a design sharpened and documented as it takes shape. Do NOT use for writing a standalone ADR about a decision already made, for general documentation, or for implementation work after the design is settled.
metadata:
  version: 1.0.0
  author: Felipe Miiller
---

# Grill With Docs

Interview the user relentlessly about a plan, decision, or design until you
share one clear understanding of it — and write the results down as you go:
a living glossary of the project's language, and Architecture Decision
Records (ADRs) for the choices that are expensive to undo.

This skill is self-contained. It combines three disciplines in one session:

1. **Grilling** — structured questioning in rounds, following the branches
   of the design tree.
2. **Domain modeling** — sharpening terminology and keeping `GLOSSARY.md`
   current the moment a term settles.
3. **Decision recording** — writing short, honest ADRs in `docs/adr/` for
   the decisions that pass the bar below.

## When to use

- The user asks to be grilled, interviewed, or challenged about a plan.
- A design is fuzzy and the user wants it sharpened before building.
- Terminology is drifting and decisions are being made without a record.

Do NOT use for:

- A single ADR about a decision that is already final and undisputed.
- Writing specs, tickets, or implementation plans after design is settled.
- General documentation or meeting notes.

## Setup: read the terrain first

Before the first round, look at what already exists in the project:

- `GLOSSARY.md` at the repo root (single bounded context), or a
  `GLOSSARY-MAP.md` pointing to per-context glossaries (multiple contexts).
- `docs/adr/` for existing ADRs and the highest number used.
- The relevant code, if the plan touches existing behavior.

Create files lazily: only when the first term or the first ADR is ready.
An empty glossary or ADR folder created up front is noise.

Facts are your job, never the user's. Anything you can look up — in the
codebase, the docs, or the environment — look it up yourself (delegate to a
sub-agent with a fresh context when the search is large). Save the user's
attention for decisions, which only they can make.

## The interview: rounds along the frontier

Picture the design as a tree: each decision branches into the decisions
that hang off it. The **frontier** is the set of decisions whose
prerequisites are already settled — the questions you can ask right now
without guessing at answers you have not heard yet.

Work in **rounds**:

1. Ask the whole frontier in one round. Number each question, and give
   your recommended answer for each, so a plain "yes" accepts it.
2. Stop and wait for the user's answers. Do not answer your own questions.
3. Settled answers reshape the tree: the frontier moves outward and new
   questions unlock. Recompute it and ask the next round.

A question whose answer depends on another question still open in the same
round belongs to a later round, not this one.

Format each round like this:

```text
❓ Q1 - Short question title: the question itself, with context and,
when useful, the realistic options.

➡️ Recommended answer, with a one-line reason.

---

❓ Q2 - Next question title: ...
```

Rules of engagement:

- Be relentless but fair: challenge vague answers, surface hidden
  assumptions, and probe edge cases with concrete scenarios ("what happens
  when the same order is cancelled twice?").
- One decision per question. If a question has two halves, split it.
- Recommend an answer every time. "It depends" is not a recommendation;
  state what you would pick and why, and let the user override.
- Keep rounds digestible. A frontier of fifteen questions is usually a
  sign the tree needs restructuring, not a longer round.
- Track what is settled. When the user contradicts an earlier answer,
  point at the contradiction and ask which one stands.

## Domain modeling during the session

Design language is part of the design. While grilling:

- **Call out conflicts with the glossary.** If the user uses a term
  differently from its recorded definition, stop and resolve it:
  "the glossary defines 'cancellation' as X, but you seem to mean Y —
  which is it?"
- **Sharpen fuzzy words.** When a term is overloaded ("account" meaning
  both the customer and the login), propose precise canonical terms and
  get the user to pick.
- **Test boundaries with scenarios.** Invent concrete cases that force the
  user to say where one concept ends and another begins.
- **Cross-check against the code.** If the user describes behavior the
  code does not have, surface the mismatch instead of writing it down as
  fact.
- **Update `GLOSSARY.md` inline.** The moment a term settles, write it —
  do not batch glossary updates for the end of the session, or they will
  be lost. Use the format in
  [references/glossary-format.md](references/glossary-format.md).

The glossary is language only: no implementation details, no specs, no
scratch notes. If it would not help a new team member speak the project's
language, it does not belong there.

## Recording decisions as ADRs

Not every settled question deserves an ADR. Offer one only when **all
three** are true:

1. **Hard to reverse** — changing your mind later costs real effort.
2. **Surprising without context** — a future reader will wonder why it was
   done this way.
3. **A real trade-off** — genuine alternatives existed and one was picked
   for specific reasons.

Typical qualifiers: architectural shape (monorepo, event sourcing),
integration patterns between contexts, technology choices with lock-in
(database, message bus, auth provider), ownership boundaries and explicit
scope exclusions, deliberate deviations from the obvious path, and
constraints invisible in the code (compliance, partner contracts).

### ADR quality bar

Write ADRs a future engineer will thank you for:

- **Title is the decision, not the question.** "Use PostgreSQL for primary
  storage", never "Should we use PostgreSQL?".
- **Date and status always.** Status is one of Proposed, Accepted,
  Deprecated, or Superseded by a newer ADR.
- **Context explains the forces**, not just the outcome: the constraints,
  pressures, and situation that made the choice necessary.
- **Decision in active voice**, tied to the context, including why this
  option and not the alternatives. The "why not" is half the value.
- **Consequences are honest.** List what gets easier *and* what gets
  harder. A one-sided ADR loses credibility the first time someone hits
  the downside.
- **Short.** 200–500 words is the target. If it needs more, link to a
  design doc instead of bloating the record.
- **Immutable.** Never edit a decision after the fact. When a decision
  changes, write a new ADR that supersedes the old one, mark the old one
  Superseded, and link them both ways. The old decision was right given
  what was known then; superseding preserves that.
- **Numbered sequentially** in `docs/adr/` as `NNNN-kebab-case-title.md`,
  zero-padded, continuing from the highest existing number.
- **Same language as the user.** Write the ADR in the language the user is
  speaking; keep technical terms in English where that is the norm.

Use the template in [references/adr-format.md](references/adr-format.md).
It offers a default structured format plus a minimal variant for simple
decisions; pick the smallest one that captures the reasoning.

### Quality checklist before saving an ADR

- [ ] Title states the decision as a noun phrase
- [ ] Date and status present and correct
- [ ] Context names the forces, not just the outcome
- [ ] Decision says why this option over the alternatives
- [ ] Consequences include at least one honest trade-off
- [ ] Supersedes / superseded-by links present when applicable
- [ ] File name and number follow the folder convention

## Ending the session

The session is done when the frontier is empty: every branch of the tree
visited, every fact looked up, nothing left silently assumed.

Before wrapping up:

1. Summarize the settled design back to the user in a few lines.
2. List what was written: glossary terms added or changed, ADRs created.
3. Name anything deliberately left open, and who owns it.
4. Ask the user to confirm you have reached a shared understanding.

Do not start implementing until the user confirms. Grilling produces a
sharpened, documented design — building it is a separate step the user
asks for.

## Examples

- "Grill me on this migration plan" → read the existing glossary and
  ADRs, then open round 1 with the frontier questions and recommended
  answers; write terms and qualifying decisions down as they settle.
- "Stress-test the checkout redesign before we build it" → interview in
  rounds, probe edge cases with scenarios, update `GLOSSARY.md` inline,
  and offer an ADR only for choices that are hard to reverse.
- "Interview me about the new billing model" → same flow, ending with a
  summary, the list of docs written, and a confirmation request before
  any implementation.

## Error handling

- **User answers "I don't know"**: narrow the question, present the
  realistic options with trade-offs, and recommend one. If it is a fact,
  go look it up instead of asking again.
- **Contradiction with an earlier answer or the glossary**: stop, quote
  both versions, and ask which stands before continuing the round.
- **No glossary or ADR folder exists**: create them lazily when the first
  term or decision is ready; never scaffold empty files.
- **User wants to stop early**: summarize what is settled, list the open
  branches, and make sure everything settled so far is already written
  down.
- **Decision does not pass the ADR bar**: say so briefly and move on;
  record it in the session summary instead of forcing an ADR.

## Anti-patterns

- **Asking what you could look up.** Facts are your homework.
- **Questions without a recommendation.** Always take a position.
- **Batching documentation.** Glossary and ADR updates happen inline, the
  moment things settle.
- **ADR inflation.** Recording trivial or easily reversed choices buries
  the decisions that matter.
- **Glossary as spec.** Implementation detail in `GLOSSARY.md` rots fast.
- **Editing old ADRs.** Supersede, never rewrite history.
- **Grilling past the frontier.** Questions that depend on unanswered
  questions produce guesses, not decisions.

## Credits

This skill combines and rewrites ideas from:

- Matt Pocock's `grill-with-docs`, `grilling`, and `domain-modeling`
  skills (https://github.com/mattpocock/skills), MIT License.
- Tech Leads Club's `create-adr` skill
  (https://github.com/tech-leads-club/agent-skills), CC-BY-4.0.

See [NOTICE.md](NOTICE.md) for full attribution.
