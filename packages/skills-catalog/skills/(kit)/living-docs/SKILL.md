---
name: living-docs
description: Consolidate finished ADRs and specs into living documentation — a fractal tree of README.md files, modular docs, and Mermaid diagrams that describe the code as delivered — and audit existing docs for staleness against the code. Use when a feature, module, or task set is done and the user says "update the docs", "consolidate the documentation", "living docs", "are the docs stale", "audit the documentation", or asks to turn completed specs/ADRs into permanent documentation. Do NOT use for writing a spec or ADR (use spec-driven or create-adr), for planning work not yet delivered, or for deleting specs/ADRs without explicit user confirmation.
metadata:
  version: 1.1.0
  author: Felipe Miiller
---

# Living Docs — Living Documentation Consolidation

Turn ephemeral execution artifacts (finished ADRs and specs) into a living,
navigable tree that is faithful to the behavior **actually delivered** in code,
and keep that tree honest as the code moves.

`<skill-dir>` is the directory containing this `SKILL.md`.

Kit neighbors, called by name: `spec-driven` and `create-adr` hand off here at
closeout; `coordinator-workflow` requires this consolidation before a delivery
counts as done; conflicts found here go back to `create-adr` as a superseding
ADR. Never go shopping for a generic documentation skill when the kit is
installed.

## 1. Core philosophy

1. **Ephemeral execution artifacts (ADRs and specs):** they plan, align, and
   guide a delivery; once it is done, they become historical/obsolete context
   if never consolidated.
2. **Living documentation (current state):** describes exclusively **how the
   application works today**, organized as a fractal tree
   (project → module → submodule) for progressive disclosure by humans and
   agents.
3. **Code is truth, divergence is news:** delivered code wins over any plan,
   but every divergence from an ADR or spec is reported, never absorbed
   silently.

## 2. Modes

Pick the mode from the request; say which one you are in.

- **Consolidate** (default): a delivery finished; fold its ADRs/specs into the
  living tree (section 6).
- **Stale audit**: docs may no longer match code. Diff code × doc, list
  divergences, and stop — **report first, rewrite only what the user
  approves** (section 7).
- **Conflict**: code contradicts an accepted ADR. Document the code, report
  the conflict, and propose a superseding ADR via `create-adr` (section 8).

## 3. Fractal architecture (README.md tree)

Mirror the repository's real module and submodule structure:

```text
README.md                          # Project overview + module map
GLOSSARY.md                        # Single canonical glossary (create-adr)
└── modules/<module>/
    ├── README.md                  # Module responsibility + submodule/doc map
    ├── docs/                      # Complementary module docs (architecture, flows, references)
    └── submodules/<submodule>/
        ├── README.md              # Submodule responsibility + its doc map
        └── docs/<topic>.md
```

### Hierarchy rules

- **The parent `README.md` never explains the child's *how*:** summarize the
  child module/submodule responsibility in **1–2 sentences** and link to its
  `README.md`. Internal refactors in the child then never invalidate the
  parent's doc. The linter flags parent entries that over-summarize.
- **Extract by density or scope:** state machines, dense rules, event
  contracts, and integrations get a dedicated document linked from the
  `README.md` at their level. Every complementary doc must be reachable by a
  link from its level's `README.md` — no orphan docs.
- **Respect local convention:** inspect where the repository already organizes
  modules and docs (e.g. `packages/<pkg>/README.md` vs. `docs/`) before
  creating new folders. When docs already exist, inventory them first: what
  exists, what duplicates, what conflicts — then merge, never fork a second
  tree beside the first.

### Single glossary

Domain terms live in exactly one place: the `GLOSSARY.md` maintained by
`create-adr` (or the per-context glossaries behind a `GLOSSARY-MAP.md`).
Living docs **link** to the glossary entry instead of redefining the term.
A term used in docs but missing from the glossary, or defined differently in
two docs, is a finding: propose the canonical term and let `create-adr`
record it. Never let two definitions of one concept survive.

### Doc metadata

Every complementary doc (not `README.md` maps) carries frontmatter:

```yaml
---
owner: <team or person accountable for this doc>
last_verified: YYYY-MM-DD
---
```

Update `last_verified` only after actually checking the doc against the
code — it is a claim, not a timestamp. A doc whose `last_verified` predates
the last change to the code it describes is a stale-audit candidate.

