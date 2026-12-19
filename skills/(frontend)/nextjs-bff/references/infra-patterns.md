# `infra/` — Padrões de adapters externos

> Onde moram os adapters para o mundo externo: DB, SMTP, OAuth, APIs de
> terceiros. Tudo que fala com "fora" do processo Next.js fica aqui.
>
> A regra central: **`infra/` não conhece regra de negócio**. Recebe
> params, retorna DTOs crus, lança `Exception`. Mapeamento para domínio
> acontece em `modules/{feature}/{feature}.service.ts`.

---

## Visão geral

```
infra/
├── db/                 ← ver drizzle-database.md
├── auth/               ← Passport strategies, OAuth, JWT
├── mail/               ← nodemailer transport
├── external/           ← integrações externas
└── storage/            ← S3/files (quando existir)
```

---

## 1. `infra/auth/` — Passport + OAuth

```
infra/auth/
├── passport.ts            ← passport.use(...) — montagem das strategies
├── strategies/
│   ├── google.strategy.ts
│   └── credentials.strategy.ts
├── token.ts               ← sign/verify JWT, helpers de sessão
└── __test__/
```

### Regra de fronteira

- **`infra/auth/strategies/*.ts`** → **pura** — só valida token/profile,
  não conhece "usuário" nem cria contas.
- **`modules/auth/auth.service.ts`** → **regra de domínio** — chama a
  strategy e decide o que fazer (find or create, vincular conta, etc.).

```ts
// ✅ infra/auth/strategies/google.strategy.ts (pura)
export async function verifyGoogleIdToken(idToken: string): Promise<GoogleProfile> {
  // chama Google, valida assinatura, retorna { sub, email, name, picture }
  if (!resp.ok) throw new Exception(HTTP_STATUS.UNAUTHORIZED.code, 'Invalid Google token');
  return resp.json();
}

// ✅ modules/auth/auth.service.ts (regra de domínio)
import { verifyGoogleIdToken } from '@/server/infra/auth/strategies/google.strategy';

export async function loginWithGoogle(idToken: string) {
  const profile = await verifyGoogleIdToken(idToken);
  return userService.findOrCreateFromGoogle(profile);
}
```

---

## 2. `infra/mail/` — Nodemailer

```
infra/mail/
├── transport.ts       ← nodemailer.createTransport(...) — único transport da app
├── templates/         ← handlebars/ejs templates
│   ├── password-reset.ts
│   └── welcome.ts
└── __test__/
```

```ts
// infra/mail/transport.ts
import nodemailer from 'nodemailer';
import { env } from '@/server/config/env';

export const mailer = nodemailer.createTransport({
  host: env.SMTP_HOST,
  port: env.SMTP_PORT,
  auth: { user: env.SMTP_USER, pass: env.SMTP_PASS },
});

export async function sendMail(opts: { to: string; html: string; subject: string }) {
  await mailer.sendMail({ from: env.MAIL_FROM, ...opts });
}
```

```ts
// ✅ modules/auth/password-reset.service.ts
import { sendMail } from '@/server/infra/mail/transport';

await sendMail({
  to: user.email,
  subject: 'Redefinição de senha',
  html: renderPasswordResetTemplate({ token, displayName: user.name }),
});
```

Regras:

- ✅ **Único** transport na app.
- ✅ Templates em `infra/mail/templates/` — strings complexas saem do
  service.
- ❌ `nodemailer.createTransport(...)` fora de `infra/mail/`.
- ❌ HTML inline no service.

---

## 3. `infra/external/` — integrações com APIs externas

```
infra/external/
├── external-api.ts          ← CNPJ/CEP
├── alterdata.ts           ← ERP de postos/clientes
├── sysop.ts               ← sistema de ocorrências
├── riocard.ts             ← vale-transporte
└── __test__/
```

> **Paths e base URLs ficam em `config/external.routes.ts` (`externalRoutes`)** —
> análogo server-side do `config/routes/<backend>.routes.ts` registry (client). O adapter em
> `infra/external/` **nunca** conhece env vars de provedor nem concatena
> path. Detalhes completos em [`external-routes.md`](external-routes.md).

### Padrão de adapter

```ts
// infra/external/external-api.ts
import { z } from 'zod';
import { fetchClient } from '@/server/common/http/fetch-client';
import { externalRoutes, authHeaders } from '@/server/config/external.routes';

const CnpjResponseSchema = z.object({
  cnpj: z.string(),
  razao_social: z.string(),
  // ...
});

export async function fetchCnpj(cnpj: string) {
  return fetchClient({
    input: externalRoutes.brasilApi.cnpj(cnpj),     // ← registry
    init: {
      method: 'GET',
      headers: { ...authHeaders('brasilApi'), Accept: 'application/json' },
    },
    schema: CnpjResponseSchema,
    timeoutMs: 5_000,
  });
}
```

