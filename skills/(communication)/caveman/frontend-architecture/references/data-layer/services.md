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

# Services — Estrutura `index.ts` + `schema.ts` + `*.service.ts`

> Toda chamada HTTP do **client** para o BFF passa por um service em
> `src/services/`. Cada service vive em uma pasta própria com
> layout padronizado.

## Hierarquia

A regra:

| Pasta                       | O que vai                                              | Quem importa                          |
| --------------------------- | ------------------------------------------------------ | ------------------------------------- |
| `src/infra/fetch/`          | Wrapper único de `fetchClient` + Zod + `ApiError`       | services (de recurso)                 |
| `src/infra/reactQuery/`     | `QueryClient` factory + `Provider` + persister         | `<Providers>` (root)                  |
| `src/services/<recurso>/`   | Service por recurso (clients, posts, auth, ...)         | hooks apenas (componentes nunca importam service) |

`infra/` guarda **infraestrutura transversal** do client (consumida por
vários services / hooks). `services/<recurso>/` guarda **lógica de
negócio do client** por domínio.

```text
src/infra/
├── fetch/                       ← wrapper único de fetch + Zod + ApiError
│   ├── index.ts                 ← entrypoint público (exporta fetchClient, ApiError, etc)
│   ├── fetch-client.ts          ← implementação
│   ├── api-error.ts             ← class ApiError + ApiErrorKind
│   ├── query-params.ts          ← URL builder
│   ├── auth.ts                  ← helpers de cookie + refresh token
│   ├── validate-path-param.ts   ← exporta validatePathParam
│   └── __test__/
│       └── index.test.ts
│
└── reactQuery/                  ← QueryClient factory + Provider
    ├── index.ts
    ├── get-query-client.ts
    ├── persister.ts (opcional)
    ├── provider.tsx
    ├── useQuerySync.ts
    └── __test__/

src/services/
├── auth/                        ← service de autenticação
│   ├── index.ts                 ← PUBLIC API (authService, GetMe, SignOut, types)
│   └── schema.ts                ← Zod schemas (request + response)
│
└── <recurso>/                  ← outros services (clients, posts, etc.)
    ├── index.ts
    └── schema.ts
```

## Padrão: 1 service = 1 pasta + 3 arquivos

### `schema.ts` — Zod schemas

**Tudo** que entra ou sai do BFF tem um schema. Schemas ficam em
`schema.ts` para isolar validação de implementação.

```typescript
// src/services/auth/schema.ts
import { z } from 'zod';

export const userSchema = z.object({
  id: z.string().uuid(),
  email: z.string().email(),
  displayName: z.string(),
  avatarUrl: z.string().nullable(),
  status: z.enum(['active', 'invited', 'suspended', 'deleted']),
});
export type AuthUser = z.infer<typeof userSchema>;

export const userResponseSchema = z.object({
  data: z.object({ user: userSchema }),
});

export const acceptedResponseSchema = z.object({
  data: z.object({ accepted: z.literal(true) }),
});

// Inputs (body, query, path param)
export const resetTokenSchema = z.string().min(20, 'Token inválido ou expirado.');
```

### `<recurso>.service.ts` — implementação

Usa `fetchClient` (de `@/infra/fetch`) + schemas (de `./schema`) +
`routesBack` (de `@/config/back.routes`).

```typescript
// src/services/auth/auth.service.ts
import { z } from 'zod';
import { routesBack } from '@/config/back.routes';
import { fetchClient, validatePathParam } from '@/infra/fetch';

import {
  userResponseSchema,
  acceptedResponseSchema,
  resetResponseSchema,
  logoutResponseSchema,
  resetTokenSchema,
} from './schema';

export type AuthResponse = z.infer<typeof userResponseSchema>;

export const authService = {
  login(email: string, password: string) {
    return fetchClient<AuthResponse>(routesBack.auth.login, {
      method: 'POST',
      schema: userResponseSchema,
      body: { email, password },
    });
  },
  // ...register, requestPasswordReset, resetPassword, getMe, signOut
};
```

