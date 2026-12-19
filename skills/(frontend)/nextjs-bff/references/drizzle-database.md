# Drizzle + PostgreSQL — Padrões da camada `infra/db/`

> Toda interação com Postgres passa por `src/server/infra/db/`. Nenhum
> controller, service, action ou hook abre conexão própria. Esta
> referência detalha setup, schema, migrations e padrões de query.

---

## 1. Setup do pool

```ts
// src/server/config/env.ts
import { z } from 'zod';

const envSchema = z.object({
  DATABASE_URL: z.string().url(),
  NODE_ENV: z.enum(['development', 'test', 'production']).default('development'),
});

export const env = envSchema.parse(process.env); // fail-fast no boot
```

```ts
// src/server/infra/db/index.ts
import { drizzle } from 'drizzle-orm/node-postgres';
import { Pool } from 'pg';
import { env } from '@/server/config/env';
import * as schema from './schema';

export const pool = new Pool({
  connectionString: env.DATABASE_URL,
  max: 10,
  idleTimeoutMillis: 30_000,
});

export const db = drizzle(pool, { schema });

export type Database = typeof db;
```

Regras (PR blocker):

- ✅ **Único** `Pool` na aplicação.
- ✅ Pool importado **apenas** por `infra/db/index.ts`.
- ✅ Schema importado como namespace (`import * as schema from './schema'`)
  para o `drizzle({ schema })` descobrir as tabelas.
- ❌ `new Pool(...)` em qualquer outro arquivo.
- ❌ `process.env.DATABASE_URL` lido fora de `config/env.ts`.

---

## 2. Schema — organização por domínio

```
infra/db/schema/
├── auth.ts        ← users, sessions, accounts
├── clients.ts     ← clients, posts
├── operations.ts  ← schedules, cobertura, ponto, ocorrências
├── platform.ts    ← empresa, filial, equipe, plano, entitlements
├── ai.ts          ← ai_*, ai_runs, ai_prompts 
└── index.ts       ← re-exporta tudo
```

```ts
// infra/db/schema/clients.ts
import { pgTable, uuid, text, timestamp, boolean } from 'drizzle-orm/pg-core';

export const clients = pgTable('clients', {
  id: uuid('id').primaryKey().defaultRandom(),
  name: text('name').notNull(),
  cnpj: text('cnpj').unique().notNull(),
  active: boolean('active').default(true).notNull(),
  createdAt: timestamp('created_at').defaultNow().notNull(),
});

export type Client = typeof clients.$inferSelect;
export type NewClient = typeof clients.$inferInsert;
```

Regras:

- ✅ Tabelas agrupadas por **domínio** (auth, clients, operations,
  platform, ai) — não por tipo técnico (sem `strings.ts`, `dates.ts`).
- ✅ Tabelas da IA Assistiva **sempre** com prefixo `ai_` .
- ✅ Tipos derivados (`$inferSelect`/`$inferInsert`) ficam no mesmo
  arquivo da tabela.
- ❌ Tabelas espalhadas por arquivo (1 tabela = 1 arquivo só se for muito
  grande).
- ❌ Lógica de domínio dentro do schema — só estrutura.

---

## 3. Schema — convenções de nome

| Item | Convenção | Exemplo |
|---|---|---|
| Tabela | snake_case, plural | `clients`, `collaborators` |
| Coluna | snake_case | `created_at`, `display_name` |
| PK | `id` (uuid defaultRandom) | `id: uuid('id').primaryKey()...` |
| FK | `{tabela}_id` (singular) | `client_id`, `user_id` |
| Timestamps | `created_at`, `updated_at` | sempre `.notNull()` |
| Boolean | `is_*` ou adjetivo | `active`, `is_admin` |
| Tenant | `tenant_id` (quando multi-tenant) | `tenant_id: uuid('tenant_id').notNull()` |

---

## 4. Migrations — drizzle-kit

```json5
// drizzle.config.ts
{
  schema: './src/server/infra/db/schema/index.ts',
  out:    './src/server/infra/db/migrations',
  dialect: 'postgresql',
  dbCredentials: {
    url: process.env.DATABASE_URL!,
  },
  verbose: true,
  strict: true,
}
```

```bash
# Gerar migration após mudar schema
yarn drizzle-kit generate

# Aplicar (dev/staging/prod)
yarn drizzle-kit migrate

# Push rápido (dev only — não usar em prod)
yarn drizzle-kit push
```

