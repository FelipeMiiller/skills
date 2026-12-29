---
name: frontend-architecture
description: Frontend organization architecture — folder ownership, routes vs layouts, data layers (native fetch + Zod domain services, React Query hooks, pure business), state tiers, centralized config (env, per-backend + front route registries), shells/providers/dialogs, one Vite + Next.js organization, Next variant. Use when a component calls a service directly or duplicates a queryKey, code must move out of routes/ or app/, a Next monorepo needs turbopack/transpilePackages, or the app is multi-tenant, PWA/backoffice, needs loading/error boundaries, a Server-or-Client decision, parallel/intercepting routes, a [locale] i18n segment, or deciding where server code lives; also "where should this component live", "should this be a hook or a service", "como organizo o front". Do NOT use for React library/performance rules (use react), server-only BFF modules (use nextjs-bff), SEO metadata (use nextjs-seo), backend boundaries (use nestjs-modular-monolith), or E2E tests (use qa-frontend-playwright).
metadata:
  author: Felipe Miiller
  version: '1.0.0'
---

# Frontend Architecture

This skill is **organization**: how a frontend is structured.
Library rules (how React itself must work, performance) live in `react`;
this skill decides where things live and how data flows between layers.

## The data flow (central rule)

```
Component -> Hook (React Query) -> Communication service -> fetch wrapper -> API
                                        |                         ^
                                   Zod schemas (in/out)    config/ (env + route
                                                           registries per backend)
Zustand: client state / app context only — never server data.
```

### Canonical folder tree

```
src/
├── config/                        # CENTRALIZED config — single source of truth
│   ├── env.ts                     # ONLY place reading process.env/import.meta.env,
│   │                              # Zod-validated, cached, fails at boot
│   ├── backends.ts                # backend registry: id -> baseUrl (from env)
│   ├── routes/
│   │   ├── products-api.routes.ts # ALL routes of that backend, one file each
│   │   └── billing-api.routes.ts  # grouped by domain, as const, id = function
│   ├── front.routes.ts            # UI route registry (href/label/permission)
│   └── api-url.ts                 # join baseUrl + path, normalize slashes
├── services/                      # infrastructure only, no domain
│   ├── query-client.ts            # React Query config (defaults, retry, stale)
│   └── fetch/                     # the single fetch wrapper
│       ├── fetch-client.ts        # ONLY file allowed raw fetch()
│       ├── api-error.ts           # typed ApiError
│       └── index.ts               # public entrypoint
├── communication/                 # one folder per module/domain
│   ├── products/
│   │   ├── products.schema.ts     # Zod schemas: params, body, response
│   │   ├── products.service.ts    # requests via fetch wrapper + schemas
│   │   └── index.ts
│   └── settings/
│       ├── settings.schema.ts
│       ├── settings.service.ts
│       └── index.ts
├── hooks/                         # React Query hooks, consume communication
│   ├── use-products.ts            # useQuery/useMutation over products.service
│   └── use-settings.ts
├── layouts/<route>/               # route-scoped UI
│   ├── components/                # separated components, consume hooks only
│   └── business/                  # pure rules: no fetch, no React, no JSX
├── components/
│   ├── ui/                        # shadcn primitives ONLY — reserved, untouched
│   ├── shared/                    # own reusable components, DOMAIN-FREE
│   ├── domain/<domain>/           # shared DOMAIN component, promoted on 2nd route
│   ├── providers/                 # global providers: Query, GlobalDialog,
│   │                              # Toaster, Theme (order below)
│   └── dialogs/                   # global dialog system (one host, typed open)
└── stores/                        # Zustand client state only

# Route entry — the ONLY part that differs (see unified pattern below):
app/<route>/page.tsx              # Next: THIN, only mounts layouts/<route>
src/routes.tsx                    # Vite: THIN route config, only mounts layouts/<route>
```

Next.js only — server/entry branch (placement here; content in siblings):

