# Exemplos de Testes

Este arquivo mostra **3 exemplos práticos** de testes que usam o helper genérico `test.setup.ts`:

1. **Teste de Service** (banco real, factory, sem mocks)
2. **Teste E2E** (HTTP com `supertest`)
3. **Teste com helper de insert** (`insertEntity` para criar entidades com UUIDv7)

---

## 1. Teste de Service — `account.service.spec.ts`

Testa o `AccountService` em isolamento, com banco PostgreSQL real e factories para gerar dados.

```typescript
import { DataSource } from 'typeorm';
import * as argon2 from 'argon2';
import { AccountService } from '../core/services/account.service';
import {
  setupIdentityServiceTest,
  closeServiceTestApp,
  truncateAllTables,
  insertEntity,
} from '../../__tests__/setup-test-db';
import { insertEntity as _insertEntityShared } from '@hub/shared-lib/test';
import { profileFactory } from '../../__tests__/factory/profile.test-factory';
import { accountFactory } from '../../__tests__/factory/account.test-factory';
import { Account } from '../../persistence/entities/accounts.entities';
import { Profile } from '../../persistence/entities/profiles.entities';

describe('AccountService (banco real)', () => {
  let service: AccountService;
  let dataSource: DataSource;

  beforeAll(async () => {
    // Resolve service + DataSource via DI com banco de teste
    const ctx = await setupIdentityServiceTest(AccountService);
    service = ctx.service;
    dataSource = ctx.dataSource;
  });

  afterAll(async () => {
    await closeServiceTestApp();
  });

  beforeEach(async () => {
    // Isola cada teste: trunca todas as tabelas
    await truncateAllTables(dataSource);
  });

  // ─── Sanidade ───
  it('deve estar definido', () => {
    expect(service).toBeDefined();
  });

  // ─── create ───
  describe('create', () => {
    it('deve criar conta local com hash argon2 (não plain text)', async () => {
      const result = await service.create({
        Email: 'novo@example.com',
        Password: 'Password@123',
      });

      expect(result.Id).toBeDefined();
      expect(result.Email).toBe('novo@example.com');
      expect(result.Provider).toBe('local');

      // Senha DEVE ser hash, não plain
      expect(result.Password).not.toBe('Password@123');
      expect(await argon2.verify(result.Password as string, 'Password@123')).toBe(true);
    });
  });

  // ─── createWithProfile (transação atômica) ───
  describe('createWithProfile (transação atômica)', () => {
    it('deve criar account + profile vinculados', async () => {
      const profile = profileFactory.build();
      const result = await service.createWithProfile({
        Email: profile.Email as string,
        Password: 'Password@123',
        Provider: 'local',
        HashRefreshToken: null,
        EmailVerified: false,
        Status: true,
        FirstName: profile.FirstName as string,
        LastName: profile.LastName ?? null,
        Photo: profile.Photo ?? null,
      });

      expect(result.Id).toBeDefined();

      // Verifica no banco real
      const profileFromDb = await dataSource
        .getRepository(Profile)
        .findOne({ where: { AccountId: result.Id } });
      expect(profileFromDb).toBeDefined();
    });

    it('deve fazer rollback se Email duplicado', async () => {
      await service.createWithProfile({
        Email: 'dup@example.com',
        Password: 'Password@123',
        Provider: 'local',
        HashRefreshToken: null,
        EmailVerified: false,
        Status: true,
        FirstName: 'A',
        LastName: null,
        Photo: null,
      });

      await expect(
        service.createWithProfile({
          Email: 'dup@example.com', // ← unique constraint violation
          Password: 'Password@123',
          Provider: 'local',
          HashRefreshToken: null,
          EmailVerified: false,
          Status: true,
          FirstName: 'B',
          LastName: null,
          Photo: null,
        }),
      ).rejects.toThrow();

      // Apenas 1 conta existe — rollback funcionou
      const all = await dataSource.getRepository(Account).find();
      expect(all.length).toBe(1);
    });
  });

  // ─── findOneById ───
  describe('findOneById', () => {
    it('deve encontrar uma conta por ID', async () => {
      const created = await service.create({
        Email: 'byid@example.com',
        Password: 'Password@123',
      });
      const found = await service.findOneById(created.Id);
      expect(found?.Id).toBe(created.Id);
    });
  });
});
```

**Pontos-chave:**
- ✅ `setupIdentityServiceTest(AccountService)` resolve a service via DI
- ✅ `truncateAllTables(dataSource)` isola cada teste
- ✅ Verifica no banco real com `dataSource.getRepository(...)`
- ✅ Testa transações atômicas com rollback

---

## 2. Teste E2E — `auth.spec.ts`

