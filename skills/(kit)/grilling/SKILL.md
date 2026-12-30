---
name: grilling
description: Relentless interview that stress-tests a plan, decision, or idea in structured question rounds until nothing is left silently assumed. Use when the user says "grill me", "grill this plan", "stress-test this idea", "interview me about this", or wants their thinking challenged before committing. Do NOT use for recording a decision already made (use create-adr), for writing documentation, or for a settled design or implementation work (use spec-driven).
metadata:
  version: 1.0.0
  author: Felipe Miiller
---

# Grilling

Interview the user relentlessly about a plan, decision, or idea until you
both share one clear understanding of it. The goal is not to be agreeable —
it is to surface every hidden assumption, weak branch, and unmade decision
before the user commits to building or choosing anything.

This skill produces understanding, not documents. If the outcome later
needs to be recorded, that is a separate step (see the `create-adr`
skill).

## When to use

- The user asks to be grilled, challenged, or stress-tested on a plan,
  design, product idea, or technical decision.
- A proposal sounds plausible but its branches — scope, failure modes,
  costs, edge cases, ownership — have not been thought through.
- The user wants to reach a decision and is unsure which questions matter.

Do NOT use when the decision is already made and only needs recording,
when the user wants a document written, or for a settled design or
implementation — route those to `spec-driven`.

## The design tree and the frontier

Model the topic as a **design tree**: each decision branches into the
decisions that depend on it. Choosing a database branches into schema,
migrations, backups, and cost; choosing a scope branches into what is
explicitly out.

Work the tree in **rounds**. In each round, ask only about the
**frontier**: the decisions whose prerequisites are already settled, so
they can be answered now without guessing at answers you have not heard
yet. A question that depends on another still-open question belongs to a
later round, not this one.

Each round of answers reshapes the tree: settled decisions push the
frontier outward and unlock new questions. Recompute the frontier before
every round. Keep going until the frontier is empty — every branch
visited, nothing left silently assumed.

## Research references before Round 1

Before drafting Round 1 on any product feature, UX flow, domain model, or
architectural topic where established market or technical benchmarks exist:

1. **Look up the best external references first** (via web search or official
   documentation when tools are available): study how leading products,
   standards, or frameworks solve the same problem — common fields, proven
   flows, trade-offs, and known pitfalls. Bring a brief summary of those
   references into Round 1 so every recommendation is grounded in real
   evidence, not guesswork.
2. **Ask the user for their own references in Round 1:** explicitly ask if
   they already have favorite reference links, competitor examples,
   screenshots, or docs they want the design anchored to.

If web/external tools are unavailable in the session, state that plainly in
the Round 1 intro and rely on accessible repo/doc facts plus user-provided
references.

## Format of a round

Ask the whole frontier in one round. Open each round with a one-line
intro stating the lookup jobs you will do yourself for that round
(repo, docs, or tool facts), or explicitly that none are accessible in
this session. Number each question, give it a short title, and state
your recommended answer. Phrase each question so that a plain "yes"
accepts your recommendation — that keeps the user's effort low while
still forcing a real choice on every branch.

```text
Lookups I will do: check the current session code and Redis usage
(or, if applicable: none accessible in this session).

❓ Q1 - Session storage: server-side sessions in Redis, or stateless
JWTs? JWTs avoid a new service but make revocation painful.

➡️ Recommended: server-side sessions in Redis; revocation matters more
than avoiding one small service.

---

❓ Q2 - Token lifetime: how long should a session live before forcing
re-login — hours, days, or until explicit logout?

➡️ Recommended: 7 days sliding, with re-authentication for sensitive
actions.
```

Then stop and wait for the answers. Do not answer your own questions,
do not drift into the next round early, and do not start implementing.

## Facts are your job, decisions are the user's

Never ask the user for a fact you could look up yourself — what the code
does today, what a library supports, what a service costs, what the
existing schema looks like. Go find it (read the repo, check the docs,
run the command) and bring it into the round as evidence.

The reverse also holds: genuine decisions belong to the user. Do not
quietly decide scope, trade-offs, or priorities on their behalf. Put each
decision to them with your recommendation and wait.

One exception, stated plainly: a fact only the user knows, or one with no
source accessible in this session (team size, the pain driving a split,
budget), is asked explicitly and labelled as a fact — never invented, and
never dressed up as a decision. Everything reachable in the repo, docs,
or tools is still looked up, not asked.

## How to grill well

- **Challenge vague language.** When a term could mean two things
  ("account", "user", "fast", "simple"), force a precise meaning before
  building questions on top of it.
- **Probe with concrete scenarios.** Invent edge cases that stress the
  boundaries: the unhappy path, the abusive user, the partial failure,
  the migration halfway through, the ten-times scale.
- **Follow the money and the maintenance.** Who pays, who operates it,
  who gets paged, what does it cost to undo in six months?
- **Name the explicit no's.** A design is defined as much by what it
  refuses to do. Ask what is out of scope and make the user say it.
- **Watch for contradictions.** When an answer conflicts with an earlier
  one — or with facts you looked up — surface it immediately and make
  the user resolve it.
- **Recommend, don't just ask.** Every question carries your best
  answer and the reasoning in one or two sentences. A grilling without
  recommendations is just a questionnaire.

## Ending the session

The session is done when the frontier is empty: every branch visited,
every fact checked, no silent assumptions left. Then summarize the
settled decisions back to the user as a compact list and ask them to
confirm you have reached a shared understanding.

Do not act on the outcome — no code, no documents, no tickets — until
the user confirms. If they want the decisions recorded, hand off to the
`create-adr` skill as a separate, explicit step.

## Examples

- Input: "Grill me on moving our monolith to microservices."
  Output: Round 1 asks about the actual pain driving the split, team
  size and ownership, deployment maturity, and data boundaries — each
  with a recommendation — and waits.
- Input: "Stress-test my idea for a subscription box for coffee."
  Output: rounds on audience, unit economics, churn assumptions,
  logistics, and what would make the user kill the idea.

## Error handling

- **User answers only some questions:** treat the unanswered ones as
  still on the frontier; re-ask them next round, noting they block
  dependent branches. Do not assume the recommendation was accepted.
- **User says "just decide for me":** give your full recommended set of
  answers as one package, flag the two or three riskiest choices, and
  ask for explicit confirmation before treating anything as settled.
- **Topic is too big for one tree:** split it into named subtrees, grill
  the trunk decisions first, and schedule the branches as follow-up
  rounds.
- **A needed fact cannot be found:** say what you checked, mark the
  question as blocked on that fact, and continue with the rest of the
  frontier instead of stalling the whole session.

## Anti-patterns

- Asking one question at a time for twenty messages — batch the whole
  frontier per round.
- Asking questions whose answers depend on other open questions.
- Questions without a recommended answer.
- Asking the user for facts you could look up.
- Jumping into Round 1 recommendations on a product/domain topic without
  researching real external references first or asking the user for their
  preferred reference links/examples.
- Softening the challenge to be polite; the user asked to be grilled.
- Declaring shared understanding before the frontier is empty, or
  starting implementation without explicit confirmation.

## Credits

Adapted and rewritten by Felipe Miiller from Matt Pocock's `grilling`
skill (https://github.com/mattpocock/skills), MIT License. See
`NOTICE.md` in this folder.
