> **Legacy note (merged skill):** Felipe no longer uses the Fastify
> adapter. Default is `@nestjs/platform-node` (`NodeAdapter`); Express and Fastify are legacy only (
> Nest >= 12.3). This reference is preserved for existing Fastify projects;
> translate plugin/middleware specifics to Express equivalents in new code.


# NestJS Expert (Fastify)

General-purpose NestJS playbook **on the Fastify adapter**. Use this skill whenever
the user touches a NestJS codebase outside a strict DDD/modular-monolith architecture
exercise.

The HTTP layer is **Fastify** via `@nestjs/platform-fastify`. Examples assume
`FastifyAdapter`, Fastify hooks (`onRequest`, `preHandler`), and `@fastify/*`
plugins (`@fastify/helmet`, `@fastify/compress`, `@fastify/multipart`,
`@fastify/jwt`, `@fastify/cookie`, `@fastify/rate-limit`). Express is supported as a
fallback but never preferred.

## When NOT to use this skill

- **DDD / bounded contexts / modular monolith** → use `nestjs-modular-monolith`.
- **Frontend (Next.js, React, Vue, Angular)** → not NestJS territory.
- **Stack-agnostic API design** → no NestJS-specific patterns apply.
- **Plain Express / Fastify** without NestJS decorators → fall back to framework docs.
- **Express-only NestJS projects** (cannot migrate to Fastify) → apply patterns, but
  swap `@fastify/*` plugins for the Express equivalents and note trade-offs.

## Defer to `nestjs-modular-monolith` for

This skill explicitly does **not** cover NestJS architecture. The following concerns
are owned by the dedicated `nestjs-modular-monolith` skill — if the user asks for
these, route there instead of answering from this skill:

- Module boundaries, module-per-bounded-capability layout, "controllers stay thin"
- Bounded contexts, aggregates, domain entities layering
- CQRS / command-query separation
- Event-driven inter-module communication (beyond basic `@nestjs/event-emitter` usage)
- State isolation across modules (per-module schemas, no shared tables)
- NX monorepo structure for modular backends
- "When to extract to microservices" evolution paths
- Circular module dependency policy
- Module public API (`exports`) strategy

## Inputs to collect

When the user has not specified, ask or pick sensible defaults before writing code:

| Decision | Recommended default | Alternative |
| --- | --- | --- |
| HTTP adapter | **Fastify** (`@nestjs/platform-fastify`) | Express (only if unavoidable) |
| Auth | **`@fastify/jwt`** + `@fastify/cookie` for refresh | `@nestjs/jwt` + Passport (Express projects) |
| Rate limit | **`@fastify/rate-limit`** | `@nestjs/throttler` |
| Security headers | **`@fastify/helmet`** | `helmet` (Express) |
| Compression | **`@fastify/compress`** | `compression` (Express) |
| File uploads | **`@fastify/multipart`** | `multer` (Express) |
| ORM | **Prisma** | TypeORM, MikroORM, Drizzle |
| API style | **REST + Swagger** | GraphQL (code-first), tRPC, RPC microservice |
| Monorepo | **NX** | Turborepo, single package |
| Linter/formatter | **Biome** | ESLint + Prettier |
| Validation | **class-validator + class-transformer** | Zod (with `nestjs-zod`) |
| Config | **`@nestjs/config` + Joi/Zod schema** | dotenv alone |

## Procedure

### Step 1 — Identify the task and load the right reference

Map the user's request to one or more files in `references/`:

| Task | Reference |
| --- | --- |
| DI tokens, providers, `forFeature`, bootstrap, lifecycle hooks | `references/di-and-providers.md` |
| `@fastify/*` plugins, Fastify hooks, schema-based serialization | `references/fastify-plugins.md` |
| SOLID, design patterns, code smells in NestJS context | `references/oop-patterns.md` |
| Middleware / guards / interceptors / pipes / filters | `references/request-lifecycle.md` |
| Exception filters, error contracts across transports | `references/errors.md` |
| DTOs, class-validator, transformation, sanitization | `references/validation-and-dtos.md` |
| Unit / integration / E2E tests, mocks | `references/testing.md` |
| Prisma / TypeORM / MikroORM access patterns | `references/database.md` |
| JWT, Passport, sessions, rate-limit, helmet, CORS | `references/security.md` |
| REST, GraphQL, tRPC, versioning, pagination, Swagger | `references/api-design.md` |
| Hybrid app, transports (TCP/Redis/NATS/Kafka), queues | `references/microservices.md` |
| Caching, async optimization, Fastify vs Express | `references/performance.md` |
| Healthcheck, graceful shutdown, logging, config, Docker | `references/devops.md` |

### Step 2 — Apply cross-cutting rules (always)

These rules apply regardless of the task. Verify before generating code:

