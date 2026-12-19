> **Precedence — read first:** the canonical tree in `SKILL.md` wins on any
> conflict with this preserved reference. Map old paths: `app/{route}/components`
> and `app/<route>/_components` -> `layouts/<route>/components/` (canonical);
> `src/services/<domain>` -> `communication/<module>/`; `src/infra/fetch` ->
> `services/fetch/`; `src/infra/reactQuery` and `@/infra/reactQuery/provider` ->
> `services/query-client.ts` + `components/providers/`; a single
> `config/back.routes.ts` -> `config/routes/<backend>.routes.ts` +
> `config/backends.ts`; the front registry covers ALL UI routes including
> public ones (no `href` literals); promotion goes to `components/shared/`
> (domain-free) or `components/domain/<domain>/` (domain component);
> queryKeys in `lib/constants` -> the hook file's `xxxKeys` factory;
> components importing services is forbidden — components consume hooks only.

# Next.js Architecture Guidelines (Generic & Monorepo)

> Transversal architectural skill for Next.js 16 applications in a monorepo workspace.
> Covers **app organization**, **layout/loading/error boundaries**, **global providers**,
> **multi-tenant context**, **layered environment variables**, **monorepo configuration (turbopack, transpile)**, and
> **build scripts**. UI composition belongs in `react` and
> server-only modules belong in `nextjs-bff`.

---

## 3-Skill Architecture Map

| Skill | Focus | When to use |
|---|---|---|
| **`frontend-architecture`** (this skill, Next variant) | App structure, providers, layout, env layers, monorepo setup, build, **rendering strategy** | "where does this file live?", "how do I configure the app in this monorepo?", "Server or Client Component?", "how to add a new app to workspace?" |
| `react` | UI, hooks, TanStack Query, composition (client-first) | "how to build this component?", "how to consume BFF endpoint?", "how to manage local state?" |
| `nextjs-bff` | Route Handlers, controllers/services, infra, server actions | "how to expose an endpoint?", "how to query server database?", "how to implement server action?" |

All three complement each other with zero overlap.

---

## Rendering Strategy (Summary)

> **Prioritize Client Components by default. Use Server Components / SSR only when a route strictly requires SEO.**

Detailed breakdown in [`rendering-strategy.md`](rendering-strategy.md).

| Application Type | Default | Exception (SEO Required) |
|---|---|---|
| Customer Store / E-commerce | Client | `(public)/store/[slug]`, `(public)/products/[id]` → Server |
| Public Landing / Marketing | Server | Interactive widgets / forms → Client |
| Admin / Backoffice PWA | **Client always** | None (SEO disabled) |

---

## Estrutura canônica de um app Next.js

```
apps/{app-a,app-b}/
├── src/
│   ├── app/                      ← App Router (file-system routing)
│   │   ├── (public)/             ← Route group: rotas públicas
│   │   ├── (authenticated)/      ← Route group: rotas autenticadas
│   │   ├── (platform)/           ← Route group: admin da plataforma
│   │   ├── api/                  ← Route Handlers (BFF) — skill nextjs-bff
│   │   ├── layout.tsx            ← Root layout (server) + Providers (client)
│   │   ├── loading.tsx           ← Suspense boundary padrão
│   │   ├── error.tsx             ← Error boundary padrão
│   │   ├── not-found.tsx
│   │   └── globals.css
│   ├── components/               ← Componentes reutilizáveis (shadcn/ui)
│   │   ├── providers/            ← Providers globais (Query, GlobalDialog, Theme)
│   │   └── ui/                   ← shadcn/ui (button, dialog, ...)
│   ├── hooks/                    ← Custom hooks (client)
│   ├── lib/                      ← Utilitários client-safe (format, utils, validators)
│   ├── config/                   ← Registries client-side (routesBack, appRoutes)
│   ├── services/                 ← fetch services client-side
│   ├── types/                    ← Tipos/Zod schemas client-side
│   ├── store/                    ← Zustand stores
│   ├── infra/                    ← Adapters client-side (reactQuery provider, etc.)
│   └── server/                   ← ⬅ TUDO server-only — skill nextjs-bff
│       ├── modules/
│       ├── infra/
│       └── common/
├── public/
├── components.json               ← shadcn config
├── next.config.ts
├── tsconfig.json
├── postcss.config.mjs
├── eslint.config.mjs
├── tailwind.config.ts
├── package.json                  ← packageManager: yarn@4.x
└── .yarnrc.yml                   ← nodeLinker: node-modules
```

