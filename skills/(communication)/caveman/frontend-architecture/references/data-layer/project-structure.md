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

# Project Structure — Client-side (UI)

> Estrutura canônica do lado **client-side** do `src/`: App Router, UI
> components (reusable), hooks, services client-facing, registries de UI.
>
> A parte **server-only** (`src/server/{config,modules,infra,common}`) é
> descrita em
> skill `nextjs-bff`, reference `project-structure.md` (por nome).
> Os dois arquivos são sincronizados.

---

## Regra de ouro — onde mora cada componente

> **`src/components/` é para componentes REUTILIZÁVEIS cross-feature.**
> Componentes específicos de rota vão **co-localizados com a rota** em
> `src/app/.../components/`.

| Tipo | Onde |
| --- | --- |
| shadcn/ui gerado | `src/components/ui/` |
| Provider (QueryClient, etc.) | `src/components/providers/` |
| Dialog/modal genérico | `src/components/dialogs/` |
| DataTable genérico | `src/components/data-table.tsx` |
| Componente de feature X | `src/app/(group)/{route}/components/X.tsx` |
| ComComponent compartilhado entre rotas do mesmo group | `src/app/(group)/components/` |
| ComComponent compartilhado entre rotas do app inteiro | `src/app/components/` |

---

## Visão geral

```text
src/
├── app/                            ← App Router (server + client components)
│   ├── components/                 ← ⬅ shared por todas as rotas
│   ├── layout.tsx                  ← Root layout (providers mount aqui)
│   ├── page.tsx                    ← Home page (Server Component)
│   ├── loading.tsx                 ← Loading UI deste segmento
│   ├── error.tsx                   ← Error UI deste segmento
│   ├── not-found.tsx               ← 404 UI deste segmento
│   ├── global-error.tsx            ← Root error boundary (inclui html/body)
│   │
│   ├── (group)/                    ← Route group (parens escondem da URL)
│   │   ├── components/             ← ⬅ shared dentro do grupo
│   │   ├── layout.tsx              ← Shared layout do grupo
│   │   ├── page.tsx                ← (se o grupo tem um hub)
│   │   ├── loading.tsx
│   │   ├── error.tsx
│   │   └── not-found.tsx
│   │   │
│   │   └── {feature}/              ← Segmento de feature
│   │       ├── components/         ← ⬅ components específicos desta rota
│   │       │   ├── XPanel.tsx
│   │       │   └── __test__/
│   │       ├── page.tsx
│   │       ├── loading.tsx
│   │       ├── error.tsx
│   │       └── not-found.tsx
│   │
│   └── api/                        ← Route Handlers (server-only — skill nextjs-bff)
│       └── {feature}/route.ts
│
├── components/                     ← ⬅ SÓ REUTILIZÁVEIS cross-feature
│   ├── ui/                         ← shadcn/ui (gerado)
│   ├── data-table.tsx              ← tabela genérica (DataTable + columns helper)
│   ├── providers/                  ← QueryProvider, ThemeProvider, etc.
│   ├── dialogs/                    ← GlobalDialog, ConfirmDialog, etc.
│   ├── hooks/                      ← cross-feature hooks (ex.: useBrowserStorage)
│   ├── app-sidebar.tsx             ← shell global
│   ├── dashboard-shell.tsx
│   └── tailwind-indicator.tsx
│
├── hooks/                          ← custom React hooks
│   └── use{Feature}.ts
│
├── services/                       ← services client-facing
│   ├── fetch/
│   │   ├── fetch-client.ts         ← único lugar que chama fetch() no client
│   │   ├── api-error.ts            ← ApiError tipado
│   │   └── index.ts                ← GetMe/SignOut re-exports (auth conveniences)
│   ├── reactQuery/
│   │   └── get-query-client.ts
│   ├── auth.service.ts             ← consome fetchClient + routesBack
│   └── {resource}.service.ts
│
├── types/
│   └── fetch/
│       └── index.ts                ← Zod schemas + inferred types
│
├── lib/
│   ├── constants/
│   │   ├── query-keys.ts           ← QueryKeys object
│   │   ├── cookies-keys.ts         ← token cookie names
│   │   └── input-masks.ts          ← BR masks (CPF/CNPJ/phone)
│   ├── utils/
│   │   ├── cn.ts                   ← cn() classnames helper
│   │   ├── format.ts               ← formatadores (CNPJ, phone, etc.)
│   │   └── validators.tsx          ← formatZodIssues + showZodValidationErrors
│   └── validators/
│       └── zod-validation-toast.tsx ← (futuro: mover p/ utils/validators.tsx)
│
├── config/                         ← registries client-facing
│   ├── front.routes.ts             ← appRoutes — UI navigation
│   ├── back.routes.ts              ← routesBack + apiUrl() — registry HTTP
│   └── env.ts                      ← ⬅ parser de NEXT_PUBLIC_* com Zod (inlined no build)
│
└── server/                         ← ⬅ server-only (skill nextjs-bff)
    ├── config/
    ├── modules/
    ├── infra/
    └── common/
```

