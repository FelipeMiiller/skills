> **Legacy note (merged skill):** Felipe no longer uses the Fastify
> adapter. Default is `@nestjs/platform-node` (`NodeAdapter`); Express and Fastify are legacy only (
> Nest >= 12.3). This reference is preserved for existing Fastify projects;
> translate plugin/middleware specifics to Express equivalents in new code.


# Backend Test Standard — Integração & End-to-End (E2E)

> **Diretriz Central:** Evite testes unitários com mocks. Use testes de **Integração Real** e **End-to-End (E2E)** que validam o comportamento real contra o PostgreSQL de teste (`app_test`).

## Contrato de Especialista (`qa-auditor-core`)

Quando acionada junto com [`qa-auditor-core`](../qa-auditor-core/SKILL.md), esta skill atua como **Especialista Backend NestJS (Nível 2/3)**:
1. **Gatilho de Ativação:** `@nestjs/core`, `@nestjs/platform-fastify`, `drizzle-orm` ou arquivos em `backend/`.
2. **Setup e Infraestrutura:** `app_test` na port configured in `.env.test` (`.env.test`), migrations Drizzle aplicadas, `maxWorkers: 1` e bootstrap E2E com `FastifyAdapter` + os mesmos `ValidationPipe`/`ExceptionFilter`/`Guards`/`Interceptors` de `apps/api/main.ts`.
3. **Padrões de Escrita:** `packages/<pkg>/__tests__/e2e/*.spec.ts` (E2E) e `packages/<pkg>/<subdomain>/__tests__/*.integration.spec.ts` (Integração), `supertest`, UUIDv7 e zero mocks de banco/repositório/`OutboxPublisher`.
4. **Mapeamento de Hipóteses:**
   - **Segurança & Multi-tenant (`401`/`403`/IDOR):** testar sem JWT, com outro `x-tenant-id` e sem add-on (`403 FEATURE_NOT_IN_PLAN`).
   - **Concorrência & Atomicidade:** rodar chamadas simultâneas com `Promise.all` validando `FOR UPDATE SKIP LOCKED` / locks ordenados e rollback integral em falha.
   - **Mensageria (`PostgresOutboxRelay` — project outbox ADR):** reprocessar o mesmo evento validando idempotência (zero efeitos duplicados) e validar payload corrompido indo para estado `DEAD` após retentativas (sem RabbitMQ/Redis no MVP).
5. **Execução e Evidências:** rodar via `scripts/test-with-jest.sh` (ou `yarn nx test <proj>`) e anexar status HTTP/SQL/outbox ao relatório de auditoria do Core.

---

## 1. Por que Evitar Testes Unitários?

1. **Mocks Mentem:** Testes unitários com mocks de repositório (`jest.fn()`) ou mocks de banco não testam constraints SQL reais (`UNIQUE`, `NOT NULL`, `FOREIGN KEY`), índices parciais (`WHERE deleted_at IS NULL`), tipos do Drizzle ou locks concorrentes (`FOR UPDATE`).
2. **Fragilidade a Refatorações:** Qualquer alteração na assinatura interna de um método quebra dezenas de mocks, gerando manutenção custosa sem agregar valor de negócio.
3. **Falsa Sensação de Segurança:** Passar em testes unitários com mocks não garante que a query SQL do Drizzle funciona no PostgreSQL ou que a migração foi aplicada corretamente.

### A Única Exceção Aceitável para Teste Unitário
Testes unitários são tolerados **apenas e exclusivamente** para funções algorítmicas/matemáticas **100% puras** sem qualquer I/O ou interação com banco (ex.: fórmulas estatísticas de Holt-Winters, algoritmo de rateio com maior resto / Hamilton-Hare).
Todo o restante (Controllers, Services, Repositories, Handlers, Consumers) **DEVE** ser coberto por Integração ou E2E.

---

## 2. As Duas Camadas Prioritárias de Teste