```
src/
├── app/
│   ├── [locale]/                  # optional i18n segment wrapping the route
│   │                              # groups; locale in URL, never in storage
│   ├── (public)/ (authenticated)/ (platform)/   # route groups / shells
│   ├── api/<feature>/route.ts     # Route Handlers THIN: parse, delegate to
│   │                              # src/server modules (content: nextjs-bff)
│   ├── sitemap.ts / robots.ts     # placement at app root (or under
│   │                              # [locale]/); content: nextjs-seo
│   └── <segment>/                 # loading.tsx / error.tsx / not-found.tsx
│                                  # are siblings of page.tsx per segment
├── middleware.ts                  # auth/tenant guard (same level as app/;
│                                  # repo root when there is no src/)
└── server/                        # server-only, never imported by client
    ├── modules/  infra/  common/  config/   # placement pointer only —
                                             # structure/content: nextjs-bff
```

Parallel routes (`@slot/`) and intercepting routes (`(.)`, `(..)`) live
under the `app/` segment they augment and stay thin like any entry: the
slot/intercepted page only mounts a `layouts/<route>/` component (e.g. a
dialog over the list route); the component itself never lives in `app/`.
Providers mount once in the root layout, in this order: **Query provider
outermost > GlobalDialog > Toaster** (Theme alongside, inside Query);
`components/providers/` composes them, `services/query-client.ts` owns the
QueryClient config, and the global dialog host lives in
`components/dialogs/` — routes open it through its typed API/store, never
by mounting a second host.

### Unified Vite + Next pattern (same organization, both)

`layouts/<route>/{components,business}` is **identical** in React Vite and
Next.js, as are `config/`, `services/`, `communication/`, `hooks/`, `components/shared`
vs `components/ui` (shadcn), and `stores/`. Only the route entry differs,
because the routers differ: Next routes by folder, Vite routes by config.

```
Next.js                              React Vite
───────────────────────────────      ───────────────────────────────
src/app/products/page.tsx            src/routes.tsx  (route config)
  └─ thin: mounts layout               └─ thin: mounts layout
src/layouts/products/                src/layouts/products/
  ├─ components/ProductTable.tsx       ├─ components/ProductTable.tsx
  └─ business/price-rules.ts           └─ business/price-rules.ts
src/hooks/use-products.ts            src/hooks/use-products.ts
src/communication/products/          src/communication/products/
src/config/{env,backends,routes/}    src/config/{env,backends,routes/}
src/services/fetch/                  src/services/fetch/
src/components/{ui,shared}/          src/components/{ui,shared}/
```

Migration mapping (moving a screen between Vite and Next touches only the
entry; everything else moves as-is):

| Concern | Next.js | React Vite |
|---|---|---|
| Route entry | `app/<route>/page.tsx` thin, mounts layout | `src/routes.tsx` (or `router.tsx`) thin config, mounts layout |
| Route components | `layouts/<route>/components/` | `layouts/<route>/components/` (same) |
| Business rules | `layouts/<route>/business/` | `layouts/<route>/business/` (same) |
| Data | `hooks/` -> `communication/<module>/` -> `services/fetch/` | same |
| Config | `config/` env + backends + `routes/<backend>.routes.ts` + `front.routes.ts` | same (only env prefix differs: `NEXT_PUBLIC_*` vs `VITE_*`) |
| Reusable UI | `components/shared/` (domain-free), `components/domain/<domain>/` (domain), `components/providers/` + `components/dialogs/`; `components/ui/` shadcn only | same |

Next also allows private folders (`app/<route>/_components/`) colocated with
the route. That is a valid Next alternative, but **not canonical here**:
`layouts/<route>/` is canonical precisely so Vite and Next screens are
organized the same way and move between them without restructuring. If a
project already uses `_components`, the same rules apply inside it
(separated components, business outside JSX, hook-only data); migrate to
`layouts/` when parity with a Vite app matters. Gate: `scripts/lint_fetch.py`
flags a fat route entry in either stack (Next `page.tsx`, Vite routes config).

1. **`services/` = infrastructure.** React Query configuration and the
   fetch wrapper live here; no domain logic, no module schemas.
2. **Native fetch only, one wrapper.** No axios, no HTTP library. The
   wrapper (`src/services/fetch/`) owns raw `fetch()`, base URL, auth
   headers, error shape (`ApiError`), and Zod validation mechanics. It is
   the only place allowed to call `fetch()`.
3. **`communication/<module>/` = domain requests.** Each module (products,
   settings, auth...) has its Zod schemas and its service requests. The
   service calls the fetch wrapper with schemas; it knows no React, no
   hooks, no components.
