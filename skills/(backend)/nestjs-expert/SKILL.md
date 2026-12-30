---
name: nestjs-expert
description: NestJS backend expert (default @nestjs/platform-node / NodeAdapter) — DI, request lifecycle, errors, validation, security, performance, microservices, build/runtime ESM-CJS pragmas, integration/E2E testing, and complete Swagger/OpenAPI documentation. Use when the user asks "como faço X no NestJS", "NestJS best practices", "NestJS review", "build quebrou ERR_MODULE_NOT_FOUND", "criar testes backend", "completar o Swagger", or implements/reviews any NestJS feature, DTO, controller, or test. Do NOT use for modular monolith / bounded context architecture design (use nestjs-modular-monolith), PostgreSQL schema/query/migration design (use sql-expert), feature specification before code (use spec-driven), final audit (use qa-auditor-core), or frontend/Next.js work.
metadata:
  author: Felipe Miiller
  version: '1.1.0'
---

# NestJS Expert

One skill, four merged playbooks. This file is the decision index: pick the
lane, load only that reference group, apply the cross-cutting rules.
**Adapter: `@nestjs/platform-node` (`NodeAdapter` / `NestNodeApplication`) is
the default.** Built directly on Node.js `node:http`, it is the fastest of
Nest's three built-in platforms and exposes Express-style request/response
helpers so standard middleware (`helmet`, `cors`, `compression`,
`cookie-parser`) works seamlessly (`NestFactory.create<NestNodeApplication>(AppModule, new NodeAdapter())`).
Both `@nestjs/platform-express` and `@nestjs/platform-fastify` are **legacy
only** (existing projects; never introduce Express or Fastify in new code).

**Versions: newest first, verified, never assumed.** Latest stable checked
2026-12-19: **NestJS 12.7.3** (12.x line since 2026-08-27; 11.x security
fixes only; Node 20.19+ or 22.12+). Before any version-sensitive advice,
read the installed versions from the project's `package.json`/lockfile
(`@nestjs/core`, `@nestjs/common`, platform adapter, `@nestjs/swagger`,
`zod`, `drizzle-orm`) and, when currency matters, check the registry/docs
online — the number above ages. New projects start on latest 12.x;
upgrades use `nest upgrade` and the official migration guide.

| Lane | Trigger | Load |
|---|---|---|
| Expert | feature, review, DI, lifecycle, errors, security, performance | `references/expert/` (one file per topic) |
| Pragmas | build/runtime broke: ESM/CJS, nest-cli, tsconfig, workspaces | `references/pragmas/pragmas.md` + its references |
| Tests | create/review backend tests | `references/tests/create-tests.md`, `example.md` |
| Swagger | document API, DTOs, OpenAPI YAML | `references/swagger/swagger-complete.md` + audit script |

## Cross-cutting rules (always, every lane)

1. **Testing philosophy wins:** integration and E2E tests against a real
   PostgreSQL validate the whole flow first; few unit tests, pure logic
   only. Never "unit test every service" with mocked repositories — a unit
   test can validate a hypothesis the real flow does not use. This
   overrides `references/expert/testing.md` where they conflict.
2. **Drizzle + PostgreSQL is the default.** Prisma/TypeORM/MikroORM content
   in `references/expert/database.md` is legacy/existing-codebase only;
   never introduce it in new code.
3. **Zod-only validation in controllers** (`references/pragmas/zod-only-validation.md`):
   validate every `@Body()`, `@Query()`, and `@Param()` in controllers using
   Zod (`nestjs-zod`: global `ZodValidationPipe` + `createZodDto()` / `@Z()`).
   **Never** introduce `class-validator`, `class-transformer`, or Nest's
   `ValidationPipe` in new code (legacy existing codebases only; this
   overrides `references/expert/validation-and-dtos.md` where they conflict).
   Keep Swagger/OpenAPI complete (`cleanupOpenApiDoc` / `@ApiProperty` where
   needed).
4. **Never invent versions or config.** Check the project's `package.json`,
   `nest-cli.json`, and `tsconfig` before prescribing; pragmas postmortems
   exist because assumed defaults broke real builds.
