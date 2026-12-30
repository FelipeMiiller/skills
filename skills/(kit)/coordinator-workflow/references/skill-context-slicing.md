# Skill context slicing

Why: a coordinator exists to pass the minimum necessary. A large skill
handed whole to an agent doing one task burns context on detail the task
never touches and dilutes the rules that matter. Skills are therefore built
as a lean core plus reference pieces, and delegation slices them.

## The shape every skill should have

- `SKILL.md` lean core: triggers, hard rules, decision index, and a load
  table mapping situation -> exact reference file. Always loaded; keep small.
- `references/*.md` detail pieces: one concern each, self-contained enough
  to act on alone, loaded only when the task hits that concern.
- Scripts, templates, data files: pointed to by path, run or searched on
  demand, never pasted into context.

## Coordinator protocol

1. Identify the active stage and the exact concern(s) it touches.
2. In the brief `CONTEXT PACK`, pass only the exact reference path(s) and
   stage instructions needed. **Stage-level selective loading:** omit even
   the full `SKILL.md` when the closed brief plus the exact reference(s)
   already carry everything the stage needs. Write paths, not "read the
   whole skill".
3. Forbid scanning the rest of the skill by default, same as scanning
   outside the pack. Extra reference = on-demand escalation: agent names
   the reference and the trigger it hit, in its return.
4. Validator gets the same treatment: acceptance criteria plus only the
   reference(s) needed to judge, black-box isolation unchanged.
5. Exceptions, stated in the brief: skill is small enough that slicing
   costs more than it saves, or the task genuinely spans most references
   (audit/migration of the skill itself).

## General on-demand context

Apply the same rule to **all** auxiliary context — neighboring source
files, docs, schemas, configs, and logs — not just skills:

- Never preload files speculatively "just in case".
- Load an extra artifact only when the active stage hits a concrete trigger
  (missing contract, failing gate, direct dependency).
- Record every on-demand file/reference loaded and why in the compact
  return so the Coordinator can tighten the pack for future stages.

## When a skill cannot be sliced

No load table, one giant `SKILL.md`, references that only make sense read
all together: that is a skill gap. Report it to the Coordinator, route the
fix through `skill-creator` (lean core, detail into references) as its own
task. Do not silently dump it whole and call it coordination.

## Measure

Return notes which references were loaded. If agents repeatedly load an
extra reference, the load table is wrong; if they never load a listed one,
the pack is too fat. Fix the table, not the agent.