## 4. Non-negotiable guardrails

1. **Zero ADR/spec references in living documentation:** never cite or link
   *"per ADR-XX"*, *"see Spec-YY"*, or `.specs/`/`adr/` paths. All useful
   information lives in full inside the consolidated document itself. The
   linter enforces this, including loose forms like "ADR 42" or `adr/…`.
2. **Real state over the original plan:** document **what the delivered code
   does today** (read the real delivered files). If implementation diverged
   from the spec, the delivered code is the truth — and the divergence is
   reported (section 8).
3. **Preserve the "why" in `Decisions and Trade-offs`:** before suggesting ADR
   disposal, extract the essential rationale (why the approach won, which
   alternatives were discarded) into a short section of the module's
   architecture document.
4. **Deletion only on explicit request:** never delete ADRs or specs
   automatically. At the end, only list which artifacts are fully absorbed
   (section 5) and wait for user confirmation.
5. **Lean `references.md` (when relevant):** record only external sources
   (RFCs, libraries, benchmarks) that still add real context.

## 5. Absorption criterion (when is an artifact "fully absorbed"?)

"100% absorbed" is a checklist, not a feeling. For each ADR/spec, build an
**absorption ledger** — one row per item the artifact contains:

| Source item | Landed in | Status |
| --- | --- | --- |
| Decision + rationale | `docs/architecture.md` § Decisions and Trade-offs | absorbed |
| Requirement / behavior | module `README.md` / `docs/flows.md` | absorbed |
| Discarded alternative | Decisions and Trade-offs | absorbed |
| Open question / future work | — | **not absorbed** |

Rules:

- Every decision, requirement, constraint, discarded alternative, and
  external reference gets a row. "Landed in" names the exact doc and section.
- An item that is obsolete because the code diverged is marked
  `superseded by delivered code` with the divergence noted — not silently
  dropped.
- **Partial absorption is a real outcome:** if any row is `not absorbed`,
  the artifact is *partially* absorbed. Say which rows remain and why, keep
  the artifact, and never list it as a removal candidate.
- Only an artifact whose ledger is complete (every row absorbed or
  superseded-by-code) may be listed for removal, still awaiting explicit
  user confirmation.

## 6. Consolidate flow

Scope first, especially in large repos and monorepos: work **incrementally
from the git diff** of the delivery (`git diff --name-only <base>..HEAD`, or
the working tree). Only modules the diff touches get docs created or
updated; untouched modules are out of scope unless the user asks for a full
audit. In a monorepo, treat each package as a module root and respect its
existing README convention.

1. **Repository mapping:** read the folder tree, identify affected
   modules/submodules from the diff, check the current `README.md` and
   complementary-doc pattern, inventory existing docs for duplicates.
2. **Read the delivery sources:** read the **delivered code** first (source of
   real behavior), then the delivery's ADRs/specs only to recover decisions,
   trade-offs, and external references. Check terms against `GLOSSARY.md`.
3. **Plan the update:** define which `README.md` files (parent and children),
   complementary docs, and Mermaid diagrams will be created or updated.
4. **Write and consolidate:** write `README.md` files in cascade (1–2 sentence
   summary + links), complementary docs with frontmatter, **Decisions and
   Trade-offs**, and diagrams, then run the linter to guarantee **zero**
   ADR/spec mentions, **zero** broken links/anchors, no orphan docs, and sane
   Mermaid:
   - macOS/Linux: `python3 <skill-dir>/scripts/lint-docs.py <paths>`
   - Windows: `py -3 <skill-dir>/scripts/lint-docs.py <paths>`
5. **Absorption ledger + completion report:** present the ledger per
   artifact (section 5), list what was created/updated, report any
   ADR×code conflicts (section 8), and present fully absorbed artifacts
   awaiting explicit user confirmation for removal. Partially absorbed
   artifacts are listed separately with what remains.

## 7. Stale-audit mode

Triggered by "are the docs stale", a `last_verified` older than the code, or
suspicion after a refactor. Audit is read-only until the user approves fixes.

1. **Scope by diff:** `git log`/`git diff` since each doc's `last_verified`
   (or a user-given range) identifies which modules moved. Audit only docs
   covering touched code; say what was excluded.
