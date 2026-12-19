# Testing — Controllers, Services, Route Handlers (BFF)

> Cobre o lado **server-only**: controller/service unit, integration de
> Route Handlers via **supertest**, mocks de Drizzle/external, faker para
> fixtures.
>
> O lado **client-side** (component tests, hook tests, MSW) está em
> [`react/references/testing.md`](../../react/references/testing.md).

## Stack

| Camada | Tools |
| --- | --- |
| **Unit (service)** | Vitest + `@faker-js/faker` (fixtures) |
| **Integration (Route Handler)** | Vitest + **supertest** + drizzle test DB |
| **External mocks** | `vi.mock` (built-in vitest) |
| **Time/auth** | `@vueuse/core`-style helpers via vitest fake timers |

## Setup

```bash
yarn add -D supertest @faker-js/faker
yarn add -D -D @types/supertest  # se não vier com supertest v7+
```

```typescript
// vitest.config.ts (complementa o do react)
import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    environment: 'node',     // server-side, sem jsdom
    setupFiles: ['./src/test/setup.server.ts'],
    include: ['src/server/**/*.test.{ts,tsx}'],
  },
});
```

```typescript
// src/test/setup.server.ts
import { vi, beforeEach } from 'vitest';

// Reset de mocks entre testes
beforeEach(() => {
  vi.useRealTimers();
});
```

## Service Unit Tests

Service tests são **puros** — sem Next.js, sem Drizzle real. Tudo via
mock.

```typescript
// src/server/modules/auth/credentials.service.test.ts
import { describe, it, expect, vi } from 'vitest';
import { faker } from '@faker-js/faker';

vi.mock('@/server/infra/db', () => ({
  db: { query: vi.fn(), insert: vi.fn() },
  getDb: vi.fn(),
}));

import { credentialsService } from './credentials.service';

describe('credentialsService.authenticate', () => {
  it('returns user when email + password match', async () => {
    const email = faker.internet.email();
    const user = {
      id: faker.string.uuid(),
      email,
      passwordHash: 'hashed',
    };

    vi.mocked(db.query).mockResolvedValue([user]);

    const result = await credentialsService.authenticate(email, 'P4ssw0rd!!12', {} as never);
    expect(result.email).toBe(email);
  });

  it('throws on wrong password (timing-safe compare)', async () => {
    vi.mocked(db.query).mockResolvedValue([{ id: 'u1', passwordHash: 'hashed' }]);
    await expect(
      credentialsService.authenticate('a@b.com', 'wrong', {} as never),
    ).rejects.toMatchObject({ status: 401 });
  });
});
```

**Convenções:**

- ✅ Mocks via `vi.mock` no topo do arquivo.
- ✅ Faker para fixtures (`faker.internet.email()`, `faker.string.uuid()`, etc).
- ✅ `toMatchObject` p/ shapes parciais; `toEqual` só quando objeto completo.
- ❌ Sem `Date.now()` ou `Math.random()` (faker tem `faker.date.recent()`).

## Controller Tests (sem Next.js runtime)

Controllers são **funções puras** que recebem `NextRequest` e retornam
`NextResponse`. Mock as dependências de service e teste o contrato.

```typescript
// src/server/modules/auth/auth.controller.test.ts
import { describe, it, expect, vi } from 'vitest';

vi.mock('@/server/modules/auth/credentials.service', () => ({
  credentialsService: {
    register: vi.fn(),
    authenticate: vi.fn(),
  },
}));

import { authController } from './auth.controller';
import { credentialsService } from '@/server/modules/auth/credentials.service';

function makeRequest(body: unknown): Request {
  return new Request('http://test/api/auth/register', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(body),
  });
}

describe('AuthController.register', () => {
  it('creates user and returns 201', async () => {
    vi.mocked(credentialsService.register).mockResolvedValue({
      id: 'u1',
      email: 'a@b.com',
      /* ... */
    });

    const res = await authController.register(makeRequest({
      email: 'a@b.com',
      displayName: 'A',
      companyName: 'Co',
      password: 'P4ssw0rd!!12',
    }) as never);

    expect(res.status).toBe(201);
  });
});
```

## Route Handler Integration Tests (supertest)

Para testar o **ciclo completo** Route → Controller → Service → DB,
use `supertest`. Ele dispara um request server-side e captura o response.

