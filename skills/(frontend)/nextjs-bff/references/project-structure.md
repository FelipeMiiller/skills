# Project Structure — BFF (server-only)

> Estrutura canônica de `src/server/**` — toda a lógica que **não pode**
> rodar no browser (controllers, services, DB, adapters externos, auth
> strategies, exceptions, etc.).
>
> A parte client-side (UI, hooks, services client-facing, registries de
> navegação) é descrita em
> [`react/references/project-structure.md`](../../react/references/project-structure.md).
> Os dois arquivos são sincronizados.

---

## Visão geral

```
src/
├── app/                        ← App Router (server + client components)
├── components/                 ← UI components (client)
├── hooks/                      ← custom hooks (client)
├── services/                   ← client-facing services (fetchClient)
├── types/                      ← Zod contracts compartilhados
├── lib/                        ← utils client/server-agnostic
├── config/                     ← registries client-facing (front.routes + routes/<backend>.routes + env build-time)
│   ├── front.routes.ts         ← appRoutes — UI navigation
│   ├── routes/<backend>.routes.ts          ← backend route registry — paths dos endpoints do BFF
│   └── env.ts                  ← ⬅ parser de NEXT_PUBLIC_* com Zod (inlined no build)
└── server/                     ← ⬅ TUDO server-only vive aqui
    │
    ├── config/                 ← registries server-side (externalRoutes, env boot-time, tenant)
    │   ├── external.routes.ts  ← ⬅ paths de APIs externas (external APIs)
    │   ├── env.ts              ← ⬅ parser de process.env server-only com Zod (boot)
    │   └── tenant.ts           ← helpers de tenant context (futuro)
    │
    ├── modules/                ← BFF business logic (regras de domínio)
    │   ├── auth/
    │   │   ├── auth.controller.ts
    │   │   ├── auth.service.ts
    │   │   ├── auth.schema.ts
    │   │   ├── session.service.ts
    │   │   ├── password.service.ts
    │   │   └── passport.ts
    │   ├── clients/
    │   │   ├── clients.controller.ts
    │   │   ├── clients.service.ts
    │   │   └── __test__/
    │   ├── collaborators/
    │   ├── posts/
    │   ├── schedules/
    │   ├── operations/
    │   ├── addresses/
    │   ├── platform/
    │   ├── integrations/
    │   ├── trial/
    │   ├── health/
    │   ├── ai/                 ← IA Assistiva 
    │   └── types/              ← BFF-only types (não compartilhados com UI)
    │
    ├── infra/                  ← ⬅ adapters para o mundo externo
    │   ├── db/                 ← Drizzle + pg pool
    │   │   ├── index.ts        ← pg pool, drizzle client
    │   │   ├── schema.ts       ← todas as tabelas
    │   │   ├── migrations/     ← drizzle output
    │   │   └── __test__/
    │   ├── auth/               ← Passport strategies, OAuth (Google), JWT helpers
    │   │   ├── passport.ts
    │   │   ├── google.strategy.ts
    │   │   └── token.ts
    │   ├── mail/               ← nodemailer transport
    │   │   ├── transport.ts
    │   │   └── templates/
    │   ├── external/           ← integrações externas (external APIs)
    │   │   ├── external-api.ts
    │   │   ├── alterdata.ts
    │   │   └── sysop.ts
    │   └── storage/            ← S3/files (quando existir)
    │
    └── common/                 ← ⬅ cross-cutting server-only
        ├── exceptions/         ← Exception class, ApiError
        ├── http-status/        ← HTTP_STATUS constants
        ├── logger/             ← logger tipado (pino, winston, etc.)
        ├── config/             ← env parsing + validação (Zod)
        └── types/              ← tipos compartilhados entre modules e infra
```

---

## Regra de ouro

> **`modules/` = regras de negócio** (o domínio).
> **`infra/` = adapters para o mundo externo** (DB, SMTP, OAuth, APIs).
> **`common/` = peças reutilizáveis que não pertencem a nenhum dos dois**
> (exceptions, http status, logger, error types).
> **`config/` = registries server-side** (paths de APIs externas, env parsing, tenant context).

| Pergunta | Resposta |
|---|---|
| "Onde coloco a regra `if (coberturaEmAndamento) {...}`?" | `modules/{feature}/{feature}.service.ts` |
| "Onde coloco a query Drizzle `db.select().from(posts)`?" | `modules/{feature}/{feature}.service.ts` chamando o pool de `infra/db` |
| "Onde configuro o pool do Postgres?" | `infra/db/index.ts` |
| "Onde coloco a chamada HTTP para an external API?" | `infra/external/external-api.ts` (adapter), consumida por `modules/{feature}/{feature}.service.ts` |
| "Onde ficam os paths/base URLs das APIs externas?" | `server/config/external.routes.ts` (registry `externalRoutes`) — análogo server-side de `config/routes/<backend>.routes.ts` registry |
| "Onde fica a classe `Exception`?" | `server/common/exceptions/exceptions.ts` |
| "Onde ficam os códigos HTTP?" | `server/common/http-status/http-status-codes.ts` |
| "Onde fica o parser de env **server-only** (Zod)?" | `server/config/env.ts` — fail-fast no boot |
| "Onde fica o parser de env **client-side** `NEXT_PUBLIC_*` (Zod)?" | `src/config/env.ts` — fail-fast no build (inlined) |

