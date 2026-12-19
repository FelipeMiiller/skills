
# BFF / Next.js — the project

> Toda a lógica que **não pode** rodar no browser vive em
> `src/server/{modules,infra,common}`. Esta skill é sobre **server-side** —
> UI/hooks/state ficam na skill [`react`](../react/SKILL.md).

---

## Estrutura canônica

```
src/
├── app/                      ← App Router (server + client components)
├── components/, hooks/,      ← UI (skill react)
├── services/, types/, lib/,  ← client-side contracts
├── config/                   ← registries
└── server/                   ← ⬅ TUDO server-only
    ├── modules/              ← BFF business logic (regras de domínio)
    │   ├── auth/             ← auth.controller, auth.service, schema, session...
    │   ├── clients/, collaborators/, posts/, schedules/
    │   ├── operations/, platform/, integrations/, trial/
    │   ├── ai/               ← IA Assistiva 
    │   └── types/            ← BFF-only types
    │
    ├── infra/                ← adapters externos
    │   ├── db/               ← Drizzle + pg pool
    │   ├── auth/             ← Passport strategies, OAuth, JWT
    │   ├── mail/             ← nodemailer transport
    │   ├── external/         ← external APIs
    │   └── storage/          ← S3/files (quando existir)
    │
    └── common/               ← cross-cutting server-only
        ├── exceptions/       ← Exception class + ApiError tipado
        ├── http-status/      ← HTTP_STATUS constants
        ├── logger/           ← logger estruturado
        ├── http/             ← fetch-client server-side
        ├── config/           ← env parsing com Zod
        └── types/            ← AuditContext, TenantContext etc.
```

A regra:

| Pasta | O que vai | Regra |
|---|---|---|
| `server/modules/{feature}/` | Regras de negócio | Conhece o domínio; compõe adapters |
| `server/infra/` | Adapters externos | NÃO conhece domínio; retorna DTOs crus |
| `server/common/` | Peças reutilizáveis | Sem regra de negócio, sem adapter |

Detalhes completos em [`references/project-structure.md`](references/project-structure.md).

---

## BFF layers — Route → Controller → Service

Nunca pular camada. Cada uma tem responsabilidade clara:

```
HTTP Request
  → app/api/{feature}/route.ts                  ← Route: extrai params, delega
    → server/modules/{feature}/{feature}.controller.ts  ← Controller: valida (Zod), try/catch, NextResponse
      → server/modules/{feature}/{feature}.service.ts   ← Service: regras, chama infra
        → server/infra/{db,mail,external,...}            ← Adapter: mundo externo
```

| Camada | O que faz | O que NÃO faz |
|---|---|---|
| **Route** (`app/api/{feature}/route.ts`) | Extrai params; delega ao controller | Lógica de negócio, try/catch, `fetch` direto |
| **Controller** (`modules/{feature}/{feature}.controller.ts`) | Zod, try/catch, `NextResponse.json`, auth guards | Chamar API externa direto |
| **Service** (`modules/{feature}/{feature}.service.ts`) | Regras de domínio, chama `infra/` | Formatar `NextResponse`, conhecer Request |
| **Adapter** (`infra/{db,mail,external}/`) | I/O puro, schemas Zod do response, retorna DTO cru | Conhecer `Client`/`Posto`/etc. |

Detalhes em [`references/bff.md`](references/bff.md).

---

## HTTP routes do BFF (a visão do server)

> O **registry** dos endpoints (`config/routes/<backend>.routes.ts` registry, `apiUrl()`) é um artefato
> **client-side** — vive em `src/config/routes/<backend>.routes.ts` e é consumido
> pelos services em `src/communication/<module>/*` via `fetchClient`. Detalhes na
> skill [`react`](../react/references/http-routes.md).

Da perspectiva **server-side**, a regra é simples:

- O Route Handler em `src/app/api/{feature}/route.ts` é o **dono** do
  path. Ele **não** importa `backend route registry.auth.login` — ele **é** o handler
  daquele path.
