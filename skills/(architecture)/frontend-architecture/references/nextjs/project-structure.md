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

# Project Structure — Next.js apps

Layout canônico de um app Next.js 16 em monorepo. Aplicado em `apps/<app>/`.

## Árvore completa

```text
apps/{name}/
├── src/
│   ├── app/
│   │   ├── (public)/
│   │   │   ├── layout.tsx           ← shell público (sem sidebar)
│   │   │   ├── components/          ← co-localizados do grupo (public)
│   │   │   ├── page.tsx             ← /
│   │   │   └── login/
│   │   │       ├── page.tsx         ← /login
│   │   │       └── components/      ← co-localizados da rota /login
│   │   ├── (authenticated)/
│   │   │   ├── layout.tsx           ← shell autenticado (sidebar, topbar, tenant guard)
│   │   │   ├── components/          ← co-localizados do grupo (authenticated)
│   │   │   ├── dashboard/
│   │   │   │   ├── page.tsx
│   │   │   │   └── components/      ← co-localizados da rota /dashboard
│   │   │   └── orders/
│   │   │       ├── page.tsx
│   │   │       └── [id]/
│   │   │           ├── page.tsx
│   │   │           └── components/  ← co-localizados da rota /orders/[id]
│   │   ├── (platform)/
│   │   │   ├── layout.tsx           ← shell plataforma + role guard
│   │   │   ├── components/          ← co-localizados do grupo (platform)
│   │   │   └── tenants/
│   │   │       ├── page.tsx
│   │   │       └── components/      ← co-localizados da rota /tenants
│   │   ├── api/                     ← Route Handlers (skill nextjs-bff)
│   │   │   └── v1/{feature}/route.ts
│   │   ├── layout.tsx               ← Root layout (Server) + <Providers>
│   │   ├── loading.tsx              ← Suspense boundary global
│   │   ├── error.tsx                ← Error boundary global
│   │   ├── not-found.tsx
│   │   ├── favicon.ico
│   │   └── globals.css
│   ├── components/                  ← Componentes **reutilizáveis** (shadcn/ui + providers globais)
│   │   ├── providers/               ← Providers globais (Query, Dialog, Toaster, Theme)
│   │   └── ui/                      ← shadcn/ui (button, dialog, ...)
│   ├── hooks/                       ← Custom hooks globais (useGlobalDialog, useSession, ...)
│   ├── lib/                         ← Utilitários client-safe (cn, format, validators)
│   ├── config/                      ← Registries client (routesBack, appRoutes)
│   ├── services/                    ← fetch services + Zod schemas
│   ├── types/                       ← Types/Zod client-side
│   ├── store/                       ← Zustand stores
│   ├── infra/                       ← Adapters client (reactQuery provider, fetchClient)
│   └── server/                      ← Tudo server-only (skill nextjs-bff)
│       ├── modules/                 ← {feature}/{feature}.controller.ts + service.ts + schema.ts
│       ├── infra/                   ← db/ auth/ mail/ external/ storage/
│       └── common/                  ← exceptions/ http-status/ logger/ http/ config/ types/
├── public/                          ← assets estáticos
├── components.json                  ← shadcn config
├── next.config.ts
├── tsconfig.json
├── postcss.config.mjs
├── eslint.config.mjs
├── tailwind.config.ts
├── package.json
└── .yarnrc.yml
```

## Onde mora cada coisa

| Pasta | Conteúdo | Visibilidade |
|---|---|---|
| `src/app/(group)/{route}/components/` | Componentes **específicos** da rota (ex.: `orders-table.tsx`, `kpi-card.tsx`) | Local à rota — não exportados para fora |
| `src/app/(group)/components/` | Componentes **compartilhados pelo grupo** (ex.: `(authenticated)/components/app-shell.tsx`) | Local ao grupo |
| `src/components/` | Componentes **reutilizáveis globais** (shadcn/ui, providers, dialogs, DataTable) | Global |
| `src/hooks/` | Custom hooks globais | Global |
| `src/lib/` | Utilitários puros (cn, format, validators) | Global |

> A regra é **do mais específico pro mais global**:
> `app/(group)/{route}/components/` → `app/(group)/components/` →
> `components/`. Nunca o contrário.

## Regra de ouro

| Pasta | Quem pode importar | Quem NÃO pode importar |
|---|---|---|
| `app/` | tudo (Server + Client) | — |
| `app/(group)/{route}/components/` | rota local + suas rotas filhas | rotas irmãs, grupos vizinhos, `components/` |
| `app/(group)/components/` | rotas do grupo | outros grupos, `components/` |
| `components/`, `hooks/`, `lib/`, `services/`, `store/`, `types/`, `config/`, `infra/` | tudo | `src/server/**` (NUNCA importar server-only) |
| `server/**` | apenas `app/api/**`, Server Components, Server Actions, middleware | Client Components, hooks, `components/` |

## Anti-patterns

❌ Importar `@/server/...` em `components/`, `hooks/`, `lib/`
❌ Colocar regra de negócio em `app/{route}/page.tsx` — usar
   `src/server/modules/{feature}/`
❌ Componentes de feature em `src/components/{feature}/` — co-localizar em
   `src/app/(group)/{route}/components/`. Cada rota tem seu próprio
   `components/` local; cada grupo tem um `components/` compartilhado.
❌ Promover componente de rota para `components/` antes que ele seja usado
   por **pelo menos 2 rotas fora do grupo**.
❌ `pages/` — sempre App Router