5. **Boundaries are not decided here.** Module/submodule design, bounded
   contexts, and context maps belong to `nestjs-modular-monolith`.
6. **RBAC permission decorator parity:** Every `@Permission(...)` key used
   on a controller must exist in the role-to-permission map, verified by an
   automated contract test so non-admin roles are never silently locked out
   with `403`.
7. **Static routes before parameterized routes + `ParseUUIDPipe`:** Declare
   static routes (e.g., `GET /resource`) before parameterized routes
   (`GET /resource/:id`) so static segments are never captured as `:id`, and
   validate UUID params with `ParseUUIDPipe` (returning `400` instead of
   leaking DB `22P02`).

## Handoffs (by name)

- Architecture, module boundaries, maturity → `nestjs-modular-monolith`
  (decide there first; afterwards offer to implement inside the decided
  boundary with this skill)
- Schema, indexes, migrations, slow queries → `sql-expert`
- Specify/design/tasks before implementing a feature → `spec-driven`
- Independent final audit / test specialist coupling → `qa-auditor-core`
  (the tests lane already speaks its 5-section specialist contract)

## Lane: Expert

Load exactly one reference per topic; do not load the whole folder.

- DI/providers, module wiring → `references/expert/di-and-providers.md`
- Guards/interceptors/pipes/filters order → `references/expert/request-lifecycle.md`
- Exception filters, error shape → `references/expert/errors.md`
- DTOs, pipes, controller validation (Zod-only) → `references/pragmas/zod-only-validation.md`
  (`references/expert/validation-and-dtos.md` for DTO separation concepts; its `class-validator` snippets are legacy only)
- Auth, helmet, CORS, rate limit → `references/expert/security.md`
- Caching, serialization, performance → `references/expert/performance.md`
  (`references/expert/fastify-plugins.md` is legacy-Fastify only)
- API shape, versioning, pagination → `references/expert/api-design.md`
  (Swagger completeness itself: Swagger lane below)
- Database access patterns → `references/expert/database.md` (Drizzle-first
  per rule 2; depth → `sql-expert`)
- Microservices/transports → `references/expert/microservices.md`
- OOP patterns in Nest → `references/expert/oop-patterns.md`
- Docker/CI/deploy → `references/expert/devops.md`
- Testing questions → Tests lane, not `references/expert/testing.md`
  (kept for legacy unit-test patterns, subordinated to rule 1)
- Architecture questions → `nestjs-modular-monolith`
  (`references/expert/architecture.md` is intentionally a pointer)

Procedure: identify lane/topic → read that reference → apply its
Incorrect/Correct rules → generate the change → verify (build + relevant
integration test) before declaring done. Original expert index preserved in
`references/expert/expert-index-original.md`.

## Lane: Pragmas (build/runtime)

Symptoms: `Cannot find module`, `does not provide an export named`,
`exports is not defined`, `ERR_MODULE_NOT_FOUND`, tsc emitting `.ts`,
decorators broken cross-package, manual `node_modules` symlinks.

- Full playbook: `references/pragmas/pragmas.md` — fixed stack, critical
  config (`package.json`, `nest-cli.json` single + monorepo, tsconfig
  `module: nodenext`, build tsconfig), bootstrap `main.ts`, and the
  postmortem traps (ESM/CJS mix, cross-package decorators, rootDir,
  `@nestjs/swagger` static assets on legacy Fastify, `ValidationPipe` needs
  class-validator, entryFile without extension, drizzle-kit partial-index
  and config-path traps, flat-layout import depth).
- Bootstrap detail: `references/pragmas/fastify-bootstrap.md` — **legacy
  Fastify**; for `@nestjs/platform-node` (`NodeAdapter` /
  `NestNodeApplication`), standard Express-style middleware (`helmet`,
  `cors`, `compression`, `cookie-parser`) works seamlessly alongside
  `SwaggerModule` setup and health endpoint.
- Monorepo decision: `references/pragmas/when-to-monorepo.md` — but module
  boundaries inside it are `nestjs-modular-monolith` territory.
- Validation: `references/pragmas/zod-only-validation.md`.

Rule: diagnose from the actual config files and error text; fix the
smallest config surface; never paper over with symlinks or `skipLibCheck`
hacks the postmortems already burned.

