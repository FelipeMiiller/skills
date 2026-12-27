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

# Runtime Config Split — client / BFF / external providers

> **Propósito**: explicar a **separação por camada de runtime** dos arquivos
> de configuração e registries em apps Next.js 16 App Router que servem
> simultaneamente de **UI client** e de **BFF server-only**.
>
> Cada camada tem o seu **próprio `config/`** com responsabilidade única.
> Misturar as camadas causa **vazamento de segredos** (client) ou **acoplamento
> desnecessário** (server).

Skills relacionadas:
- Detalhe do `src/config/` (client) — este arquivo + [`route-registry.md`](route-registry.md)
- Detalhe do `src/server/config/` (BFF) — skill `nextjs-bff`, references `environment-variables.md` e `external-routes.md` (por nome)
- Detalhe de `src/services/*` consumindo o registry — skill `react` (por nome)

---

## TL;DR — o split

| Camada | Pasta | Quem acessa | Importa de quem | Exports típicos |
|---|---|---|---|---|
| **Client** | `src/config/` | Componentes, hooks, services | Apenas de si mesma + libs | `env`, `front.routes`, `back.routes`, `nav-config` |
| **BFF server-only** | `src/server/config/` | Route Handlers, controllers, services server, middleware | Apenas de si mesma | `env`, `external.routes`, `auth-headers`, `ConfigurationException` |
| **External providers** (registry) | dentro de `src/server/config/` | Adapters em `src/server/infra/external/` | Apenas de si mesma | `externalRoutes`, `authHeaders(provider)` |

Regra de ouro:

> **`import` de `src/server/**` dentro de `src/**` (client) é PR blocker.**
> A Next.js quebra build se você importar um módulo server-only a partir de um
> componente client.

---

## Estrutura canônica

```text
src/
├── config/                              ← CLIENT ONLY
│   ├── env.ts                              build-time envs (NEXT_PUBLIC_*)
│   ├── front.routes.ts                     registry: paths do browser
│   ├── back.routes.ts                      registry: endpoints HTTP do BFF
│   ├── nav-config.ts                       o que renderizar no sidebar hoje
│   └── public-assets.ts                    (opcional) URLs de CDN/imagery
│
├── server/                              ← BFF / SERVER-ONLY
│   ├── config/
│   │   ├── env.ts                              server-only envs (Zod, sem NEXT_PUBLIC_)
│   │   ├── external.routes.ts                  registry: endpoints de APIs externas
│   │   ├── auth-headers.ts                     factory de Authorization headers
│   │   └── (outras configs server-side)
│   ├── common/                            exceptions, filters, http helpers
│   ├── modules/                           controllers, services, gateways
│   ├── infra/                             db, external, cache, mail, queue
│   └── middleware.ts                      (se necessário)
│
├── app/                                 ← App Router (mistura client + server)
│   ├── layout.tsx                         server component (root)
│   ├── (public)/                          route groups
│   ├── (authenticated)/
│   ├── (platform)/
│   └── api/                              ← Route Handlers (server-only)
│
├── components/, hooks/, services/, store/  ← CLIENT ONLY
├── infra/ (http, reactQuery), lib/
└── ...
```

---

## Por que o split existe

### 1. Segurança (vazamento de segredos)

```ts
// ERRADO — `src/config/env.ts`
export const env = {
  DATABASE_URL: process.env.DATABASE_URL,                  // ← SEGRED!
  PROVIDER_A_API_KEY: process.env.PROVIDER_A_API_KEY,              // ← SEGRED!
  NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL,
};
```

Se algum componente client importar `env` ou se o Next.js bundlear isso por
engano, o segredo vaza.

```ts
// CERTO — separar em 2 arquivos
// src/config/env.ts (client) — só NEXT_PUBLIC_*
// src/server/config/env.ts (server-only) — segredos
```

### 2. Acoplamento (responsabilidade única)

`front.routes.ts` (UI) e `back.routes.ts` (HTTP) **não** devem importar um ao
outro. Mantê-los em arquivos separados com responsabilidades claras:

| Registry | Define | Consome |
|---|---|---|
| `front.routes.ts` | Paths do browser (`/dashboard`) | UI (sidebar, breadcrumb, links) |
| `back.routes.ts` | Paths da API BFF (`/api/v1/auth/signin`) | Services (Zod schemas + fetch) |
| `src/server/config/external.routes.ts` | URLs de APIs externas consumidas pelo BFF | Adapters em `infra/external/` |

### 3. Tree-shaking e bundle size

O client bundle não inclui `src/server/**`. Quanto mais concentrado server-side
o arquivo, melhor para o bundle:

```ts
// ❌ ERRADO — vaza adapter server-only pro client
// src/hooks/use-external-api.ts (client)
import { fetchCompanyRegistry } from '@/server/infra/external/provider-a';

// ✅ CERTO — só consume via BFF
// src/services/integrations.service.ts (client)
import { apiUrl, routesBack } from '@/config/back.routes';
const url = apiUrl(routesBack.integrations.providerA.company);
```

---

## O que mora em cada camada

