# Config — env + route registries, centralized

> Consolidated from the source skills and generalized: `react`
> (`references/data-layer/http-routes.md` here, `rules/http-routes-registry.md`: `routesBack`
> in `src/config/back.routes.ts`, `apiUrl()`, no scattered `/api/...`),
> the Next.js variant (`references/nextjs/env-layers.md`: Zod env, cached getter,
> public vs server-only; `references/nextjs/route-registry.md`: `front.routes.ts`;
> `references/nextjs/runtime-config-split.md`: client `config/` vs server
> `server/config/`), `nextjs-bff` (`references/external-routes.md`: one
> registry per provider, baseUrl from env read once). Generalized here from
> one backend to **many backends**, and from Next-only env to Vite too.

## The rule

Everything configurable lives in `src/config/`. A route — front (UI) or
backend (API) — is defined **once** in its registry and referenced by
symbol everywhere else. **Changing a route is a one-file change.**
No scattered string URLs, paths, hrefs, or env reads anywhere else;
`scripts/lint_fetch.py` enforces it.

```
src/config/
├── env.ts                       # ONLY env reader, Zod-validated, cached
├── backends.ts                  # backend id -> baseUrl (from env)
├── routes/
│   ├── products-api.routes.ts   # ALL routes of this backend, one file
│   └── billing-api.routes.ts    # ALL routes of that backend, one file
├── front.routes.ts              # UI routes: href + label + permission
└── api-url.ts                   # join baseUrl + path, normalize slashes
```

## env.ts — validated once, read nowhere else

- One Zod schema declaring every client env var, parsed once, cached,
  failing loudly at boot with field errors — never re-validated per call,
  never `process.env.X` / `import.meta.env.X` outside this file.
- Public prefix only for what the browser may see: `NEXT_PUBLIC_*` (Next)
  or `VITE_*` (Vite). A secret (DB URL, API key, JWT secret) never gets
  the public prefix; server-only env lives in `src/server/config/env.ts`
  (see `nextjs-bff`) and client code never imports it.
- One base-URL var per backend. Empty = same origin (e.g. the Next BFF).

```ts
// src/config/env.ts (Next shown; Vite: import.meta.env.VITE_*)
import { z } from 'zod';

const envSchema = z.object({
  NEXT_PUBLIC_PRODUCTS_API_URL: z.string().url().or(z.literal('')).default(''),
  NEXT_PUBLIC_BILLING_API_URL: z.string().url(),
  NEXT_PUBLIC_APP_NAME: z.string().min(1).default('App'),
});

const parsed = envSchema.safeParse({
  NEXT_PUBLIC_PRODUCTS_API_URL: process.env.NEXT_PUBLIC_PRODUCTS_API_URL,
  NEXT_PUBLIC_BILLING_API_URL: process.env.NEXT_PUBLIC_BILLING_API_URL,
  NEXT_PUBLIC_APP_NAME: process.env.NEXT_PUBLIC_APP_NAME,
});
if (!parsed.success) throw new Error(`Invalid env: ${JSON.stringify(parsed.error.flatten().fieldErrors)}`);
export const env = parsed.data;
```

## backends.ts — which backends exist, where they live

```ts
// src/config/backends.ts
import { env } from './env';

export const backends = {
  productsApi: { baseUrl: env.NEXT_PUBLIC_PRODUCTS_API_URL }, // '' = same origin
  billingApi: { baseUrl: env.NEXT_PUBLIC_BILLING_API_URL },
} as const;

export type BackendId = keyof typeof backends;
```

Adding a backend = one env var + one entry here + one routes file.
Nothing else learns its URL.

## routes/<backend>.routes.ts — all routes of one backend, one file

Relative paths only (baseUrl is `backends.ts`' job), grouped by domain,
`as const`. A path with an id is a **function** with `encodeURIComponent` —
never a `:id` literal, never `'/products/' + id` concatenation at call sites.

```ts
// src/config/routes/products-api.routes.ts
export const productsRoutes = {
  products: {
    list: '/products',
    create: '/products',
    findById: (id: string) => `/products/${encodeURIComponent(id)}`,
    stock: (id: string) => `/products/${encodeURIComponent(id)}/stock`,
  },
  categories: { list: '/categories' },
} as const;

// src/config/routes/billing-api.routes.ts
export const billingRoutes = {
  invoices: {
    list: '/invoices',
    findById: (id: string) => `/invoices/${encodeURIComponent(id)}`,
  },
} as const;
```

## Consuming: service -> wrapper -> backend baseUrl

The communication service imports **its backend's** registry and passes the
backend id to the fetch wrapper; the wrapper resolves that backend's
baseUrl from `backends.ts`, joins it with `api-url.ts` (normalize slashes,
never manual `base + path`), applies the `query` option via
`URLSearchParams` (never `'?a=' + a`), validates with the module's Zod
schemas, and throws typed `ApiError`. Hooks/components never see a path.

```ts
// src/communication/products/products.service.ts
import { productsRoutes } from '@/config/routes/products-api.routes';
import { fetchClient } from '@/services/fetch';
import { productListSchema, type ProductList } from './products.schema';

export const productsService = {
  list: (query?: { page?: number }) =>
    fetchClient<ProductList>(productsRoutes.products.list, {
      backend: 'productsApi', schema: productListSchema, query,
    }),
  findById: (id: string) =>
    fetchClient(productsRoutes.products.findById(id), {
      backend: 'productsApi', schema: productSchema,
    }),
};
```

## front.routes.ts — UI routes, separate registry

Browser paths are a different domain from API paths; never mix them
(an API path is never an `href`, a UI href is never fetched). Sidebar,
breadcrumbs, guards and internal links consume this registry — no
`href="/orders"` literals scattered in components.

```ts
// src/config/front.routes.ts
export const appRoutes = {
  home: { href: '/', label: 'Home' },
  products: { href: '/products', label: 'Products' },
  orders: { href: '/orders', label: 'Orders', permission: 'orders.read' },
} as const;
```

The Vite route entry mounts by registry href
(`{ path: appRoutes.products.href, element: <ProductsLayout/> }`); in Next
the `app/<route>/` folder name must match the registry href.

## Changing a route = one place

- Backend renames `/invoices` -> `/billing/invoices`: edit
  `config/routes/billing-api.routes.ts` only. Services, hooks, components,
  tests and MSW handlers reference `billingRoutes.invoices.*` and do not
  change. Backend moves host: edit its env var only.
- UI route `/orders` -> `/pedidos`: edit `config/front.routes.ts` only
  (plus the Next folder name / nothing in Vite, whose entry reads the
  registry). Links, sidebar, breadcrumbs and guards follow automatically.
- If a rename needs a second edit anywhere, a literal leaked — fix the
  leak, and let `lint_fetch.py` catch the next one.

## Anti-patterns (lint-enforced)

- `fetchClient('/products')`, `'/api/products/' + id`, template path
  literals outside `config/routes/`.
- Absolute URL literals (`https://api...`) outside `config/`.
- `href="/orders"` / `to="/orders"` literals outside `config/front.routes.ts`.
- `process.env.*` / `import.meta.env.*` reads outside `config/env.ts`
  (server: `server/config/`).
- Query strings by concatenation; `:id` literal in a final path.
- Importing a routes registry in a component/hook (services only for API
  routes; UI components consume `front.routes.ts`, never API routes).
