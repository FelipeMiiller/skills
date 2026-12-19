# Stack Configuration

## Table of Contents

1. NestJS + Fastify Bootstrap (line ~10)
2. Prisma Setup (line ~60)
3. DTOs and Validation (line ~100)
4. Exception Filter (line ~170)
5. Biome Configuration (line ~250)
6. NestJS Module Definition (line ~290)
7. **NX Flat Layout (sem pasta `src/`)** (line ~425) — **REQUIRED in monorepo mode**

---

## 1. NestJS + Fastify Bootstrap

Fastify is the recommended HTTP adapter for modular monoliths. It's ~2-3x faster than Express with better TypeScript support and a plugin architecture that aligns with the modular philosophy.

```typescript
// apps/api/main.ts                  # FLAT — entrypoint na raiz de apps/api/
import { NestFactory } from '@nestjs/core'
import { FastifyAdapter, NestFastifyApplication } from '@nestjs/platform-fastify'
import { ValidationPipe, Logger } from '@nestjs/common'
import { SwaggerModule, DocumentBuilder } from '@nestjs/swagger'
import { AppModule } from './app.module'
import { HttpExceptionFilter } from '@project/shared/infrastructure'

async function bootstrap() {
  const app = await NestFactory.create<NestFastifyApplication>(AppModule, new FastifyAdapter({ logger: true }))

  // Global prefix
  app.setGlobalPrefix('api')

  // Validation
  app.useGlobalPipes(
    new ValidationPipe({
      whitelist: true,
      forbidNonWhitelisted: true,
      transform: true,
      transformOptions: { enableImplicitConversion: true },
    }),
  )

  // Exception filter
  app.useGlobalFilters(new HttpExceptionFilter())

  // Swagger
  const config = new DocumentBuilder()
    .setTitle('Modular Monolith API')
    .setDescription('API documentation')
    .setVersion('1.0')
    .addBearerAuth()
    .build()
  SwaggerModule.setup('docs', app, SwaggerModule.createDocument(app, config))

  const port = process.env.PORT ?? 3000
  await app.listen(port, '0.0.0.0')
  Logger.log(`Application running on port ${port}`, 'Bootstrap')
}

bootstrap()
```

### Express Alternative

If the team prefers Express or needs Express-specific middleware:

```typescript
// apps/api/main.ts                  # FLAT
import { NestFactory } from '@nestjs/core'
import { AppModule } from './app.module'

async function bootstrap() {
  const app = await NestFactory.create(AppModule)
  // ... same configuration as above, without FastifyAdapter
  await app.listen(process.env.PORT ?? 3000)
}

bootstrap()
```

---

## 2. Prisma Setup

### PrismaService

```typescript
// shared/shared/infrastructure/database/prisma.service.ts    # FLAT
import { Injectable, OnModuleInit, OnModuleDestroy, Logger } from '@nestjs/common'
import { PrismaClient } from '@prisma/client'

@Injectable()
export class PrismaService extends PrismaClient implements OnModuleInit, OnModuleDestroy {
  private readonly logger = new Logger(PrismaService.name)

  async onModuleInit() {
    await this.$connect()
    this.logger.log('Database connection established')
  }

  async onModuleDestroy() {
    await this.$disconnect()
    this.logger.log('Database connection closed')
  }
}
```

### PrismaModule

```typescript
// shared/shared/infrastructure/database/prisma.module.ts    # FLAT
import { Global, Module } from '@nestjs/common'
import { PrismaService } from './prisma.service'

@Global()
@Module({
  providers: [PrismaService],
  exports: [PrismaService],
})
export class PrismaModule {}
```

---

## 3. DTOs and Validation

### Create DTO with Swagger

```typescript
// shared/billing/application/dtos/create-billing-plan.dto.ts
import { ApiProperty, ApiPropertyOptional } from '@nestjs/swagger'
import { IsString, IsInt, IsEnum, IsNotEmpty, Min, MinLength, MaxLength } from 'class-validator'
import { Transform } from 'class-transformer'

export class CreateBillingPlanDto {
  @ApiProperty({ example: 'Pro Plan', minLength: 2, maxLength: 100 })
  @IsString()
  @IsNotEmpty()
  @MinLength(2)
  @MaxLength(100)
  @Transform(({ value }) => value?.trim())
  name: string

  @ApiProperty({ example: 2999, description: 'Price in cents' })
  @IsInt()
  @Min(0)
  priceInCents: number

  @ApiProperty({ enum: ['MONTHLY', 'YEARLY'] })
  @IsEnum(['MONTHLY', 'YEARLY'])
  interval: string
}
```