Regras:

- ✅ **Um arquivo por integração** (não agrupar tudo em `external.ts`).
- ✅ Schemas Zod do response — toda chamada é tipada.
- ✅ Timeout + retry configurados por adapter (não global).
- ✅ URL montada via `externalRoutes.{provedor}.{endpoint}(params)`.
- ❌ Adapter importa `process.env.XXX_BASE_URL` direto.
- ❌ Concatenar URL com string (``${BASE}/${id}` sem encode).
- ❌ Conhecer entidade de domínio (`Client`, `Posto`).

### Mapeamento para domínio

```ts
// ✅ modules/clients/clients.service.ts
import { fetchCnpj } from '@/server/infra/external/brasil-api';

export async function lookupClientByCnpj(cnpj: string): Promise<ClientDTO> {
  const raw = await fetchCnpj(cnpj);           // adapter cru
  return mapBrasilApiToClientDTO(raw);          // mapeamento de domínio
}

function mapBrasilApiToClientDTO(raw: BrasilApiCnpj): ClientDTO {
  return {
    legalName: raw.razao_social,
    cnpj: raw.cnpj,
    // ...
  };
}
```

---

## 4. `infra/storage/` — S3/files (placeholder)

Para upload/download de arquivos quando existir:

```
infra/storage/
├── s3.ts                ← client S3
├── upload.ts            ← helpers
└── __test__/
```

Regras (a aplicar quando entrar):

- ✅ **Único** client S3.
- ✅ URLs pré-assinadas para cliente (não stream pelo BFF).
- ❌ Buffers grandes trafegando pelo Node — usar multipart quando der.

---

## 5. `common/http/fetch-client.ts` — wrapper server-side

O `fetchClient` que vive em `src/server/common/http/` (servidor) tem as
mesmas regras do `src/infra/fetch/fetch-client.ts` (cliente), mas:

- Roda em **server-only** (pode usar Node APIs, secrets, etc.).
- Pode reusar o helper do cliente ou ter sua própria versão
  simplificada.
- **Nunca** exponha `fetchClient` server-side para o client via re-export.

Veja detalhes em [`http-routes.md`](http-routes.md) § 4.

---

## 6. Auth — guards server-side

Padrão de guard em `modules/{feature}/{feature}.controller.ts`:

```ts
// server-side auth check antes de chamar service
const user = await sessionService.getCurrentUser();
if (!user) {
  throw new Exception(HTTP_STATUS.UNAUTHORIZED.code, 'Não autenticado');
}
if (!user.permissions.includes('clients.read')) {
  throw new Exception(HTTP_STATUS.FORBIDDEN.code, 'Sem permissão');
}

const data = await clientsService.list(user.tenantId);
return NextResponse.json({ data });
```

Regra:

- ✅ Guard no **controller** (camada HTTP), não no service.
- ✅ Service recebe contexto validado (tenantId, userId, permissions).
- ❌ Service chamando `sessionService.getCurrentUser()` — acoplamento
  com a request.

---

## 7. Logging & erros

```ts
import { logger } from '@/server/common/logger';
import { fetchCnpj } from '@/server/infra/external/brasil-api';

try {
  const resp = await fetchCnpj(cnpj);
  logger.info({ cnpj, status: 'ok' }, 'cnpj fetched');
  return resp;
} catch (err) {
  logger.error({ cnpj, err }, 'brasil api failed');
  throw err;
}
```

Regras:

- ✅ Logger estruturado (JSON em prod) — pino ou similar.
- ✅ Logar contexto (tenantId, userId, feature) — não PII.
- ❌ `console.log(...)` direto no service.
- ❌ Logar senha, token, cnpj completo etc.

---

## 8. Anti-patterns (PR blocker)

- ❌ Adapter em `infra/` que conhece entidade de domínio.
- ❌ Adapter que retorna `any` (perde Zod validation).
- ❌ `fetch` direto em service — sempre via `infra/external/` ou
  `common/http/fetch-client`.
- ❌ `nodemailer.createTransport` fora de `infra/mail/`.
- ❌ `passport.use(...)` fora de `infra/auth/passport.ts`.
- ❌ Secrets em log (`logger.info({ password })`).
- ❌ `process.env.X` fora de `config/env.ts`.