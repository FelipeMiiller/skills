# Templates — Fractal Living Documentation, Ledger & Reports

Complementary docs (everything except `README.md` maps) start with
frontmatter: `owner` (accountable team/person) and `last_verified`
(YYYY-MM-DD, only after checking against code). Domain terms link to the
single `GLOSSARY.md` maintained by `create-adr`; never redefine a term here.

## 1. Root `README.md` (project map)

```markdown
# <Project Name>

1-2 sentences: what the system does today and who it serves.

## Modules
- [`<module-a>`](modules/<module-a>/README.md) — Responsibility in 1 sentence, no internal details.
- [`<module-b>`](modules/<module-b>/README.md) — Responsibility in 1 sentence, no internal details.

## Shared Language
- [Glossary](GLOSSARY.md) — Canonical domain terms.
```

---

## 2. Module `README.md` (navigable map)

```markdown
# Module `<Module Name>`

Direct 1-2 sentence summary of this module's current purpose in the system.

## Submodules
- [`<submodule-a>`](submodules/<submodule-a>/README.md) — Responsibility in 1 sentence, no internal details.
- [`<submodule-b>`](submodules/<submodule-b>/README.md) — Responsibility in 1 sentence, no internal details.

## Complementary Documentation
- [Architecture and Trade-offs](docs/architecture.md)
- [Flows and Events](docs/flows.md)
- [API Contract](docs/api.md) <!-- only if the module exposes an API -->
- [Runbook](docs/runbook.md) <!-- only if the module is operated on call -->
- [External References](docs/references.md) <!-- only if applicable -->
```

Parent rule: 1–2 sentences per child + link. Explaining the child's *how*
here is over-summarizing and the linter flags it.

---

## 3. Architecture document (`docs/architecture.md`)

```markdown
---
owner: <team-or-person>
last_verified: YYYY-MM-DD
---

# Architecture — `<Module Name>`

Structural view faithful to the current implementation (ports, tables, contracts, responsibility boundaries).

## Decisions and Trade-offs

- **<Decision topic>:** Chose `<current approach>` over `<discarded alternative>` because `<objective rationale observed in the project>`. Accepted trade-off: `<known cost/limitation>`.
```

*(Rule: never write "per ADR-NNN" or "defined in spec X" — the rationale must stand on its own.)*

---

## 4. Flows document (`docs/flows.md`)

```markdown
---
owner: <team-or-person>
last_verified: YYYY-MM-DD
---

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

## 5. API contract document (`docs/api.md`)

```markdown
---
owner: <team-or-person>
last_verified: YYYY-MM-DD
---

# API — `<Module Name>`

Base path, auth model, and versioning in 2-3 sentences, as delivered.

## Endpoints
| Method | Path | Purpose | Auth |
| --- | --- | --- | --- |
| POST | `/orders` | Create an [order](../../GLOSSARY.md#order) | Bearer |

## Errors
| Status | Code | Meaning |
| --- | --- | --- |
| 409 | `ORDER_ALREADY_PAID` | State does not allow this transition |

## Events emitted
- `order.paid` — payload fields, delivery guarantee, ordering.
```

Document only routes/events that exist in the delivered code; verify against
the router, not against any plan.

---

## 6. Runbook (`docs/runbook.md`)

```markdown
---
owner: <team-or-person>
last_verified: YYYY-MM-DD
---

# Runbook — `<Module Name>`

## Health signals
- Dashboard / alert names, what "healthy" looks like, key thresholds.

## Common incidents
### <Symptom>
- Likely cause: <...>
- Check: <command or query>
- Mitigate: <safe first action>
- Escalate to: <owner>

## Safe operations
- Restart / drain / replay procedure, with the blast radius of each.
```

---

## 7. External references (`docs/references.md`)

```markdown
---
owner: <team-or-person>
last_verified: YYYY-MM-DD
---

# External References — `<Module Name>`

Only sources that still add real context. One line each: what it is and why
it matters here. Remove entries that no longer inform the current code.

- [<RFC / library / benchmark>](<url>) — <why it matters>
```

---

## 8. Absorption ledger (per ADR/spec, in the completion report)

```markdown
### Absorption ledger — `<artifact path>`
| Source item | Landed in | Status |
| --- | --- | --- |
| Decision + rationale | `docs/architecture.md` § Decisions and Trade-offs | absorbed |
| Requirement <name> | `docs/flows.md` § <section> | absorbed |
| Discarded alternative <name> | `docs/architecture.md` § Decisions and Trade-offs | absorbed |
| Requirement <name> | — | superseded by delivered code: <divergence> |
| Open question <name> | — | not absorbed: <why> |

Verdict: fully absorbed | partially absorbed (<n> items remain)
```

Only a complete ledger (no `not absorbed` rows) makes the artifact a
removal candidate, still awaiting explicit user confirmation.

---

## 9. Stale-audit report (read-only until approved)

```markdown
## Documentation Stale Audit — <scope: diff range / modules>

### Findings
| Doc | Claim | Code today | Evidence | Severity |
| --- | --- | --- | --- | --- |
| `docs/flows.md` | `PENDING -> PAID` only | adds `PENDING -> EXPIRED` | `src/orders/state.ts:42` | wrong behavior |

### ADR × code conflicts
- `<ADR>`: decided <X>; code does <Y> since <commit/date>. Proposed: superseding ADR via create-adr.

### Not audited
- <modules/docs excluded by scope, and why>

Approve which findings to fix; nothing was rewritten yet.
```

---

## 10. Final consolidation report (output to the user)

```markdown
## Living Documentation Consolidation Complete

### Documents Created / Updated
- `<path/README.md>` — Map updated with submodule links.
- `<path/docs/architecture.md>` — Real state + Decisions and Trade-offs section.

### Quality Checklist
- ADR/spec references in living docs: **0**
- Broken links/anchors, orphans: **0**
- Mermaid diagrams sanity-checked: X
- Glossary terms linked, none redefined: yes

### Absorption Ledgers
<one ledger per artifact, section 8>

### ADR × code conflicts
- <conflict + superseding-ADR proposal, or "none">

### Ephemeral Artifacts Ready for Removal (Awaiting Confirmation)
Fully absorbed (complete ledger), **not** deleted automatically:
- `<path/spec-or-adr.md>`

Partially absorbed — kept, items remain:
- `<path/spec-or-adr.md>` — <what remains>

Should I remove the fully absorbed files now?
```