### Pagination DTO (Reusable)

```typescript
// shared/shared/domain/dtos/pagination.dto.ts               # FLAT
import { ApiPropertyOptional } from '@nestjs/swagger'
import { IsOptional, IsString, IsInt, Min, Max } from 'class-validator'
import { Type, Transform } from 'class-transformer'

export class PaginationDto {
  @ApiPropertyOptional({ description: 'Cursor for pagination' })
  @IsOptional()
  @IsString()
  cursor?: string

  @ApiPropertyOptional({ minimum: 1, maximum: 100, default: 20 })
  @IsOptional()
  @Type(() => Number)
  @IsInt()
  @Min(1)
  @Max(100)
  @Transform(({ value }) => value ?? 20)
  limit: number = 20
}
```

### Response DTO

```typescript
// shared/billing/application/dtos/billing-plan-response.dto.ts
import { ApiProperty } from '@nestjs/swagger'
import { BillingPlan } from '../../domain/entities/billing-plan.entity'

export class BillingPlanResponseDto {
  @ApiProperty() id: string
  @ApiProperty() name: string
  @ApiProperty() priceInCents: number
  @ApiProperty() interval: string
  @ApiProperty() createdAt: Date

  static from(plan: BillingPlan): BillingPlanResponseDto {
    const dto = new BillingPlanResponseDto()
    dto.id = plan.id
    dto.name = plan.name
    dto.priceInCents = plan.priceInCents
    dto.interval = plan.interval
    dto.createdAt = plan.createdAt
    return dto
  }
}
```

---

## 4. Exception Filter

Maps domain exceptions to HTTP status codes. Keeps domain logic free from HTTP concerns.

```typescript
// shared/shared/infrastructure/filters/http-exception.filter.ts    # FLAT
import { ExceptionFilter, Catch, ArgumentsHost, HttpException, HttpStatus, Logger } from '@nestjs/common'

type DomainErrorClass = new (...args: unknown[]) => Error
type HttpExceptionCreator = (message: string) => HttpException

@Catch()
export class HttpExceptionFilter implements ExceptionFilter {
  private readonly logger = new Logger(HttpExceptionFilter.name)

  /** Map domain exceptions to HTTP status codes. Add new domain exceptions here as your modules grow. */
  private readonly errorMap = new Map<DomainErrorClass, HttpExceptionCreator>()

  /** Register a domain error to HTTP exception mapping. Call this from module initialization to register module-specific errors. */
  registerError(errorClass: DomainErrorClass, creator: HttpExceptionCreator): void {
    this.errorMap.set(errorClass, creator)
  }

  catch(exception: unknown, host: ArgumentsHost): void {
    const ctx = host.switchToHttp()
    const response = ctx.getResponse()
    const request = ctx.getRequest()

    const httpException = this.resolveHttpException(exception)
    const status = httpException.getStatus()
    const body = httpException.getResponse()

    response.status(status).send({
      ...(typeof body === 'object' ? body : { message: body }),
      timestamp: new Date().toISOString(),
      path: request.url,
    })
  }

  private resolveHttpException(exception: unknown): HttpException {
    if (exception instanceof HttpException) return exception

    if (exception instanceof Error) {
      const mapped = this.mapDomainError(exception)
      if (mapped) return mapped
      this.logger.error(exception.message, exception.stack)
    } else {
      this.logger.error('Unknown exception', exception)
    }

    return new HttpException('Internal server error', HttpStatus.INTERNAL_SERVER_ERROR)
  }

  private mapDomainError(error: Error): HttpException | null {
    for (const [errorType, creator] of this.errorMap.entries()) {
      if (error instanceof errorType) return creator(error.message)
    }
    return null
  }
}
```

### Usage — Registering Module Errors

