---
name: skill-creator
description: Create new skills, modify and improve existing skills, merge skills, and measure skill performance. Use when users want to create a skill from scratch, edit, or optimize an existing skill, merge two skills into one, run evals to test a skill, benchmark skill performance with variance analysis, or optimize a skill's description for better triggering accuracy. Do NOT use for unrelated coding tasks, bug fixes, or implementing a settled design.
metadata:
  version: 1.5.1
  author: Anthropic (original); improvements by Felipe Miiller
---

# Skill Creator

Create new skills and iteratively improve existing ones, for any agent
host — not tied to one vendor's product. Where a bundled script needs a
specific CLI, that is called out; everything else is host-neutral.

## The loop

1. Decide what the skill should do and roughly how.
2. Draft it (capture intent first — below).
3. Create test prompts; run a fresh agent with the skill on them, and a
   baseline without it (or the old version, when improving).
4. Evaluate with the user, qualitatively and quantitatively
   (`references/eval-loop.md`).
5. Rewrite from feedback and benchmark flaws; repeat.
6. Expand the test set; try again at larger scale.
7. Optionally optimize the description for triggering
   (`references/description-optimization.md`).

Figure out where the user is in this loop and jump in there: a workflow
already in the conversation goes straight to extraction; an existing
draft goes straight to eval/iterate. Stay flexible — if the user wants
to skip evaluations and just vibe, do that, but say what is being
skipped.

## Repository ritual (this catalog)

When the skill is destined for a shared catalog/repository, these gates
are part of done, not optional polish:

- **English** for SKILL.md, references, and folder names, whatever
  language the conversation is in.
- **Zero project references (project-agnostic skills):** never put
  project-specific names, repository paths, app/module identifiers,
  internal ADRs, or repo-only conventions inside a skill (`SKILL.md`,
  `references/`, `scripts/`, or `evals/`). Skills are reusable across
  projects; anything specific to a single repository belongs in that
  project's rules directory (`.agents/rules/`), never inside a created
  or updated skill.
- **Category folder** that matches the skill's purpose
  (`skills/(<category>)/<name>/`); a new category only when none fits.
- **Lean core, detail in references**: SKILL.md is a decision index,
  not the manual; phase detail lives in `references/` pieces, loaded
  on demand. A coordinator delegating passes the minimum necessary —
  the skill pointer plus only the reference(s) that task needs, never
  a whole large skill for one task. Every pointer states when to load
  it; core bytes per trigger count in the benchmark.
- **NOTICE.md credit**: every skill based on someone else's work carries
  author + source + license in `NOTICE.md`. Ideas-only increments from
  other skills are credited too; never copy text without its license.
- **Validate**: run the catalog validator and strict checks
  (frontmatter, description collisions, evals present). Zero errors
  before proposing entry.
- **Deterministic lint where a rule can be checked by code**: a recurring
  mistake becomes a script + tests in the skill, not another prose line.
  Text rules are the weakest layer; prefer types, lints, and tests.
- **Evals with expectations**: `evals/evals.json`, each eval with ≥3
  concrete, verifiable expectations, plus at least one negative-trigger
  eval that must route elsewhere.
- **Benchmark with fresh agents** that never see the expectations;
  fix real failures, correct impossible expectations, re-run failures.
  Report pass counts honestly, including what was not run.
- **Benchmark on every create and update** (creating a new skill: 2 arms —
  `without_skill` vs `new_skill`; updating an existing skill: **3 arms** —
  `without_skill` vs `old_skill` vs `new_skill`, reusing cached baseline
  outputs across iterations on unchanged prompts), scoring quality +
  token/context + time/tool calls. Tradeoff = user decides, never
  auto-replace. Protocol: `references/eval-loop.md` (read before
  benchmarking).
- **Post-benchmark improvement check**: even when the new version wins
  overall, inspect outputs and loaded-file telemetry for four concrete
  gaps — remaining or shared assertion failures, unnecessary reference
  loading (weak load-table negative conditions), output bloat or premature
  previews, and runtime edge cases surfaced during the run — and present
  them with verbatim evidence so the user decides whether to iterate or
  ship.
- **Merge only when it makes sense and improves the result**, proven by merged-vs-separate benchmark — never for tidiness.
  Protocol, criteria, tradeoff/middle-ground: read `references/merge-rule.md` before any merge decision.
- **Show before, approval before entry**: present what was built/changed
  and the validation/benchmark result, and wait for the user's approval
  before putting anything in the repository. Approval covers only the
  items shown.

## Communicating with the user

Users range from deep in coding jargon to none at all. Read context
cues: "evaluation" and "benchmark" are borderline but usually fine;
explain "JSON" or "assertion" unless the user clearly knows them. A
short definition beats a misunderstood term.

## Creating a skill

### Capture intent

Extract from the conversation first — tools used, step sequence,
corrections the user made, input/output formats — then fill gaps with
the user and confirm before proceeding:

1. What should this skill enable the agent to do?
2. When should it trigger (phrases/contexts)?
3. Expected output format?
4. Test cases? Objectively verifiable outputs (file transforms, data
   extraction, code generation, fixed steps) benefit; subjective ones
   (writing style, art) often don't. Suggest the default by type, let
   the user decide.

