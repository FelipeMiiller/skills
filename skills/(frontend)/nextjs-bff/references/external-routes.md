# External Routes — registry de APIs externas (server-side)

> Toda chamada do BFF para uma API externa (external APIs, etc.) passa por um **registry centralizado** em
> `src/server/config/external.routes.ts`. É o análogo server-side do
> `config/routes/<backend>.routes.ts` registry (que vive em `src/config/routes/<backend>.routes.ts` e serve ao
> **client**).
>
> A analogia:
>
> | Registry | Quem define | Quem consome | Onde |
> |---|---|---|---|
> | `config/routes/<backend>.routes.ts` registry | Paths dos endpoints que o **BFF expõe** | **Client** (services) | `src/config/routes/<backend>.routes.ts` |
> | `externalRoutes` | Paths/endpoints de APIs **externas** que o BFF chama | **Server** (adapters em `infra/external/`) | `src/server/config/external.routes.ts` |

---

## 1. Por que um registry separado

Sem registry, cada adapter (`infra/external/external-api.ts`,
`alterdata.ts`, ...) tem que conhecer:
- A **base URL** do provedor (vem de env ou hardcoded).
- Os **paths** dos endpoints.
- A composição (`base + path + id` + encode).

Problemas:
- ❌ **Concatenação manual** espalhada (`${base}${path}${id}` sem encode).
- ❌ **Base URL duplicada** entre arquivos.
- ❌ **Paths órfãos** sem fonte de verdade — refactor quebra silenciosamente.
- ❌ **Impossível testar** sem mockar env e strings.

Com `externalRoutes`:
- ✅ **Única fonte** de paths e base URLs.
- ✅ **Encode** centralizado (`encodeURIComponent`).
- ✅ **Versionamento explícito** por provedor.
- ✅ **Mockável** — testes trocam o registry.

---

## 2. Estrutura

```
src/server/config/
├── external.routes.ts       ← registry de APIs externas (este doc)
├── env.ts                   ← parser de process.env com Zod
└── tenant.ts                ← helpers de tenant context (futuro)
```

`src/server/config/` é **sibling** de `src/server/{modules,infra,common}/`.
Pode ser importado por qualquer um dos três (mas principalmente por
`infra/external/`).

---

## 3. O registry

```ts
// src/server/config/external.routes.ts
const PROVIDERS = {
  brasilApi:   { baseUrl: process.env.BRASIL_API_BASE_URL   ?? 'https://brasilapi.com.br/api',  apiKey: undefined },
  alterdata:   { baseUrl: process.env.ALTERDATA_BASE_URL   ?? 'https://api.alterdata.com.br/v1', apiKey: process.env.ALTERDATA_API_KEY },
  sysop:       { baseUrl: process.env.SYSOP_BASE_URL       ?? 'https://api.sysop.com.br/v2',   apiKey: process.env.SYSOP_API_KEY },
  riocard:     { baseUrl: process.env.RIOCARD_BASE_URL     ?? 'https://api.riocard.com.br/v1', apiKey: process.env.RIOCARD_API_KEY },
} as const;

export const externalRoutes = {
  brasilApi: {
    cep:   (cep: string)        => `${PROVIDERS.brasilApi.baseUrl}/cep/v2/${encodeURIComponent(cep)}`,
    cnpj:  (cnpj: string)       => `${PROVIDERS.brasilApi.baseUrl}/cnpj/v1/${encodeURIComponent(cnpj)}`,
    // banker, fipe, holidays, ...
  },
  alterdata: {
    client: (id: string)        => `${PROVIDERS.alterdata.baseUrl}/clients/${encodeURIComponent(id)}`,
    post:   (clientId: string, postId: string) =>
      `${PROVIDERS.alterdata.baseUrl}/clients/${encodeURIComponent(clientId)}/posts/${encodeURIComponent(postId)}`,
  },
  sysop: {
    occurrence: (id: string)    => `${PROVIDERS.sysop.baseUrl}/occurrences/${encodeURIComponent(id)}`,
  },
  riocard: {
    card: (cardNumber: string)  => `${PROVIDERS.riocard.baseUrl}/cards/${encodeURIComponent(cardNumber)}`,
  },
} as const;

export type ExternalProvider = keyof typeof PROVIDERS;
```

**Convenções (PR blocker):**

- Paths com parâmetro viram **função** que recebe o id e usa
  `encodeURIComponent`. Nunca `:id` literal no path final.
- `baseUrl` lido de `process.env` (com fallback) **uma vez** no topo do
  arquivo. Não em cada adapter.
- `apiKey` quando aplicável — passado pro `fetchClient` server-side
  como header (`Authorization: Bearer ...`).
- Tudo termina em `as const` pra inferência estrita.
- Endpoints fixos são **funções puras** que retornam URL completa — o
  adapter só chama e fetch.

---

## 4. Helpers de URL (opcional mas recomendado)

