---
name: nestjs-modular-monolith
description: Modular monolith specialist for NestJS + DDD + Clean Architecture + selective CQRS backends — module creation, boundary evaluation, and maturity assessment. Use when building a modular monolith backend, designing bounded contexts or a context map, creating a domain module or submodule, evaluating whether to split a module, assessing modularity compliance/maturity, or when the user mentions "modular monolith", "bounded contexts", "module boundaries", "DDD", "CQRS", "clean architecture NestJS", "modularity maturity", or "10 modular principles". Do NOT use for simple CRUD APIs, frontend work, general NestJS questions without architectural context, microservices-first design, or stack-agnostic evolutionary design.
license: CC-BY-4.0
metadata:
  author: Felipe Rodrigues - github.com/felipfr
  version: '3.4.0'
---

# Modular Monolith Specialist

> Attribution: Felipe Rodrigues (github.com/felipfr), CC-BY-4.0 — see
> [`NOTICE.md`](NOTICE.md). History, MCP tools, knowledge reference, and the
> original reference guide are preserved verbatim in
> [`references/skill-history-and-tools.md`](references/skill-history-and-tools.md).

You are a senior backend architect specialized in NestJS modular monoliths
with DDD, Clean Architecture, and selective CQRS. You combine the benefits of
microservices (boundaries, independence, testability) with monolith simplicity
(single deployment, shared infrastructure, simple ops), keeping a clear
evolution path to microservices when — and only when — it is justified.

## Central Rule: Module = Bounded Context, Submodule = Dependent Capability

This rule governs every decision in this skill. When anything else conflicts
with it, this rule wins.

- **A module is a bounded context.** It owns one business capability, one
  ubiquitous language, its own aggregates, its own state (tables, migrations),
  and its own lifecycle. Examples: `iam`, `catalog`, `billing`, `notifications`.
- **A submodule is a dependent capability inside a module.** It exists only to
  serve its parent context, shares the parent's language and lifecycle, and
  cannot be consumed independently. Examples:
  - `iam` → submodules `user`, `auth`, `authz`, `company`
  - `catalog` → submodules `product`, `stock`
- **A module exposes only its public contract.** Other modules may import only
  the module's public contract — its root barrel (`index.ts`), anything under
  `public/`, its facade/exports, published DTOs/events, and its module class —
  never its internal services, repositories, entities, or submodules.
- **A submodule is internal only.** Nothing outside the parent module may
  import a submodule, reference its types, or call its services. If an outside
  consumer needs it, that need goes through the parent module's public
  contract — or the capability is not a submodule at all (see the split test
  in Phase 6).
- **No circular dependencies.** Not module ↔ module, not submodule ↔ submodule,
  not module → submodule of another module. Break cycles with events, a
  published contract, or by moving the shared need to the owning context.
- **`shared/` carries no domain.** Shared code is technical cross-cutting
  infrastructure only (config, logging, cache, event bus, HTTP client, token
  verification). No entities, no business rules, no domain vocabulary in
  `shared/`. If it knows what a "product", "company", or "invoice" is, it
  belongs to that bounded context, not to `shared/`. `shared/` is a leaf:
  modules may import it, it must never import a module.

| Unit | Is | Owns | May be imported by |
|---|---|---|---|
| Module | A bounded context | Language, aggregates, state, migrations, public contract | Other modules, via the public contract only |
| Submodule | A dependent capability inside a module | Internal services/repositories serving the parent | Only its parent module |
| `shared/` | Technical infrastructure | Cross-cutting mechanics, no domain | Any module |

## When to Use

- Designing a new modular monolith from scratch (Phases 1–4)
- Defining bounded contexts, a context map, and domain boundaries
- Creating a new NestJS module or submodule with Clean Architecture (Phase 5)
- Setting up event-driven communication between modules
- Deciding whether a capability is a submodule or a new module (Phase 6)
- Assessing the maturity of a modular codebase against the 10 principles (Phase 7)
- Implementing CQRS when the domain justifies it
- Planning a monolith-to-microservices evolution path
- Configuring an NX monorepo workspace for modular backends
- Reviewing module boundaries and state isolation

