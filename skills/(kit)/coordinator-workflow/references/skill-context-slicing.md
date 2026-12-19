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

1. Identify the one task and the concern(s) it actually touches.
2. In the brief `CONTEXT PACK`, pass: skill name/path, the core, and the
   exact reference path(s) for those concerns. Write paths, not "read the
   whole skill".
3. Forbid scanning the rest of the skill by default, same as scanning
   outside the pack. Extra reference = on-demand escalation: agent names
   the reference and the trigger it hit, in its return.
4. Validator gets the same treatment: acceptance criteria plus only the
   reference(s) needed to judge, black-box isolation unchanged.
5. Exceptions, stated in the brief: skill is small enough that slicing
   costs more than it saves, or the task genuinely spans most references
   (audit/migration of the skill itself).

## When a skill cannot be sliced

No load table, one giant `SKILL.md`, references that only make sense read
all together: that is a skill gap. Report it to the Coordinator, route the
fix through `skill-creator` (lean core, detail into references) as its own
task. Do not silently dump it whole and call it coordination.

## Measure

Return notes which references were loaded. If agents repeatedly load an
extra reference, the load table is wrong; if they never load a listed one,
the pack is too fat. Fix the table, not the agent.