- O controller valida input com Zod, chama o service, e devolve
  `NextResponse.json(...)`. Não conhece `fetch`, `config/routes/<backend>.routes.ts` registry nem o
  client.
- Services em `src/server/modules/{feature}/{feature}.service.ts` falam
  com `src/server/infra/{db,mail,external}/` — não com `config/routes/<backend>.routes.ts` registry.

**Convenções de path** (para o BFF saber o que está expondo):

- Paths com `:id` viram **segmento dinâmico** Next.js:
  `app/api/{resource}/[id]/route.ts`.
- Recursos do mesmo domínio ficam **agrupados** sob o mesmo path prefix
  (`/api/auth/*`, `/api/clients/*`, ...).
- Versionamento: prefixo `/api/v1/` quando o contrato mudar.

---

## Error handling — `Exception` + `HTTP_STATUS`

```ts
import { Exception } from '@/server/common/exceptions/exceptions';
import HTTP_STATUS from '@/server/common/http-status/http-status-codes';

// Service: throw on failure (sem NextResponse)
if (!config.apiKey) {
  throw new Exception(
    HTTP_STATUS.INTERNAL_SERVER_ERROR.code,
    'Erro interno. Consulte o administrador.',
    'Missing API key in environment',  // detalhe interno, vai pro log
  );
}

// Controller: catch e formata
try {
  const result = await service.execute(input);
  return NextResponse.json({ data: result });
} catch (error) {
  if (error instanceof Exception) {
    return NextResponse.json({ message: error.message }, { status: error.statusCode });
  }
  return NextResponse.json({ message: 'Erro interno' }, { status: 500 });
}
```

- ❌ **Nunca** `throw new Error('...')` em BFF.
- ❌ **Nunca** `try/catch` no Route.
- ✅ Mensagem da `Exception` é user-facing; o 3º arg é log-only.

Detalhes em [`references/bff.md`](references/bff.md) § Error Handling.

---

## External Routes — `externalRoutes` registry

> Toda chamada do BFF para uma **API externa** (external APIs, ...) passa pelo registry `externalRoutes` em
> **`src/server/config/external.routes.ts`**. É o análogo server-side do
> `config/routes/<backend>.routes.ts` registry (que vive em `src/config/routes/<backend>.routes.ts` e serve ao
> **client**).

| Registry | Quem define | Quem consome | Onde |
|---|---|---|---|
| `config/routes/<backend>.routes.ts` registry | Paths dos endpoints que o **BFF expõe** | **Client** (services) | `src/config/routes/<backend>.routes.ts` |
| `externalRoutes` | Paths/endpoints de APIs **externas** que o BFF chama | **Server** (adapters em `infra/external/`) | `src/server/config/external.routes.ts` |

```ts
// src/server/config/external.routes.ts
export const externalRoutes = {
  brasilApi: {
    cep:  (cep: string)  => `${BASE.brasilApi}/cep/v2/${encodeURIComponent(cep)}`,
    cnpj: (cnpj: string) => `${BASE.brasilApi}/cnpj/v1/${encodeURIComponent(cnpj)}`,
  },
  alterdata: {
    client: (id: string) => `${BASE.alterdata}/clients/${encodeURIComponent(id)}`,
  },
  // sysop, riocard, ...
} as const;

// src/server/infra/external/external-api.ts
import { externalRoutes, authHeaders } from '@/server/config/external.routes';

export async function fetchCnpj(cnpj: string) {
  return fetchClient({
    input: externalRoutes.brasilApi.cnpj(cnpj),
    init:  { method: 'GET', headers: { ...authHeaders('brasilApi'), Accept: 'application/json' } },
    schema: CnpjResponseSchema,
    timeoutMs: 5_000,
  });
}
```

Regras (PR blocker):