4. **`hooks/` = React Query layer.** Hooks consume communication services
   and own server cache: queryKeys, invalidation after writes (never
   `refetch` to refresh), stale policy. Hooks never call the fetch wrapper
   directly. **QueryKeys are a factory in the hook file** — `xxxKeys`
   (e.g. `productsKeys.all`, `productsKeys.list(filters)`,
   `productsKeys.detail(id)`) defined next to the hook that owns them,
   never in `lib/constants` and never duplicated inline in components;
   this factory is canonical over any `lib/constants` placement in the
   references. Auth-dependent queries gate with `enabled` on the
   auth/tenant context being ready, and writes invalidate by the
   `xxxKeys.all` prefix so every list/detail variant refreshes.
5. **Component consumes hook.** A component never imports a communication
   service or the fetch wrapper, never calls `fetch`, never builds a
   queryKey inline.
6. **Zustand = client state** (UI/app context shared across the app).
   Server data belongs to React Query; navigation/filters belong to the URL.
7. **Zod validates every boundary** — request params/body going out,
   response coming in. Unvalidated API data never reaches a hook.
8. **Thin page, separated components.** A page (SPA or server-rendered)
   is never the whole screen in one file: `page.tsx` only mounts
   components. Each component is its own file under
   `layouts/<route>/components/`; its business rules live outside JSX in
   `layouts/<route>/business/` (pure, no fetch, no React). The component
   wires hook + business + UI primitives; the rule itself is testable
   without rendering.
9. **`components/ui/` is reserved for shadcn.** It holds generated shadcn
   primitives and is left untouched — never put a custom/domain component
   there, never edit a primitive to carry domain logic. Own
   reusable components live in `components/shared/` (domain-free: props
   in, events out; no communication service, no business rule of one
   route). Local first: a component starts in `layouts/<route>/components/`
   and is promoted only when a second route uses it — to
   `components/shared/` if it is domain-free, or to
   `components/domain/<domain>/` if it carries a domain (a product card,
   an order status badge). A domain component consumes hooks like any
   component, never communication services or the fetch wrapper, and
   never lands in `components/ui/` or domain-free `components/shared/`.

10. **`config/` centralizes env and every route — change in one place only.**
    Env vars are read in exactly one file (`config/env.ts`), Zod-validated
    and cached, failing loudly at boot; nobody else touches `process.env` /
    `import.meta.env`. Client env is public-only (`NEXT_PUBLIC_*` in Next,
    `VITE_*` in Vite) — a secret never gets the public prefix, and
    server-only env stays in `server/config/` (see `nextjs-bff`). Each
    backend the app talks to gets **one routes file**
    (`config/routes/<backend>.routes.ts`) holding **all** its routes,
    grouped by domain, `as const`, relative paths only; a path with an id
    is a function using `encodeURIComponent`, never a `:id` literal or
    string concatenation. `config/backends.ts` maps backend id -> baseUrl
    (from validated env; empty baseUrl = same origin, e.g. the Next BFF).
    Communication services consume the registry of their backend and pass
    the backend id to the fetch wrapper, which resolves that backend's
    baseUrl and joins it via `api-url.ts` — services never hardcode a URL,
    path, or query string (query params go through the wrapper's `query`
    option / `URLSearchParams`). UI routes live in the separate
    `config/front.routes.ts` registry (href + label + permission/scope);
    sidebar, breadcrumbs, guards and internal links consume it, never an
    `href="/..."` literal, and never mix front routes with API routes.
    **Renaming a route — front or backend — is a one-file change** in its
    registry; every consumer (service, hook, link, test/MSW handler)
    references the registry symbol, so nothing else is edited. Detail and
    worked multi-backend example: `references/config.md`.

11. **Auth/tenant chain is one seam, decided here.** `middleware.ts`
    guards the route (session + tenant resolution) and forwards identity
    as request headers; the Route Handler/controller guard re-checks and
    builds the request context `{ tenantId, userId, permissions }` that
    server modules receive — tenant/user never come from the client body,
    localStorage, or a component. On the UI side, `front.routes.ts`
    entries carry the permission/scope per route, and sidebar, guards and
    links read that registry instead of re-deciding access per component.
    Guard/handler implementation detail: `nextjs-bff`.