---

## `config/` — registries (em **dois** lugares)

Há **dois** `config/` no projeto, cada um com escopo próprio:

### `src/config/` (raiz — client-facing)

```
config/
├── front.routes.ts       ← appRoutes — UI navigation registry
├── routes/<backend>.routes.ts        ← backend route registry — paths dos endpoints que o BFF expõe (consumido pelo client)
└── env.ts                ← ⬅ parser de NEXT_PUBLIC_* com Zod (inlined no build)
```

Tudo aqui pode ser importado pelo **client** (componentes, hooks,
services em `src/communication/`). `env.ts` valida as vars `NEXT_PUBLIC_*`
no momento do build — falha de configuração é detectada antes do
deploy.

### `src/server/config/` (server-only — sibling de modules/infra/common)

```
config/
├── external.routes.ts          ← externalRoutes (paths de APIs externas)
├── env.ts                      ← parser de process.env server-only com Zod (fail-fast no boot)
└── tenant.ts                   ← helpers de tenant context (futuro)
```

Regra: **`config/` é sibling** de `modules/`, `infra/`, `common/`. Pode
ser importado por qualquer um dos três (mas principalmente por
`infra/external/`, que consome `externalRoutes`).

> **Diferença de `src/config/`** (na raiz do `src/`): o `config/` da
> raiz é client-facing — `front.routes.ts` (UI navigation),
> `routes/<backend>.routes.ts` (registry HTTP que o client consome via `fetchClient`)
> e `env.ts` (parser de `NEXT_PUBLIC_*` no build). O `config/` dentro de
> `server/` é server-facing — paths de APIs que **o BFF chama** e parser
> de env server-only no boot. Não confunda os dois.

Detalhes em [`external-routes.md`](external-routes.md).

---

## `modules/{feature}/`

Cada feature de negócio fica em `src/server/modules/{feature}/`. Estrutura
típica:

```
modules/auth/
├── auth.controller.ts      ← Route Handler adapter — valida input, chama service
├── auth.service.ts         ← regras de negócio, chama infra (db, external, mail)
├── auth.schema.ts          ← Zod schemas (request + response)
├── session.service.ts      ← se a feature tiver sub-serviços
├── password.service.ts
├── passport.ts             ← pode morar aqui OU em infra/auth/ (ver abaixo)
├── components/             ← Server Components consumidos pela feature
└── __test__/
    ├── auth.service.test.ts
    ├── auth.controller.test.ts
    └── fixtures/
```

### Quando algo sai de `modules/` e vai para `infra/`?

**`modules/`** quando:
- É regra de negócio específica de um domínio (cobertura, escala, ponto).
- Compõe múltiplos adapters para entregar um caso de uso.
- Faz validação de negócio (ex.: "esse colaborador pode cobrir esse turno?").

**`infra/`** quando:
- É setup técnico (pool, transport, client).
- É adapter genérico para um serviço externo (pode ser reutilizado por
  várias features sem mudança).
- **Não conhece** nenhum conceito de domínio — recebe IDs, retorna DTOs
  crus.

Exemplo:

```
✅ modules/cobertura/cobertura.service.ts chama infra/db/index.ts para query
✅ modules/auth/auth.service.ts chama infra/mail/transport.ts para enviar e-mail
❌ modules/auth/auth.service.ts abre o pool do Postgres direto
❌ infra/external/external-api.ts conhece a entidade "colaborador"
```

### `passport.ts` — fronteira cinzenta

Há uma decisão de projeto: **a config do Passport pode viver em
`modules/auth/passport.ts` ou em `infra/auth/passport.ts`**.

Regra adotada:

- **`infra/auth/passport.ts`** → contém apenas as **strategies**
  genéricas (Google OAuth, JWT, etc.) — pure tech, sem regra de negócio.
- **`modules/auth/passport.ts`** → contém a **montagem** das strategies no
  `passport.use(...)` que sabe como encontrar/criar usuário (regra de
  domínio).
- Se a strategy for "qualquer coisa técnica" (ex.: validar JWT
  assinado), vai para `infra/`.
- Se ela precisa chamar `userService.findOrCreate(...)`, fica em
  `modules/`.

---

## `infra/db/` — Drizzle

```
infra/db/
├── index.ts           ← exporta `db` (drizzle client) + `pool` (pg)
├── schema.ts          ← todas as tabelas (re-exporta dos arquivos de domínio)
├── schema/
│   ├── auth.ts        ← users, sessions, accounts (Better Auth ou similar)
│   ├── clients.ts     ← clients, posts
│   ├── operations.ts  ← schedules, cobertura, ponto, ocorrências
│   ├── platform.ts    ← empresa, filial, equipe, plano, entitlements
│   └── ai.ts          ← ai_*, ai_runs, ai_prompts 
├── migrations/        ← saída do drizzle-kit
└── __test__/
    └── db.test.ts     ← smoke tests do pool
```