### `src/config/` (client)

| Arquivo | Conteúdo | Quem consome |
|---|---|---|
| `env.ts` | Validação Zod de `NEXT_PUBLIC_*`. Expõe `getPublicEnv()` e constante `PUBLIC_ENV` | Tudo do client |
| `front.routes.ts` | Registry de rotas UI (`AppRouteDefinition[]`) | `<NavMain>`, `<Breadcrumb>`, `<TeamSwitcher>`, guards |
| `back.routes.ts` | Registry de endpoints BFF (`/api/v1/...`) + helpers `apiUrl()` | Services (`src/services/*`), MSW |
| `nav-config.ts` | Filtros visuais aplicados ao `front.routes` (esconder itens sem permissão) | `<NavMain>`, `<MobileNav>` |

```ts
// src/config/env.ts — padrão atual da skill
export const publicEnvSchema = z.object({
  NEXT_PUBLIC_APP_NAME: z.string().min(1).default('App Name'),
  NEXT_PUBLIC_API_URL: z.string().url().default(''),
  NEXT_PUBLIC_TENANT_HEADER: z.string().min(1).default('x-tenant-id'),
  NEXT_PUBLIC_APP_VARIANT: z.enum(['web', 'pwa']),
});

let cached: PublicEnv | null = null;
export function getPublicEnv(): PublicEnv { /* parse + cache */ }
export const PUBLIC_ENV: PublicEnv = getPublicEnv();  // falha no boot se inválido
```

### `src/server/config/` (BFF, server-only)

| Arquivo | Conteúdo | Quem consome |
|---|---|---|
| `env.ts` | Validação Zod de envs server-only (sem prefixo) + factories tipadas por provider | Route Handlers, controllers, infra |
| `external.routes.ts` | Registry de URLs de APIs externas + URL builders com `encodeURIComponent` | Adapters em `src/server/infra/external/*` |
| `auth-headers.ts` | Factory `authHeaders(provider) => HeadersInit` (external APIs) | Adapters que chamam APIs externas |
| `mail-env.ts`, `mailer.ts` | (opcional) Config específica de SMTP, RabbitMQ, etc. | MailService, Queues |

```ts
// src/server/config/env.ts — exemplo
const serverEnvSchema = z.object({
  DATABASE_URL: z.string().url(),
  JWT_SECRET: z.string().min(32),
  RABBITMQ_URL: z.string().url().optional(),
  PROVIDER_A_BASE_URL: z.string().url().default('https://provider-a.example.com'),
  PROVIDER_B_BASE_URL: z.string().url().optional(),
});

let cached: ServerEnv | null = null;
export function getServerEnv(): ServerEnv {
  if (cached) return cached;
  const parsed = serverEnvSchema.safeParse(process.env);
  if (!parsed.success) throw new ConfigurationException(parsed.error.message);
  return (cached = parsed.data);
}
```

### `src/server/config/external.routes.ts` (registries do BFF)

```ts
const BASE = {
  providerA:  getServerEnv().PROVIDER_A_BASE_URL,
  providerB:  getServerEnv().PROVIDER_B_BASE_URL ?? '',
};

export const externalRoutes = {
  providerA: {
    postalCode: (code: string)  => `${BASE.providerA}/postal-code/${encodeURIComponent(code)}`,
    company: (id: string) => `${BASE.providerA}/company/${encodeURIComponent(id)}`,
  },
  providerB: {
    client: (id: string) => `${BASE.providerB}/clients/${encodeURIComponent(id)}`,
  },
} as const;

export type ExternalRoutes = typeof externalRoutes;
```

Detalhes na skill `nextjs-bff`, references `environment-variables.md` e `external-routes.md` (por nome).

---

## Quem importa de quem

```text
components/, hooks/              ─┐
        │                        ├─→ src/config/* (client)
services/, store/                ─┘
                                  │
                                  ✗ nunca importam de src/server/**

src/app/(public|authenticated|platform)/
                                   ├─→ @/components, @/hooks (livre)
                                   └─→ @/server/** SOMENTE em server components
                                       (route handlers, server actions, metadata)

src/app/api/**/route.ts          ─┐
src/server/modules/**            ├─→ src/server/config/* + src/server/common/**
src/server/infra/**              ─┘             │
                                                ▼
                                       src/server/infra/external/**
                                       usa externalRoutes + authHeaders
                                                │
                                                ▼
                                       APIs externas (an external API, ...)
```

**Resumo**:

- `src/server/**` **nunca** importa de `src/components/`, `src/hooks/`, `src/services/`, `src/store/`. Server não depende de UI.
- `src/components/**`, `src/hooks/**`, `src/services/**`, `src/store/**` **nunca** importam de `src/server/**`. Client não toca segredos.
- `src/server/config/*` **nunca** importa de `src/config/*`. Cada camada tem o seu config.
- Route Handlers (`src/app/api/**/route.ts`) são server-only por construção — podem importar ambos os lados **do server**.

---

## Casos especiais

### Server Component dentro de `(authenticated)/`

