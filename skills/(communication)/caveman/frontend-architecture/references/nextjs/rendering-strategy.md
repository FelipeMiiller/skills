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

# Rendering strategy — quando priorizar client-side

## Regra de ouro

> **Priorizar Client Components (`'use client'`) por padrão.**
> Usar Server Components / SSR **apenas quando a rota precisa de SEO**
> (indexação em mecanismos de busca, Open Graph, JSON-LD, meta tags dinâmicas).

Server Components continuam sendo o **default de renderização** do App Router, mas
a decisão sobre **o que cada rota renderiza** deve seguir esta tabela:

| Route / Application Type | Renders as | Rationale |
|---|---|---|
| `(public)` Landing & Catalog | **Server Component** (with hydration) | SEO + dynamic meta tags (products, stores, locations) |
| `(public)` Marketing Pages | **Server Component** | Strong SEO ranking |
| `(authenticated)` Dashboard / App | **Client Component** | Logged-in area, zero SEO need, high interactive performance |
| `(authenticated)` Backoffice / PWA | **Client Component** | Touch-friendly, offline capabilities, zero SEO requirement |
| `(platform)` Admin Console | **Client Component** | Authenticated admin views, zero SEO requirement |
| `app/api/**` | **Route Handler** (server-only) | Handled by BFF layer |
| `app/error.tsx` / `loading.tsx` / `not-found.tsx` | **Client Component** (requires React hooks) | Standard Next.js 16 pattern |

## When to use Server Components (even without SEO)

Use Server Components in specific islands when:

- **Large initial dataset** that would block first client render (e.g. initial server fetch of 1000+ items).
- **Direct access to server secrets / DB** — server environment only.
- **JS bundle size reduction** for content-heavy read-only pages.

Example: `app/(public)/store/[slug]/page.tsx` fetches initial store catalog on the Server Component, then passes items to Client Components for interactive filtering and shopping cart.

## When to avoid Server Components

- Authenticated views with **heavy mutable state** (POS register, complex wizard forms).
- Routes depending on **interactive UI libraries / stores** (TanStack Query, Zustand, Dialog controls).
- **Offline-first PWAs** — Server Components fail when offline.
- Dashboards with **frequent client-side polling / real-time updates**.

## Rendering Strategy Defaults by Application Type

| Application Type | Default Rendering | SEO Exception |
|---|---|---|
| **E-commerce / Storefront** | Client Component | `(public)/stores/[slug]`, `(public)/products/[id]` require SEO → Server Component |
| **Public catalog/portal** | Client Component | `(public)/search`, `(public)/items/[id]` require SEO → Server Component |
| **Branded Portal** | Client Component | `(public)/[slug]` (White-label landing) requires SEO → Server Component |
| **Backoffice PWA / Admin** | **Client Component Always** | No routes require SEO |

## Convenção no código

Quando um arquivo é Client Component:

```tsx
"use client";

import { useState } from "react";
// ...
```

Quando é Server Component (padrão do App Router):

```tsx
// sem "use client"

import { fetchProducts } from "@/server/modules/catalog/catalog.service";

export default async function Page() {
  const products = await fetchProducts();
  return <ProductList products={products} />;
}
```

> ⚠️ **Server Components não podem ter `'use client'`.**
> A regra é: ou é Client (com a diretiva) ou é Server (sem a diretiva).
> Misturar os dois = hierarquia. Server pode renderizar Client passando props,
> Client **não pode** importar Server direto (só via BFF).

## Impacto nas skills vizinhas

- **Skill `react`**: incentiva `'use client'` por padrão em **componentes interativos** (hooks, estado, eventos).
- **Skill `nextjs-bff`**: Route Handlers continuam server-only — quando a rota é toda Client Component, o backend fica num serviço separado.
- **Skill `nextjs-seo`**: só é aplicada em apps onde (public) precisa de SEO — ou seja, **NÃO** num app backoffice/PWA autenticado.

## Anti-patterns (PR blocker)

❌ Adicionar `'use client'` em layout raiz (`app/layout.tsx`) — quebra metadata/SEO
❌ Server Component fazendo fetch direto de API externa (vaza secret no bundle) — use BFF ou skill `nextjs-bff`
❌ Misturar `'use client'` com `async function` no mesmo arquivo — não funciona
❌ Marcar tudo como Client só por hábito — componentes estáticos (ícones, badges) ficam Server
❌ Tratar `(authenticated)/*` como se precisasse SEO — desperdício de bundle JS

## Resumo

| Pergunta | Resposta |
|---|---|
| Rota precisa de SEO? | **Sim** → Server Component (ou híbrido com Server pra shell + Client pra interativo) |
| Rota precisa de offline? | **Sim** → Client Component puro |
| Rota tem mutação pesada + interatividade? | **Sim** → Client Component puro |
| Rota autenticada sem SEO? | **Sim** → Client Component puro |
| Em dúvida? | **Client Component** (padrão da plataforma para apps autenticados) |