Regras (PR blocker):

- ❌ **Nunca** criar pool ad-hoc em outro lugar.
  Sempre `import { db } from '@/server/infra/db'`.
- ❌ **Nunca** acessar `process.env.DATABASE_URL` fora de
  `config/env.ts` — parse com Zod no boot.
- ✅ Schema organizado por **domínio de negócio**, não por tipo técnico.
- ✅ Tabelas da IA Assistiva (`ai_*`) ficam em `schema/ai.ts` .

Detalhes em [`drizzle-database.md`](drizzle-database.md).

---

## `infra/mail/` — Nodemailer

```
infra/mail/
├── transport.ts       ← nodemailer.createTransport(...)
├── templates/         ← handlebars/ejs templates para os e-mails
└── __test__/
```

`modules/auth/password-reset.service.ts` chama
`infra/mail/transport.ts.send(...)` — **não** cria transport.

---

## `infra/auth/` — Passport strategies

```
infra/auth/
├── passport.ts            ← passport.use(...) — montagem
├── strategies/
│   ├── google.strategy.ts
│   └── credentials.strategy.ts
├── token.ts               ← sign/verify JWT
└── __test__/
```

Se a strategy tem regra de negócio (ex.: "cria usuário se não existir
com essa conta Google"), mova a chamada para
`modules/auth/auth.service.ts` e deixe a strategy só com auth mecânica.

---

## `infra/external/`

Adapters para APIs externas. **Cada arquivo = uma integração**.

```
infra/external/
├── external-api.ts          ← CNPJ/CEP
├── alterdata.ts           ← ERP de postos/clientes
├── sysop.ts               ← sistema de ocorrências
├── riocard.ts             ← vale-transporte
└── __test__/
```

Regra: **não conhecem domínio** — recebem params, retornam o DTO cru da
API externa. Mapeamento para o domínio acontece no `service` que
consome.

```ts
// ✅ infra/external/external-api.ts
export async function fetchCnpj(cnpj: string): Promise<BrasilApiCnpjResponse> {
  const resp = await fetch(`${BASE_URL}/cnpj/v1/${cnpj}`);
  if (!resp.ok) throw new Exception(...);
  return resp.json();
}

// ✅ modules/clients/clients.service.ts
const raw = await brasilApi.fetchCnpj(cnpj);
return mapCnpjToClient(raw);  // <-- mapeamento de domínio aqui
```

---

## `common/` — peças reutilizáveis server-only

```
common/
├── exceptions/
│   └── exceptions.ts          ← class Exception + ApiError tipado
├── http-status/
│   └── http-status-codes.ts   ← HTTP_STATUS constants
├── logger/
│   └── logger.ts              ← logger tipado (pino/winston)
├── config/
│   └── env.ts                 ← parse de process.env com Zod
└── types/
    └── index.ts               ← tipos compartilhados (ex.: AuditContext)
```

`common/` não tem regra de negócio nem é adapter — é **infraestrutura
transversal**. Toda camada (`modules/`, `infra/`, app routes) pode
importar daqui sem medo de criar acoplamento cíclico.

---

## Tests

Co-localize em `__test__/` ao lado do arquivo testado:

```
modules/auth/
├── auth.service.ts
└── __test__/
    └── auth.service.test.ts

infra/db/
├── index.ts
└── __test__/
    └── db.test.ts
```

Convenções (PR blocker):

- ✅ Usa Vitest (`*.test.ts`).
- ✅ Service test usa MSW para mockar chamadas externas **e** mocka
  `infra/db` quando necessário.
- ✅ Controller test usa `next-test-api-route-handler` ou similar.
- ❌ Test que precisa de rede real.
- ❌ Test que depende de ordem de execução de outros testes.

---

## Naming conventions

| Tipo | Convenção | Exemplo |
|---|---|---|
| Controller | `{feature}.controller.ts` | `auth.controller.ts` |
| Service | `{feature}.service.ts` | `clients.service.ts` |
| Schema | `{feature}.schema.ts` (ou inline) | `auth.schema.ts` |
| Adapter infra | `{integration}.ts` | `external-api.ts` |
| Strategy | `{name}.strategy.ts` | `google.strategy.ts` |
| Exception | `Exception` (PascalCase) | `throw new Exception(...)` |
| HTTP status | `HTTP_STATUS.NOT_FOUND` | (constante UPPER_SNAKE) |
| Test | `*.test.ts` | `auth.service.test.ts` |

---

## Imports

- ✅ Sempre `@/server/modules/...`, `@/server/infra/...`,
  `@/server/common/...`.
- ❌ Nunca `../../../modules/auth/...` (relative crossing module
  boundary).
- ❌ Nunca importar de `src/components/`, `src/hooks/`, `src/communication/`
  em código de `server/` (UI não pode ser importado pelo server sem
  quebrar o split do bundle).