### `index.ts` — public API

**Único** arquivo importado de fora da pasta. Re-exporta a service,
aliases (GetMe/SignOut), e tipos.

```typescript
// src/services/auth/index.ts
import { authService } from './auth.service';

export { authService };
export type { AuthResponse } from './auth.service';
export type { AuthUser } from './schema';

// Aliases PascalCase para hooks de UI
export const GetMe = authService.getMe;
export const SignOut = authService.signOut;
```

**Regra (PR blocker):** NUNCA importe de `./auth.service` ou `./schema`
de fora da pasta `auth/`. Sempre de `@/services/auth`. Esses são
detalhes de implementação que podem ser refatorados sem quebrar
consumidores.

## Como usar nos hooks

```typescript
// src/hooks/use-session.ts (client)
import { GetMe, type AuthResponse } from '@/services/auth';

export function useSession() {
  return useQuery<AuthResponse>({
    queryKey: ['session', 'me'],
    queryFn: () => GetMe(),
  });
}
```

O hook **não** sabe:
- Qual schema é validado (fica no service)
- Qual é o path do BFF (fica no `routesBack`)
- Que `fetchClient` é o transporte (fica no service)

O hook só conhece a **função** exposta e o **tipo** de retorno.

## Onde mora cada coisa

| Conceito | Mora em | Quem importa |
|---|---|---|
| **fetch wrapper** (fetch + Zod + ApiError) | `@/infra/fetch` | services |
| **Schemas Zod** (request/response/input) | `<service>/schema.ts` | service.ts do mesmo service |
| **Implementação** (métodos do service) | `<service>/<service>.service.ts` | só `index.ts` do mesmo service |
| **Public API** (re-exports + aliases) | `<service>/index.ts` | hooks, components, outros services |
| **Routes** (`/api/auth/login` etc.) | `@/config/back.routes` | services |
| **Tipos de domínio** (ex.: `AuthUser`) | `<service>/schema.ts` | service + index + consumidores |

## Testes por camada

```
src/services/auth/__test__/
├── auth.service.test.ts        ← mocka fetchClient, testa cada método isolado
└── schema.test.ts             ← testes diretos nos schemas Zod
```

Veja a skill `react`, reference `testing.md` (por nome), para setup completo + faker.

## Quando criar um service novo

1. **Identifica o recurso BFF** em `src/config/back.routes` (já deve
 existir via `nextjs-bff`).
2. **Cria pasta** `src/services/<recurso>/` com 3 arquivos.
3. **`schema.ts`**: define request/response/input schemas.
4. **`<recurso>.service.ts`**: implementa métodos que usam
 `fetchClient` + `routesBack` + schemas.
5. **`index.ts`**: re-exporta a service, aliases e tipos.
6. **Consumidores** (hooks apenas; componentes consomem hooks) importam só de
 `@/services/<recurso>`.
7. **Testes** em `__test__/<recurso>.service.test.ts` (msw + faker).

## Anti-patterns (PR blocker)

- ❌ Service com `fetch()` direto (use `fetchClient`).
- ❌ `URLSearchParams` ou string concatenation de path no service
 (use `routesBack`).
- ❌ Service sem schema Zod — adicione input validation via
 `bodySchema`/`querySchema` no `fetchClient`.
- ❌ Zod validation dentro de hook/componente (fica no service ou
 `formatZodIssues`).
- ❌ Importar de `@/services/auth/auth.service` direto de fora da
 pasta `auth/`. Sempre `@/services/auth`.
- ❌ Misturar `routesBack` (HTTP) com `appRoutes` (UI) — domínios
 diferentes.

## Cross-references

- [`http-routes.md`](http-routes.md) — `routesBack` registry + `apiUrl()`
- `react` — `testing.md` (por nome): faker para fixtures, MSW, supertest
- `nextjs-bff` — `testing.md` (por nome): testes no server-side
- SKILL.md → "HTTP Routes" e "State Management"