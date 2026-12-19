# ui-navigation-registry

**Impact: CRITICAL | PR blocker**

## Never hardcode UI navigation paths in dashboard pages/components

Toda navegação interna da área autenticada vem de
`src/config/front.routes.ts` via `appRoutes.X.href`. Pages, layouts,
components e Server Components **não** escrevem strings de rota
autenticada diretamente.

```tsx
// ❌ Hardcoded path in page/component
import Link from 'next/link';

export function BackToHome() {
  return <Link href="/home">← Voltar ao início</Link>;
}

// ❌ Hardcoded path in Server Component redirect
if (!user) {
  redirect(`/login?redirect=${encodeURIComponent('/reports')}`);
}

// ✅ appRoutes — single source of truth
import Link from 'next/link';
import { appRoutes } from '@/config/front.routes';

export function BackToHome() {
  return <Link href={appRoutes.home.href}>← Voltar ao início</Link>;
}

if (!user) {
  redirect(
    `/login?redirect=${encodeURIComponent(appRoutes.reports.href)}`,
  );
}
```

## Rules

| Rule | Severity |
|---|---|
| ❌ `href="/..."` em page/layout/component autenticado | PR blocker |
| ❌ `redirect('/...')` apontando para rota autenticada | PR blocker |
| ❌ Array manual de menu com strings duplicadas (use `appRouteList`) | PR blocker |
| ❌ Importar `appRoutes` em arquivos fora da área autenticada (público/auth) | PR blocker |
| ❌ Adicionar rota pública (`/`, `/login`, ...) em `appRoutes` | PR blocker |
| ❌ Misturar `appRoutes` (UI) com rotas API (`config/routes/`) | PR blocker |
| ✅ Toda navegação autenticada via `appRoutes.X.href` | required |
| ✅ Toda navegação programática via `appRoutes.X.href` | required |
| ✅ Menu/sidebar itera sobre `appRouteList` (não arrays manuais) | required |
| ✅ Rotas públicas (landing, login, signup) ficam literais no próprio arquivo | required |

## Scope

`appRoutes` cobre **apenas** a área autenticada (rotas com `scope`
e `visibility` definidos). URLs públicas (`/`, `/login`, `/signup`,
...) ficam literais no arquivo da página — não tente adicioná-las em
`appRoutes`.

## Reference

→ [references/ui-navigation.md](../references/ui-navigation.md) — guia
completo com estrutura de `appRoutes`, exemplos de consumo em
`<Link>`, `redirect()`, sidebar, e separação entre `appRoutes` (UI),
rotas API (`config/routes/`) e `xxxKeys` (factory no hook, TanStack Query).