```typescript
// shared/billing/billing.module.ts
import { Module, OnModuleInit } from '@nestjs/common'
import { HttpExceptionFilter } from '@project/shared/infrastructure'
import { NotFoundException, ConflictException } from '@nestjs/common'
import { BillingPlanNotFoundError } from './domain/exceptions'

@Module({
  /* ... */
})
export class BillingModule implements OnModuleInit {
  constructor(private readonly exceptionFilter: HttpExceptionFilter) {}

  onModuleInit() {
    this.exceptionFilter.registerError(BillingPlanNotFoundError, (msg) => new NotFoundException(msg))
  }
}
```

---

## 5. Biome Configuration

Biome replaces both ESLint and Prettier with a single, significantly faster tool.

```json
{
  "$schema": "https://biomejs.dev/schemas/1.9.0/schema.json",
  "organizeImports": { "enabled": true },
  "linter": {
    "enabled": true,
    "rules": {
      "recommended": true,
      "style": { "useConst": "error", "useTemplate": "error" },
      "complexity": { "noForEach": "off" },
      "suspicious": { "noExplicitAny": "error" }
    }
  },
  "formatter": {
    "enabled": true,
    "formatWithErrors": false,
    "indentStyle": "space",
    "indentWidth": 2,
    "lineWidth": 100,
    "lineEnding": "lf"
  },
  "javascript": {
    "formatter": { "quoteStyle": "single", "trailingCommas": "all", "semicolons": "always" }
  },
  "files": {
    "include": ["**/*.ts", "**/*.tsx", "**/*.js", "**/*.jsx"],
    "ignore": ["node_modules", "dist", "coverage", ".nx"]
  }
}
```

### Package.json Scripts

```json
{
  "scripts": {
    "lint": "biome check .",
    "lint:fix": "biome check --write .",
    "format": "biome format --write ."
  }
}
```

---

## 6. NestJS Module Definition Pattern

Every domain module follows this structure. This example shows the **simple service pattern** (default):

```typescript
// shared/billing/billing.module.ts
import { Module } from '@nestjs/common'
import { EventEmitterModule } from '@nestjs/event-emitter'

// Presentation
import { BillingPlanController } from './presentation/billing-plan.controller'

// Application — Services
import { BillingPlanService } from './application/services/billing-plan.service'

// Application — Event Handlers
import { OnUserCreatedHandler } from './application/handlers/on-user-created.handler'

// Infrastructure — Repositories
import { PrismaBillingPlanRepository } from './infrastructure/repositories/prisma-billing-plan.repository'

// Domain — Constants
import { BILLING_PLAN_REPOSITORY } from './domain/repositories/billing-plan.repository'

// Shared — Events
import { EVENT_PUBLISHER } from '@project/shared/contracts'
import { EventPublisherModule } from '@project/shared/infrastructure'

@Module({
  imports: [EventPublisherModule],
  controllers: [BillingPlanController],
  providers: [
    BillingPlanService,
    OnUserCreatedHandler,
    { provide: BILLING_PLAN_REPOSITORY, useClass: PrismaBillingPlanRepository },
  ],
  // Only export what other modules need (contracts, not internals)
  exports: [],
})
export class BillingModule {}
```

For CQRS modules, add `CqrsModule` to imports and replace the service with command/query handlers:

```typescript
import { CqrsModule } from '@nestjs/cqrs'

const CommandHandlers = [CreateBillingPlanHandler]
const QueryHandlers = [GetBillingPlanHandler]

@Module({
  imports: [CqrsModule, EventPublisherModule],
  controllers: [BillingPlanController],
  providers: [
    ...CommandHandlers,
    ...QueryHandlers,
    OnUserCreatedHandler,
    { provide: BILLING_PLAN_REPOSITORY, useClass: PrismaBillingPlanRepository },
  ],
  exports: [],
})
export class BillingModule {}
```

**Key points:**

- Bind repository interface to implementation via DI
- Export NOTHING unless another module genuinely needs it
- Cross-module communication goes through events, not exports
- Use simple services by default; upgrade to CQRS only when the module's complexity warrants it

---

## 7. NX Flat Layout (sem pasta `src/`)