> **Tudo que está abaixo de `src/server/**` é server-only.** Veja a skill
> skill `nextjs-bff` para a árvore completa (por nome).

---

## Co-localização de componentes

A regra é **proximidade**: cada componente vive o mais perto possível
da rota que o usa.

### 3 níveis de escopo

```text
src/app/components/                          ← share por TODAS as rotas
src/app/(group)/components/                  ← share dentro do grupo
src/app/(group)/{route}/components/          ← ⬅ escopo da rota específica
```

**Exemplos no the project:**

| Componente | Caminho | Por quê |
| --- | --- | --- |
| `DataTable` | `src/components/data-table.tsx` | Usado em `plataforma`, `usuarios`, `ai-analytics` (cross-feature) |
| `GlobalDialog` | `src/components/dialogs/global-dialog.tsx` | Usado em todo o app (cross-group) |
| `AppSidebar` | `src/components/app-sidebar.tsx` | Layout global do dashboard |
| `PlatformManagementPanel` | `src/app/(dashboard)/administracao/plataforma/components/platform-management-panel.tsx` | Usado só em `plataforma/page.tsx` |
| `ClientsPanel` | `src/app/(dashboard)/operacao/clientes/components/clients-panel.tsx` | Usado só em `clientes/page.tsx` |
| `AuthForm` | `src/app/(auth)/components/auth-form.tsx` | Usado em `login/page.tsx` e `reset-password/page.tsx` (ambos em `(auth)`) |
| `OperationalSummaryAssistant` | `src/app/(dashboard)/inteligencia/resumo-operacional/components/operational-summary-assistant.tsx` | Usado só em `resumo-operacional/page.tsx` |

### Imports relativos vs `@/`

Componentes co-localizados usam **import relativo**:

```ts
// src/app/(dashboard)/operacao/postos/page.tsx
import { PostsPanel } from './components/posts-panel';
```

Componentes reutilizáveis usam **alias `@/`**:

```ts
// qualquer página
import { Button } from '@/components/ui/button';
import { DataTable } from '@/components/data-table';
```

Regras (PR blocker):

- ✅ Componente em `src/app/.../components/` → import relativo `./components/...` ou `../components/...` da página consumidora.
- ✅ Componente em `src/components/` → import absoluto `@/components/...`.
- ❌ Componente de feature em `src/components/{feature}/` — sempre co-localize na rota.
- ❌ Import relativo cruzando `app/` boundary (ex.: `app/(auth)/page.tsx` → `app/(dashboard)/.../components/...`).

### Quando promover de co-localizado → `src/components/`?

Promova para `src/components/` quando o componente atender **pelo menos
uma** destas condições:

1. Usado por **2+ rotas** (mesmo grupo ou grupos diferentes)
2. Faz parte de uma **biblioteca interna** (DataTable, Dialog, Provider)
3. É **altamente reutilizável** (Button, Card, Input — shadcn/ui)
4. Tem **testes isolados** (sem dependência de feature)

Caso contrário, mantenha co-localizado.

---

## `config/` — registries (split front/back)

Há **dois** registries `config/` no projeto, cada um com escopo próprio.

### `src/config/` (raiz — client-facing)

```text
config/
├── front.routes.ts         ← appRoutes — UI navigation
├── back.routes.ts          ← routesBack — paths dos endpoints que o BFF expõe
└── env.ts                  ← parser de NEXT_PUBLIC_* com Zod (inlined no build)
```

Tudo aqui pode ser importado pelo **client**. `env.ts` valida as vars
`NEXT_PUBLIC_*` no build — falha de configuração é detectada antes do
deploy.