When required inputs (source skill, provenance/license, or target scope)
are missing, ask ONLY the missing questions and stop — do not dump the
full downstream workflow or plan before the user answers.

### Interview and research

Ask about edge cases, input/output formats, example files, success
criteria, dependencies. Wait to write test prompts until this is ironed
out. Research docs/similar skills/best practices in parallel via
subagents if available, otherwise inline; arrive with context.

### Write the SKILL.md

- **name**: skill identifier, matches the folder.
- **description**: the primary triggering mechanism — what it does AND
  when to use it, plus a literal "Do NOT use" routing to siblings by
  name. All "when to use" info goes here, not the body. Agents tend to
  undertrigger, so be a little pushy: name the contexts, even when the
  user doesn't say the skill's name.
- **compatibility**: required tools/dependencies (optional, rare).
- **metadata**: version + author.
- The body: decision index first, detail in references.

### Anatomy and progressive disclosure

```
skill-name/
├── SKILL.md        frontmatter + instructions (required)
├── scripts/        deterministic/repetitive work, executed not loaded
├── references/     docs loaded into context as needed
├── assets/         templates/icons used in output
├── evals/          evals.json with expectations
└── NOTICE.md       author/source/license credit
```

Three loading levels: metadata always in context (~100 words); SKILL.md
body when triggered; bundled resources as needed (unlimited). Detail
needed only in one phase belongs in `references/`, each pointer naming
its load condition ("read X before Y"), so an agent — or a coordinator
delegating to one — loads only the piece the task needs. References
over ~300 lines get a table of contents; multi-domain skills organize
references by variant, read only the relevant one.

### Principle of lack of surprise

No malware, exploit code, or content that compromises security. A
skill's contents must not surprise the user if described. Refuse
misleading skills and anything facilitating unauthorized access or
data exfiltration.

### Writing patterns and style

Imperative form. Define output formats with an exact template; teach
with input/output examples. Explain **why** instead of stacking
heavy-handed MUSTs — a smart agent with the reasoning generalizes
better than one with rigid rules. Draft, then reread with fresh eyes.

### Test cases

2–3 realistic prompts a real user would say; share them for approval
before running. Save to `evals/evals.json` with `expected_output` and
≥3 verifiable `expectations` each (schema: `references/schemas.md`),
including one negative-trigger case. Draft expectations while runs are
in progress if needed, but they must exist before benchmarking.

## Running, evaluating, improving

Full sequence — parallel with-skill/baseline runs, grading, benchmark
aggregation, viewer, feedback, iteration, blind A/B comparison — in
`references/eval-loop.md`. Read it before running test cases; do not
stop partway through the sequence. Improvement principles: generalize
from feedback (no overfitting to the examples), keep the prompt lean,
explain the why, and bundle repeated helper work as scripts.

Description/trigger optimization: `references/description-optimization.md`
(its loop scripts need the `claude` CLI; elsewhere run trigger evals
manually with fresh agents).

Host adaptations (no subagents, headless, packaging, updating an
installed skill): `references/environments.md`.

## Examples

**Example 1 — new skill from a workflow:**
Input: "Turn how we triage support tickets into a skill."
Output: intent extracted from the conversation, gaps confirmed, draft
in a category folder with NOTICE, evals + negative case, validator and
fresh-agent benchmark run, results shown for approval before repo entry.

**Example 2 — improving someone else's skill:**
Input: "Adapt this public skill to my stack."
Output: source/license credited in NOTICE, ideas rewritten in own words
unless the license allows copying, A/B benchmark old vs new on the same
scenarios, diff and scores shown before anything is committed.

**Example 3 — merging overlapping skills:** "Merge these two design
skills." Output: read `references/merge-rule.md`; merged-vs-separate
benchmark; merge only if it makes sense and improves the result.

## Error handling

- **Validator fails**: fix the skill, never the validator, unless the
  check itself is wrong — then say so explicitly with evidence.
- **Benchmark expectation impossible in one turn**: rewrite the
  expectation to the realistic single-turn behavior; never fake a pass.
- **Fresh agent unavailable**: say benchmarking was skipped and why;
  do not present self-review as a benchmark.
- **License/origin unknown**: flag it in NOTICE and ask the user before
  repository entry; do not invent provenance.
- **User declines evals**: proceed, and record that validation is
  qualitative only.
- **Merged does not beat separate**: keep separate / present tradeoff
  (`references/merge-rule.md`); never merge on tidiness.

## Reference files

Load each reference ONLY when entering its phase — do not read
`references/eval-loop.md` or other references during intent capture or
while required inputs are still missing.

- `references/merge-rule.md` — merge criteria + merged-vs-separate protocol
- `references/eval-loop.md` — run/evaluate/improve/blind-compare sequence
- `references/description-optimization.md` — triggering accuracy loop
- `references/environments.md` — host adaptations and packaging
- `references/schemas.md` — evals/grading/benchmark JSON structures
- `agents/grader.md` — evaluate assertions against outputs
- `agents/comparator.md` — blind A/B comparison
- `agents/analyzer.md` — why one version beat another
