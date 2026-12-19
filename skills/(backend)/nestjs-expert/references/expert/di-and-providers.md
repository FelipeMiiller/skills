# DI, Providers & Lifecycle

NestJS mechanics for dependency injection, providers, and module lifecycle. These
rules govern **how** code is wired, not **what** code does. For architectural
decisions (module boundaries, bounded contexts, controller thinness, circular
deps, module-per-capability), defer to `nestjs-modular-monolith`.

---

## 1. Use DI Tokens for Non-Class Dependencies

**Impact:** HIGH
**Tags:** di, tokens, configuration

External libraries and primitives (config, logger, third-party clients) should be
injected via DI tokens, not imported directly inside services.

**Incorrect:**
```typescript
import { createConnection } from 'mongoose';

@Injectable()
export class UsersService {
  private conn = createConnection(process.env.MONGO_URL); // hidden global
}
```

**Correct:**
```typescript
// database.providers.ts
export const DATABASE_CONNECTION = 'DATABASE_CONNECTION';

export const databaseProviders = [
  {
    provide: DATABASE_CONNECTION,
    useFactory: (config: ConfigService) => createConnection(config.get('MONGO_URL')),
    inject: [ConfigService],
  },
];

// users.service.ts
@Injectable()
export class UsersService {
  constructor(@Inject(DATABASE_CONNECTION) private conn: Connection) {}
}
```

**Why:** DI tokens make dependencies explicit, swappable in tests, and visible to the
module graph.

---

## 2. Use `forFeature` and Dynamic Modules for Per-Consumer Config

**Impact:** HIGH
**Tags:** modules, configuration, scope

A shared module (e.g., a `DatabaseModule` or `StorageModule`) must accept per-consumer
options via `forFeature` / `register` / `forRoot` patterns. Never share mutable static
state across consumers.

**Incorrect:**
```typescript
@Module({
  providers: [StorageService],
})
export class StorageModule {}

// users.module.ts
@Module({
  providers: [
    { provide: 'S3_BUCKET', useValue: 'users-bucket' }, // ad-hoc string token
    UsersService,
  ],
})
export class UsersModule {}
```

**Correct:**
```typescript
@Module({})
export class StorageModule {
  static forFeature(options: StorageOptions): DynamicModule {
    return {
      module: StorageModule,
      providers: [
        { provide: 'STORAGE_OPTIONS', useValue: options },
        StorageService,
      ],
      exports: [StorageService],
    };
  }
}

// users.module.ts
@Module({
  imports: [StorageModule.forFeature({ bucket: 'users-bucket' })],
})
export class UsersModule {}
```

**Why:** Dynamic modules keep configuration scoped, type-safe, and testable.

---

## 3. Bootstrap Logic Stays in `main.ts`

**Impact:** HIGH
**Tags:** bootstrap, lifecycle

`main.ts` is for application bootstrap (adapter, port, signal handlers). Business
logic, providers, and imports belong in modules. Cross-cutting concerns registered
globally go through `APP_*` tokens, not `app.useGlobalX(new X())`.

**Incorrect:**
```typescript
// main.ts
async function bootstrap() {
  const app = await NestFactory.create(AppModule);
  app.useGlobalPipes(new ValidationPipe());
  app.useGlobalGuards(new JwtAuthGuard()); // ❌ instantiating guards at boot, no DI
  const config = new ConfigService();
  await app.listen(3000);
}
```

**Correct:**
```typescript
// main.ts
async function bootstrap() {
  const app = await NestFactory.create(AppModule, new FastifyAdapter());
  app.enableShutdownHooks();
  await app.listen(process.env.PORT ?? 3000);
}

// app.module.ts
@Module({
  providers: [
    { provide: APP_GUARD, useClass: JwtAuthGuard }, // global guard via DI
    { provide: APP_PIPE, useClass: ValidationPipe },
    { provide: APP_INTERCEPTOR, useClass: LoggingInterceptor },
  ],
})
export class AppModule {}
```

**Why:** Global pipes/guards/filters registered via `APP_*` tokens go through DI and
remain testable. Manual `useGlobalX()` skips lifecycle hooks and hides side effects.

---

## 4. Lifecycle Hooks for Resource Management

**Impact:** MEDIUM
**Tags:** lifecycle, hooks, observability

Use `OnModuleInit` / `OnModuleDestroy` / `OnApplicationShutdown` for resource
lifecycle (DB pool, cache warmup, graceful drain). Never put this logic in
constructors or `main.ts`.