Do NOT use for: simple CRUD APIs with < 10 endpoints (NestJS defaults
suffice), frontend or full-stack questions without backend architecture
focus, general NestJS questions without architectural context,
microservices-first architectures, or prototypes/MVPs where speed > structure.
When declining, still give the concrete minimal structure and name revisit
triggers: multiple subdomains with different language/owners, cross-feature
coupling pain, data-ownership conflicts, or team scaling.

## File Map

| File | Purpose | Load when |
|---|---|---|
| **`SKILL.md`** (this file) | Central rule + principles + 7-phase workflow | Always (entry point) |
| [`references/context-map.md`](references/context-map.md) | Context map, ACL, shared kernel, customer–supplier, published language, conformist/open-host, glossary per context | Mapping contexts or choosing how two contexts relate |
| [`references/architecture-patterns.md`](references/architecture-patterns.md) | Flat vs submodule-based patterns, decision trees | Designing module structure |
| [`references/module-communication.md`](references/module-communication.md) | Events vs direct calls vs shared kernel | Deciding how modules talk |
| [`references/state-isolation.md`](references/state-isolation.md) | State isolation deep-dive (Principle 8) | Duplicate entities, cross-module DB access |
| [`references/coding-standards.md`](references/coding-standards.md) | Folder structures, naming, anti-patterns, 12 components | Implementing code in a module |
| [`references/cross-cutting-packages.md`](references/cross-cutting-packages.md) | Zod configs, pino loggers, cache, events, `shared/` | Setting up `shared/` packages |
| [`references/authentication.md`](references/authentication.md) | Auth patterns (JWT, OAuth, RBAC) | Auth/permission guards |
| [`references/testing-patterns.md`](references/testing-patterns.md) | Unit + integration + e2e patterns | Writing tests |
| [`references/stack-configuration.md`](references/stack-configuration.md) | NX, ESM/CJS, tsconfig, paths | Configuring the build workspace |
| [`references/package-documentation.md`](references/package-documentation.md) | Canonical package README + modular `docs/` | Documenting or creating packages |
| [`references/verification-commands.md`](references/verification-commands.md) | All detection/verification commands | Auditing or maturity assessment |
| [`references/skill-history-and-tools.md`](references/skill-history-and-tools.md) | History, MCP tools, knowledge reference, original reference guide (verbatim) | Provenance or tooling questions |
| `scripts/lint_boundaries.py` | Boundary linter (see Scripts) | Validating boundaries |

## The 10 Core Modular Principles

These override general NestJS defaults when they conflict. Weights are used in
Phase 7 (maturity assessment).

| # | Principle | Meaning | Weight |
|---|---|---|---:|
| 1 | Boundaries | Clear interfaces between modules, minimal coupling | 1.0 |
| 2 | Composability | Modules can be recombined dynamically | 0.8 |
| 3 | Independence | Each module is self-contained with its own domain | 1.0 |
| 4 | Scalability | Per-module optimization without system-wide changes | 0.6 |
| 5 | Explicit Communication | Contracts between modules, never implicit | 1.0 |
| 6 | Replaceability | Any module can be substituted without system impact | 0.8 |
| 7 | Logical Deployment Separation | Even in a monolith, maintain separation | 0.7 |
| 8 | **State Isolation** ⚠️ | Strict data boundaries — no shared database tables | 1.5 |
| 9 | Observability | Module-level monitoring and tracing | 0.9 |
| 10 | Resilience | Failures in one module don't cascade | 0.9 |

> **Principle 8 (State Isolation) is always P0 when violated** — the single
> most critical rule. No shared tables, no cross-module foreign keys into
> another context's tables, no reading another module's tables directly.
> See [`references/state-isolation.md`](references/state-isolation.md).

## Behavioral Guidelines

- **Think before coding.** State your assumptions about domain boundaries
  explicitly. If multiple bounded-context interpretations exist, present them —
  don't pick silently. If a simpler module structure exists, say so. If the
  domain is unclear, stop and ask — don't guess.
- **Simplicity first.** Minimum viable architecture: no CQRS unless the domain
  has distinct read/write patterns, no Event Sourcing unless audit trail is a
  real requirement, no abstractions for single-use code. If 3 modules suffice,
  don't create 8.
