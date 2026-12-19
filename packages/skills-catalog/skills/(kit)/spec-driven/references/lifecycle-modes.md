# Lifecycle & Exploration Modes (CLI-Free)

Optional workflows integrated from OpenSpec into `.specs/` — implemented directly with standard file/git operations and the shipped Python validators, with **zero external CLI dependency**.

---

## 1. Explore Mode (`"explore"`, `"think through"`, `"brainstorm before specifying"`)

A **read-only** thinking partner mode before committing to a spec.

- **Guardrail**: Never write application code or scaffold `.specs/features/<feature>/` artifacts during Explore. You may read codebase files, check `.specs/STATE.md` / `.specs/specs/`, and sketch ASCII diagrams or option trade-offs in chat.
- **How to run**:
  1. Clarify the real problem, constraints, and existing codebase patterns.
  2. Compare 2–3 concrete options with pros/cons and blast radius.
  3. Surface gray areas early.
  4. When the user settles on a direction, offer to transition into **Specify** (`references/specify.md`).

---

## 2. Mid-Flight Revision (`"update spec"`, `"revise plan"`, `"scope changed"`)

When requirements change after a spec or task list was already approved:

1. **Assess impact**: Identify which `spec.md` requirements, `design.md` components, and `tasks.md` tasks are affected. Preserve already-completed tasks (`[x]`) unless their behavior changed.
2. **Update artifacts**: Edit `spec.md` (and `design.md` / `tasks.md` / `## Checks` if needed) so criteria, tasks, and proofs stay aligned.
3. **Re-run gates**:
   - Run `python3 <skill-dir>/scripts/validate_spec.py <feature>`
   - Run `python3 <skill-dir>/scripts/validate_tasks.py <feature>`
4. **Re-approve if ACs changed**: If acceptance criteria or scope changed, ask the user to re-approve before resuming Execute.

---

## 3. Living Capability Specs & Delta Sync (`"sync specs"`, `"living specs"`)

For projects that want an always-current source of truth per capability (in addition to per-feature specs):

- **Where living specs live**: `.specs/specs/<capability>/spec.md`
- **Delta sections in feature specs** (optional): When a feature modifies an existing capability, `spec.md` can group requirement changes under `### ADDED`, `### MODIFIED`, and `### REMOVED` so reviewers see the exact behavioral diff.
- **Syncing**:
  1. Read `.specs/features/<feature>/spec.md` and `.specs/specs/<capability>/spec.md` (create the capability file if new).
  2. Merge `ADDED` requirements, replace `MODIFIED` requirements in place, and remove `REMOVED` requirements.
  3. Keep the feature folder open until verification passes and the user archives it.

---

## 4. Archive Completed Features (`"archive feature"`, `"bulk archive"`)

Retire finished features out of `.specs/features/` once verified, keeping active work uncluttered.

- **Pre-check (mandatory)**:
  1. Run `python3 <skill-dir>/scripts/validate_verification.py <feature>` — never archive a feature whose verification gate is not PASS (unless the user explicitly overrides for a cancelled/abandoned feature).
  2. If the project uses living specs (`.specs/specs/`), sync any unmerged spec deltas first.
- **Archive step (CLI-free)**:
  - Move `.specs/features/<feature>/` to `.specs/archive/YYYY-MM-DD-<feature>/` (using `git mv` if `.specs/` is tracked, or `mv` if gitignored).
  - For **bulk archive**: verify each candidate feature in turn, resolve any overlapping capability edits in `.specs/specs/` chronologically, and move each verified folder to `.specs/archive/`.

---

## 5. Post-Verification Documentation Trigger

When `validate_verification.py <feature>` exits `0` (all tests pass, proofs are green, and the Verifier report is `PASS`), **documentation is mandatory before closing or archiving**:

1. **Hand off to `living-docs` by name**: it is the kit's documentation skill — do not go shopping for a generic docs skill or the marketplace while it is installed. Only if `living-docs` is absent, search installed skills/marketplace or ask the user.
2. **Apply & sync**:
   - `living-docs` consolidates the finished spec/ADRs into the living README tree (`README.md`, `docs/`, API contracts), preserving Decisions and Trade-offs with zero spec/ADR references, and produces the absorption ledger; fully absorbed artifacts are removal candidates only with explicit user confirmation.
   - If using living specs (`.specs/specs/`), sync the feature's spec deltas into `.specs/specs/<capability>/spec.md`.
3. **Verify alignment**: Ensure documented endpoints, behaviors, and examples match the verified `HEAD` before closing the feature.
