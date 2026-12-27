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

# HTTP Routes — Back-end & Front-end

> **Escopo:** qualquer chamada HTTP do cliente para o BFF Next.js (ou para
> qualquer API interna). Cobre o registro de endpoints, a construção da URL,
> o wrapper de fetch e o consumo a partir de services/hooks.

## TL;DR

```
routesBack        →  define SOMENTE o path relativo do endpoint.
apiUrl()          →  combina path + URL base, normalizando barras.
fetchClient       →  wrapper único que faz fetch + valida Zod + trata erros.
service X.service →  consome fetchClient + routesBack, exporta funções tipadas.
hook useX         →  consome o service via TanStack Query, sem fetch/Zod.
```

**Nunca:** `fetch()` solto em hook/componente · string `/api/...` espalhada ·
`?a=1&b=2` concatenado · validação Zod no hook.

---

## 1. Por que dois registries (`routesBack` + `front.routes.ts`)

| Registry | Domínio | Conteúdo | Quem usa |
|---|---|---|---|
| `back.routes.ts` (legado; canônico: `config/routes/<backend>.routes.ts`) | API/HTTP | `routesBack` (paths), `apiUrl()`, `apiUrlWithParams()` | Cliente (fetch), testes, MSW handlers |
| `src/config/front.routes.ts` | UI/navegação | `appRoutes` (href + label + permission + scope) | Sidebar, links internos, middleware |

Misturar os dois é anti-pattern: UI links não devem ser passados para
`fetchClient`, e endpoints de API não devem ser usados como `href` em `<Link>`.

---

## 2. `routesBack` — endpoints do BFF

Centraliza todos os endpoints em `src/config/back.routes.ts`:

```ts
export const routesBack = {
  auth: {
    login: '/api/auth/login',
    password: {
      forgot: '/api/auth/password/forgot',
      reset:  '/api/auth/password/reset',
    },
  },
  {resource}: {
    list:    '/api/{resource}',
    create:  '/api/{resource}',
    findById: (id: string) => `/api/{resource}/${encodeURIComponent(id)}`,
    update:   (id: string) => `/api/{resource}/${encodeURIComponent(id)}`,
    subResource: (id: string) => `/api/{resource}/${encodeURIComponent(id)}/{sub-resource}`,
  },
  {parent}: {
    {child}: {
      update: (parentId: string, childId: string) =>
        `/api/{parent}/${encodeURIComponent(parentId)}/{child}/${encodeURIComponent(childId)}`,
    },
  },
} as const;
```

**Convenções (PR blocker):**
- Paths com `:id` viram **funções** que recebem o id e usam
  `encodeURIComponent`. Nunca `:id` literal no path final.
- Recursos do mesmo domínio ficam **agrupados** sob a mesma chave
  (`auth`, `{resource}`, `{other}`, ...).
- Tudo termina em `as const` para literais e inferência estrita.
- Endpoints fixos são strings puras — não concatenar.

---

## 3. `apiUrl()` + `apiUrlWithParams()`

```ts
const API_URL = process.env.NEXT_PUBLIC_API_URL ?? '';

export function apiUrl(path: string): string {
  const base = API_URL.replace(/\/$/, '');
  const clean = path.replace(/^\//, '');
  return base ? `${base}/${clean}` : `/${clean}`;
}
```

Regras:
- **Nunca** concatenar `API_URL + path` manualmente — `//` ou paths colados
  sem `/` quebram em produção.
- Para query params, use **`apiUrlWithParams`** (ou `URLSearchParams` no
  wrapper). Nunca `'?a=' + a + '&b=' + b` — espaços, `&` e acentos quebram
  isso sem encode.
- `API_URL` vazia = mesma origem (caso BFF monolítica do Next.js).

---

## 4. `fetchClient` — wrapper único

`src/infra/fetch/fetch-client.ts` é o **único** lugar onde `fetch()` é
chamado no cliente. Fornece:

- Validação Zod em **toda** resposta.
- `content-type: application/json` automático quando há body.
- Lançar `ApiError` tipado (categorias: `network`, `http`, `schema`).
- Suporte a `AbortSignal` para cancelamento.
- Suporte a `query` params via `URLSearchParams` (não concatenação).

```ts
// src/infra/fetch/fetch-client.ts
export async function fetchClient<TResponse>(
  path: string,
  options: {
    method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
    body?: Record<string, unknown>;
    schema: z.ZodType<unknown>;
    headers?: HeadersInit;
    signal?: AbortSignal;
    query?: Record<string, string | number | boolean | null | undefined>;
  },
): Promise<TResponse> { /* ... */ }
```