## Lane: Tests (integration/E2E first)

Canonical playbook: `references/tests/create-tests.md`; worked example:
`references/tests/example.md`.

- Real PostgreSQL test database (name/port from `.env.test`), Drizzle
  migrations applied, atomic cleanup (truncate), `maxWorkers: 1` unless
  per-worker databases/testcontainers isolate specs.
- Bootstrap E2E with `@nestjs/platform-node` (`NodeAdapter`, matching prod) and the same `ZodValidationPipe` /
  ExceptionFilter / Guards / Interceptors as production `main.ts` — a test
  app that differs from prod validates a fiction.
- No mocks of repositories, query builders, or the database. Factories with
  realistic data; UUIDv7 mandatory where the schema uses it.
- Cover the flow end to end: HTTP in → guards/validation → service →
  Drizzle → real constraints → response/error shape. Outbox/messaging:
  reprocess the same event (idempotency, zero duplicated effects) and
  corrupted payload → `DEAD` after retries.
- Unit tests only for pure logic with no I/O (calculations, parsers,
  state machines). If a service needs five mocks to test, the test belongs
  at integration level instead.
- Specialist contract for `qa-auditor-core` is in the playbook; keep it.

## Lane: Swagger (OpenAPI 100%)

Playbook: `references/swagger/swagger-complete.md`. Swagger is the API's
source of truth for frontend/AI client generation — completeness is the
feature.

- `main.ts`: DocumentBuilder title/description/version/server, auth scheme.
- Every controller: tags, operation summary, responses per status code.
- Every DTO field: `@ApiProperty`/`@ApiPropertyOptional` with realistic
  `description` + `example` (never `"string"`/`"number"`/`"uuid"`),
  `format`/`enum` where applicable, bounds (`maxLength`, `minimum`, …).
  Boolean and JWT fields are exempt from format/bounds.
- Zod schemas and Swagger DTOs must not drift: one source, generated or
  checked.
- Audit deterministically before declaring done (see Scripts). Generic
  examples are a failure, not a warning.

## Scripts

`<skill-dir>` is the directory containing this `SKILL.md`.

```bash
python3 <skill-dir>/scripts/audit_dtos.py [path] [--strict] [--json]
# Windows: py -3 <skill-dir>\scripts\audit_dtos.py [path] [--strict]
```

Audits `*.dto.ts` under `path` (default `packages`): per `@ApiProperty`
checks description, example (generic examples flagged), format/enum/type,
and bounds, with boolean/JWT/plain-string/plain-number exemptions;
PartialType-only update DTOs are skipped. Exit 0 = ok (or findings without
`--strict`), 1 = strict findings (missing description/example or generic
example), 2 = usage/path error. Ported from the original
`audit-dtos.sh`; behavior preserved, cross-platform.

## Examples

- "ERR_MODULE_NOT_FOUND after adding a shared package" → Pragmas lane:
  check workspace `exports`, tsconfig paths, ESM/CJS mix in
  `references/pragmas/pragmas.md`; fix config, no symlinks.
- "Test the checkout endpoint" → Tests lane: E2E on `@nestjs/platform-node` (`NodeAdapter`) +
  real test Postgres, factory data, assert DB state and response; no
  repository mocks.
- "Completar o Swagger dos DTOs de usuário" → Swagger lane: decorate every
  field, run `audit_dtos.py --strict`, fix generic examples.
- "Should billing be its own module or part of catalog?" → not this skill:
  hand off to `nestjs-modular-monolith`.

## Error handling

- Reference conflicts with cross-cutting rules → rules win (testing,
  Drizzle); note the conflict instead of silently following the reference.
- Project stack differs (legacy Express/Fastify, Prisma, class-validator-only) → adapt to
  the existing stack, flag the divergence, do not migrate unasked.
- Build error not in the postmortems → read the real config + full error,
  reproduce with a clean build, fix smallest surface; add the trap to the
  pragmas reference if it cost real time.
- Audit script finds nothing (no DTOs under path) → say so and check the
  path; an empty audit is not a pass.
- Architecture/schema/spec/audit question → hand off by name (above)
  instead of improvising outside this skill's lanes.