```
        ┌────────────────────────────────────────────────────────┐
        │  1. TESTES END-TO-END (E2E FLOWS)                      │
        │  Controller HTTP (supertest) → Fastify → Pipes (Zod)   │
        │  → Guards (Auth/Tenant) → Services → Drizzle           │
        │  → PostgreSQL Real (app_test)                   │
        │  Exemplos: auth-flow.spec.ts, catalog-flow.spec.ts     │
        ├────────────────────────────────────────────────────────┤
        │  2. TESTES DE INTEGRAÇÃO (BANCO REAL)                  │
        │  Direct Container / Service → Drizzle Repository       │
        │  → Queries SQL Reais → Constraints & Soft-Delete Reais │
        │  Exemplos: product-soft-delete.integration.spec.ts     │
        └────────────────────────────────────────────────────────┘
```

---

## 3. Regras Não-Negociáveis

1. **Banco Real, Sempre:**
   - Todo teste de integração e E2E roda contra o PostgreSQL real (`app_test` na port configured in `.env.test` local ou configurada no `.env.test`).
   - NUNCA mockar `drizzle`, `pg.Pool`, `DatabaseModule` ou classes de Repository.
2. **UUIDv7 Mandatório:**
   - Todos os IDs gerados em testes devem ser UUIDv7 válidos (via `uuidV7Column()`, `defaultColumns()` ou `faker.string.uuid()`).
3. **Mocks Restritos a Fronteiras Externas:**
   - Mockar **apenas** serviços de terceiros não-locais: gateways de pagamento externos (Stripe/Cielo), provedores externos de SMS, ou storage S3 quando não houver LocalStack.
   - Provedores locais de dev (Mailpit na porta 1025 e PostgreSQL no docker) NÃO devem ser mockados desnecessariamente.
4. **Isolamento Atômico Entre Testes:**
   - Cada teste deve ser determinístico e independente.
   - Use rotinas de limpeza via `truncate` em `afterEach` ou `beforeEach`.

5. **🔴 `maxWorkers: 1` — Execução Serial é Obrigatória:**
   Todos os specs de integração/E2E compartilham o **mesmo** PostgreSQL
   (`app_test`). Rodar em paralelo faz o `TRUNCATE` de um spec apagar os
   dados que outro está lendo, gerando falhas **INTERMITENTES** que passam no CI
   local e quebram no CI remoto (ou vice-versa).

   ```ts
   // packages/<pkg>/jest.config.ts  e  apps/<app>/jest.config.cts
   export default {
     testMatch: ["**/__tests__/**/*.spec.ts"],
     // ⚠️ SERIAL é obrigatório — specs compartilham o mesmo Postgres e fazem TRUNCATE.
     maxWorkers: 1,
   };
   ```

   > Para paralelizar no futuro, cada spec precisa de um **schema/banco próprio**
   > (ex.: `app_test_<spec>`) ou de `testcontainers` por worker.

6. **Nenhum teste pode depender de "resíduo" de outro teste:**
   - ❌ `const [row] = await db.select().from(tabela).limit(1)` — pega qualquer
     linha da tabela inteira, sem filtro. Se outro spec truncou, quebra.
   - ✅ Crie os dados **dentro do próprio teste** (ou no `beforeAll` do seu
     `describe`) e sempre filtre por `tenantId`/`variantId`/id.

   ```ts
   // ❌ depende de residue — flaky
   const batch = (await db.select().from(inventoryBatches).limit(1))[0];

   // ✅ cria localmente e filtra
   const created = await repository.upsertBatchInbound(tenantId, { /* ... */ });
   const batch = await repository.findByCode(tenantId, storeId, variantId, created.batchCode);
   ```

7. **Dados de seed (system-level) precisam ser re-aplicados:**
   `TRUNCATE` apaga também tabelas de seed (ex.: `iam_roles` com
   `tenant_id IS NULL` — os platform-level roles). Testes que dependem desses
   dados devem re-aplicar o seed no `beforeEach`.

   ⚠️ **Não** coloque o re-seed dentro da rotina de truncate: testes que contam
   linhas (ex.: `listPlatformTemplates`) esperam banco literalmente vazio.
   Exporte o seed como função separada e chame explicitamente onde precisa.

