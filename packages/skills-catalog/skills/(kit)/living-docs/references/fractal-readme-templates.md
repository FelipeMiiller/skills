# Templates — Fractal Living Documentation & Consolidation Report

## 1. Module `README.md` (navigable map)

```markdown
# Module `<Module Name>`

Direct 1-2 sentence summary of this module's current purpose in the system.

## Submodules
- [`<submodule-a>`](submodules/<submodule-a>/README.md) — Responsibility in 1 sentence, no internal details.
- [`<submodule-b>`](submodules/<submodule-b>/README.md) — Responsibility in 1 sentence, no internal details.

## Complementary Documentation
- [Architecture and Trade-offs](docs/architecture.md)
- [Flows and Events](docs/flows.md)
- [External References](docs/references.md) <!-- only if applicable -->
```

---

## 2. Architecture document (`docs/architecture.md`)

```markdown
# Architecture — `<Module Name>`

Structural view faithful to the current implementation (ports, tables, contracts, responsibility boundaries).

## Decisions and Trade-offs

- **<Decision topic>:** Chose `<current approach>` over `<discarded alternative>` because `<objective rationale observed in the project>`. Accepted trade-off: `<known cost/limitation>`.
```

*(Rule: never write "per ADR-NNN" or "defined in spec X" — the rationale must stand on its own.)*

---

## 3. Flows document (`docs/flows.md`)

```markdown
# Flows — `<Module Name>`

## `<Entity>` Lifecycle

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> CONFIRMED: confirm()
    CONFIRMED --> CANCELED: cancel()
```
```

---

## 4. Final consolidation report (output to the user)

```markdown
## Living Documentation Consolidation Complete

### Documents Created / Updated
- `<path/README.md>` — Map updated with submodule links.
- `<path/docs/architecture.md>` — Real state + Decisions and Trade-offs section.

### Quality Checklist
- ADR/spec references in living docs: **0**
- Mermaid diagrams validated: X

### Ephemeral Artifacts Ready for Removal (Awaiting Confirmation)
The following artifacts are fully consolidated into living documentation and were **not** deleted automatically:
- `<path/spec-or-adr.md>`

Should I remove these files now?
```