Testa endpoints HTTP com `supertest` + JWT real + RabbitMQ mockado (via `jest.mock('nodemailer')`).

```typescript
import request from 'supertest';
import { INestApplication } from '@nestjs/common';
import { DataSource } from 'typeorm';
import { createIdentityApp } from '../../__tests__/e2e/setup';
import { accountFactory } from '../../__tests__/factory/account.test-factory';
import { profileFactory } from '../../__tests__/factory/profile.test-factory';
import { HttpStatus } from '@nestjs/common';

// Mocka serviços externos (RabbitMQ, SMTP, etc.)
jest.mock('nodemailer', () => ({
  createTransport: jest.fn().mockReturnValue({
    sendMail: jest.fn().mockResolvedValue({ messageId: 'mock-id' }),
  }),
}));

describe('AuthController (e2e)', () => {
  let app: INestApplication;
  let dataSource: DataSource;
  let accessToken: string;

  beforeAll(async () => {
    const setup = await createIdentityApp();
    app = setup.app;
    dataSource = setup.dataSource;
  });

  afterAll(async () => {
    await app.close();
  });

  // ─── Registro de conta ───
  describe('POST /auth/signup', () => {
    it('cria conta com dados válidos', async () => {
      const account = accountFactory.build();
      const profile = profileFactory.build();
      const userData = {
        Email: account.Email,
        Password: 'Test@123',
        FirstName: profile.FirstName,
        LastName: profile.LastName,
      };

      const res = await request(app.getHttpServer())
        .post('/auth/signup')
        .send(userData)
        .expect(HttpStatus.CREATED);

      expect(res.body).toHaveProperty('data');
      expect(res.body.data.Email).toBe(userData.Email?.toLowerCase());
      expect(res.body.data.Status).toBe(true);
      expect(res.body.data).not.toHaveProperty('Password'); // ← nunca exposto
      expect(res.body.data).not.toHaveProperty('HashRefreshToken');
    });

    it('não permite Email duplicado (409)', async () => {
      const account = accountFactory.build();
      const userData = {
        Email: account.Email,
        Password: 'Test@123',
        FirstName: 'User',
      };

      // Cria primeira conta
      await request(app.getHttpServer())
        .post('/auth/signup')
        .send(userData)
        .expect(HttpStatus.CREATED);

      // Tenta criar de novo — deve falhar
      const res = await request(app.getHttpServer())
        .post('/auth/signup')
        .send({ ...userData, FirstName: 'Other' })
        .expect(HttpStatus.CONFLICT);

      expect(res.body.message).toBe('E-mail já cadastrado');
    });
  });

  // ─── Signin + acesso a rota protegida ───
  describe('POST /auth/signin + GET /auth/me', () => {
    beforeAll(async () => {
      // Cria usuário e faz login para obter token
      const account = accountFactory.build();
      await request(app.getHttpServer())
        .post('/auth/signup')
        .send({
          Email: account.Email,
          Password: 'Test@123',
          FirstName: 'User',
        });

      const loginRes = await request(app.getHttpServer())
        .post('/auth/signin')
        .send({ Email: account.Email, Password: 'Test@123' })
        .expect(HttpStatus.OK);

      accessToken = loginRes.body.data.AccessToken;
    });

    it('retorna dados do account autenticado via JWT', async () => {
      const res = await request(app.getHttpServer())
        .get('/auth/me')
        .set('Authorization', `Bearer ${accessToken}`)
        .expect(HttpStatus.OK);

      expect(res.body.data).toHaveProperty('Email');
    });

    it('rejeita acesso sem token (401)', async () => {
      await request(app.getHttpServer())
        .get('/auth/me')
        .expect(HttpStatus.UNAUTHORIZED);
    });
  });
});
```

**Pontos-chave:**
- ✅ `createIdentityApp()` cria o app inteiro com `IdentityModule`
- ✅ `jest.mock('nodemailer')` para SMTP (serviço externo, não DB)
- ✅ `request(app.getHttpServer())` para chamadas HTTP
- ✅ `expect(HttpStatus.CREATED)` em vez de magic numbers

---

## 3. Teste com `insertEntity` (helper para evitar bug do `Id` null)

Quando você precisa criar dados no banco SEM usar o service (ex.: seed de catálogo, setup complexo), use `insertEntity` em vez de `getRepository(X).save({...})` direto.

