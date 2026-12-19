# Skill History and Tools — Preserved Verbatim

> Preserved verbatim from the source `nestjs-modular-monolith/SKILL.md`
> (530 lines, version 3.2.0 frontmatter) when the skill was slimmed to
> version 3.4.0. Nothing below was rewritten, translated, or summarised;
> it is kept here so no information is lost. Load this file only when
> you need the skill's history, its MCP tool notes, its knowledge
> reference, or the original reference guide.

## Version Notes (verbatim from source header)

> **v3.3 (2026-09-18)**: Added mandatory Canonical Package README & Modular `docs/` requirement (Rule 4 in `coding-standards.md`) to provide complete architectural, API integration, and implementation guidance for AI agents and human engineers.
> **v3.2 (2026-09-18)**: Added § 7 in `architecture-patterns.md` (Pragmatic Bounded Context Aggregation — Martin Fowler dilemma resolution) and refined Pattern 2 in `coding-standards.md` (@Global() package persistence module, dedicated subdomain Nest modules, and co-located sub-second tests).
> **v3.1 (2026-09-02)**: Split into **rules** (this file) + **references/** (deep-dive).

---

## Reference Guide

| Topic | Skill | Load When |
|---|---|---|
| Architecture overview | (this skill) | Starting from scratch, designing new module |
| State isolation rules | [`references/state-isolation.md`](references/state-isolation.md) | Running audits, fixing duplicate entities |
| Modular principles 1-10 | (this skill) | Reviewing code against principles |
| Coding patterns | [`references/coding-standards.md`](references/coding-standards.md) | Reviewing service/controller/repo implementations |
| Resilience & observability | (this skill § Phase 7) | Adding circuit breakers, logging, tracing |
| Third-party integration | (this skill § 5.6) | Configuring external API clients |
| Implementation checklist | [`references/verification-commands.md`](references/verification-commands.md) | Running maturity assessment |
| **NX monorepo** | `.github/skills/nx-monorepo/SKILL.md` | Scaffolding projects, generators, run tasks, migration from Yarn Workspaces |
| **Workspaces (Yarn)** | `.github/skills/workspaces/SKILL.md` | Bootstrapping Yarn Workspaces Berry 4.x, link local packages |
| **NestJS best practices** | `.github/skills/nestjs-expert/SKILL.md` | Fastify adapter, DI, error handling, security, performance |
| **NestJS pragmas** | `.github/skills/nest-platform-pragmas/SKILL.md` | Build NestJS in monorepo, ESM/CJS, decorators cross-package |
| **NestJS Swagger** | `.github/skills/nestjs-swagger-complete/SKILL.md` | 100% Swagger/OpenAPI in controllers and DTOs |
| **NestJS tests** | `.github/skills/nestjs-create-tests/SKILL.md` | Unit, integration, e2e tests in NestJS + ORM packages |
| **Docker platform** | `.github/skills/docker-platform/SKILL.md` | Docker Compose, Dockerfile, Postgres init scripts |
| **SQL expert** | `.github/skills/sql-expert/SKILL.md` | Complex queries, indexes, schema, migrations |

---

## Stack Recommendations

| Component | Recommendation | Why |
|---|---|---|
| HTTP Adapter | **Fastify** | 2-3x faster than Express, better TS, plugin architecture |
| ORM | **Prisma** (recommended) or **TypeORM** or **Drizzle** | Type-safe queries vs mature ecosystem vs lightweight SQL |
| API Layer | **tRPC** or **REST + Swagger** | tRPC for full-stack TS; REST for public APIs |
| Monorepo | **NX** | Task orchestration, affected commands, module boundaries |
| Linting | **Biome** | 35x faster than Prettier, single tool for format+lint |
| Testing | **Jest** (unit) + **Supertest** (E2E) | NestJS native support |
| Auth | **Passport/JWT** or **Better Auth** | Standard flows vs modern plugin-based |
| Logger | **Pino** (NOT winston) | 3-5x faster, native Fastify support |
| Validation | **Zod 3** | Source-of-truth for runtime + Swagger |
| Complexity | **Simple services** (default) | CQRS only when domain justifies it |

> Always ask the user before assuming. Present alternatives with tradeoffs.

---

## MCP Tools

- **context7**: Query latest docs for NestJS, Prisma, Better Auth, NX, and other stack components. Always prefer fresh docs over built-in knowledge.
- **sequential-thinking**: Use for complex architectural analysis, multi-step design decisions, and tradeoff evaluation.
- **mcp__graphify__query_graph**: If connected to a graphify MCP server, query the codebase graph for module boundaries, dependencies, and coupling metrics.
- **explore subagent**: Use for broad codebase mapping when assessing a full repository.

---

## Knowledge Reference

NestJS, Fastify, Express, TypeScript, NX, Prisma, TypeORM, Drizzle, Zod, tRPC, DDD, Clean
Architecture, CQRS, Event Sourcing, Bounded Contexts, Domain Events, Passport, JWT,
Better Auth, Pino, Slack-webhook, class-validator (legacy), Swagger/OpenAPI, Jest, Supertest,
Biome, Kafka, SQS, Redis, RabbitMQ, NX generators, nx-tagged-project,
madge (cycle detection)

---

## Histórico deste skill

- **v1 (orig)**: Single skill focused on architecture role + workflow (15.9KB)
- **v1 (create)**: Standalone `create-domain-module` skill (38.4KB)
- **v1 (evaluate)**: Standalone `evaluate-domain-module` skill (13.3KB)
- **v1 (assess)**: Standalone `modularity-maturity-assessor` skill (14.5KB)
- **v2 (2026-08-29)**: Consolidated all 4 into a single `nestjs-modular-monolith`
  SKILL.md (~70KB). Adds 7-phase workflow, cross-references between phases,
  shared TL;DR, and unified constraints/Knowledge Reference.
- **v3 (2026-09-02)**: Added § 5.7.2 (Config Per Package with Zod) and
  § 5.7.3 (Standard Cross-Cutting Packages — auth, loggers, cache, event,
  http-client, database, common, config). Migrated from winston → pino
  (3-5x faster). Expanded § 5.10 with 8 new verification commands (7-14).
  Updated Recommended Module Structure with the new `shared/` layout.
- **v3.1 (2026-09-02)**: Split into **rules** (SKILL.md ~400 lines) + **references/**
  (deep-dive content). Lean SKILL.md loads on demand; references load only
  when needed. File Map added at top for navigation.

Backups of the 3 absorbed skills are in
`D:\Files\downloads\skills\.backup-modular-<date>\`.