> **Regra canônica (2026-09-01 — plataforma-comercio).** Em modo monorepo NX, **NÃO usar pasta `src/`** dentro de `apps/` ou `shared/`. Cada workspace NX tem seus entrypoints (`main.ts`, `app.module.ts`, `*.module.ts`, `index.ts`, `drizzle.config.ts`, etc.) na **raiz** do workspace. Subpastas (`domain/`, `application/`, `infrastructure/`, `presentation/`, `core/`, `http/`, `drizzle/`, `migrations/`) **só** para organizar artefatos internos — nunca como wrapper `src/`.

### Por que flat (e não `src/`)

| Razão | Benefício |
|---|---|
| **Menos aninhamento** | `apps/api/main.ts` em vez de `apps/api/src/main.ts`; imports relativos mais curtos (`./app.module` em vez de `../../../app.module`). |
| **Alinhamento com NX 16+** | Nx moderno (`--preset=nest`) gera projetos sem `src/` por padrão. Manter o padrão evita mover arquivos após o scaffold. |
| **Refactor-friendly** | Mover um arquivo entre workspaces não exige ajustar paths `../../` — o entrypoint raiz fica no mesmo nível. |
| **CI mais simples** | Greps `apps/*/main.ts` e `shared/*/index.ts` substituem `apps/*/src/main.ts` e `shared/*/src/index.ts`. |
| **Mesmo padrão da referência** | `temp/userhub-back/apps/identity/main.ts` + `temp/userhub-back/packages/identity/identity.module.ts` + `temp/userhub-back/packages/notification/index.ts` (todos na raiz). |

### Estrutura canônica (NX monorepo flat)

```text
backend/
├── nx.json
├── package.json                          # private: true, workspaces: ["apps/*", "shared/*"]
├── tsconfig.base.json
│
├── apps/
│   └── api/                              # NestJS app (Fastify)
│       ├── main.ts                       # RAIZ — entrypoint (não src/main.ts)
│       ├── app.module.ts                 # RAIZ — root module
│       ├── app.controller.ts             # RAIZ — GET /health
│       ├── api.http                      # RAIZ — REST Client smoke
│       ├── project.json                  # NX targets: serve/build/lint/test/db:migrate
│       ├── tsconfig.json
│       ├── tsconfig.app.json
│       └── webpack.config.js             # ou esbuild config (NX moderno)
│
└── shared/
    ├── shared/
    │   ├── domain/                       # Shared kernel
    │   │   ├── entities/
    │   │   ├── value-objects/
    │   │   └── dtos/                     # ex.: pagination.dto.ts na RAIZ de domain/
    │   ├── contracts/                    # Cross-module event/command interfaces
    │   ├── infrastructure/               # Database, logging, config, filters
    │   │   ├── database/
    │   │   │   ├── prisma.service.ts     # RAIZ de database/ (não src/database/)
    │   │   │   └── prisma.module.ts
    │   │   └── filters/
    │   │       └── http-exception.filter.ts
    │   ├── shared.module.ts              # @Global() — RAIZ
    │   └── index.ts                      # barrel — RAIZ
    │
    └── {module}/                         # Por bounded context (billing, identity, ...)
        ├── domain/
        │   ├── entities/
        │   ├── aggregates/
        │   ├── value-objects/
        │   ├── repositories/             # interfaces (ports)
        │   ├── policies/
        │   ├── exceptions/
        │   └── events/
        ├── application/
        │   ├── services/
        │   ├── commands/                 # somente se CQRS justificado
        │   ├── queries/                  # somente se CQRS justificado
        │   ├── handlers/
        │   ├── facades/
        │   └── dtos-or-schemas/
        ├── infrastructure/
        │   ├── persistence/              # repos concretos, mappers
        │   ├── integrations/             # adapters externos
        │   ├── mappers/
        │   └── workers/
        ├── presentation/
        │   ├── http/                     # controllers
        │   ├── websocket/
        │   └── consumers/
        ├── {module}.module.ts            # NestJS Module — RAIZ
        └── index.ts                      # barrel — RAIZ (contrato público)
```

### Pattern 2 (subdomínios) — quando um bounded context cresce