Regras:

- ✅ Migration gerada com `generate` (não editada à mão).
- ✅ Toda migration nova roda em **CI** antes do merge.
- ❌ `drizzle-kit push` em produção (skipa migration, perigoso).
- ❌ Migration sem teste de rollback (manual ou script).

---

## 5. Patterns de query

### Select básico

```ts
import { eq } from 'drizzle-orm';
import { db } from '@/server/infra/db';
import { clients } from '@/server/infra/db/schema/clients';

// ✅ Single result
const client = await db.query.clients.findFirst({
  where: eq(clients.id, id),
});

// ✅ List com filtros
const list = await db.query.clients.findMany({
  where: eq(clients.active, true),
  orderBy: (clients, { desc }) => [desc(clients.createdAt)],
  limit: 20,
});
```

### Insert / Update

```ts
const [created] = await db.insert(clients).values({
  name: 'Foo',
  cnpj: '...',
}).returning();

const [updated] = await db.update(clients)
  .set({ name: 'Bar' })
  .where(eq(clients.id, id))
  .returning();
```

### Transaction

```ts
await db.transaction(async (tx) => {
  await tx.insert(ocorrencias).values({ ... });
  await tx.update(posts).set({ status: 'coberto' }).where(eq(posts.id, postId));
});
```

### Tenant isolation

```ts
// helpers de escopo ficam em common/types/ ou por módulo
export async function findClientsForTenant(tenantId: string) {
  return db.query.clients.findMany({
    where: eq(clients.tenant_id, tenantId),
  });
}
```

Regras:

- ✅ Sempre usar `db.query.*` (relational query) — Drizzle monta o JOIN
  certo.
- ✅ Tenant isolation sempre via WHERE — nunca confiar só no controller.
- ✅ Transações explícitas quando há múltiplas escritas que devem ser
  atômicas.
- ❌ `db.execute(sql\`...\`)` cru sem necessidade — perde type-safety.
- ❌ Pool compartilhado entre requests sem `BEGIN/COMMIT`.

---

## 6. pgvector (embeddings da IA)

```ts
// infra/db/schema/ai.ts
import { customType, vector } from 'drizzle-orm/pg-core';

export const embedding = customType<{ data: number[]; driverData: string }>({
  dataType() { return 'vector(1536)'; }, // tamanho do provider
  toDriver(value: number[]) { return `[${value.join(',')}]`; },
  fromDriver(value: string) {
    return value.slice(1, -1).split(',').map(Number);
  },
});

export const aiDocumentChunks = pgTable('ai_document_chunks', {
  id: uuid('id').primaryKey().defaultRandom(),
  documentId: uuid('document_id').notNull(),
  content: text('content').notNull(),
  embedding: embedding('embedding'), // 1536-dim por padrão
  metadata: jsonb('metadata').$type<Record<string, unknown>>(),
});
```

Regras :

- ✅ Tabelas `ai_*` sempre com prefixo.
- ✅ Dimensão do vetor casada com o provider — definida em
  `config/env.ts`.
- ❌ Não usar pgvector fora do domínio `ai`.

---

## 7. Testes do DB

```ts
// infra/db/__test__/db.test.ts
import { db } from '..';
import { clients } from '../schema/clients';

describe('db connection', () => {
  it('connects and can query', async () => {
    const result = await db.select().from(clients).limit(1);
    expect(result).toBeDefined();
  });
});
```

- ✅ Testes de schema em `__test__/` ao lado.
- ✅ Testes de query em `modules/{feature}/__test__/{feature}.service.test.ts`
  com mock do `db` (NUNCA rodar contra DB real no CI).
- ❌ Migration test contra DB de produção.

---

## 8. Anti-patterns (PR blocker)

- ❌ `import { Pool } from 'pg'` fora de `infra/db/`.
- ❌ Schema SQL inline (`db.execute(sql\`...\`)`) sem migration.
- ❌ `db.insert(...).values(...)` sem `.returning()` quando se quer o
  registro criado.
- ❌ Tabela sem `created_at` / `updated_at`.
- ❌ FK sem índice.
- ❌ Soft-delete (`deleted_at`) sem campo explícito no schema.
- ❌ `process.env.DATABASE_URL` lido fora de `config/env.ts`.
- ❌ Migration editada à mão depois de gerada.