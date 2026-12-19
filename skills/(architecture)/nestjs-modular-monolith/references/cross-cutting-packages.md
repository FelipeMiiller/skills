# Cross-Cutting Infrastructure (`shared/`)

> **Rule (2026-09-16):** The `shared/` directory is strictly divided into two categories:
> 1. **`shared/common/`**: Pure TypeScript without any NestJS `@Module`. Reusable across apps and packages without module injection.
> 2. **`shared/modules/`**: The 7 complete NestJS modules providing cross-cutting infrastructure to Bounded Contexts.

**Source:** SKILL.md § 5.10 (consolidated here for easy reference)

## Canonical Architecture of `shared/`

```
shared/
├── common/                         # Pure TypeScript (NO NestJS @Module)
│   ├── core/
│   │   ├── exceptions/             # DomainException, NotFoundException, etc.
│   │   ├── filters/                # HttpExceptionFilter, ZodExceptionFilter, etc.
│   │   ├── types/                  # Generic pagination, response shapes, primitives
│   │   └── utils/                  # Pure utility functions
│   └── index.ts                    # Re-exports as @shared/common
│
└── modules/                        # 8 Complete NestJS Modules (@Module)
    ├── persistences/               # @shared/persistences — DATABASE_POOL (pg.Pool) + Drizzle
    ├── loggers/                    # @shared/loggers — PinoLogger + LoggerService
    ├── http-client/                # @shared/http-client — Axios wrapper
    ├── event/                      # @shared/event — @nestjs/event-emitter bus
    ├── config/                     # @shared/config — Zod ConfigService
    ├── cache/                      # @shared/cache — Redis cache provider
    ├── auth/                       # @shared/auth — Stateless token validation & Guards
    └── integrations/               # @shared/integrations — RabbitMQ broker config & integration contracts
```

## Required Packages & Responsibilities

| Package | Responsibility | Tech | Role in Monolith |
|---|---|---|---|
| `shared/common/` | Pure filters, exceptions, types, utils | native TypeScript + Zod | Imported directly; no NestJS DI required |
| `shared/modules/persistences/` | DB pool (`pg.Pool`) + Drizzle base | `drizzle-orm` + `pg` | Provides `DATABASE_POOL`; each BC instantiates its own schema-scoped DB service |
| `shared/modules/loggers/` | Structured JSON logging + context | `pino` + `nestjs-pino` | `@Global()` module providing transient `LoggerService` per class |
| `shared/modules/http-client/` | Generic HTTP client for external APIs | `@nestjs/axios` + `axios` | Standardized outbound HTTP requests |
| `shared/modules/event/` | Internal event bus | `@nestjs/event-emitter` | Inter-context domain events (`*.created`, `*.updated`) |
| `shared/modules/config/` | Base env validation & ConfigService | Zod + `@nestjs/config` | Fail-fast schema validation at startup |
| `shared/modules/cache/` | Distributed cache | `cache-manager-redis-yet` + `ioredis` | Caching tokens, sessions, query results |
| `shared/modules/auth/` | Stateless JWT verification, Guards, Decorators, Cookies | `@nestjs/jwt`, `@nestjs/passport`, `argon2` | Cross-cutting request authentication & tenant isolation |
| `shared/modules/integrations/` | RabbitMQ broker config & cross-context integration contracts | `@golevelup/nestjs-rabbitmq` + Zod | Shared messaging config & contracts for async workers |

---

## Critical Boundary: `@shared/auth` vs `@platform/iam`

| Concern | `@shared/auth` (Shared Infrastructure) | `@platform/iam` (Domain Bounded Context) |
|---|---|---|
| **Role** | Request authenticator & route guard | Sovereign owner of identity and access data |
| **State** | Stateless (validates incoming JWT signatures) | Stateful (owns DB tables `iam_accounts`, `iam_tenants`, etc.) |
| **Guards** | Exports `JwtAuthGuard`, `TenantContextGuard`, `PermissionGuard` | Uses the guards on its own controllers |
| **Decorators** | Exports `@CurrentUser()`, `@TenantId()`, `@Public()` | Consumes decorators on endpoints |
| **Tokens** | Validates JWT payload `{ sub, email, status, jti, tenants }` | Signs JWT and manages refresh token rotation in DB |
| **OAuth** | **Forbidden** (does not handle Google/OAuth flows) | Implements Google OAuth start/callback endpoints & credentials |
| **Dependencies**| Zero domain dependencies | Depends on `@shared/common`, `@shared/persistences` |