1. **DI for everything.** No `new SomeService()` outside the root bootstrap (`main.ts`). Providers come from the module's `providers` array.
2. **Validate at the boundary.** Every external input (HTTP body/query/params, RPC payload, GraphQL args, queue message body) passes through a `ValidationPipe` (or equivalent).
3. **Errors cross transports uniformly.** Throw a domain exception → one or more filters translate it to the right transport format. Never `try/catch` at the controller just to map to `HttpException`.
4. **No `any`.** Use `unknown` + narrowing, or the exact DTO/entity type. Enable `strict: true` in `tsconfig.json`.
5. **Async all the way.** Controllers and services return `Promise<T>`; never block the event loop with sync I/O.
6. **Configuration via env, validated at boot.** `ConfigModule` + Joi/Zod schema fails fast on missing/invalid config.
7. **Observability is part of the design.** Logger + interceptor for request context (method, path, latency, request ID).
8. **Tests are not optional.** At least one unit test per service/handler; integration test for module boundaries; E2E for HTTP entry points when business-critical.
9. **No implicit singletons.** Modules that need different configs per consumer should use `forFeature` / dynamic modules; never share mutable state via static fields.
10. **Module boundary strategy → defer to `nestjs-modular-monolith`.** This skill handles DI mechanics; the focused skill handles architecture.

### Step 3 — Generate the change

Produce files in NestJS idiomatic order:

1. **Entity / schema / model** (database shape).
2. **Repository** (or DB client wrapper) — interface in domain, implementation in infrastructure.
3. **DTOs** (request and response) with `class-validator` decorators and Swagger `@ApiProperty`.
4. **Service** (business logic) — depends on repository interface, not concrete DB.
5. **Controller** (HTTP/RPC/GraphQL surface) — depends on service, validates DTOs.
6. **Module** — wires imports/controllers/providers/exports.
7. **Tests** — unit (service) + integration (controller via `@nestjs/testing`).
8. **Feature flag / config keys** if needed.

Always include an explicit `@Module({...})` even when empty — never implicit.

### Step 4 — Verify before declaring done

- [ ] `tsc --noEmit` clean
- [ ] `npm run build` (or `nest build`) succeeds
- [ ] `npm test` passes; coverage on the new service is ≥ 80%
- [ ] No `any` in new code; `strictNullChecks` respected
- [ ] DTOs validated at every entry point
- [ ] Errors caught at service / domain boundary, not at transport layer
- [ ] Logging includes request ID + method + path + latency
- [ ] No new hardcoded secrets or env values; `ConfigService` used

## Output contract

When generating NestJS code, deliver:

- A **module file** (`*.module.ts`) with explicit `imports`, `controllers`, `providers`, `exports`.
- A **controller** that delegates to a service and validates inputs.
- A **service** that owns the business logic, depends on interfaces, returns `Promise<T>`.
- **DTOs** with `class-validator` + `class-transformer` + Swagger decorators when API is public.
- **Tests** in `*.spec.ts` (co-located) or `__tests__/` (separate).
- A short note about which `references/` files informed the choices.

When reviewing existing NestJS code, deliver:

- A list of issues with file:line references.
- Each issue tagged with severity: **CRITICAL** (runtime error / security) / **HIGH** (reliability / maintainability) / **MEDIUM** (consistency) / **LOW** (style).
- Concrete fix proposals following the patterns in `references/`.

## Failure handling

- Reference doesn't cover the topic → fall back to https://docs.nestjs.com (always prefer latest).
- Task requires DDD / modular monolith architecture → route to `nestjs-modular-monolith`.
- User's project uses non-default stack (Express + TypeORM + REST) → follow the user's choice, mention trade-offs only if they hurt.
- User asks about an unrelated framework (Hapi, Koa, Adonis) → don't apply; explain that the skill is NestJS-specific.
- Conflict between this skill and an installed `nestjs-modular-monolith` skill → defer to `nestjs-modular-monolith` for architecture decisions.

## Examples

### Input
"Cria um módulo de autenticação NestJS com JWT."

### Output
1. `auth/auth.module.ts` — imports `JwtModule`, `PassportModule`, `UsersModule`; providers `AuthService`, `JwtStrategy`; controllers `AuthController`.
2. `auth/auth.controller.ts` — `POST /auth/login`, `POST /auth/register`, `POST /auth/refresh`.
3. `auth/auth.service.ts` — `validateUser`, `login`, `refreshTokens`.
4. `auth/dto/login.dto.ts`, `register.dto.ts`, `token-response.dto.ts` — with `class-validator` + Swagger.
5. `auth/strategies/jwt.strategy.ts` — extends `PassportStrategy(Strategy)`.
6. `auth/guards/jwt-auth.guard.ts` and `roles.guard.ts` — extend `AuthGuard`.
7. `auth/__tests__/auth.service.spec.ts` — unit tests with mocked users repo.
8. `auth/__tests__/auth.controller.spec.ts` — integration via `@nestjs/testing`.
9. Short note: "Followed `references/security.md` (JWT + Passport + refresh tokens) and `references/di-and-providers.md` (DI tokens, providers)."