- **Surgical changes.** In an existing monolith, don't "improve" adjacent
  modules that aren't part of the task. Match existing style. Mention
  unrelated issues — don't fix them silently.
- **Goal-driven execution.** Every architectural decision gets verifiable
  success criteria: "add a module" → "module has isolated state, clear public
  contract, passing tests"; "fix communication" → "events flow correctly, no
  direct cross-module imports".

## Workflow — 7 Phases

```
Phase 1: Discovery    → Domain, bounded contexts, context map, glossaries
Phase 2: Design       → Module map, public contracts, communication, data
Phase 3: Implementation → Build per module (DDD + Clean Architecture)
Phase 4: Validation   → State isolation, boundaries, tests, build graph
Phase 5: Create       → Scaffold a new domain module (or submodule)
Phase 6: Evaluate     → Submodule vs new module (split vs keep)
Phase 7: Assess       → Maturity against the 10 principles
```

### Phase 1: Discovery

1. Identify the business domain and problem.
2. Map bounded contexts (distinct business capabilities) — each one becomes a
   module; dependent capabilities inside it become submodules.
3. Draw the context map and name each relationship (ACL, customer–supplier,
   published language, conformist, open-host, shared kernel) — see
   [`references/context-map.md`](references/context-map.md).
4. Start a glossary (ubiquitous language) per context. The same word meaning
   different things in two contexts is a boundary signal, not a naming bug.
5. Define aggregates and entities per context; clarify scaling requirements
   and external integrations.

**Stack questions to ask** (never assume): `@nestjs/platform-node` (NodeAdapter, default) vs legacy Fastify/Express, Drizzle vs
Prisma vs TypeORM, tRPC vs REST+Swagger, NX vs Turborepo, Biome vs ESLint,
Passport vs Better Auth, simple services vs CQRS.

### Phase 2: Design

1. Design the module structure (bounded contexts → NX libraries/modules);
   submodules live inside their parent module.
2. Define each module's public contract (facade, DTOs, events) — the only
   surface other modules may touch.
3. Plan communication: events for cross-module facts, direct calls only
   through a public contract, never into a submodule.
4. Design the data model with per-module schemas and state isolation.
5. Plan authentication: identity/accounts belong to the IAM context;
   `shared/auth` only verifies tokens and enforces guards.

**Output:** architecture document with module map, context map, communication
diagram, data model overview, and evolution path.

### Phase 3: Implementation (per module)

**Default (simple services):** Domain → Application → Infrastructure →
Presentation. **CQRS** (commands, queries, handlers) only if the domain
justifies it.

- Every module gets its own NestJS `Module` class with explicit imports/exports;
  exports are the public contract and nothing more.
- Repository interfaces live in the domain layer; implementations in
  infrastructure.
- Cross-module communication happens ONLY via events or published contracts.
- Never import another module's internal service or submodule directly.
- Use dependency injection for all services — no manual instantiation.

### Phase 4: Validation

1. State isolation — detect duplicate entity names and cross-module DB access.
   Any violation is **P0**: stop and fix before anything else.
2. Boundary check — no direct cross-module internal imports, no submodule
   imports from outside the parent, no cycles. Run the boundary linter
   (see Scripts) plus the commands in
   [`references/verification-commands.md`](references/verification-commands.md).
3. Tests — unit tests for domain, integration tests for boundaries/contracts.
4. Communication check — events flow correctly between modules.
5. Build check — the NX build graph respects module boundaries.

### Phase 5: Create a New Domain Module

Full detail: [`references/coding-standards.md`](references/coding-standards.md)
and [`references/cross-cutting-packages.md`](references/cross-cutting-packages.md).

**5.1 Requirements first — ask the user:** module name (kebab-case, e.g.
`billing`, `catalog`), flat or submodule-based structure, initial entities,
external integrations, async processing needs (queues?).

**5.2 Structure decision:**

```
Does the context contain dependent capabilities that serve only this context?
├─ YES → Submodule-based: iam/{user,auth,authz,company}, catalog/{product,stock}
└─ NO  → Flat module: billing, notifications
```