> ⚠️ **Anti-Pattern Warning:**
> - NEVER put domain OAuth configs (like `google.oauth.config.ts`) in `@shared/auth`. They belong to `packages/iam/config/`.
> - NEVER put messaging/notification configs (like `rabbitmq.config.ts`) in `@shared/auth`.
> - `@shared/auth` MUST boot without requiring third-party credentials.

## Canonical loggers layout (with pino, NOT winston)

```
shared/loggers/
├── index.ts                          # barrel
├── logger.module.ts                  # @Global() LoggerModule
├── config/
│   └── logger.config.ts              # registerAs('logger', ...) with Zod
└── core/
    ├── logger.service.ts             # facade over PinoLogger with context
    └── slack-logger.service.ts       # Slack webhook integration
```

## LoggerService pattern (pino, NOT winston)

```typescript
import { Injectable, Scope } from '@nestjs/common';
import { PinoLogger } from 'nestjs-pino';

@Injectable({ scope: Scope.TRANSIENT })
export class LoggerService {
  private _contextName = 'LoggerService';
  constructor(private readonly pino: PinoLogger) {}

  set contextName(name: string) { this._contextName = name; }
  get contextName(): string { return this._contextName; }

  info(message: string, meta?: Record<string, unknown>): void {
    this.pino.info({ context: this._contextName, ...meta }, message);
  }
  warn(message: string, meta?: Record<string, unknown>): void {
    this.pino.warn({ context: this._contextName, ...meta }, message);
  }
  error(message: string, trace?: string, meta?: Record<string, unknown>): void {
    this.pino.error({ context: this._contextName, trace, ...meta }, message);
  }
  audit(message: string, meta?: Record<string, unknown>): void {
    this.pino.info({ context: this._contextName, audit: true, ...meta }, message);
  }
}
```

## LoggerModule pattern

```typescript
import { Global, Module } from '@nestjs/common';
import { LoggerModule as PinoModule } from 'nestjs-pino';
import { ConfigService } from '@nestjs/config';
import { LoggerService } from './core/logger.service';
import { SlackLoggerService } from './core/slack-logger.service';
import { loggerConfig } from './config/logger.config';

@Global()
@Module({
  imports: [
    PinoModule.forRootAsync({
      inject: [ConfigService],
      useFactory: (config: ConfigService) => {
        const cfg = config.get<{ level: string; pretty: boolean }>('logger');
        return {
          pinoHttp: {
            level: cfg?.level ?? 'info',
            transport: cfg?.pretty
              ? { target: 'pino-pretty', options: { singleLine: true, colorize: true } }
              : undefined,
          },
        };
      },
    }),
  ],
  providers: [LoggerService, SlackLoggerService],
  exports: [LoggerService, SlackLoggerService],
})
export class LoggerModule {}
```

## Config Per Package with Zod (source: § 5.7.2)

> **Rule (2026-09-01):** Every package (shared + domain) MUST have its own
> `config/` folder with Zod-validated configs. NEVER hardcode env vars in
> services, NEVER use `class-validator` (we use Zod 3).

**Canonical folder structure:**

```
{package}/
├── config/
│   ├── *.config.ts          # one file per namespace (jwt, db, redis, smtp, etc.)
│   └── index.ts              # re-export all configs
```

**Canonical pattern (Zod + `registerAs`):**

