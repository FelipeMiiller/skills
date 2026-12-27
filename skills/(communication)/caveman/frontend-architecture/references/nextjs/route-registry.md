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

# Route Registry — `front.routes.ts`

> **Propósito**: centralizar **toda** definição de rota do app num único
> arquivo, servir de fonte de verdade para o sidebar (`<NavMain>`), `<TeamSwitcher>`,
> breadcrumbs, guards e gates de permissão — substituindo `href`s espalhados em
> meia dúzia de componentes.

Skill relacionada: `react` § composition (usa o
registry) · `nextjs-bff` § route-handlers (BFF
proxies usam o mesmo path).

---

## TL;DR

```ts
// src/config/front.routes.ts
import { BarChart3, ShoppingCart, type LucideIcon } from 'lucide-react';

export type RouteScope = 'company' | 'platform';
export type RouteVisibility = 'authenticated' | 'platform-admin';

export interface AppRouteDefinition {
  href: string;                                  // '/dashboard'
  label: string;                                 // 'Visão geral'
  icon?: LucideIcon;                              // BarChart3
  group: 'principal' | 'operacao' | 'inteligencia' | 'administracao';
  permission?: string;                           // 'platform.manage'
  scope: RouteScope;
  visibility: RouteVisibility;
}

export const appRouteList: readonly AppRouteDefinition[] = [
  // ── (public) — fora do AppShell, links no próprio componente ──
  // /login, /signup → definidos nos próprios arquivos (não centralizados)

  // ── (authenticated) ───────────────────────────────────────────
  { href: '/dashboard',  label: 'Dashboard',  icon: BarChart3,    group: 'principal', scope: 'company', visibility: 'authenticated' },
  { href: '/pos',        label: 'POS',        icon: ShoppingCart, group: 'principal', scope: 'company', visibility: 'authenticated' },
  { href: '/products',   label: 'Produtos',   icon: Package,      group: 'principal', scope: 'company', visibility: 'authenticated' },
  { href: '/inventory',  label: 'Estoque',    icon: Boxes,        group: 'principal', scope: 'company', visibility: 'authenticated' },
  { href: '/stores',     label: 'Lojas',      icon: Store,        group: 'principal', scope: 'company', visibility: 'authenticated' },
  { href: '/users',      label: 'Usuários',   icon: UserCog,      group: 'principal', scope: 'company', visibility: 'authenticated' },

  // ── (platform) ────────────────────────────────────────────────
  { href: '/tenants',    label: 'Tenants',    icon: Building2,    group: 'administracao', permission: 'platform.manage', scope: 'platform', visibility: 'platform-admin' },
];

export function getRouteDefinition(pathname: string): AppRouteDefinition | undefined {
  return [...appRouteList]
    .sort((a, b) => b.href.length - a.href.length)
    .find((r) => pathname === r.href || pathname.startsWith(`${r.href}/`));
}
```

---

## Por que centralizar

| Antes (espalhado) | Depois (centralizado) |
|---|---|
| `<NavMain items={[{href:'/pos', label:'POS'}, ...]} />` hardcoded no `app-sidebar.tsx` | `<NavMain />` lê `appRouteList.filter(r => r.group === 'principal')` |
| `<Breadcrumb>` em `app-shell.tsx` com `if (pathname === '/pos') return ...` | `<Breadcrumb>` chama `getRouteDefinition(pathname)` |
| Tenant dropdown com `<Link href="/stores">Lojas</Link>` no shell | `<TenantMenu items={appRouteList.filter(r => r.scope === 'platform')} />` |
| Guards de rota espalhados em layouts (vários arquivos) | `routeRequiresAuth(r)` e `routeRequiresPermission(r, user)` helpers no mesmo arquivo |

Benefícios:
- **Single source of truth** — adicionar uma rota nova significa alterar **um** lugar
- **Refactor-safe** — renomear `/pos` para `/pos` atualiza sidebar + breadcrumb + guards automaticamente
- **Tipos fechados** — `RouteScope`, `RouteVisibility` são union types → erros de compilação
- **Tree-shaking preservado** — `appRouteList` é `readonly` + literal, exportado uma vez

---

## Estrutura recomendada

```text
src/config/
├── front.routes.ts          ← ESTE ARQUIVO (registry puro, sem deps React)
├── back.routes.ts           ← registry paralelo do backend NestJS (paths BFF)
└── nav-config.ts            ← o que renderizar no sidebar hoje (filtra o registry)
```

**Não misture concerns**: `front.routes.ts` define **o que existe**. `nav-config.ts` decide
**o que mostrar** (ex.: esconder `/products` para um perfil sem produtos).