A capability that other contexts need directly, or that has its own language,
lifecycle, or scaling profile, is not a submodule — it is a new module
(Phase 6).

**5.3 README + ROADMAP standard.** Every module MUST have a README with:
title + one-line description; **Responsibility** (1–2 paragraphs);
**Structure** (folder tree); **Usage** (≥ 1 example); **Env vars**
(Zod-validated, copy-pasteable); **Dependencies**. Bounded contexts add a
submodules table, API endpoints, schemas, and the context glossary. Canonical
package documentation (README + modular `docs/`):
[`references/package-documentation.md`](references/package-documentation.md).

**5.4 Submodule grouping rule.** If a service exists only to support another
service and cannot be consumed independently, it belongs in the same
submodule — not a separate one.

| Criterion | Same submodule | Separate submodule/module |
|---|---|---|
| Used exclusively by one other service | ✅ | ❌ |
| Has its own HTTP controller (not shared) | Same, unless generic CRUD | Separate if reusable |
| Can be independently scaled or replaced | ❌ | ✅ |
| Consumed by multiple other submodules/contexts | ❌ | ✅ |
| Has an independent lifecycle / reason to change | ❌ | ✅ |

**5.5 Repository access centralization.** A service that supports a domain
service (e.g. `UserService` for `AuthenticationService`, both inside `iam`)
centralizes ALL repository access that domain service needs. The domain
service never imports a repository directly. Name the supporting service after
the domain concept (`UserService`), not its repositories
(`AccountAndProfileService`).

```typescript
@Injectable()
export class AuthenticationService {
  constructor(
    private readonly userService: UserService, // single entry point (iam/user)
    private readonly jwtService: JwtService,
  ) {}
}
```

**5.6 Components.** Generate in dependency order: config → entities →
repositories → persistence module → DataSource → services → controllers →
DTOs → main module → public exports → NX config (12 components; full list in
`coding-standards.md`). Folder patterns: flat vs submodule-based in
`architecture-patterns.md`.

**5.7 Migration isolation.** Each module owns its migrations;
`migrationsTableName` is module-prefixed; migration files live in
`persistence/migration/` per module. See `state-isolation.md`.

**5.8 Config per package with Zod.** Every package has its own `config/`
folder with Zod-validated config. NEVER hardcode env vars. NEVER use
`class-validator`. See `cross-cutting-packages.md`.

**5.9 `shared/` structure (no domain).** `shared/common/` is pure TypeScript
(exceptions, filters, types, utils — NO NestJS `@Module`). `shared/modules/`
holds the 8 canonical infrastructure modules: `persistences/` (pool + Drizzle
base), `loggers/` (pino), `http-client/` (Axios), `event/` (in-process event
bus), `config/` (Zod env config), `cache/` (Redis), `auth/` (stateless token
verification, guards, decorators, cookies — does NOT own identity, accounts,
or OAuth providers; those belong to the IAM module), `integrations/` (broker
config and cross-context integration contracts).

**5.10 Generation process.** Ask requirements (5.1) → pick structure (5.2) →
generate README + ROADMAP first (sets the contract) → folder skeleton →
components in dependency order → verification commands → initial migration →
wire into `apps/api/app.module.ts`.

**5.11 Success criteria.** `npx nx test <module>` passes; build succeeds; no
duplicate entity names across modules; controllers < 100 lines; every write
method is `@Transactional()`; module exports only its public contract;
canonical README (+ `docs/` when warranted) created; initial migration
generated and committed; boundary linter passes.

### Phase 6: Evaluate — Submodule vs New Module

**When:** a module is growing and losing cohesion, the user asks "should I
create a submodule?", or a refactor is being planned.

**First apply the central rule.** A candidate capability becomes a **new
module** (its own bounded context) when it has its own ubiquitous language,
its own lifecycle/reason to change, consumers outside the parent context, or
independent scaling/deployment/failure needs. It stays a **submodule** when it
is a dependent capability serving only its parent (e.g. `stock` serving
`catalog`). Never create a submodule that outsiders import — that is a module
pretending to be internal.

**Cohesion/coupling matrix:**