```ts
// src/server/config/external.routes.ts (continuação)

/**
 * Compõe URL com query params tipados, normalizando encoding.
 */
export function externalUrlWithParams(
  url: string,
  query?: Record<string, string | number | boolean | null | undefined>,
): string {
  if (!query) return url;
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value !== null && value !== undefined) params.append(key, String(value));
  }
  const qs = params.toString();
  return qs ? `${url}?${qs}` : url;
}

/**
 * Headers de auth por provedor.
 */
export function authHeaders(provider: ExternalProvider): HeadersInit {
  const apiKey = PROVIDERS[provider].apiKey;
  return apiKey ? { Authorization: `Bearer ${apiKey}` } : {};
}
```

---

## 5. Consumo em `infra/external/`

```ts
// src/server/infra/external/external-api.ts
import { z } from 'zod';
import { externalRoutes, externalUrlWithParams, authHeaders } from '@/server/config/external.routes';
import { fetchClient } from '@/server/common/http/fetch-client';

const CnpjSchema = z.object({
  cnpj: z.string(),
  razao_social: z.string(),
  // ...
});

export async function fetchCnpj(cnpj: string) {
  return fetchClient({
    input: externalRoutes.brasilApi.cnpj(cnpj),     // ← registry, não concat
    init: {
      method: 'GET',
      headers: { ...authHeaders('brasilApi'), Accept: 'application/json' },
    },
    schema: CnpjSchema,
    timeoutMs: 5_000,
  });
}
```

Regras:

- ✅ Adapter **só** importa `externalRoutes` + `authHeaders(provider)`.
- ✅ Schema Zod do response **co-localizado** com a função.
- ✅ Timeout/retry **por função** (não global).
- ❌ Adapter importa `process.env.BRASIL_API_BASE_URL` direto.
- ❌ Adapter concatena path manualmente.
- ❌ Adapter conhece domínio (`Client`, `Posto`).

---

## 6. Adicionando um novo provedor — checklist

1. **Env**: adicionar `XXX_BASE_URL` e (se houver) `XXX_API_KEY` em
   `.env.example` + `config/env.ts` (parse Zod).
2. **Registry**: adicionar entrada em `PROVIDERS` + os endpoints em
   `externalRoutes` no arquivo `src/server/config/external.routes.ts`.
3. **Adapter**: criar `src/server/infra/external/{provedor}.ts` com as
   funções que consomem `externalRoutes.{provedor}.*` + Zod schemas.
4. **Service**: expor no `modules/{feature}/{feature}.service.ts` que
   precisa — service chama adapter, faz mapeamento para domínio.
5. **Teste**: `infra/external/__test__/{provedor}.test.ts` com MSW
   mockando o endpoint.

---

## 7. Diferença de `config/routes/<backend>.routes.ts` registry (client)

| Aspecto | `config/routes/<backend>.routes.ts` registry (client) | `externalRoutes` (server) |
|---|---|---|
| Onde | `src/config/routes/<backend>.routes.ts` | `src/server/config/external.routes.ts` |
| Quem define | Paths que o **BFF expõe** | Paths de APIs **externas** que o BFF chama |
| Quem consome | Services em `src/communication/<module>/*` | Adapters em `src/server/infra/external/*` |
| Base URL | `per-backend public env in `config/backends.ts` (`''` = same origin)` (mesma origem) | `process.env.XXX_BASE_URL` (provedor externo) |
| Auth | Cookie de sessão | `Authorization: Bearer ${API_KEY}` por provedor |
| Mock | MSW handlers | MSW handlers (mesma lib) |
| Versionamento | Prefixo `/api/v1/` (BFF) | Sufixo `/v1`, `/v2` no path do provedor |

> **Regra de ouro**: se a chamada sai do **cliente** para o BFF →
> `config/routes/<backend>.routes.ts` registry. Se sai do **BFF** para fora → `externalRoutes`. Os dois
> registries **nunca** se cruzam.

---

## 8. Anti-patterns (PR blocker)

- ❌ `fetch(\`${process.env.BRASIL_API_BASE_URL}/cep/v2/${cep}\`)` em
  qualquer lugar que não seja `external.routes.ts`.
- ❌ Adapter em `infra/external/` que conhece env vars de outro provedor.
- ❌ `as any` no schema Zod do response — perde validação.
- ❌ Path com `:id` literal — sempre função com `encodeURIComponent`.
- ❌ Concatenar `?a=1&b=2` manual — sempre `URLSearchParams`.
- ❌ Hardcoded API key em código — sempre `process.env.XXX_API_KEY`.
- ❌ Adapter que retorna entidade de domínio (`Client`, `Posto`).

---

## 9. Migração do código atual

Hoje, `src/modules/integrations/brasil-api.service.ts` tem a base URL
hardcoded via `getBrasilApiEnv()` e concatena path manualmente
(`/cep/v2/${...}`). Migração proposta (ADR-0003):

1. Mover `brasil-api.service.ts` → `src/server/infra/external/external-api.ts`.
2. Criar `src/server/config/external.routes.ts` com `brasilApi.cep()` /
   `brasilApi.cnpj()`.
3. Reescrever `brasil-api.service.ts` (novo) para consumir
   `externalRoutes.brasilApi.cnpj(cnpj)` em vez de
   `${baseUrl}/cnpj/v1/${id}`.
4. Adicionar `alterdata`, `sysop`, `riocard` ao mesmo registry quando
   os adapters entrarem.

> **Status**: a documentação entra primeiro (esta skill); a migração
> física fica pra ADR-0003.