2. **Diff code × doc claim by claim:** endpoints, states, rules, names,
   diagrams. Each divergence is a finding: doc says X, code does Y, evidence
   (file/line or route), severity (wrong behavior > missing behavior >
   cosmetic).
3. **Report, don't rewrite:** present findings grouped by doc. Never
   silently rewrite a stale doc during audit — the user picks what to fix,
   because a divergence can mean the code regressed, not that the doc aged.
4. **Fix approved findings** via the consolidate flow, bump `last_verified`
   on each doc actually re-checked, and re-run the linter.

## 8. ADR × code conflict

When delivered code contradicts an accepted ADR:

1. Document the code as it is (guardrail 2) — living docs never describe the
   ADR's intent instead of reality.
2. Report the conflict explicitly in the completion/audit report: ADR,
   decision, what the code does instead, since when (git blame/log if cheap).
3. Propose a **superseding ADR via `create-adr`** capturing the new decision
   and why; the old ADR's status line becomes `Superseded by …`. Never edit
   the old ADR's decision, and never let the conflict pass unmentioned
   because "code wins".

## 9. Mermaid diagrams (visual representation)

Prefer focused diagrams over long walls of text, always using real entity,
route, and event names from the code:

- **`flowchart TD` / `LR`:** business flows, pipelines, module relationships.
- **`sequenceDiagram`:** HTTP/RPC calls, queues/outbox, webhooks, auth.
- **`stateDiagram-v2`:** entity lifecycles (order, payment, subscription,
  session).
- **`erDiagram`:** essential persistence entities and relationships.

Rule of thumb: **1 flow or concept per diagram**, short readable labels. The
linter sanity-checks diagram type and bracket balance; rendering correctness
is still yours to eyeball.

## Examples

- Input: "Cart-recovery feature is done, consolidate the docs."
  Output: plugin `README.md` + parent map updated (1–2 sentences + link),
  `docs/architecture.md` with Decisions and Trade-offs (no ADR citation),
  state diagram, absorption ledger showing every spec item landed, spec
  listed as removal candidate awaiting confirmation — not deleted.
- Input: "Are the orders docs still true after the refactor?"
  Output: stale audit scoped to the refactor diff; findings list (doc says
  `PENDING → PAID`, code adds `PENDING → EXPIRED`), no doc rewritten until
  the user approves; approved fixes bump `last_verified`.
- Input: "Spec said external cache; we shipped a Postgres column."
  Output: docs describe the Postgres column only; ledger marks the cache
  requirement `superseded by delivered code`; conflict with the caching ADR
  reported with a superseding-ADR proposal via `create-adr`.

## Error handling

- Spec/ADR conflicts with delivered code: document the code, report the
  conflict, propose a superseding ADR via `create-adr`; never silently
  rewrite history.
- Artifact only partially absorbed: name it partial, keep it, list what
  remains; it is not a removal candidate.
- Linter errors (broken links/anchors, ADR/spec citations, orphans): fix
  before finishing, or report each remaining error with file and line.
- Deletion requested vaguely ("clean up"): list fully absorbed files and
  wait for explicit confirmation naming them.

## 11. Validation checklist before finishing

- [ ] Scope came from the delivery diff; untouched modules left alone?
- [ ] Every new module/submodule linked from the immediately superior
      `README.md`, and no orphan complementary docs?
- [ ] Text reflects the real delivered code, not old spec promises?
- [ ] Linter run with `0` errors (links, anchors, ADR/spec mentions,
      Mermaid sanity, orphans, parent summaries, metadata)?
- [ ] Architectural rationale preserved in **Decisions and Trade-offs**?
- [ ] Terms match the single `GLOSSARY.md`; no duplicate definitions?
- [ ] Absorption ledger complete per artifact; partial ones named as such?
- [ ] ADR×code conflicts reported with superseding-ADR proposals?
- [ ] `owner` + `last_verified` set on complementary docs actually checked?
- [ ] No ADR or spec deleted without an explicit user request?

## 12. Templates on demand

Before writing the documents or the final cleanup report, consult
[`references/fractal-readme-templates.md`](references/fractal-readme-templates.md)
— root/module README, architecture, flows, API contract, runbook,
references, absorption ledger, stale-audit report, and completion report.
