---
name: living-docs
description: Consolidate finished ADRs and specs into living documentation — a fractal tree of README.md files, modular docs, and Mermaid diagrams that describe the code as delivered. Use when a feature, module, or task set is done and the user says "update the docs", "consolidate the documentation", "living docs", or asks to turn completed specs/ADRs into permanent documentation. Do NOT use for writing a spec or ADR (use spec-driven or create-adr), for planning work not yet delivered, or for deleting specs/ADRs without explicit user confirmation.
metadata:
  version: 1.0.0
  author: Felipe Miiller
---

# Living Docs — Living Documentation Consolidation

Turn ephemeral execution artifacts (finished ADRs and specs) into a living,
navigable tree that is faithful to the behavior **actually delivered** in code.

`<skill-dir>` is the directory containing this `SKILL.md`.

## 1. Core philosophy

1. **Ephemeral execution artifacts (ADRs and specs):** they plan, align, and
   guide a delivery; once it is done, they become historical/obsolete context
   if never consolidated.
2. **Living documentation (current state):** describes exclusively **how the
   application works today**, organized as a fractal tree
   (project → module → submodule) for progressive disclosure by humans and
   agents.

## 2. Fractal architecture (README.md tree)

Mirror the repository's real module and submodule structure:

```text
README.md                          # Project overview + module map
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
  parent's doc.
- **Extract by density or scope:** state machines, dense rules, event
  contracts, and integrations get a dedicated document linked from the
  `README.md` at their level.
- **Respect local convention:** inspect where the repository already organizes
  modules and docs (e.g. `packages/<pkg>/README.md` vs. `docs/`) before
  creating new folders.

## 3. Non-negotiable guardrails

1. **Zero ADR/spec references in living documentation:** never cite or link
   *"per ADR-XX"*, *"see Spec-YY"*, or `.specs/`/`adr/` paths. All useful
   information lives in full inside the consolidated document itself.
2. **Real state over the original plan:** document **what the delivered code
   does today** (read the real delivered files). If implementation diverged
   from the spec, the delivered code is the truth.
3. **Preserve the "why" in `Decisions and Trade-offs`:** before suggesting ADR
   disposal, extract the essential rationale (why the approach won, which
   alternatives were discarded) into a short section of the module's
   architecture document.
4. **Deletion only on explicit request:** never delete ADRs or specs
   automatically. At the end, only list which artifacts are 100% absorbed and
   wait for user confirmation.
5. **Lean `references.md` (when relevant):** record only external sources
   (RFCs, libraries, benchmarks) that still add real context.

## 4. Mermaid diagrams (visual representation)

Prefer focused diagrams over long walls of text, always using real entity,
route, and event names from the code:

- **`flowchart TD` / `LR`:** business flows, pipelines, module relationships.
- **`sequenceDiagram`:** HTTP/RPC calls, queues/outbox, webhooks, auth.
- **`stateDiagram-v2`:** entity lifecycles (order, payment, subscription,
  session).
- **`erDiagram`:** essential persistence entities and relationships.

Rule of thumb: **1 flow or concept per diagram**, short readable labels.

## 5. Execution flow (5 steps)

1. **Repository mapping:** read the folder tree, identify affected
   modules/submodules, check the current `README.md` and complementary-doc
   pattern.
2. **Read the delivery sources:** read the **delivered code** first (source of
   real behavior), then the delivery's ADRs/specs only to recover decisions,
   trade-offs, and external references.
3. **Plan the update:** define which `README.md` files (parent and children),
   complementary docs, and Mermaid diagrams will be created or updated.
4. **Write and consolidate:** write `README.md` files in cascade (1–2 sentence
   summary + links), complementary docs with **Decisions and Trade-offs** and
   diagrams, then run the linter to guarantee **zero** ADR/spec mentions and
   **zero** broken relative links:
   - macOS/Linux: `python3 <skill-dir>/scripts/lint-docs.py <paths>`
   - Windows: `py -3 <skill-dir>/scripts/lint-docs.py <paths>`
5. **Completion report and cleanup candidates:** list what was
   created/updated and present the exact list of fully absorbed ADRs/specs
   awaiting explicit user confirmation for removal.

## 6. Validation checklist before finishing

- [ ] Every new module/submodule linked from the immediately superior
      `README.md`?
- [ ] Text reflects the real delivered code, not old spec promises?
- [ ] Linter run with `0` errors (zero broken links, zero ADR/spec mentions)?
- [ ] Architectural rationale preserved in **Decisions and Trade-offs**?
- [ ] Complex flows and state machines have valid, focused Mermaid diagrams?
- [ ] Existing repository folders and conventions respected?
- [ ] No ADR or spec deleted without an explicit user request?

## 7. Templates on demand

Before writing the documents or the final cleanup report, consult
[`references/fractal-readme-templates.md`](references/fractal-readme-templates.md).