12. **Rendering canonical: client-first.** App screens (authenticated,
    backoffice, PWA) are Client Components by default; Server Components
    are for SEO/public surfaces only (content rules: `nextjs-seo`).
    Any reference text describing the BFF as server-by-default applies to
    server code, and is superseded for app screens by this rule — do not
    server-render an app screen just because the BFF is server-only.
13. **Both sides of a feature: sequence the skills.** Organize placement
    first with this skill (tree, layers, registries, seam), then build
    the server side with `nextjs-bff`, then the client side with
    `react` inside the decided placement. Never let implementation in
    either sibling silently re-decide folder ownership.
14. **Zero fake in-memory BFF fallbacks:** Never catch API or BFF errors
    and return hardcoded in-memory seed arrays; propagate real errors
    (`ApiError`) to the hook/error boundary or render explicit empty states.
15. **Edit-form hydration round-trip (`API -> Zod schema -> Form`):** Zod
    `safeParse` silently strips undeclared fields; verify edit forms
    hydrate every persisted field (options, weights, images, descriptions)
    from the parsed API response instead of initializing empty defaults.
16. **Route registry parity:** Keep client route constants 1:1 with
    BFF/server route handlers and enforce path/method parity with an
    automated test.

Deterministic gate: `scripts/lint_fetch.py <src>` flags axios imports, raw
`fetch()` outside the wrapper, boundary violations
(component->service/wrapper, hook->wrapper, service->hook/component,
wrapper->domain), custom/domain code inside `components/ui/` (shadcn
only), domain imports in `components/shared/`, scattered config (API path
or absolute URL literals, `href="/..."` literals, and raw
`process.env`/`import.meta.env` reads outside `config/`), and fat route entries in both stacks (hooks or
fetch/service/business imports, or >60 lines, in Next `app/<route>/page.tsx`
or in the Vite route config `src/routes.tsx`/`router.tsx` — an entry only
mounts the layout). Run it before declaring structure done, and name this
gate (plus this SKILL.md tree's precedence over preserved references) in
every placement answer. Older references
using `src/infra/fetch` / `src/services/<domain>` map to
`src/services/fetch` / `src/communication/<domain>` in this tree.

## Organization rules

- **Route entry is router-owned, and thin in both stacks.** Next:
  `app/<route>/page.tsx`; Vite: `src/routes.tsx` config. Both only mount
  `layouts/<route>/`; components/hooks/business never live in the entry.
  Detail: `references/generic-architecture.md`.
- **Keep local, promote on second use.** Route-specific code stays with the
  route; promote only when a second route needs it — domain-free to
  `components/shared/`, domain-carrying to `components/domain/<domain>/`.
  Never promote into `components/ui/` — that folder is shadcn's.
- **Three layers strictly separated:** services (HTTP) -> hooks (React
  Query) -> business (pure rules, no fetch, no React).
- **Shells:** public vs authenticated layout shells; global providers in
  `components/providers/` (Query > GlobalDialog > Toaster, Theme inside
  Query) and the global dialog host in `components/dialogs/`; route
  registries instead of scattered path strings.
- **Next.js variant:** route groups (public/auth/platform), providers,
  layered env, monorepo config, client-first rendering (Server Components
  only where SEO/public requires), thin `app/api/` handlers,
  `middleware.ts`, `sitemap.ts`/`robots.ts` placement, optional
  `[locale]` segment, per-segment `loading`/`error`/`not-found`
  siblings, parallel/intercepting routes. Load
  `references/nextjs/nextjs-variant.md` plus the one reference matching
  the topic from the table below; do not load the whole folder.

| Need | Load |
|---|---|
| Generic organization, layers, shells, dialogs | `references/generic-architecture.md` |
| Env, backends, API + front route registries (canonical) | `references/config.md` |
| Domain services, schemas, service file shape | `references/data-layer/services.md` |
| HTTP route registry + fetch wrapper consumption | `references/data-layer/http-routes.md` |
| Client project structure, component homes (preserved) | `references/data-layer/project-structure.md` |
| Next.js app shape overview (start here for Next) | `references/nextjs/nextjs-variant.md` |
| Server-or-Client decision, client-first rendering | `references/nextjs/rendering-strategy.md` |
| Route groups (public/authenticated/platform), shells | `references/nextjs/route-groups.md` |
| Root layout, global providers, provider order | `references/nextjs/providers-layout.md` |
| Env layers: build-time vs server-only vs external | `references/nextjs/env-layers.md` |
| Client `config/` vs server `server/config/` split | `references/nextjs/runtime-config-split.md` |
| `front.routes.ts` registry detail, consumers, guards | `references/nextjs/route-registry.md` |
| Next in a monorepo: turbopack root, transpilePackages, ports | `references/nextjs/monorepo-nextjs.md` |
| Full Next `src/` tree example (preserved) | `references/nextjs/project-structure.md` |

## Handoffs (by name)

**Redirect protocol (mandatory, every handoff):** name the sibling skill,
do not do its job, and end by offering to help with this skill's own lane
once that decision is made (e.g. "once frontend-architecture decides the
placement, I can build the component/hook inside it").

- React composition/performance/hooks rules -> `react`
- Server-only modules, Route Handlers, server actions -> `nextjs-bff`
- Metadata, sitemap, structured data -> `nextjs-seo`
- Backend bounded contexts/submodules -> `nestjs-modular-monolith`
- Frontend E2E/integration proof -> `qa-frontend-playwright`
- Specify before building a feature -> `spec-driven`

## Examples

- "Where does the product list fetch go?" -> `communication/products/` (schemas +
  typed requests via the fetch wrapper), `hooks/use-products.ts` (React Query),
  component renders from the hook. No axios, no fetch in the component.
- "New authenticated area in Next" -> route group + shell from the Next.js
  variant reference; data still flows component -> hook -> service.
- "Dialog only orders uses + button 3 routes use" -> dialog local
  `layouts/orders/components/`, button promoted `components/shared/`
  (never `components/ui/`), routes folder stays router-owned.
- "Same products screen in Vite and Next" -> identical
  `layouts/products/{components,business}`, `hooks/`, `communication/`,
  `services/fetch/`; only entry differs: Next `app/products/page.tsx` vs
  Vite `src/routes.tsx`, both thin mounts. `_components` noted, not canonical.
- "App talks to products API + billing API; billing renames `/invoices` to
  `/billing/invoices`, and the UI route `/orders` becomes `/pedidos`" ->
  `config/env.ts` (Zod, one baseUrl var per backend), one routes file per
  backend under `config/routes/`, `config/backends.ts` id -> baseUrl,
  services consume their backend's registry and pass its id to the wrapper;
  rename = edit `billing-api.routes.ts` only for the API and
  `front.routes.ts` only for the UI (plus the Next folder / Vite entry
  mount) — no scattered string edits; `lint_fetch.py` flags path/URL/href
  literals and env reads outside `config/`.
- "Products page with table, filters and price rules" -> thin
  `app/products/page.tsx` (Next) mounts `layouts/products/components/*`;
  price rules in `layouts/products/business/`, data via
  `hooks/use-products.ts`; a reusable `DataTable` used by a second route
  goes to `components/shared/`, never `components/ui/` (shadcn only); `lint_fetch.py` flags fat page + ui domain code.

- "ProductCard now used by products and orders routes" -> promote from
  `layouts/products/components/` to `components/domain/products/` (it
  carries the products domain; hooks only, never the service); a generic
  `DataTable` would go to `components/shared/`; neither goes to
  `components/ui/` (shadcn only).
- "Next app: where do the API handler, middleware, sitemap, locale and
  loading/error files go?" -> thin `app/api/<feature>/route.ts`
  delegating to `src/server/{modules,infra,common,config}` (content:
  `nextjs-bff`), `src/middleware.ts` guard forwarding identity headers,
  `app/sitemap.ts` + `app/robots.ts` placement (content: `nextjs-seo`),
  optional `app/[locale]/` wrapping the route groups,
  `loading.tsx`/`error.tsx`/`not-found.tsx` as siblings of each
  segment's `page.tsx`; screens stay client-first, Server only for
  SEO/public.

## Error handling

- Wrapper throws typed `ApiError`; hooks surface it; components render
  error state — never swallow, never `console.log` and continue.
- Zod parse failure on a response is a contract bug: surface it loudly in
  dev, map to `ApiError` in prod; never cast unvalidated data with `as`.
- If the lint flags fetch outside the wrapper, move the call into the
  domain service; do not add allowlist exceptions per file.
