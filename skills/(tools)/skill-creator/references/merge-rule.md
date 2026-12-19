# Merge rule — detail

Load this before any decision to merge two skills into one. The core
rule in SKILL.md is the gate; this file is the protocol behind it.

## The rule

Merge skills only when it makes sense **and** improves the result.
Merging is never automatic tidiness: fewer folders, a shorter catalog,
or thematic similarity is not a reason.

## When it makes sense

All of these must hold:

- **Triggers genuinely collide, or one skill already contains the
  other** — the same request would load both, or one is a subset /
  older copy of the other. Distinct triggers are a reason to keep
  separate, however related the topics look.
- **One clear boundary** survives the merge: the combined skill can
  state what it does and its literal "Do NOT use" routing without
  getting vaguer. A fatter skill with a vaguer trigger is a failure,
  not a merge.
- **Nothing is lost**: every rule, reference, script, eval, and credit
  from both sources is accounted for — kept, moved to references, or
  explicitly dropped with a reason shown to the user.
- **Credits survive**: NOTICE.md carries author + source + license for
  every source skill, plus who made the merge/improvement.

## Prove the improvement

Benchmark **merged vs separate** before merging, never after:

1. Same scenarios for both arms, covering each source skill's main
   trigger, the overlap zone, and a negative trigger that must route
   elsewhere.
2. Fresh agents, blind to the expectations, one arm per agent: arm A
   gets the merged skill, arm B gets the two separate skills.
3. Score three axes:
   - **Result quality** — expectations passed per scenario.
   - **Token/context consumption** — one trigger loading one skill vs
     two competing triggers loading both; core SKILL.md bytes loaded
     per trigger, references only when actually read.
   - **Time / tool calls** to finish each scenario.
4. Fix real failures, correct impossible expectations, re-run failures.
   Report pass counts honestly, including what was not run. Never
   invent run-token numbers that were not captured.

## Deciding

- **Merged wins quality and does not lose context/time**: recommend
  the merge, show the result, wait for approval before repo entry.
- **Merged does not beat separate, or wins one axis and loses
  another** (quality up, context up; context down, quality down):
  do not merge on tidiness. Report the tradeoff and a middle-ground
  option, and let the user decide which axis wins. Middle grounds:
  - keep separate, sharpen both descriptions/boundaries so triggers
    stop colliding;
  - merge only the overlapping part into one skill and keep a thin
    sibling for the distinct remainder;
  - keep the merged skill but move phase detail into references so
    the core stays lean (see lean-core rule in SKILL.md).
- **Distinct triggers, distinct boundaries**: keep separate. Say so
  plainly; do not run a merge benchmark to justify a foregone
  conclusion unless the user asks.

## Checklist before proposing entry

- [ ] Collision/containment evidence named, not assumed
- [ ] Combined boundary + "Do NOT use" routing written
- [ ] Nothing-lost inventory across both sources
- [ ] NOTICE credits every source + merge author
- [ ] Merged-vs-separate benchmark: quality + context + time/tool calls
- [ ] Tradeoff/middle ground reported when any axis loses
- [ ] Shown to the user; approval before repository entry