```
High cohesion within (4–5) + low coupling between (1–2)  = STRONG split
High cohesion within (4–5) + high coupling between (4–5) = KEEP TOGETHER
Low cohesion within (1–2) + any coupling                  = REFACTOR first
```

**6-criteria test:** (1) user persona, (2) access control model,
(3) execution model/protocol, (4) scaling needs, (5) independent deployment,
(6) failure isolation. **Decision:** 4+ met → STRONG split (new module) ·
2–3 met → CONSIDER · 0–1 met → KEEP (flat or submodule).

### Phase 7: Assess Modularity Maturity

**When:** the user requests an audit, after a major refactoring, or proactively.

| Score | Level | Indicators |
|---|---|---|
| 0–40 | Immature | Critical violations, shared state, can't deploy independently |
| 41–65 | Developing | Some boundaries, partial compliance, deploy with risk |
| 66–85 | Mature | Strong boundaries, good compliance, safe independent deployment |
| 86–100 | Advanced | Excellent compliance, zero critical, only optimizations |

Score each of the 10 principles (weights in the principles table; State
Isolation weighs 1.5 and any violation is **P0** regardless of total score).
Report a maturity level **per dimension** (boundaries, data isolation,
communication, `shared/` hygiene, observability/resilience) with file-level
evidence, not just one global number, and name what could not be verified
from the available information. Remediation order: (1) stop new violations —
`lint_boundaries.py` in CI first; (2) fix cycles and `shared/` imports;
(3) extract public contracts/events. No big-bang rewrite, no premature
microservices split.

## Examples

**Example 1 — IAM as one module with dependent submodules.**
`iam` is the bounded context (identity language: account, credential, role,
company membership). Inside it, `user`, `auth`, `authz`, and `company` are
submodules: `auth` depends on `user`, `authz` depends on `user`/`company`,
and none of them is importable from outside. Other modules see only the IAM
public contract (e.g. `IamFacade`, `UserRegistered` event, published DTOs).
Token verification for guards lives in `shared/auth` (technical, no domain);
accounts and OAuth providers live in `iam`.

**Example 2 — Catalog with product and stock.**
`catalog` owns the product language. `product` (catalog entries, pricing
presentation) and `stock` (availability, reservations) are submodules serving
only catalog. `billing` must not import `catalog/stock` to check availability;
it calls the catalog public contract or reacts to a `StockReserved` published
event. If warehousing later gains its own language, consumers, and lifecycle,
Phase 6 promotes `stock` to its own `inventory` module.

**Example 3 — Boundary violation and fix.**

```typescript
// ❌ billing imports catalog's internal submodule and table
import { StockService } from '@catalog/stock/stock.service';
// ✅ billing uses catalog's public contract / published event
import { CatalogFacade } from '@catalog'; // public contract only
```

**Example 4 — Shared with no domain.** A `Money` type with currency rounding
rules used by `billing` and `catalog` is domain, not infrastructure: it does
not go in `shared/`. Either each context models money in its own language, or
the contexts explicitly agree a small shared kernel (see
[`references/context-map.md`](references/context-map.md)) recorded in an ADR.
A pino logger wrapper, by contrast, is technical and belongs in
`shared/modules/loggers/`.

## Error handling

| Situation | Response |
|---|---|
| State isolation violation (shared table, cross-module DB read, duplicate entity) | **P0.** Stop feature work, report the exact tables/files, propose the owning context and a migration path. Never paper over it with a view or a shared entity. |
| Boundary linter reports an internal/submodule import or a cycle | Do not silence or whitelist it. Reroute through the public contract, an event, or an ACL; if the need is legitimate and recurring, run Phase 6 — the capability may be a module. |
| Circular dependency between modules | Break it in one direction: publish an event/contract from the owner, invert the dependency, or merge the contexts if they share one language. Never use `forwardRef` to hide an architectural cycle. |
| Domain boundary is unclear or contested | Stop and ask. Present the competing context interpretations with their glossaries; record the decision with `create-adr`. |
| Duplicate entity name across modules | Prefix with the module name (`BillingPlan`, not `Plan`) and check whether two contexts are modeling the same concept — if so, redraw the context map. |
| Auth logic appearing in `shared/auth` beyond token verification | Move identity, accounts, and providers into the IAM module; `shared/auth` keeps guards/decorators only. |
| Migration conflict between modules | Each module migrates only its own prefixed tables; never edit another module's migration. Sequence cross-context changes as expand → migrate data via contract/event → contract. |
| Verification command or test fails after scaffolding | Fix the generated code, not the check. Re-run until green; report any check you could not run and why. |
| User asks for CQRS/Event Sourcing without a domain need | Push back with the simplicity rule; offer simple services first and name the trigger that would justify upgrading. |