---

## 5. Service — `auth.service.ts` etc.

Services são a **única** camada que conhece `routesBack` + `fetchClient`.

```ts
// src/services/auth.service.ts
import { z } from 'zod';
import { routesBack } from '@/config/back.routes';
import { fetchClient } from './fetch/fetch-client';

const userSchema = z.object({
  id: z.string().uuid(),
  email: z.string().email(),
  // ...
});
const userResponseSchema = z.object({ data: z.object({ user: userSchema }) });

export type AuthUser = z.infer<typeof userSchema>;
export type AuthResponse = z.infer<typeof userResponseSchema>;

export const authService = {
  login(email: string, password: string) {
    return fetchClient<AuthResponse>(
      routesBack.auth.login,
      {
        method: 'POST',
        schema: userResponseSchema,
        body: { email, password },
      },
    );
  },

  requestPasswordReset(email: string) {
    return fetchClient(
      routesBack.auth.password.forgot,
      { method: 'POST', schema: acceptedResponseSchema, body: { email } },
    );
  },
};
```

**Convenções:**
- Schemas Zod ficam **co-localizados** com o service que os consome.
- Tipos são derivados via `z.infer<typeof schema>`.
- Service **não** conhece `useQuery`/`fetch` direto — ele só retorna a promise.

---

## 6. Hook — fine wrapper TanStack Query

```ts
// src/hooks/useCurrentUser.ts
import { useQuery } from '@tanstack/react-query';
import { authService } from '@/services/auth.service';

export function useCurrentUser() {
  return useQuery({
    queryKey: QueryKeys.auth.me,
    queryFn: () => authService.me(),
    staleTime: 5 * 60 * 1000,
  });
}
```

Regras (do skill `react`):
- **Não** chamar `fetch` no hook.
- **Não** validar Zod no hook (já foi feito no service).
- **Não** criar query keys inline — usar `QueryKeys.*` em
  `src/lib/constants/query-keys.ts`.

---

## 7. Adicionando um novo endpoint — checklist

1. **Backend**: criar `src/app/api/<domínio>/<recurso>/route.ts` (Route
   Handler) + Controller + Service + schemas Zod no backend.
2. **Registro**: adicionar a entrada em `routesBack.<domínio>` em
   `src/config/back.routes.ts`. Função para path com id.
3. **Wrapper**: nada — `fetchClient` já cobre.
4. **Service**: criar `src/services/<domínio>.service.ts` com a função que
   chama `fetchClient(routesBack.<domínio>.<recurso>, ...)`.
5. **QueryKeys**: adicionar a chave em `src/lib/constants/query-keys.ts`.
6. **Hook**: criar `src/hooks/use<Recurso>.ts` chamando `useQuery` →
   `<service>`.
7. **Teste**: adicionar teste unitário (`*.service.test.ts`) usando MSW para
   mockar o endpoint.

---

## 8. Anti-patterns (PR blocker)

- ❌ `fetch('/api/{resource}/123')` direto em hook ou componente.
- ❌ `'/api/{resource}/' + id` — concat manual de path.
- ❌ `'?page=1&limit=' + limit` — concat de query.
- ❌ Validar Zod no hook (deve ser no service).
- ❌ Schemas duplicados (frontend e backend mantendo o mesmo contrato).
- ❌ Path com `:id` literal — sempre função com `encodeURIComponent`.
- ❌ Importar `routesBack` em componente — só services/hooks.
- ❌ Misturar `routesBack` (API) com `appRoutes` (UI) — são domínios
  diferentes.

---

## 9. Estrutura de pastas esperada

```
src/
├── config/
│   ├── back.routes.ts      ← routesBack + apiUrl()
│   └── front.routes.ts     ← appRoutes (UI/navegação)
├── services/
│   ├── fetch/
│   │   ├── fetch-client.ts ← único lugar que chama fetch()
│   │   └── api-error.ts    ← ApiError tipado
│   ├── auth.service.ts
│   ├── {resource}.service.ts
│   └── ...
├── hooks/
│   ├── useCurrentUser.ts
│   └── ...
├── lib/
│   └── constants/
│       └── query-keys.ts   ← constantes de query keys
└── types/
    └── fetch/              ← schemas compartilhados (opcional)
```