- ✅ Adapter em `infra/external/` **só** importa `externalRoutes` + `authHeaders(provider)`.
- ✅ Paths com `:id` viram **função** com `encodeURIComponent`.
- ✅ `process.env.XXX_BASE_URL` lido **uma vez** no topo do registry.
- ❌ Adapter importa `process.env.BRASIL_API_BASE_URL` direto.
- ❌ Adapter concatena path manualmente (`${base}${path}`).
- ❌ Hardcoded API key em código.

Detalhes em [`references/external-routes.md`](references/external-routes.md).

---

## Infra — adapters externos

| Adapter | Local | Regra |
|---|---|---|
| DB (Drizzle/pg) | `src/server/infra/db/` | Único pool; schema por domínio; migrations versionadas |
| Auth (Passport/OAuth) | `src/server/infra/auth/` | Strategies puras; regra de domínio fica em `modules/auth/` |
| Mail (Nodemailer) | `src/server/infra/mail/` | Único transport; templates separados |
| External APIs | `src/server/infra/external/{name}.ts` | Um arquivo por integração; consome `externalRoutes`; não conhece domínio |
| Storage (S3) | `src/server/infra/storage/` | (placeholder) URLs pré-assinadas |

Detalhes em [`references/infra-patterns.md`](references/infra-patterns.md) e [`references/drizzle-database.md`](references/drizzle-database.md).

---

## App Router — arquivos especiais

Cada segmento com `page.tsx` deve ter `loading.tsx`, `error.tsx` e
`not-found.tsx` como siblings. Regras:

- Server Component por default — `'use client'` só quando precisa.
- Params são **Promise** em Next.js 15+ → sempre `await params`.
- `error.tsx` é `'use client'` por design.
- `global-error.tsx` inclui `<html>`/`<body>`.
- Metadata API só em Server Components.

Detalhes em [`references/nextjs-app-router.md`](references/nextjs-app-router.md).

---

## Middleware — auth guards, rate limit, headers

`middleware.ts` na raiz do projeto. Use para:

- Auth guard (redireciona não autenticado).
- Authorization por role/permission.
- Rate limiting.
- Request ID, headers de cache.

Regras:

- ✅ Sempre `export const config = { matcher: [...] }` — escopo explícito.
- ✅ Auth check em middleware → passa user via headers para Server
  Components.
- ❌ Heavy compute no middleware (Edge = ms budget).
- ❌ Ler `request.body()` no middleware (consome uma vez).

Detalhes em [`references/middleware.md`](references/middleware.md).

---

## Server Actions

Funções async com `'use server'` chamadas de Client/Server Components ou
forms.

```ts
'use server';
import { Exception } from '@/server/common/exceptions/exceptions';

export async function createEntity(formData: FormData) {
  const parsed = EntityFormSchema.safeParse(Object.fromEntries(formData));
  if (!parsed.success) {
    return { errors: parsed.error.flatten().fieldErrors };
  }
  await entityService.create(parsed.data);
  revalidatePath('/entities');
  redirect('/entities');
}
```

- ✅ Validar com Zod **sempre**.
- ✅ `revalidatePath()` ou `revalidateTag()` após mutação.
- ✅ `useTransition` / `useActionState` no client.
- ✅ `useOptimistic` para feedback instantâneo.
- ❌ Retornar dados sensíveis (`passwordHash`, tokens).
- ❌ `revalidate` faltando após mutação (UI fica stale).

Detalhes em [`references/server-actions.md`](references/server-actions.md).

---

## Environment variables

| Escopo | Prefixo | Onde ler |
|---|---|---|
| Server-only | (nenhum) | `process.env.X` em `src/server/config/env.ts` (validado com Zod no boot) |
| Cliente | `NEXT_PUBLIC_` | `process.env.NEXT_PUBLIC_X` em qualquer lugar (bundle-time) |

- ✅ Parse com Zod no boot — fail-fast.
- ✅ `.env.example` commitado, `.env*` gitignored.
- ❌ `NEXT_PUBLIC_SECRET_*` (expõe).
- ❌ `process.env.DATABASE_URL` fora de `config/env.ts`.