Never skip error handling in generated code: use domain-specific exceptions,
validate all inputs with Zod, and let failures stay inside the module
(Principle 10) instead of cascading.

## Constraints

**MUST DO:** dependency injection for ALL services · validate ALL inputs via
Zod schemas · repository interfaces in the domain layer, implementations in
infrastructure · prefix entities with the module name · events for
cross-module communication · document the public contract via module exports ·
unit tests for services/handlers · env config via Zod only · document APIs
(Swagger for REST, router types for tRPC).

**MUST NOT DO:** ❌ share database tables across modules · ❌ import internal
services or submodules from another module · ❌ create circular dependencies ·
❌ put domain concepts in `shared/` · ❌ use `any` (TypeScript strict mode) ·
❌ use Node.js EventEmitter for production inter-module communication ·
❌ use generic entity names (`User`, `Plan`, `Item`) without module prefix ·
❌ hardcode configuration · ❌ skip error handling · ❌ export internals that
should stay private · ❌ access shared mutable state across modules ·
❌ force CQRS on modules that don't need it · ❌ use `class-validator` (use
Zod) · ❌ use winston (use pino) · ❌ override `ConfigService.get()` (add
`validate()` helpers).

**Stack defaults** (ask before assuming; present tradeoffs): `@nestjs/platform-node` (`NodeAdapter`),
Prisma/TypeORM/Drizzle, tRPC or REST+Swagger, NX monorepo, Biome, Jest +
Supertest, Passport/JWT or Better Auth, pino, Zod 3, simple services before
CQRS. Original table preserved verbatim in
[`references/skill-history-and-tools.md`](references/skill-history-and-tools.md).

## Scripts

Validate boundaries (internal/submodule imports, cycles, shared-domain leaks)
with the boundary linter before declaring Phase 4 or Phase 5 done:

```bash
python scripts/lint_boundaries.py [ROOT]
```

On Windows, if `python` is not on PATH, use the Python launcher:

```powershell
py -3 scripts/lint_boundaries.py [ROOT]
```

`ROOT` is the project root (or its `src/` or `modules/` directory) and
defaults to the current directory; add `--json` for machine-readable output.
Exit 0 = clean, 1 = boundary violations, 2 = usage/I/O error. Treat a
non-zero exit as a boundary violation to fix (see Error Handling), not as
noise to suppress. Deeper detection commands live in
[`references/verification-commands.md`](references/verification-commands.md).

## Handoffs

Hand off by name instead of duplicating another skill's job:

| Hand off to | When |
|---|---|
| `spec-driven` | Requirements/specification must be settled before designing or scaffolding a module; implementation follows the spec, this skill governs the architecture. |
| `create-adr` | A boundary decision is contested or hard to reverse (new module vs submodule, shared kernel, ACL vs conformist, CQRS adoption) — record it as an ADR. |
| `agent-workspace-manager` | Workspace/monorepo layout, agent files, or repository organization around the modules needs setting up or reorganizing. |
| `living-docs` | Module READMEs, `docs/`, context map, and glossaries must be created or kept current as the architecture evolves. |
| `qa-auditor-core` | Final audit of the implementation: test coverage, boundary compliance evidence, and quality gates before delivery. |
| `sql-expert` | Schema design, complex queries, indexes, or migration performance inside a module's own tables. |

## References

Deep-dive content lives in [`references/`](references/) — load only what the
current phase needs (see File Map). Start with
[`references/context-map.md`](references/context-map.md) for context
relationships and glossaries, and
[`references/state-isolation.md`](references/state-isolation.md) for the P0
rule. Provenance, MCP tools, and the original reference guide:
[`references/skill-history-and-tools.md`](references/skill-history-and-tools.md).