### `src/server/config/` (server-only)

```text
config/
├── external.routes.ts      ← externalRoutes (paths de APIs externas)
├── env.ts                  ← parser de process.env server-only com Zod (boot)
└── tenant.ts               ← helpers de tenant context (futuro)
```

Server-only. Detalhes em
skill `nextjs-bff` § Estrutura canônica (por nome).

### Qual `env.ts` usar?

| Cenário | Arquivo | Quando carrega |
| --- | --- | --- |
| Validar `NEXT_PUBLIC_APP_URL`, `NEXT_PUBLIC_API_URL`, etc. | `src/config/env.ts` | Build-time (inlined no bundle do client) |
| Validar `DATABASE_URL`, `SESSION_SECRET`, `PROVIDER_A_BASE_URL`, etc. | `src/server/config/env.ts` | Boot-time (Node) |
| Validar ambos | Os dois | Build + boot (separados) |

Regras (PR blocker):

- ✅ `process.env.NEXT_PUBLIC_*` lido em **`src/config/env.ts`**.
- ✅ `process.env.*` (sem prefixo `NEXT_PUBLIC_`) lido em **`src/server/config/env.ts`**.
- ❌ `process.env.DATABASE_URL` em `src/config/env.ts` (server-only, não deve entrar no bundle).
- ❌ `process.env.NEXT_PUBLIC_API_URL` em `src/server/config/env.ts` (client-side, perde o ponto de validar no build).

---

## Naming Conventions

| Tipo | Convenção | Exemplo |
| --- | --- | --- |
| Componentes | PascalCase | `SearchSection.tsx` |
| Hooks | camelCase `use*` | `useCompanySearch.ts` |
| Services | camelCase | `{resource}.service.ts` |
| Types/Schemas | PascalCase + Schema suffix | `CompanySchema`, `CompanyResponse` |
| Query Keys | `QueryKeys.feature.action` | `QueryKeys.{feature}.list` |
| Constantes | UPPER_SNAKE ou PascalCase | `HTTP_STATUS.NOT_FOUND` |

## Route Groups (`(group)/`)

Convenção do App Router que organiza rotas por contexto sem afetar a
URL. O projeto decide os nomes (ex.: `(public)`, `(auth)`,
`(authenticated)`, `(marketing)`).

Em the project:

| Grupo | Rotas |
| --- | --- |
| `(auth)` | `login`, `reset-password` |
| `(dashboard)` | `administracao`, `operacao`, `inteligencia`, `dashboard` (hub) |

---

## Imports

```typescript
// ✅ Reusable cross-feature — alias @/
import { Button } from '@/components/ui/button';
import { DataTable } from '@/components/data-table';
import { useSession } from '@/hooks/useSession';

// ✅ Co-localizado — import relativo
import { PostsPanel } from './components/posts-panel';
import { OperationalSummaryAssistant } from '../resumo-operacional/components/operational-summary-assistant';

// ❌ Relative cruzando boundary
import { Button } from '../../../components/ui/button';

// ❌ Hook/componente importando de @/server/**
import { foo } from '@/server/modules/auth/auth.service';
```

- ✅ `@/` para cross-feature (components reusáveis, hooks, services, lib).
- ✅ Relativo para co-localizado (sibling, parent, sibling-of-parent).
- ❌ Relativo cruzando `app/` boundary.
- ❌ Hook/componente importando de `@/server/**` — server-only não pode entrar no bundle do client.

---

## Tests

Co-localize em `__test__/` ao lado do arquivo testado:

```text
src/app/(dashboard)/operacao/postos/components/
├── posts-panel.tsx
└── __test__/
    └── posts-panel.test.tsx
```

Convenções (PR blocker):

- ✅ Vitest + Testing Library + MSW para mocks de fetch.
- ✅ Component tests em `src/app/(group)/{route}/components/__test__/`.
- ✅ Reusable component tests em `src/components/{lib}/__test__/`.
- ✅ Hook tests em `src/hooks/__test__/`.
- ❌ Component test que faz `fetch` real.
- ❌ Hook test que importa de `@/server/**`.

> Testes de **service, controller, schema** ficam em
> `src/server/modules/{feature}/__test__/` (skill `nextjs-bff`).