Detalhes em [`references/environment-variables.md`](references/environment-variables.md).

---

## Server-side auth pattern

```ts
// modules/{feature}/{feature}.controller.ts
export async function handleGet(request: NextRequest) {
  // 1. Auth guard (no controller, não no service)
  const user = await sessionService.getCurrentUser();
  if (!user) throw new Exception(HTTP_STATUS.UNAUTHORIZED.code, 'Não autenticado');

  // 2. Permission check
  if (!user.permissions.includes('clients.read')) {
    throw new Exception(HTTP_STATUS.FORBIDDEN.code, 'Sem permissão');
  }

  // 3. Business call com contexto validado
  const data = await clientsService.list({ tenantId: user.tenantId });

  return NextResponse.json({ data });
}
```

- ✅ Guard no **controller** (camada HTTP).
- ✅ Service recebe `{ tenantId, userId, permissions }` — não conhece
  `Request`.
- ❌ Service chamando `sessionService.getCurrentUser()` (acopla com a
  request).

---

## All references

| File | Topic |
|---|---|
| [project-structure.md](references/project-structure.md) | `src/server/{modules,infra,common,config}` — onde mora cada coisa |
| [bff.md](references/bff.md) | Route → Controller → Service, Exception, HTTP_STATUS |
| [back-routes.md](references/back-routes.md) | `routes/<backend>.routes.ts` registry (paths HTTP do BFF consumidos pelo client) |
| [external-routes.md](references/external-routes.md) | `externalRoutes` registry server-side (paths de APIs externas) |
| [server-config.md](references/server-config.md) | `src/server/config/` — env (Zod), external routes, auth-headers, exceptions do BFF |
| [nextjs-app-router.md](references/nextjs-app-router.md) | layout, loading, error, not-found, parallel/intercepting routes, metadata |
| [middleware.md](references/middleware.md) | Auth guards, NextAuth, rate limit, matcher, headers |
| [server-actions.md](references/server-actions.md) | `use server`, useActionState, revalidate, optimistic, Zod |
| [environment-variables.md](references/environment-variables.md) | .env files, NEXT_PUBLIC_, Zod validation, Vercel |
| [infra-patterns.md](references/infra-patterns.md) | infra/auth (Passport), infra/mail, infra/external |
| [drizzle-database.md](references/drizzle-database.md) | Drizzle setup, schema por domínio, migrations, pgvector |

> **Visão geral do split de config** (cliente `src/config/` vs BFF `src/server/config/` vs external providers) — [`nextjs-architecture/references/runtime-config-split.md`](../nextjs-architecture/references/runtime-config-split.md).
> Esta skill só vê o **lado server** (`src/server/config/`); o **lado client** está em [`react`](../react/SKILL.md) e o **split completo** em `nextjs-architecture`.

---

## Fronteira com a skill `react`

| Tópico | Onde mora |
|---|---|
| **Server Components**, Route Handlers, layouts server, controllers, services, infra, DB | **`nextjs-bff`** ← esta skill |
| Server Actions (BFF side) | **`nextjs-bff`** |
| **Client Components**, shadcn/ui, hooks, TanStack Query (no client), useReducer/Context, forms (react-hook-form), performance, animations | **`react`** |
| Server Actions (consumo no client) | **`react`** |
| `appRoutes` (UI navigation), `<Link>`, `redirect()` em Server Components | **`react`** |
| `config/routes/<backend>.routes.ts` registry + `apiUrl()` + `fetchClient` (cliente) | **`react`** |
| `config/routes/<backend>.routes.ts` registry, `apiUrl()`, controllers, services (server-side) | **`nextjs-bff`** |

Quando uma task toca os dois lados (ex.: criar endpoint + hook + página),
**comece pela skill `nextjs-bff`** (controller/service) e termine na
`react` (hook/página).