8. **🔴 Fluxos E2E de FRONTEND com API real precisam de `globalSetup` (.mts):**
   Ao validar UI contra este backend após rodar `jest` (que trunca tabelas de seed como `iam_roles`), use o especialista [`qa-frontend-playwright`](../qa-frontend-playwright/SKILL.md) e seu padrão [`global-setup-seed.md`](../qa-frontend-playwright/references/global-setup-seed.md) para reaplicar `seed-iam-permissions.ts` automaticamente antes da suíte de browser.

---

## 4. Padrão 1: Testes End-to-End (E2E Flow)

Testam a jornada completa do usuário/lojista pela API HTTP:

### Estrutura de um Teste E2E Flow
Localização: `packages/<pkg>/__tests__/e2e/<flow-name>.spec.ts`

```typescript
import request from "supertest";
import { describe, it, expect, beforeAll, afterAll, beforeEach } from "@jest/globals";
import { INestApplication } from "@nestjs/common";
import { FastifyAdapter } from "@nestjs/platform-fastify";
import { Test } from "@nestjs/testing";
import { AppModule } from "../../../apps/api/app.module";
import { truncateTables, getTestPool } from "../test-utils/db";

describe("Catalog Lifecycle Flow (E2E)", () => {
  let app: INestApplication;
  let authToken: string;
  let tenantId: string;

  beforeAll(async () => {
    const moduleRef = await Test.createTestingModule({
      imports: [AppModule],
    }).compile();

    app = moduleRef.createNestApplication(new FastifyAdapter());
    await app.init();
    await (app.getHttpAdapter().getInstance() as any).ready();

    // Setup de autenticação real via flow de auth
    const authRes = await request(app.getHttpServer())
      .post("/iam/authentication/sign-in")
      .send({ email: "admin@loja.local", password: "Password123!" });

    authToken = authRes.body.data.accessToken;
    tenantId = authRes.body.data.tenantId;
  });

  afterAll(async () => {
    await app.close();
  });

  beforeEach(async () => {
    await truncateTables(["catalog_products", "catalog_categories"]);
  });

  it("deve executar o fluxo completo: criar categoria → cadastrar produto → consultar vitrine", async () => {
    // 1. Criar Categoria
    const catRes = await request(app.getHttpServer())
      .post("/catalog/categories")
      .set("Authorization", `Bearer ${authToken}`)
      .set("x-tenant-id", tenantId)
      .send({ name: "Bebidas", slug: "bebidas" });

    expect(catRes.status).toBe(201);
    const categoryId = catRes.body.data.id;

    // 2. Criar Produto vinculado à Categoria
    const prodRes = await request(app.getHttpServer())
      .post("/catalog/products")
      .set("Authorization", `Bearer ${authToken}`)
      .set("x-tenant-id", tenantId)
      .send({
        name: "Suco Natural",
        slug: "suco-natural",
        categoryId,
        type: "PRODUCT",
      });

    expect(prodRes.status).toBe(201);
    const productId = prodRes.body.data.id;

    // 3. Consultar vitrine e verificar integridade
    const getRes = await request(app.getHttpServer())
      .get(`/catalog/products/${productId}`)
      .set("Authorization", `Bearer ${authToken}`)
      .set("x-tenant-id", tenantId);

    expect(getRes.status).toBe(200);
    expect(getRes.body.data.name).toBe("Suco Natural");
    expect(getRes.body.data.categoryId).toBe(categoryId);
  });
});
```

---

## 5. Padrão 2: Testes de Integração com Banco Real (Direct Instantiation)

Para testes focados em regras de negócio complexas, concorrência, transações e validação de constraints sem o overhead do HTTP:

### Estrutura de Container Direto (Direct Instantiation)
Localização: `packages/<pkg>/<subdomain>/__tests__/<feature>.integration.spec.ts`

