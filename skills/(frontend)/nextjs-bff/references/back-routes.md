# Back Routes — centralized registry, one file per backend

> Canonical model lives in `frontend-architecture` (`references/config.md`
> there): `src/config/` holds env, `backends.ts` (backend id -> baseUrl)
> and `routes/<backend>.routes.ts` — **all routes of one backend in one
> file**, relative paths, grouped by domain, `as const`, id paths as
> functions with `encodeURIComponent`. This reference is the BFF side of
> that contract: the BFF is one of the backends (usually same-origin,
> baseUrl `''`), and external providers are the server-side mirror.
> The old single-file model (`src/config/back.routes.ts`, one `routesBack`
> object, one `NEXT_PUBLIC_API_URL`) is **superseded** — do not recreate it;
> it assumed exactly one backend.

## The two registries (never cross)

| | Client -> backend | BFF -> external provider |
|---|---|---|
| Where | `src/config/routes/<backend>.routes.ts` (+ `backends.ts`) | `src/server/config/external.routes.ts` |
| Defines | Paths the backend/BFF exposes | Paths of external APIs the BFF calls |
| Consumed by | `communication/<module>` services via fetch wrapper | Adapters in `src/server/infra/external/` |
| Base URL | `backends.ts` from public env, `''` = same origin | Server env per provider, read once |
| Auth | Session cookie | Provider API key header |

UI paths are a third registry (`config/front.routes.ts`) — an API path is
never an `href`, a UI href is never fetched.

## BFF as a backend

```ts
// src/config/routes/bff.routes.ts — every endpoint this BFF exposes
export const bffRoutes = {
  auth: {
    signin: '/api/v1/auth/signin', // POST
    me: '/api/v1/auth/me',         // GET
    signout: '/api/v1/auth/signout', // POST
  },
  tenants: { listMy: '/api/v1/me/tenants' }, // GET
  clients: {
    list: '/api/v1/clients', // GET — query via wrapper `query` option
    findById: (id: string) => `/api/v1/clients/${encodeURIComponent(id)}`, // GET
  },
} as const;
```

Conventions (PR blocker):

- Fixed path = string literal; path with ids = function, every id through
  `encodeURIComponent` (an id with `/` or `?` breaks routing / opens path
  traversal). Never a `:id` literal, never concatenation at call sites.
- HTTP verb in the trailing comment, not in the field name
  (`listMy`, not `getMyTenants`).
- No query string in the registry — query goes through the fetch
  wrapper's `query` option (`URLSearchParams`), never `'?a=' + a`.
- `as const` always: literal types + readonly, no `any`.
- Adding another backend (standalone Nest, billing API...) = one env var
  + one `backends.ts` entry + one `routes/<backend>.routes.ts` file.
  Nothing else learns its URL.

## Two-sided sequence (endpoint = both sides)

1. Registry entry in `config/routes/bff.routes.ts` (verb comment, encode).
2. Route Handler thin in `src/app/api/**/route.ts` — it does **not** import
   the registry to know its own path; the folder is the path.
3. Controller: session/tenant/permission check + Zod input.
4. Service: domain rules, tenant-scoped queries.
5. Client side: `communication/<module>` service consumes the registry
   symbol + backend id through the fetch wrapper, Zod schema validates
   the response; hook wraps it in React Query.
6. MSW handler in tests references the same registry symbol.

Renaming a route = edit the registry file (plus the `app/api/` folder name
in Next). Services, hooks, components and tests reference the symbol and
do not change.

## Anti-patterns

- Scattered `'/api/...'` literals or full URLs outside `src/config/`
  (lint-enforced, see `frontend-architecture`).
- One mega-registry mixing several backends, or BFF paths mixed with
  external provider paths.
- Registry importing `front.routes.ts` or vice versa — orthogonal.
- Hardcoded id in a path (`/api/clients/acme-corp`) instead of a function.
