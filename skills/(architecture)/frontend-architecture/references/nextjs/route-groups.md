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

# Route Groups — (public) / (authenticated) / (platform)

Route groups (parênteses) separam **áreas** sem criar segmento de URL.

## Padrão

```text
src/app/
├── (public)/                  → /, /login, /signup, /forgot-password
│   ├── layout.tsx             → shell público (sem sidebar, sem guard)
│   ├── page.tsx               → /
│   └── login/page.tsx         → /login
├── (authenticated)/           → /dashboard, /orders, /settings
│   ├── layout.tsx             → shell autenticado (sidebar + topbar + tenant guard)
│   ├── dashboard/page.tsx
│   └── orders/
│       ├── page.tsx           → /orders
│       └── [id]/page.tsx      → /orders/:id
└── (platform)/                → /platform/* (admin da plataforma)
    ├── layout.tsx             → shell plataforma + role guard
    └── tenants/page.tsx       → /tenants (dentro do (platform))
```

## Regras

- ✅ Cada grupo tem **layout próprio** com `loading.tsx` e `error.tsx`.
- ✅ Guards de auth/tenant/role ficam no **layout** do grupo, não em cada
   page.
- ✅ `appRoutes` (em `src/config/front.routes.ts`) **só** referencia paths
   autenticados. Rotas públicas usam literal no próprio arquivo (não
   precisam de `scope`/`visibility`).
- ❌ Não misturar áreas (autenticada em `(public)`).
- ❌ Não usar grupos como "pastas de organização" — eles existem pra
   separar **comportamentos de layout e guard**.

## Exemplo de layout autenticado

```tsx
// src/app/(authenticated)/layout.tsx
import { redirect } from "next/navigation";
import { getSession } from "@/server/modules/auth/auth.service";
import { AppShell } from "@/components/app-shell";

export default async function AuthenticatedLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const session = await getSession();
  if (!session) {
    redirect("/login");
  }

  return <AppShell user={session.user}>{children}</AppShell>;
}
```