```typescript
import { describe, it, expect, beforeAll, afterAll, beforeEach } from "@jest/globals";
import { getTestPool, truncateTables } from "../../test-utils/db";
import { ProductRepository } from "../product.repository";
import { ProductService } from "../product.service";
import { drizzle } from "drizzle-orm/node-postgres";
import * as schema from "../../catalog.schema";
import { faker } from "@faker-js/faker";

describe("Product Persistence & Soft Delete (Integration)", () => {
  let pool: any;
  let db: any;
  let repository: ProductRepository;
  let service: ProductService;

  beforeAll(async () => {
    pool = getTestPool();
    db = drizzle({ client: pool, schema });
    repository = new ProductRepository(db);
    service = new ProductService(repository);
  });

  afterAll(async () => {
    // Pool gerenciado globalmente ou fechado no final
  });

  beforeEach(async () => {
    await truncateTables(["catalog_products"]);
  });

  it("deve aplicar soft-delete real no Postgres e permitir reuso do slug único", async () => {
    const tenantId = faker.string.uuid();
    const slug = "produto-teste";

    // Inserir primeiro produto
    const p1 = await service.createProduct({
      tenantId,
      name: "Produto 1",
      slug,
    });

    expect(p1.id).toBeDefined();

    // Soft delete do primeiro produto
    await service.softDeleteProduct(tenantId, p1.id);

    // Confirmar que deleted_at foi preenchido no Postgres
    const rawDeleted = await db.query.catalogProducts.findFirst({
      where: (t: any, { eq }: any) => eq(t.id, p1.id),
    });
    expect(rawDeleted.deletedAt).toBeInstanceOf(Date);

    // Criar segundo produto com o MESMO slug (deve funcionar graças ao índice parcial WHERE deleted_at IS NULL)
    const p2 = await service.createProduct({
      tenantId,
      name: "Produto 2 Reutilizando Slug",
      slug,
    });

    expect(p2.id).toBeDefined();
    expect(p2.id).not.toBe(p1.id);
  });
});
```

---

## 6. Utilização de Test Factories

Nunca hardcode dados ou use fixtures estáticas. Crie factories geradoras:

```typescript
// packages/<pkg>/__tests__/factories/product.factory.ts
import { faker } from "@faker-js/faker";

export function createProductPayload(overrides = {}) {
  return {
    name: faker.commerce.productName(),
    slug: faker.helpers.slugify(faker.commerce.productName()).toLowerCase(),
    type: "PRODUCT" as const,
    hasStock: true,
    ...overrides,
  };
}
```

---

## 7. Anti-Patterns a Evitar Rigorosamente

| Proibido (Anti-Pattern) | Motivo | O que fazer em vez disso |
|---|---|---|
| `jest.mock('../repository')` | Oculta erros de SQL, tipos e constraints | Instanciar o Repository real com o pool do PostgreSQL de teste |
| Mocks de `drizzle.select()` / `drizzle.insert()` | Mocks de query builders são frágeis e ilusórios | Executar contra o banco real `app_test` |
| Testes unitários com dezenas de `jest.fn()` para controllers | Não testam validação de DTO nem autorização | Criar teste E2E usando supertest com a aplicação NestJS/Fastify |
| Hardcode de IDs estáticos (`'1'`, `'abc'`) | Causa colisões de chave e falhas de constraint | Gerar UUIDv7 via factory ou `faker.string.uuid()` |
| Compartilhar estado sujo entre testes | Gera testes intermitentes (flaky) | `truncateTables()` no `beforeEach` ou `afterEach` |
| Ignorar concorrência e constraints | Falha em produção sob carga | Testar race conditions e constraints reais do Postgres |

---

## 8. Comandos de Execução

```bash
# Executar todos os testes do package com banco real
yarn nx test @platform/<package>

# Executar suíte E2E específica
bash scripts/test-with-jest.sh packages/<pkg>/jest.config.ts packages/<pkg>/__tests__/e2e/<flow>.spec.ts

# Executar teste de integração específico
bash scripts/test-with-jest.sh packages/<pkg>/jest.config.ts packages/<pkg>/<subdomain>/__tests__/<feature>.integration.spec.ts
```
