# UI Navigation — `appRoutes` registry

> Lane split: **placement/config** of `config/front.routes.ts` belongs to
> `frontend-architecture` (centralized config, one-file rename);
> **consumption** — `<Link>`, `redirect()`, sidebar, breadcrumbs, guards
> reading `href`/`label`/`permission` — is this reference's lane in
> `react`. Never decide registry placement from here.

> **Escopo:** toda navegação interna do **dashboard autenticado**. Cobre
> `<Link href>`, `<a href>` em navegação programática, e `redirect()` em
> Server Components que aponta para rotas autenticadas.

## TL;DR

```
appRoutes              →  registry único de URLs do app autenticado.
appRoutes.X.href       →  use em <Link href>, <a href> e redirect().
                          NUNCA hardcodar '/dashboard', '/operacao/...'
                          etc. em componentes, hooks ou pages.
appRoutes.X.label      →  use para tooltips, breadcrumbs e menus.
appRoutes.X.permission →  use com getRouteDefinition() para checar
                          autorização antes de permitir a navegação.
```

**Nunca:** `href="/dashboard"` em page/component · `href="/operacao/..." + id`
em link · string de URL espalhada em page.tsx.

---

## 1. Por que um registry de URLs (`appRoutes`)

Centralizar URLs em `src/config/front.routes.ts`
resolve problemas clássicos:

- **Refactor seguro**: trocar a URL de `/dashboard` para `/inicio` muda
  um único lugar. Sidebar, links contextuais, redirects, middleware e
  testes apontam para o mesmo símbolo.
- **Type safety**: `appRoutes.inteligencia.indicadores.href` é checado
  em tempo de compilação; typos viram erro de TypeScript.
- **Permissões declarativas**: cada rota tem `permission`, `scope` e
  `visibility`. Middleware de proteção de rota consome a mesma fonte.
- **Tooltips e breadcrumbs**: `label` é a fonte canônica do texto
  exibido ao usuário; nada de string duplicada em 5 lugares.

---

## 2. Estrutura de `appRoutes`

```typescript
// src/config/front.routes.ts
export const appRoutes = {
  dashboard: {
    href: '/dashboard',
    label: 'Visão geral operacional',
    module: 'dashboard',
    permission: 'dashboard.read',
    scope: 'tenant',
    visibility: 'authenticated',
  },
  operacao: {
    index:         { href: '/operacao', ... },
    colaboradores: { href: '/operacao/colaboradores', ... },
    clientes:      { href: '/operacao/clientes', ... },
    postos:        { href: '/operacao/postos', ... },
    escalas:       { href: '/operacao/escalas', ... },
  },
  inteligencia: {
    index:             { href: '/inteligencia', ... },
    buscaSemantica:    { href: '/inteligencia/busca-semantica', ... },
    resumoOperacional: { href: '/inteligencia/resumo-operacional', ... },
    indicadores:       { href: '/inteligencia/indicadores', ... },
    prompts:           { href: '/inteligencia/prompts', ... },
  },
  administracao: {
    index:      { href: '/administracao', ... },
    plataforma: { href: '/administracao/plataforma', ... },
    usuarios:   { href: '/administracao/usuarios', ... },
  },
} as const;
```

Cada entrada satisfaz `AppRouteDefinition`:

```typescript
interface AppRouteDefinition {
  href: string;
  label: string;
  module: RouteModule;
  permission: RoutePermission;
  scope: 'tenant' | 'platform';
  visibility: 'authenticated' | 'platform-admin';
}
```

---

## 3. Consumo correto

### Page / Layout — `<Link>` no dashboard

```tsx
// ✅ appRoutes
import Link from 'next/link';
import { appRoutes } from '@/config/front.routes';

<Link href={appRoutes.dashboard.href}>← Voltar ao dashboard</Link>
<Link href={appRoutes.inteligencia.indicadores.href}>
  Indicadores de IA
</Link>

// ❌ hardcoded
<Link href="/dashboard">← Voltar ao dashboard</Link>
<Link href="/inteligencia/indicadores">Indicadores de IA</Link>
```

### Server Component — `redirect()` autenticado

```tsx
// ✅ appRoutes
import { redirect } from 'next/navigation';
import { appRoutes } from '@/config/front.routes';

if (!user) {
  redirect(`/login?redirect=${encodeURIComponent(appRoutes.inteligencia.indicadores.href)}`);
}

// ❌ hardcoded
if (!user) {
  redirect(`/login?redirect=${encodeURIComponent('/inteligencia/indicadores')}`);
}
```

### Sidebar / menu — `label` + `href`