```tsx
// src/app/(authenticated)/dashboard/page.tsx — Server Component
import { getPublicEnv } from '@/config/env';                  // OK: client config
import { getServerSession } from '@/server/modules/auth/auth.service';
                                                           // OK: server module

export default async function DashboardPage() {
  const env = getPublicEnv();                              // build-time
  const session = await getServerSession();                // server-only
  return <h1>Bem-vindo, {session.user.email}!</h1>;
}
```

Server Component **pode** importar `src/config/*` (é só env build-time, vai pro
bundle do client só se for inlineado — mas envs são objetos serializáveis, então
funciona). Server Component **pode** importar `src/server/**`.

### Server Action chamada por Client Component

```tsx
// src/app/(authenticated)/settings/actions.ts — 'use server'
'use server';
import { revalidateTag } from 'next/cache';
import { getServerEnv } from '@/server/config/env';         // OK
import { db } from '@/server/infra/db';                     // OK

export async function saveSettings(input: SettingsInput) {
  const env = getServerEnv();
  await db(env.DATABASE_URL).update(...).set(input);
  revalidateTag('settings');
}
```

Server Action vive no server — pode importar ambos os lados do server.

### Hook (client) não pode chamar `getServerEnv()`

```ts
// ERRADO — hook do client não tem acesso a segredos
'use client';
import { getServerEnv } from '@/server/config/env';         // build vai quebrar

export function useApi() {
  const env = getServerEnv();                                // ← vaza segredo
  ...
}

// CERTO — passar só o que o client precisa via BFF ou env pública
'use client';
import { PUBLIC_ENV } from '@/config/env';

export function useApi() {
  return PUBLIC_ENV.NEXT_PUBLIC_API_URL;
}
```

---

## Como aplicar este split num app novo

Checklist:

1. ✅ Criar `src/config/` com 4 arquivos padrão: `env.ts`, `front.routes.ts`, `back.routes.ts`, `nav-config.ts`
2. ✅ Criar `src/server/config/` com 3 arquivos padrão: `env.ts`, `external.routes.ts`, `auth-headers.ts`
3. ✅ Garantir que `tsconfig.json` tem `"@/server/*": ["src/server/*"]` e `"@/*": ["src/*"]`
4. ✅ Adicionar regra de lint (`no-restricted-imports` no ESLint) proibindo `import` de `@/server/**` em arquivos `'use client'`
5. ✅ Adicionar `ConfigurationException` em `src/server/common/exceptions/` e usar nos `*env.ts` quando Zod falhar
6. ✅ Adicionar `RepositoryHookService` no BFF: factory única para validar envs + retornar erro tipado

---

## Anti-patterns

❌ **Misturar envs no mesmo arquivo**:
```ts
// src/config/env.ts (ERRADO)
export const env = {
  NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL,
  DATABASE_URL: process.env.DATABASE_URL,                  // segredo no client!
};
```

❌ **Server importando de client config**:
```ts
// src/server/infra/db.ts (ERRADO)
import { PUBLIC_ENV } from '@/config/env';                  // server não precisa de NEXT_PUBLIC_*
```

❌ **Client importando de server config**:
```ts
// src/services/auth.service.ts (ERRADO)
import { getServerEnv } from '@/server/config/env';          // build quebra + vaza segredo
```

❌ **Adapter external misturando registry de rotas UI**:
```ts
// src/server/infra/external/external-api.ts (ERRADO)
import { routesBack } from '@/config/back.routes';          // server não deve depender de registry client
const url = routesBack.integrations.providerA.cep;          // conflita com externalRoutes
```

❌ **Path de API externa hardcoded em adapter**:
```ts
// ERRADO
const url = `https://provider-a.example.com/cep/v2/${cep}`;

// CERTO
import { externalRoutes } from '@/server/config/external.routes';
const url = externalRoutes.providerA.cep(cep);
```

❌ **Dois registries paralelos confundidos**:
- `front.routes.ts` (UI) ≠ `back.routes.ts` (BFF) ≠ `external.routes.ts` (adapters)
- Se você está misturando, releia esta página.

---

## Relação com as outras skills

| Skill | Onde ela vê o split |
|---|---|
| `frontend-architecture` (`SKILL.md`, Next variant) | Visão de **runtime layers** (Server Component vs Client Component) e onde mora cada config |
| [`env-layers.md`](env-layers.md) | Detalhe de **env vars em 3 camadas** (build-time, server-only, external) |
| [`route-registry.md`](route-registry.md) | **`front.routes.ts`** (UI) — registrado aqui |
| `nextjs-bff` — `environment-variables.md` + `external-routes.md` (por nome) | **`src/server/config/`** completo: env, external.routes, auth-headers, exceptions |
| `nextjs-bff` — `back-routes.md` (por nome) | **`back.routes.ts`** (BFF HTTP) — registrado aqui |
| `nextjs-bff` — `external-routes.md` (por nome) | **`src/server/config/external.routes.ts`** (adapters) — registrado aqui |
| `react` § "HTTP Routes" (por nome) | Como services/hooks client consomem `back.routes.ts` |