```typescript
import { DataSource } from 'typeorm';
import { TenantService } from '../core/services/tenant.service';
import { Tenant } from '../../persistence/entities/tenants.entities';
import {
  setupIdentityServiceTest,
  closeServiceTestApp,
  truncateAllTables,
} from '../../__tests__/setup-test-db';
import { insertEntity } from '@hub/shared-lib/test';
import { tenantFactory } from '../../__tests__/factory/tenant.test-factory';

describe('TenantService (banco real)', () => {
  let service: TenantService;
  let dataSource: DataSource;

  beforeAll(async () => {
    const ctx = await setupIdentityServiceTest(TenantService);
    service = ctx.service;
    dataSource = ctx.dataSource;
  });

  afterAll(async () => {
    await closeServiceTestApp();
  });

  beforeEach(async () => {
    await truncateAllTables(dataSource);
  });

  describe('update', () => {
    it('deve atualizar dados do tenant', async () => {
      // ✅ Usa insertEntity (gera UUIDv7 explicitamente)
      const created = await insertEntity(dataSource, Tenant, {
        ...tenantFactory.build(),
        Name: 'Old',
        Slug: 'old',
        Status: 'active',
      });

      const updated = await service.update(created.Id, { Name: 'New' });
      expect(updated?.Name).toBe('New');
      expect(updated?.Slug).toBe('old'); // inalterado
    });
  });
});
```

**Por que `insertEntity` é necessário?**

`dataSource.getRepository(Tenant).save({...})` NÃO chama o construtor da entidade, então o `Id` (que seria gerado via `uuidv7()`) não é setado → **erro de constraint `null value in column "Id"`**.

`insertEntity` resolve isso gerando o `Id` UUIDv7 explicitamente e chamando `repo.create()` + `repo.save()` corretamente.

**Regra de ouro**: NUNCA use `getRepository(X).save({...})` direto em testes. SEMPRE use `insertEntity(dataSource, X, {...})`.

---

## 4. Setup padrão `setup-test-db.ts`

Este é o **ponto de entrada da Camada 2** — deve ser o ÚNICO arquivo que cada package precisa customizar:

```typescript
// packages/<pkg>/__tests__/setup-test-db.ts

import { createServiceTestApp, InjectableClass, insertEntity } from '@hub/shared-lib/test';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { TypeOrmModule } from '@nestjs/typeorm';
import { ModuleMetadata } from '@nestjs/common';
import typeormConfig, { ALL_ENTITIES, ALL_MIGRATIONS } from '../config/typeorm.config';
import { PkgModule } from '../pkg.module';

export const pkgModuleMetadata: ModuleMetadata = {
  imports: [
    ConfigModule.forRoot({ isGlobal: true, envFilePath: ['.env.test'], load: [typeormConfig] }),
    TypeOrmModule.forRootAsync({
      name: '<pkg-name>',
      imports: [ConfigModule],
      inject: [ConfigService],
      useFactory: (cs: ConfigService) => ({
        ...cs.get('typeorm'),
        entities: ALL_ENTITIES,
        migrations: ALL_MIGRATIONS,
        migrationsRun: true,
        synchronize: false,
      }),
    }),
    PkgModule,
  ],
};

let activeApp: { close: () => Promise<void> } | null = null;

export async function setupPkgServiceTest<T>(ServiceClass: InjectableClass<T>) {
  const ctx = await createServiceTestApp<T>(pkgModuleMetadata, ServiceClass, {
    dataSourceName: '<pkg-name>',
    resetDatabase: true,
  });
  activeApp = ctx.app as unknown as { close: () => Promise<void> };
  return { service: ctx.service, dataSource: ctx.dataSource };
}

export async function closePkgServiceTest() {
  if (activeApp) {
    await activeApp.close();
    activeApp = null;
  }
}

export async function truncateAllTables(dataSource: DataSource) {
  await dataSource.query(`TRUNCATE TABLE "YourTable1", "YourTable2" RESTART IDENTITY CASCADE`);
}

// Re-exporta insertEntity para conveniência
export { insertEntity };
```

---

## Resumo: qual helper usar?

| Situação | Helper |
|----------|--------|
| Testar service isolado com DI | `setupIdentityServiceTest(ServiceClass)` |
| Testar controller HTTP com supertest | `createIdentityApp()` |
| Inserir entidade no banco (seed/setup) | `insertEntity(dataSource, Entity, data)` |
| Limpar tabelas entre testes | `truncateAllTables(dataSource)` |
| Testar transação atômica com rollback | `expect(...).rejects.toThrow()` + contar rows |
| Hash de senha (verificar não plain text) | `argon2.verify(hash, plain)` |

---

## Referências

- Helper genérico: `shared/lib/test/test.setup.ts`
- Helper do package: `packages/<pkg>/__tests__/setup-test-db.ts`
- Factories: `packages/<pkg>/__tests__/factory/*.test-factory.ts`
- Exemplo real: `packages/identity/authentication/__tests__/account.service.spec.ts`
- Exemplo e2e real: `packages/identity/authentication/__tests__/e2e/auth.spec.ts`