```typescript
// src/app/api/auth/register/__test__/route.test.ts
import { describe, it, expect, vi } from 'vitest';
import request from 'supertest';
import { faker } from '@faker-js/faker';
import { POST } from '@/app/api/auth/register/route';

vi.mock('@/server/modules/auth/credentials.service', () => ({
  credentialsService: { register: vi.fn() },
}));

import { credentialsService } from '@/server/modules/auth/credentials.service';

describe('POST /api/auth/register', () => {
  it('returns 201 with user payload', async () => {
    const body = {
      email: faker.internet.email(),
      displayName: faker.person.fullName(),
      companyName: faker.company.name(),
      password: faker.internet.password({ length: 14 }),
    };

    vi.mocked(credentialsService.register).mockResolvedValue({
      id: faker.string.uuid(),
      email: body.email,
      displayName: body.displayName,
      avatarUrl: null,
      status: 'active',
    });

    // supertest aceita a Route Handler exportada diretamente
    const res = await request(POST)
      .post('/api/auth/register')
      .send(body);

    expect(res.status).toBe(201);
    expect(res.body.data.user.email).toBe(body.email);
  });

  it('returns 422 on invalid body schema', async () => {
    const res = await request(POST)
      .post('/api/auth/register')
      .send({ email: 'not-an-email' });

    expect(res.status).toBe(422);
  });
});
```

**Convenções:**

- ✅ Mock o `service` (não o controller) para isolar a Route Handler.
- ✅ Faker gera `email`, `name`, `uuid`, `password` realistas.
- ✅ `supertest` aceita Route Handler exportado: `request(POST).post('/api/...')`.
- ❌ Não chama `fetch` direto (não há servidor real; supertest mocka internals).
- ❌ Não compartilha estado entre tests (`vi.clearAllMocks` no `beforeEach`).

## Drizzle / DB Tests

Para integration tests com Drizzle real, use um **schema de teste**
separado:

```typescript
// src/test/db.ts
import { drizzle } from 'drizzle-orm/node-postgres';
import { Pool } from 'pg';
import * as schema from '@/server/infra/db/schema';

let pool: Pool | undefined;

export function getTestDb() {
  if (!pool) {
    pool = new Pool({ connectionString: process.env.TEST_DATABASE_URL });
  }
  return drizzle(pool, { schema });
}

export async function resetTestDb() {
  const db = getTestDb();
  await db.execute(sql`TRUNCATE TABLE users, sessions, posts RESTART IDENTITY CASCADE`);
}
```

```typescript
// src/server/modules/collaborators/collaborators.service.test.ts
import { beforeEach } from 'vitest';
import { faker } from '@faker-js/faker';
import { getTestDb, resetTestDb } from '@/test/db';

beforeEach(async () => {
  await resetTestDb();
});

it('creates a collaborator and reads it back', async () => {
  const db = getTestDb();
  const input = {
    id: faker.string.uuid(),
    email: faker.internet.email(),
    displayName: faker.person.fullName(),
  };

  await db.insert(collaborators).values(input);
  const [row] = await db.select().from(collaborators).where(eq(collaborators.id, input.id));

  expect(row.email).toBe(input.email);
});
```

**Convenções:**

- ✅ `TEST_DATABASE_URL` aponta para um Postgres de teste separado.
- ✅ `resetTestDb()` no `beforeEach` para isolamento.
- ✅ Faker para dados realistas (`faker.person.fullName()`, `faker.company.name()`).
- ❌ Não usar o DB de produção (acidental).
- ❌ Não commar testes com DB deprecado.

## External API Mocks (an external API, an external AI API)

```typescript
// src/server/infra/external/brasil-api/brasil-api.service.test.ts
import { describe, it, expect, vi } from 'vitest';
import { faker } from '@faker-js/faker';

vi.mock('@/server/common/http/fetch-client', () => ({
  fetchClient: vi.fn(),
}));

import { fetchCnpj } from './brasil-api.service';
import { fetchClient } from '@/server/common/http/fetch-client';

it('normaliza CNPJ retornado pela an external API', async () => {
  const cnpj = faker.string.numeric(14);
  vi.mocked(fetchClient).mockResolvedValue({
    cnpj,
    razao_social: faker.company.name(),
    /* ... */
  });

  const result = await fetchCnpj(cnpj);
  expect(result.documentNumber).toBe(cnpj);
});
```

## Anti-patterns (PR blocker)

- ❌ Test contra DB de produção.
- ❌ `Date.now()` ou `Math.random()` em fixtures (use faker).
- ❌ Compartilhar mocks entre tests sem `vi.clearAllMocks()`.
- ❌ Test de controller que tenta rodar Next.js runtime (teste só o contrato HTTP).
- ❌ `fetch()` direto no controller test — sempre via `fetchClient` mockado.
- ❌ Hardcoded UUIDs / emails nos tests (use `faker.string.uuid()`, `faker.internet.email()`).

## Quando usar qual nível

| Camada | Quando usar |
| --- | --- |
| **Service unit** | Regra de negócio isolada (ex.: cálculo de cobertura) |
| **Controller unit** | Validação de schema + mapeamento error → status code |
| **Route Handler (supertest)** | Cobertura completa: auth + cookies + headers |
| **Drizzle integration** | Queries complexas, joins, transactions |
| **External mock** | Contrato de API externa mudou? Adiciona teste aqui |

Para testes **client-side** (component, hook, service-fetch), ver
[`react/references/testing.md`](../../react/references/testing.md).
