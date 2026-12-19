# Canonical template — `agentes.yaml`

Initialize or update `<agent-dir>/agentes.yaml` (respecting `.agents/` or
`.agent/` per repository convention). Paths may be quoted or unquoted; the
checker parses real YAML (block subset) and validates both. No placeholders
(`<...>`) in committed files — the checker rejects them.

```yaml
schema_version: "1.0"

project:
  name: "my-repository"
  docs_root: README.md
  ephemeral_artifacts:
    - "docs/adr/"
    - ".specs/"

rules_files:
  - ".agents/rules/core.md"

roles:
  - id: "executor"
    path: ".agents/roles/executor.md"
    trigger: "Implementing an approved task with a minimal context pack."
  - id: "validator"
    path: ".agents/roles/validator.md"
    trigger: "Independent audit of a delivery before acceptance."

local_agent_boundaries:
  # Root, stack boundaries, critical modules only.
  - path: "AGENTS.md"
    scope: "root-coordinator"
  - path: "backend/AGENTS.md"
    scope: "backend-stack"

forbidden_skills:
  - "example"

core_skills:
  - id: "coordinator-workflow"
    path: ".agents/skills/coordinator-workflow/SKILL.md"
    trigger: "Multi-step orchestration, minimal-context delegation, independent validation."
    source: "github.com/FelipeMiiller/skills"
    ref: "v1.0.0"
    license: "MIT"
    reviewer: "Felipe Miiller"
  - id: "living-docs"
    path: ".agents/skills/living-docs/SKILL.md"
    trigger: "After final delivery approval, consolidate ADRs/specs into living READMEs."
  - id: "agent-workspace-manager"
    path: ".agents/skills/agent-workspace-manager/SKILL.md"
    trigger: "Project start, new skills, module/boundary structure changes."

# Monorepo only; omit otherwise. Package paths relative to package root.
packages:
  - path: "packages/api"
    boundary: "AGENTS.md"

workflows:
  feature_delivery:
    - "Read .agents/agentes.yaml and root AGENTS.md / README.md (progressive disclosure)."
    - "Check definition gaps; load complementary skills (spec/ADR/domain)."
    - "Delegate to Executor with minimal CONTEXT PACK (role + local AGENTS.md + target README)."
    - "Independent validation: Blocker=0 and Major=0, max 3 rounds."
    - "Hand off to living-docs; list finished ADRs/specs for on-demand cleanup."
```

## Field rules

| Field | Required | Rule |
|---|---|---|
| `schema_version` | yes | Bump on format change; migrate offline in one diff |
| `project.name`, `project.docs_root` | yes | `docs_root` must exist |
| `core_skills[].id/path/trigger` | yes | Unique ids; path exists; trigger says when it fires |
| `core_skills[].source/ref/license/reviewer` | external skills | Provenance before install; pin `ref` |
| `roles[].id/path/trigger` | if roles exist | Role file states failure condition |
| `local_agent_boundaries[].path/scope` | yes | Root + stack + critical only |
| `forbidden_skills` | no | Installed forbidden skill = checker error |
| `packages[]` | monorepo | Own manifest only if independently deployable + agent-run |

## Lockfile — `skills.lock.json`

Beside the manifest. Update in the same change as any skill update.

```json
{
  "skills": [
    {"id": "coordinator-workflow", "source": "github.com/FelipeMiiller/skills",
     "ref": "v1.0.0", "sha256": "<sha256 of SKILL.md>"}
  ]
}
```

Drift (unlocked skill, missing skill, hash change) fails the checker.

## Boundary AGENTS.md skill sections

Each boundary declares scope with two optional sections the checker reads:

```markdown
## Allowed skills
- coordinator-workflow
- living-docs

## Forbidden skills
- example
```

Allowed must be installed; forbidden must not be installed for that scope.