A regra:

| Pasta | Conteúdo | Quem consome |
|---|---|---|
| `app/` | File-system routing + layouts/loading/error | Next.js |
| `components/{ui,providers}/` | shadcn + providers globais | Client Components |
| `hooks/`, `lib/`, `services/`, `store/`, `types/` | Lógica client-safe | Client + Server Components |
| `config/` | Registries (routesBack, appRoutes) | Client (services + UI) |
| `infra/` | Adapters client (reactQuery, fetchClient) | Client + Server Components |
| `server/**` | Tudo server-only | Apenas server (Route/Server Components/Actions) |

> ⚠️ **Regra de ouro:** nada em `src/server/**` pode entrar no bundle do
> client. Importações de `src/server/**` em Client Components/hooks quebram
> em build/SSR.

---

## Route groups — `(public)` / `(authenticated)` / `(platform)`

Use **route groups** (parênteses no nome da pasta) para separar áreas sem
mudar a URL:

```text
src/app/
├── (public)/                  → /, /login, /signup
│   ├── layout.tsx             → marketing shell
│   ├── components/            → co-localizados do grupo (public)
│   └── login/
│       ├── page.tsx
│       └── components/        → co-localizados da rota /login
├── (authenticated)/           → /dashboard, /orders, /settings
│   ├── layout.tsx             → app shell autenticado (sidebar, topbar)
│   ├── components/            → co-localizados do grupo (authenticated)
│   ├── dashboard/
│   │   ├── page.tsx
│   │   └── components/        → co-localizados da rota /dashboard
│   └── orders/
│       └── [id]/
│           ├── page.tsx
│           └── components/    → co-localizados da rota /orders/[id]
└── (platform)/                → /platform/* (admin-only)
    ├── layout.tsx             → platform shell + guard
    ├── components/            → co-localizados do grupo (platform)
    └── tenants/
        ├── page.tsx
        └── components/        → co-localizados da rota /tenants
```

- ✅ Cada grupo tem **layout próprio** com guards/redirects.
- ✅ Componentes da rota moram em `layouts/<route>/components/` (canônico; ver banner de precedência).
- ✅ Shell do grupo mora com o layout do grupo (ex.: app-shell do shell autenticado).
- ✅ `appRoutes` (em `src/config/front.routes.ts`) referencia **todas** as rotas de UI, públicas incluídas — sem literal de `href` (ver banner).
- ❌ **Nunca** misture `()` com escopo errado (ex.: página autenticada em
   `(public)`).
- ❌ **Nunca** promova componente de rota para `src/components/` antes que
   ele seja usado por **pelo menos 2 rotas fora do grupo**.

> **Convenção completa**: ver [`route-registry.md`](route-registry.md)
> para o padrão de **`front.routes.ts` como single source of truth** —
> shape de `AppRouteDefinition`, helpers (`routeRequiresAuth`,
> `routeRequiresPermission`, `getRouteDefinition`), consumers (`<NavMain>`,
> `<Breadcrumb>`, `<TeamSwitcher>`, guards), relação com `back.routes.ts`,
> e anti-patterns (hardcode de href).

---

## Root layout + Providers globais

```tsx
// src/app/layout.tsx (Server Component)
import type { Metadata } from "next";
import { Providers } from "@/components/providers";

export const metadata: Metadata = { title: "...", description: "..." };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
```

```tsx
// src/components/providers/index.tsx ('use client')
export function Providers({ children }: { children: React.ReactNode }) {
  return (
    <ProviderQuery>
      <GlobalDialog />
      <Toaster />
      {children}
    </ProviderQuery>
  );
}
```

Ordem típica:

1. `ProviderQuery` (TanStack Query) — sempre o mais externo
2. `GlobalDialog` (Zustand store + Base UI/Dialog)
3. `Toaster` (sonner)
4. `children`

---

## Env vars em camadas

| Camada | Onde mora | Onde é parseada | Quem acessa |
|---|---|---|---|
| **Build-time** (`NEXT_PUBLIC_*`) | `process.env.NEXT_PUBLIC_*` no client | inline no bundle | Client + Server |
| **Server-only** (env vars normais) | `process.env.*` | `src/server/config/env.ts` (Zod) | Apenas server (`src/server/**`) |
| **External providers** | `externalRoutes` registry | `src/server/config/external.routes.ts` | Apenas server |