```tsx
// ✅ appRoutes
import { appRoutes } from '@/config/front.routes';
import { appRouteList } from '@/config/front.routes';

{appRouteList.map((route) => (
  <SidebarMenuItem key={route.href}>
    <Link href={route.href}>{route.label}</Link>
  </SidebarMenuItem>
))}

// ❌ array manual com strings duplicadas
const items = [
  { href: '/dashboard', label: 'Dashboard' },
  { href: '/operacao', label: 'Operação' },
];
```

### Resolução dinâmica de rota a partir de URL

Use o helper `getRouteDefinition(pathname)` (já exportado em
`front.routes.ts`) para descobrir o módulo/permissão de qualquer URL:

```ts
import { getRouteDefinition } from '@/config/front.routes';

const route = getRouteDefinition('/inteligencia/indicadores');
// → { href: '/inteligencia/indicadores', label: 'Indicadores de IA',
//     module: 'indicadores', permission: 'ai.analytics', ... }

if (!can(user, route.permission)) {
  redirect('/dashboard');
}
```

---

## 4. Escopo do registry

`appRoutes` cobre **apenas** rotas do dashboard autenticado. Outras URLs
ficam de fora por design (tipagem incompatível):

| URL | Onde mora | Por que não está em `appRoutes` |
|---|---|---|
| `/` (home) | `app/page.tsx` (ra) | Página pública de marketing, sem permissão |
| `/login` | `app/(auth)/login` (ra) | Auth gate, pré-autenticação |
| `/signup` | `app/(auth)/signup` (ra) | Auth gate, pré-autenticação |
| `/trial-expired` | `app/trial-expired` (ra) | Página pública de erro comercial |
| `/api/auth/logout` | `src/app/api/...` (ra) | **Endpoint** HTTP, não navegação |
| `/api/auth/google` | `src/app/api/...` (ra) | **Endpoint** HTTP, não navegação |

> **Regra de bolso**: se a rota tem `scope` (`tenant`/`platform`) e
> `visibility` (`authenticated`/`platform-admin`), vai em `appRoutes`. Se
> não tem (público/auth), fica como literal no arquivo da página.

---

## 5. Adicionando uma nova rota — checklist

1. Criar a page em `src/app/(dashboard)/<domínio>/<recurso>/page.tsx`.
2. Adicionar a entrada em `appRoutes.<domínio>.<recurso>` em
   `src/config/front.routes.ts` com `href`, `label`, `module`,
   `permission`, `scope`, `visibility`.
3. Adicionar à lista `appRouteList` (se for item de menu).
4. Adicionar tipos correspondentes (`RouteModule`, `RoutePermission`)
   se forem novos.
5. Atualizar o `getRouteDefinition` se houver regras de matching
   especiais (geralmente não precisa — ele faz `startsWith`).
6. Consumir via `appRoutes.X.href` em todos os links/redirects que
   apontem para essa rota.

---

## 6. Anti-patterns (PR blocker)

- ❌ `href="/dashboard"` em page, layout, component ou hook.
- ❌ `redirect('/operacao/escalas')` em Server Component.
- ❌ Array manual de menu com strings duplicadas — usar `appRouteList`.
- ❌ Importar `appRoutes` em arquivo fora de `(dashboard)` (público/auth).
- ❌ Misturar `appRoutes` (UI) com rotas API — são domínios diferentes.
  Rotas API moram em `src/config/routes/<backend>.routes.ts`.
- ❌ Adicionar rota pública (`/`, `/login`, ...) em `appRoutes` — a
  tipagem `scope`/`visibility` rejeita.

---

## 7. Relação com outros registries

| Registry | Arquivo | Domínio | Quem consome |
|---|---|---|---|
| `appRoutes` | `src/config/front.routes.ts` | UI/dashboard | `<Link>`, `<a>`, `redirect()`, sidebar, middleware |
| rotas por backend | `src/config/routes/<backend>.routes.ts` | API/HTTP | services de `communication/`, MSW handlers |
| `xxxKeys` factory | no arquivo do hook (`hooks/`) | TanStack Query | Hooks de query/mutation |

---

## 8. Estrutura esperada

```
src/
├── app/
│   ├── (auth)/                    # /login, /signup — auth gate (literais)
│   ├── (dashboard)/               # dashboard autenticado (usa appRoutes)
│   │   ├── administracao/
│   │   │   ├── page.tsx           # appRoutes.administracao.index.href
│   │   │   ├── plataforma/
│   │   │   └── usuarios/
│   │   ├── inteligencia/
│   │   │   ├── indicadores/
│   │   │   ├── prompts/
│   │   │   └── ...
│   │   └── operacao/
│   ├── page.tsx                   # landing pública (literais)
│   ├── not-found.tsx              # 404 (literais)
│   └── trial-expired/
├── components/
│   └── app-sidebar.tsx            # consome appRoutes + appRouteList
└── config/
    ├── front.routes.ts            # appRoutes
    └── routes/<backend>.routes.ts # rotas daquele backend
```