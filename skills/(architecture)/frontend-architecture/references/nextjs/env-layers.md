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

# Env Vars em camadas

## 3 camadas

| Camada | Onde mora | Onde é parseada | Quem acessa |
|---|---|---|---|
| **Build-time** (`NEXT_PUBLIC_*`) | `process.env.NEXT_PUBLIC_*` | `src/config/env.ts` (Zod) | Client + Server (inlineada no bundle) |
| **Server-only** | `process.env.*` | `src/server/config/env.ts` (Zod) | Apenas `src/server/**` |
| **External providers** | `externalRoutes` registry | `src/server/config/external.routes.ts` | Apenas `src/server/**` (adapters em `infra/external/`) |

## Regra

- Vai pro client → prefixo `NEXT_PUBLIC_`.
- É segredo (DB URL, API key, JWT secret) → **nunca** `NEXT_PUBLIC_*`.

## Padrão de implementação

Ambos os lados usam o mesmo padrão:

1. **Schema Zod** declarando todas as variáveis com tipos e defaults
2. **Getter cacheado** (`getPublicEnv()` no client, `getServerEnv()` no server)
3. **`ConfigurationException`** quando o schema falhar (skill `nextjs-bff`)
4. **Constante exportada** opcional (`PUBLIC_ENV`) para acesso síncrono
   após validação no boot

## Exemplo — env client (build-time)

```ts
// src/config/env.ts
import { z } from "zod";
import { ConfigurationException } from "@/server/common/exceptions/configuration.exception";

const publicEnvSchema = z.object({
  NEXT_PUBLIC_APP_NAME: z.string().min(1).default("App Name"),
  NEXT_PUBLIC_APP_BASE_URL: z.string().url().default("http://localhost:3000"),
  NEXT_PUBLIC_API_URL: z.string().optional().default(""),
  NEXT_PUBLIC_TENANT_HEADER: z.string().min(1).default("x-tenant-id"),
  NEXT_PUBLIC_APP_VARIANT: z.enum(["web", "pwa"]).default("web"),
});

export type PublicEnv = z.infer<typeof publicEnvSchema>;

let cached: PublicEnv | null = null;

export function getPublicEnv(): PublicEnv {
  if (cached) return cached;

  const input = {
    NEXT_PUBLIC_APP_NAME: process.env.NEXT_PUBLIC_APP_NAME,
    NEXT_PUBLIC_APP_BASE_URL: process.env.NEXT_PUBLIC_APP_BASE_URL,
    NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL,
    NEXT_PUBLIC_TENANT_HEADER: process.env.NEXT_PUBLIC_TENANT_HEADER,
    NEXT_PUBLIC_APP_VARIANT: process.env.NEXT_PUBLIC_APP_VARIANT,
  };

  const parsed = publicEnvSchema.safeParse(input);
  if (!parsed.success) {
    throw new ConfigurationException(
      `As variáveis NEXT_PUBLIC_* não estão configuradas corretamente: ${JSON.stringify(
        parsed.error.flatten().fieldErrors
      )}`
    );
  }

  cached = parsed.data;
  return cached;
}

export const PUBLIC_ENV: PublicEnv = getPublicEnv();
```

## Exemplo — env server (server-only)

```ts
// src/server/config/env.ts
import { z } from "zod";
import { ConfigurationException } from "@/server/common/exceptions/configuration.exception";

const serverEnvSchema = z.object({
  GOOGLE_CLIENT_ID: z.string().min(1),
  GOOGLE_CLIENT_SECRET: z.string().min(1),
  GOOGLE_CALLBACK_URL: z.string().url(),
  SESSION_SECRET: z.string().min(32),
  TRIAL_DAYS: z.coerce.number().int().min(0).max(365).default(10),
});

export type ServerEnv = z.infer<typeof serverEnvSchema>;

export function getServerEnv(): ServerEnv {
  const parsed = serverEnvSchema.safeParse(process.env);
  if (!parsed.success) {
    throw new ConfigurationException(
      `As variáveis do servidor não estão configuradas: ${JSON.stringify(
        parsed.error.flatten().fieldErrors
      )}`
    );
  }
  return parsed.data;
}
```

Para múltiplos grupos (auth, mail, ai, ...) o padrão é um schema + getter
por grupo:

```ts
const mailEnvSchema = z.object({ ... }).superRefine(...);
export function getMailEnv(): MailEnv { ... }
```

## Acesso no código

| Camada | Como acessar |
|---|---|
| Client (build-time) | `import { PUBLIC_ENV } from "@/config/env"` (síncrono) **ou** `getPublicEnv()` (com cache) |
| Server | `import { getServerEnv } from "@/server/config/env"` (chamado **uma vez** no boot do módulo) |
| External provider | `import { externalRoutes } from "@/server/config/external.routes"` (síncrono) |

> Server getters são chamados **uma vez** no boot do módulo (lazy init).
> Depois disso, o objeto cacheado é reutilizado.

## Anti-patterns

❌ `process.env.SECRET` em `src/components/` ou `src/hooks/`
❌ `NEXT_PUBLIC_DATABASE_URL` — vaza segredo pro client
❌ Acessar `process.env` sem validação Zod no boot
❌ Acessar env direto no adapter — sempre via `externalRoutes`
❌ Re-validar a cada chamada (`safeParse` em todo request) — cacheie no boot
❌ Misturar variáveis secretas com `NEXT_PUBLIC_*` no mesmo schema
❌ Esquecer `ConfigurationException` — erro genérico sem contexto de campo