```typescript
// packages/notification/config/mail.config.ts
import { registerAs } from '@nestjs/config';
import { z } from 'zod';

const mailEnvSchema = z.object({
  SMTP_HOST: z.string().default('localhost'),
  SMTP_PORT: z.coerce.number().default(1025),
  SMTP_SECURE: z.string().transform((v) => v === 'true').default('false'),
  SMTP_USER: z.string().optional(),
  SMTP_PASS: z.string().optional(),
  SMTP_FROM_NAME: z.string().default('Plataforma'),
  SMTP_FROM_ADDRESS: z.string().email().default('noreply@plataforma.local'),
});

export const mailConfig = registerAs('mail', () => {
  const raw = {
    SMTP_HOST: process.env['SMTP_HOST'] ?? 'localhost',
    SMTP_PORT: process.env['SMTP_PORT'] ?? '1025',
    // ... collect all relevant env vars
  };
  const parsed = mailEnvSchema.parse(raw);   // ← Zod throws on invalid
  return {
    host: parsed.SMTP_HOST,
    port: parsed.SMTP_PORT,
    secure: parsed.SMTP_SECURE,
    from: `${parsed.SMTP_FROM_NAME} <${parsed.SMTP_FROM_ADDRESS}>`,
  };
});
```

**`ConfigService` extension pattern (in `shared/config/`):**

```typescript
import { Injectable } from '@nestjs/common';
import { ConfigService as NestConfigService } from '@nestjs/config';
import { z } from 'zod';

@Injectable()
export class ConfigService extends NestConfigService {
  validate<S extends z.ZodTypeAny>(schema: S, path: string): z.infer<S> {
    return schema.parse(super.get(path, { infer: true }));
  }
  getString(path: string): string {
    const v = super.get(path, { infer: true });
    return v == null ? '' : String(v);
  }
  getNumber(path: string): number {
    const v = super.get(path, { infer: true });
    return v == null ? 0 : Number(v);
  }
  getBoolean(path: string): boolean {
    const v = super.get(path, { infer: true });
    return v === true || v === 'true';
  }
}
```

**DO NOT override `ConfigService.get()`** — base class has 4 overloaded
signatures. Override will trigger `TS2416` (target signature provides too few
arguments). Instead, add new methods like `validate()`, `getString()`, etc.

## Anti-patterns (cross-cutting packages)

| ❌ Don't | ✅ Do |
|---|---|
| Use **winston** for logging | Use **pino** (3-5x faster, native Fastify support) |
| Create logs from inside services without context | Use `@Injectable({ scope: TRANSIENT })` per-class context |
| Put Slack integration in services | Put in `SlackLoggerService` (separate provider) |
| Use `cache-manager-redis-store` (deprecated) | Use `cache-manager-redis-yet` |
| Wire `HttpModule` inline in feature modules | Use `shared/http-client/HttpClientModule` |
| Emit raw `EventEmitter2.emit('foo')` with no namespace | Use `*.foo.bar` (wildcard + dot delimiter) |
| Read `process.env['FOO']` directly in services | Use `ConfigModule.forFeature(configName)` |
| Use `class-validator` decorators | Use Zod 3 `z.object()` schemas |
| One giant `config.ts` per package | One file per namespace (jwt, db, redis, etc.) |
| Hardcode fallbacks like `'dev-secret'` | Use Zod `.default()` or fail-fast |
| Override `ConfigService.get()` | Add `validate()` / `getString()` helpers |

## Verification commands

```bash
# 12. Standard cross-cutting structure exists
test -d "shared/common" && echo "✓ shared/common" || echo "✗ MISSING shared/common"
for pkg in auth loggers cache event http-client persistences config integrations; do
  test -d "shared/modules/$pkg" && echo "✓ shared/modules/$pkg" || echo "✗ MISSING shared/modules/$pkg"
done

# 13. No winston in deps (we use pino)
grep -r "\"winston\"" package.json backend/package.json  # should be empty
grep "nestjs-pino" package.json backend/package.json       # should exist

# 14. loggers module is @Global()
grep -l "@Global()" shared/loggers/logger.module.ts        # should exist

# 9. Every package has config/ folder with Zod usage
find packages/ shared/ -type d -name "config" -not -path "*/node_modules/*"
grep -r "z.object" packages/*/config/ shared/*/config/ --include="*.ts" | wc -l

# 10. No class-validator in configs (we use Zod)
grep -r "@IsString\|@IsNumber\|class-validator" packages/*/config/ shared/*/config/ \
  --include="*.ts"                                          # should be empty

# 11. No direct process.env in services
grep -r "process\.env\[" packages/*/src/ shared/*/src/ apps/api/src/ \
  --include="*.service.ts" --include="*.controller.ts"     # should be empty
```