---

## Convenção por route group

| Route group | Onde a rota mora | Está no registry? | Por quê |
|---|---|---|---|
| `(public)` | `src/app/(public)/**` | ❌ Não | Tipicamente 1–2 rotas (`/login`, `/signup`). Hardcoded nos componentes — ganham complexidade de permission/scope que não fazem sentido. |
| `(authenticated)` | `src/app/(authenticated)/**` | ✅ Sim | O sidebar `<NavMain>` é construído **inteiramente** a partir do registry. Breadcrumbs também. |
| `(platform)` | `src/app/(platform)/**` | ✅ Sim, com `visibility: 'platform-admin'` | Aparece num menu separado (`<PlatformNav>`) ou esconde se o user não tem a permissão. |

---

## Consumers do registry

| Consumer | Arquivo | Uso |
|---|---|---|
| `<NavMain>` | `src/components/sidebar/nav-main.tsx` | `appRouteList.filter(r => r.group === 'principal')` |
| `<TeamSwitcher>` | `src/components/sidebar/team-switcher.tsx` | Lista as rotas que mudam conforme o tenant |
| `<Breadcrumb>` | `src/app/(authenticated)/components/AppShell.tsx` | `getRouteDefinition(pathname).label` |
| `(authenticated)/layout.tsx` | guard raiz | `routeRequiresAuth(getRouteDefinition(pathname))` |
| `not-found.tsx` | fallback | Lista de todas as rotas para sugestão ("talvez você quis dizer …") |

---

## Helpers prontos (cole em `front.routes.ts`)

```ts
export function routeRequiresAuth(r: AppRouteDefinition): boolean {
  return r.visibility === 'authenticated' || r.visibility === 'platform-admin';
}

export function routeRequiresPermission(
  r: AppRouteDefinition,
  userPermissions: readonly string[],
): boolean {
  if (!r.permission) return true;
  return userPermissions.includes(r.permission);
}

export function filterByScope(
  routes: readonly AppRouteDefinition[],
  scope: RouteScope,
): readonly AppRouteDefinition[] {
  return routes.filter((r) => r.scope === scope);
}

export function filterByVisibility(
  routes: readonly AppRouteDefinition[],
  visibility: RouteVisibility,
): readonly AppRouteDefinition[] {
  return routes.filter((r) => r.visibility === visibility);
}
```

---

## Anti-patterns

❌ **Hardcode de href em componentes**:
```tsx
// ERRADO
<Link href="/dashboard">Dashboard</Link>
<Link href="/products">Produtos</Link>

// CERTO
const route = appRouteList.find((r) => r.href === '/dashboard');
return <Link href={route.href}>{route.label}</Link>;
```

❌ **Criar objeto `AppRouteDefinition` dentro de componente**:
```tsx
// ERRADO — recria a cada render
function MyComponent() {
  const items = [{ href: '/pos', label: 'POS' }, ...];
  return <NavMain items={items} />;
}

// CERTO — referência estável
import { appRouteList } from '@/config/front.routes';
function MyComponent() {
  return <NavMain items={appRouteList} />;
}
```

❌ **Misturar `(public)` com `(authenticated)` no registry**:
- `/login` é público, não tem permission nem scope. Adicionar traz complexidade
  sem ganho.

❌ **Exportar `AppRouteDefinition` mutável**:
- Use `readonly` + `as const` para que o consumer não consiga mutar.

---

## Relação com `back.routes.ts`

Skill `nextjs-bff` § BFF tem um registry paralelo
para os endpoints que o frontend chama no backend:

```ts
// src/config/back.routes.ts
export const backRoutes = {
  auth: {
    signin: { method: 'POST', path: '/api/v1/auth/signin' },
    signout:{ method: 'POST', path: '/api/v1/auth/signout' },
    me:     { method: 'GET',  path: '/api/v1/auth/me' },
    myTenants: { method: 'GET', path: '/api/v1/auth/me/tenants' },
  },
  catalog: {
    modules: { method: 'GET', path: '/api/v1/catalog/modules' },
  },
  identity: {
    users:    { method: 'GET',  path: '/api/v1/identity/users' },
  },
} as const;
```

Os **dois registries coexistem**:
- `front.routes.ts` → **rotas da UI** (paths do browser)
- `back.routes.ts` → **rotas da API** (paths do backend)

A BFF Route Handler em `src/app/api/v1/auth/[...path]/route.ts` faz o mapeamento
entre eles. Manter os dois separados evita import circular e deixa cada um com
uma responsabilidade clara.