```text
shared/identity/                            # @platform/identity — Pattern 2
├── identity.module.ts                    # RAIZ — agrega os 4 subdomínios
├── shared/                               # kernel (IdentityPersistenceModule, schema Drizzle)
│   ├── shared-kernel.module.ts           # @Global() — RAIZ de shared/
│   ├── schema.ts                         # Drizzle schema consolidado
│   ├── repositories/
│   └── migrations/
├── account/                              # subdomínio
│   ├── account.module.ts                 # RAIZ de account/
│   ├── core/                             # entities, services, repositories
│   └── http/                             # controllers, schemas Zod, dtos
├── authentication/                       # subdomínio
│   ├── authentication.module.ts          # RAIZ de authentication/
│   ├── core/                             # AuthService, AccountService, EmailProducer
│   ├── strategies/                       # Local/Jwt/Refresh/GoogleOauth
│   ├── guards/                           # LocalAuthGuard, RefreshAuthGuard
│   └── http/                             # AuthController + MeController
├── catalog/                              # subdomínio
│   ├── catalog.module.ts                 # RAIZ de catalog/
│   ├── core/                             # 3 entities + repos + CatalogSeedService
│   └── http/                             # CatalogController
└── tenant/                               # subdomínio
    ├── tenant.module.ts                  # RAIZ de tenant/
    ├── core/                             # 6 services (Tenant, AccountTenant, ...)
    └── http/                             # 6 controllers
```

### `tsconfig.base.json` paths (NX flat)

```json
{
  "compilerOptions": {
    "baseUrl": ".",
    "paths": {
      "@project/shared/domain":            ["shared/shared/domain/index.ts"],
      "@project/shared/contracts":         ["shared/shared/contracts/index.ts"],
      "@project/shared/infrastructure":    ["shared/shared/infrastructure/index.ts"],
      "@project/shared":                   ["shared/shared/index.ts"],
      "@project/billing":                  ["shared/billing/index.ts"],
      "@project/identity":                 ["shared/identity/index.ts"],
      "@project/orders":                   ["shared/orders/index.ts"]
    }
  }
}
```

> **Mudança vs template original:** paths apontam para `shared/<x>/index.ts` (raiz), **não** `shared/<x>/src/index.ts`. NX flat não tem `src/`.

### `project.json` mínimo (lib flat)

```json
{
  "name": "billing",
  "$schema": "../../node_modules/nx/schemas/project-schema.json",
  "sourceRoot": "shared/billing",
  "projectType": "library",
  "tags": ["scope:billing", "type:domain-lib"],
  "targets": {
    "build": {
      "executor": "nx:run-commands",
      "options": { "cwd": "shared/billing", "command": "tsc --build tsconfig.lib.json" }
    },
    "lint": {
      "executor": "@nx/eslint:lint",
      "options": { "lintFilePatterns": ["shared/billing/**/*.ts"] }
    },
    "test": {
      "executor": "@nx/jest:jest",
      "options": { "jestConfig": "shared/billing/jest.config.ts" }
    }
  }
}
```

> **`sourceRoot`** aponta para a raiz da lib (`shared/billing`), não `shared/billing/src`. Os `lintFilePatterns` cobrem `shared/billing/**/*.ts` (incluindo `domain/`, `application/`, etc.).

### Exceção: single-package backend (não monorepo)

Se o projeto for **single-package** (sem NX, sem monorepo), a estrutura tradicional com `src/` permanece válida:

```text
src/
├── main.ts
├── app.module.ts
├── app.controller.ts
└── <bounded-context>/
    └── ...
```

A regra flat só vale para o **modo monorepo NX**. Em single-package, `src/` é apropriado.

### Verificação (CI grep targets)

Adicione ao CI para garantir que ninguém reintroduz `src/` em modo monorepo NX:

```bash
# Deve ser VAZIO em monorepo NX (qualquer src/ dentro de apps/ ou shared/ é violação)
rg "^src/" apps/ shared/ -g '!node_modules' -g '!dist'

# Deve encontrar entrypoints na RAIZ de cada workspace NX
rg "^(export|@Module|async function bootstrap)" apps/api/main.ts apps/api/app.module.ts shared/*/index.ts shared/*/*.module.ts
```

### Compatibilidade com subdomínios (Pattern 2)

A regra flat vale também dentro de subdomínios. Cada subdomínio tem seu próprio `*.module.ts` na raiz, com `core/` e `http/` como subpastas permitidas. O bounded context raiz (`identity.module.ts`) agrega via `imports: [AccountModule, AuthenticationModule, CatalogModule, TenantModule]`.