Regra:

- Variável que **precisa** ir pro client → prefixo `NEXT_PUBLIC_`.
- Variável **secreta** (DB URL, API key) → server-only, validada por Zod no
  boot (`getServerEnv()`, `getMailEnv()`, etc.) e lançada via
  `ConfigurationException` se inválida.

---

## Monorepo — configuração Next.js

Em monorepo, Next.js precisa de ajuda pra achar dependências e raiz:

```ts
// next.config.ts
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  typedRoutes: true,
  transpilePackages: [], // pacotes locais que precisam ser transpilados
  experimental: {
    turbopack: {
      // Resolve o aviso "Next.js ignored package-lock.json above workspace root"
      root: process.cwd(),
    },
  },
};

export default nextConfig;
```

Cada app no monorepo usa:

- `packageManager: "yarn@4.x"` (fixado)
- `.yarnrc.yml` com `nodeLinker: node-modules` (evita PnP no Next 16)
- `paths` em `tsconfig.json`: `"@/*": ["src/*"]`

---

## Scripts padrão

```json
{
  "scripts": {
    "dev": "next dev -p 3001",
    "build": "next build",
    "start": "next start -p 3001",
    "lint": "next lint",
    "typecheck": "tsc --noEmit"
  }
}
```

| Application | Port |
|---|---|
| Web Store / Front | 3001 |
| Portal app | 3002 |
| Platform / SaaS Admin | 3003 |
| Backoffice/PWA app | 3004 |

---

## Multi-tenant (TenantContext)

Toda página autenticada lê o `tenantId` de um contexto server-only
preenchido pelo middleware (skill `nextjs-bff` § middleware) e passado via
`headers()` no layout autenticado. Nenhum componente/hook lê `tenantId` de
localStorage ou URL — sempre do contexto.

---

## Quando criar arquivos em cada lugar

| Você está fazendo... | Pasta |
|---|---|
| Adicionar uma página nova | `src/app/(group)/{route}/page.tsx` |
| Adicionar um componente reutilizável | `src/components/{name}.tsx` |
| Adicionar shadcn ui | `src/components/ui/{name}.tsx` |
| Adicionar um provider global | `src/components/providers/` |
| Adicionar um custom hook | `src/hooks/` (ou co-localizado em `src/hooks/{feature}/`) |
| Adicionar um utilitário puro client-safe | `src/lib/` |
| Adicionar uma rota do BFF | `src/app/api/{feature}/route.ts` (skill nextjs-bff) |
| Adicionar controller/service | `src/server/modules/{feature}/` (skill nextjs-bff) |
| Adicionar adapter externo | `src/server/infra/external/` (skill nextjs-bff) |
| Adicionar env parser | `src/server/config/env.ts` (skill nextjs-bff) |
| Adicionar registry client | `src/config/{back,front}.routes.ts` (skill react) |

---

## Anti-patterns (PR blocker)

❌ Importar `src/server/**` em Client Component ou hook
❌ `pages/` (Pages Router) — sempre App Router
❌ Layout server sem `<Providers>` envolvendo `{children}`
❌ Misturar áreas (autenticada em `(public)`)
❌ Hardcoded `NEXT_PUBLIC_*` sem prefixo
❌ `process.env.X` em `src/components/` ou `src/hooks/` — usar Zod em
   `src/server/config/env.ts`
❌ `pages/_app.tsx` / `pages/_document.tsx`
❌ `getServerSideProps` / `getStaticProps` (App Router usa Server Components)
❌ Ignorar o aviso de `turbopack.root` em monorepo

---

## Referências

- [`project-structure.md`](project-structure.md) — layout completo do `src/` com exemplos
- [`route-groups.md`](route-groups.md) — `(public)`/`(authenticated)`/`(platform)` em detalhe
- [`route-registry.md`](route-registry.md) — `front.routes.ts` como single source of truth (AppRouteDefinition, helpers, consumers, anti-patterns)
- [`runtime-config-split.md`](runtime-config-split.md) — **separação por camada de runtime** do config (`src/config/` client vs `src/server/config/` BFF vs external providers) — visão geral
- [`monorepo-nextjs.md`](monorepo-nextjs.md) — `turbopack.root`, `transpilePackages`, ports, `.yarnrc.yml`
- [`providers-layout.md`](providers-layout.md) — Providers globais, ordem, root layout
- [`env-layers.md`](env-layers.md) — Build-time vs server-only vs external providers