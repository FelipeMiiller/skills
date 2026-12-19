---
name: nextjs-bff
description: Backend-for-Frontend on Next.js App Router — server-only modules under src/server/{modules,infra,common}, Route Handler to Controller to Service layers, Drizzle data access, auth/session (Passport/OAuth), middleware guards (tenant guard, rate limit), server actions with revalidate, mail adapters, external API adapters behind a route registry. Use when the user asks "criar endpoint no Next", "BFF", "route handler", "server action", "módulo server-only", "rate limit", "login OAuth/Passport", "enviar e-mail no server", "tenant guard", "revalidatePath/Tag", or builds/reviews Next.js server-side code. Do NOT use for UI/hooks/client state (use react), frontend folder organization (use frontend-architecture), a standalone NestJS backend or bounded-context design (use nestjs-expert / nestjs-modular-monolith), SEO (use nextjs-seo), or PostgreSQL schema depth (use sql-expert).
metadata:
  author: Felipe Miiller
  version: '1.0.0'
---

# Next.js BFF (server-only)

Everything that must not run in the browser lives in
`src/server/{modules,infra,common}`. This skill is the server side of a
Next.js app; UI/hooks/state belong to `react`, organization to
`frontend-architecture`.

## Rules

1. **Layered flow:** Route Handler (thin) -> Controller (parse/validate,
   auth context) -> Service (domain rules) -> infra adapters (DB, mail,
   external APIs). Handlers never query the DB directly.
2. **Server-only boundary is real:** `server-only` imports, no server code
   reachable from client components, secrets never in `NEXT_PUBLIC_*`.
3. **Zod validates every input** (params, body, env). Env parsed once in
   `common/config`; missing env fails at boot, not at request time.
4. **External APIs behind adapters + registry:** one adapter per provider
   in `infra/external/`, paths in the external route registry, native
   `fetch` server-side with timeout; provider shapes never leak to modules.
5. **Drizzle + PostgreSQL default** for BFF persistence; schema depth,
   indexes, migrations -> `sql-expert`.
6. **Errors are typed:** never `throw new Error(...)` in BFF code — always
   `Exception` + HTTP status constants; handler maps to the API error
   envelope the frontend wrapper expects. (Boot-time env parse failure is
   the one exception: fail fast before serving.)
7. **Guards in middleware, context in controller:** rate limit + auth/
   tenant guard run in middleware (matcher scoped, API routes get the
   envelope, never HTML redirect); controller re-checks session/tenant/
   permission and passes `{ tenantId, userId, permissions }` to services —
   tenant isolation also enforced in the query WHERE, never controller-only.
8. **Mutations revalidate:** every server action / mutation ends with
   `revalidatePath`/`revalidateTag` for affected UI, or the UI goes stale.
9. **Two-sided sequence:** build the contract both sides together —
   registry entry (`config/routes/<backend>.routes.ts`, see
   `frontend-architecture`) -> Route Handler -> controller -> service ->
   communication service + Zod schema -> hook. Endpoint without its
   registry entry and client schema is unfinished.
10. **When BFF vs Nest:** BFF serves this frontend (aggregation, session,
   shaping). A standalone domain backend with bounded contexts belongs to
   `nestjs-modular-monolith` + `nestjs-expert` — do not grow a second
   backend inside Next by accident.

## Lanes (load one reference)

| Need | Load |
|---|---|
| Canonical structure, where code lives | `references/bff-overview.md`, `project-structure.md` |
| Route Handlers / back routes registry | `references/back-routes.md`, `nextjs-app-router.md` |
| External integrations | `references/external-routes.md`, `infra-patterns.md` |
| DB / Drizzle | `references/drizzle-database.md` |
| Middleware, auth/tenant guards, rate limit | `references/middleware.md` |
| Passport/OAuth, mail (SMTP) adapters | `references/infra-patterns.md` |
| Server actions, revalidate | `references/server-actions.md` |
| Env vars | `references/environment-variables.md` |
| BFF pattern rationale | `references/bff.md` |
| Tests | `references/testing.md` (integration/E2E first; proof -> `qa-frontend-playwright`) |

## Handoffs (by name)

- UI, hooks, client state -> `react`; organization -> `frontend-architecture`
- Standalone backend / module boundaries -> `nestjs-expert`, `nestjs-modular-monolith`
- Schema/index/migration design -> `sql-expert`
- Specify before building -> `spec-driven`; final audit -> `qa-auditor-core`

## Examples

- "Endpoint listing orders for the dashboard" -> Route Handler -> orders
  controller (session + Zod query) -> orders service -> Drizzle query;
  response shaped for the frontend, envelope matches the fetch wrapper.
- "Call the payments provider" -> adapter in `infra/external/` + registry
  entry + Zod response schema; module consumes the adapter, never raw fetch.

## Error handling

- Provider timeout/5xx maps to typed `Exception` with upstream status
  logged, never leaked raw to the client.
- Auth failure in middleware returns the envelope, not an HTML redirect,
  for API routes.