**Incorrect:**
```typescript
@Injectable()
export class CacheService {
  constructor() {
    this.client = redis.createClient(); // leaks on module replacement
  }
}
```

**Correct:**
```typescript
@Injectable()
export class CacheService implements OnModuleInit, OnModuleDestroy {
  private client: Redis;

  async onModuleInit() {
    this.client = redis.createClient({ url: this.config.get('REDIS_URL') });
    await this.client.connect();
  }

  async onModuleDestroy() {
    await this.client.quit();
  }
}
```

**Why:** Lifecycle hooks run in deterministic order and participate in graceful
shutdown. Resources created in constructors leak when modules are reloaded in tests.

---

## 5. Provider Scope: Default to Singleton

**Impact:** HIGH
**Tags:** di, scope, performance

Use the default (singleton) scope unless you have a verified need for request scope.
Request-scoped providers are 5–10x slower and break the DI tree in subtle ways.

**Incorrect:**
```typescript
@Injectable({ scope: Scope.REQUEST })
export class UsersService { /* accidentally request-scoped */ }
```

**Correct:**
```typescript
@Injectable() // singleton by default
export class UsersService {
  // Pass request context explicitly via @Req() or a custom decorator if needed
}
```

**Why:** Request scope forces a new provider graph per HTTP request, kills
performance, and surprises developers who expect singletons. Use it only when state
truly must live for a single request (e.g., per-request tracing context). For
request ID / user / tenant propagation, prefer `AsyncLocalStorage` — see
`request-lifecycle.md` rule 9.

---

## 6. Custom Provider Forms: `useClass`, `useValue`, `useFactory`, `useExisting`

**Impact:** MEDIUM
**Tags:** di, custom-providers

Pick the right custom provider form for the use case.

| Form | Use when |
| --- | --- |
| `useClass` | Substituting the implementation (e.g., mock in tests) |
| `useValue` | Injecting a constant, config object, or pre-built instance |
| `useFactory` | Construction needs runtime values, async work, or other providers |
| `useExisting` | Aliasing one provider under another token |

**Incorrect:**
```typescript
// using useFactory for a static config
{
  provide: 'CONFIG',
  useFactory: () => ({ port: 3000 }), // ❌ useValue is simpler
}

// using useValue for something that needs ConfigService
{
  provide: 'DB',
  useValue: createConnection(process.env.DB_URL), // ❌ no DI, captured at import time
}
```

**Correct:**
```typescript
// static → useValue
{ provide: 'CONFIG', useValue: { port: 3000 } }

// dynamic with DI → useFactory + inject
{
  provide: 'DB',
  useFactory: (config: ConfigService) => createConnection(config.get('DB_URL')),
  inject: [ConfigService],
}
```

**Why:** Picking the right form makes intent obvious. `useFactory` everywhere hides
which dependencies are real.

---

## 7. Async Providers for Async Construction

**Impact:** MEDIUM
**Tags:** di, async, factory

If a provider's construction is async (DB connect, cache prime), `useFactory` returns
`Promise<T>`. NestJS awaits it during module init.

**Correct:**
```typescript
{
  provide: 'KAFKA_PRODUCER',
  useFactory: async (config: ConfigService): Promise<Producer> => {
    const kafka = new Kafka({ brokers: [config.get('KAFKA_BROKER')] });
    const producer = kafka.producer();
    await producer.connect();
    return producer;
  },
  inject: [ConfigService],
}
```

**Why:** NestJS handles `Promise<T>` factories natively. Wrapping them in
`OnModuleInit` separately is unnecessary.

---

## 8. Don't Mix `APP_*` Tokens with `useGlobalX()`

**Impact:** MEDIUM
**Tags:** di, global, consistency

For any cross-cutting concern (guards, pipes, interceptors, filters), pick **one**
registration pattern: either `APP_*` provider OR `app.useGlobalX()` in `main.ts`.
Don't mix.

**Why:** Mixed registration causes subtle ordering bugs and skips DI for one set
but not the other. Pick `APP_*` (DI-friendly) unless you have a specific reason.

---

## Reference

- https://docs.nestjs.com/fundamentals/custom-providers
- https://docs.nestjs.com/fundamentals/lifecycle-events
- https://docs.nestjs.com/modules#dynamic-modules
- https://docs.nestjs.com/fundamentals/injection-scopes
