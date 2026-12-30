> **Legacy note (merged skill):** Felipe no longer uses the Fastify
> adapter. Default is `@nestjs/platform-node` (`NodeAdapter`); Express and Fastify are legacy only (
> Nest >= 12.3). This reference is preserved for existing Fastify projects;
> translate plugin/middleware specifics to Express equivalents in new code.

# Fastify Plugins & Adapter Patterns

NestJS on the **Fastify adapter** uses `@nestjs/platform-fastify` and pairs with
the `@fastify/*` plugin ecosystem. This reference is the canonical guide for
plugin selection and integration patterns.

---

## 1. Bootstrap with `FastifyAdapter`

**Impact:** CRITICAL
**Tags:** bootstrap, fastify, adapter

Always pass `FastifyAdapter` to `NestFactory.create`. Configure adapter options
once at bootstrap — not via `app.use()` later.

**Incorrect:**
```typescript
const app = await NestFactory.create(AppModule); // defaults to Express
app.use(helmet()); // Express middleware path
```

**Correct:**
```typescript
import { FastifyAdapter, NestFastifyApplication } from '@nestjs/platform-fastify';

const adapter = new FastifyAdapter({
  logger: false, // let NestJS logger handle it
  trustProxy: true,
  bodyLimit: 1_000_000, // 1 MB
});

const app = await NestFactory.create<NestFastifyApplication>(AppModule, adapter);
app.enableShutdownHooks();
await app.listen(process.env.PORT ?? 3000, '0.0.0.0');
```

**Why:** Default Express adapter has 2–3x lower throughput and a different
middleware ecosystem. Pin Fastify at bootstrap.

---

## 2. Register `@fastify/*` Plugins via `app.register()`

**Impact:** HIGH
**Tags:** fastify, plugins, registration

Fastify plugins are scoped with `app.register(plugin, options)`. NestJS exposes
`register()` on `NestFastifyApplication`. Use `await app.register()` BEFORE
`app.listen()`.

**Incorrect:**
```typescript
const app = await NestFactory.create<NestFastifyApplication>(AppModule, adapter);
// plugins registered after listen won't apply
await app.listen(3000);
await app.register(helmet); // ❌ too late
```

**Correct:**
```typescript
const app = await NestFactory.create<NestFastifyApplication>(AppModule, adapter);
await app.register(helmet);
await app.register(compress);
await app.register(cookie, { secret: config.get('COOKIE_SECRET') });
await app.register(rateLimit, { max: 100, timeWindow: '1 minute' });
await app.enableShutdownHooks();
await app.listen(3000, '0.0.0.0');
```

**Why:** Fastify plugin order matters; `register` before `listen` ensures proper
encapsulation and request lifecycle wiring.

---

## 3. Helmet via `@fastify/helmet`

**Impact:** HIGH
**Tags:** helmet, security-headers, fastify

Use `@fastify/helmet`, not the bare `helmet` package. The Fastify variant respects
Fastify's response API.

**Correct:**
```typescript
import helmet from '@fastify/helmet';

await app.register(helmet, {
  contentSecurityPolicy: {
    directives: {
      defaultSrc: [`'self'`],
      scriptSrc: [`'self'`, `'unsafe-inline'`],
    },
  },
});
```

**Why:** `@fastify/helmet` integrates with Fastify's reply object. The bare `helmet`
package assumes Express's `res.setHeader()`.

---

## 4. JWT via `@fastify/jwt` (Not `@nestjs/jwt` Alone)

**Impact:** HIGH
**Tags:** jwt, auth, fastify, fastify-jwt

For Fastify, register `@fastify/jwt` as a plugin and inject `FastifyRequest['user']`
in controllers. Use a `preHandler` hook for global auth instead of a guard if you
want zero-per-request overhead.

**Incorrect:**
```typescript
// @nestjs/jwt works but doesn't auto-decode into req.user
@Injectable()
export class JwtAuthGuard extends AuthGuard('jwt') {} // requires Passport setup
```

**Correct:**
```typescript
import fastifyJwt from '@fastify/jwt';

await app.register(fastifyJwt, { secret: config.get('JWT_SECRET') });

// preHandler hook — applied via decorator or globally
const authHook = async (req: FastifyRequest) => {
  try {
    await req.jwtVerify();
  } catch {
    throw new UnauthorizedException();
  }
};

// controller
@Post()
@UseGuards(new FastifyAuthGuard(['jwt'])) // see request-lifecycle.md
async create(@Req() req: FastifyRequest) {
  req.user; // decoded payload
}
```

**Alternative — manual preHandler:**
```typescript
// app.register with a custom decorator
app.decorate('authenticate', async function (req: FastifyRequest) {
  await req.jwtVerify();
});
fastify.decorate('authenticate', ...);
```

**Why:** `@fastify/jwt` uses native Fastify primitives (faster, schema-aware) and
exposes `req.jwtVerify()` / `req.jwtSign()` directly on the request object.

---

## 5. Cookies via `@fastify/cookie`

**Impact:** HIGH
**Tags:** cookies, refresh-tokens, fastify

For refresh tokens in httpOnly cookies, use `@fastify/cookie`. Sign cookies for
tamper detection.

**Correct:**
```typescript
import fastifyCookie from '@fastify/cookie';

await app.register(fastifyCookie, { secret: config.get('COOKIE_SECRET') });

// in controller
@Post('login')
async login(@Body() dto: LoginDto, @Res({ passthrough: true }) res: FastifyReply) {
  const { access, refresh } = await this.auth.login(dto);
  res.setCookie('refresh', refresh, {
    httpOnly: true, secure: true, sameSite: 'strict', path: '/auth/refresh', signed: true,
  });
  return { accessToken: access };
}
```

**Why:** Bare Express `res.cookie()` is unavailable; `@fastify/cookie` exposes
`reply.setCookie()` with Fastify semantics.

---

## 6. File Uploads via `@fastify/multipart`

**Impact:** HIGH
**Tags:** multipart, uploads, fastify

Use `@fastify/multipart` for file uploads. The Express `multer` middleware does
not work with Fastify.

**Incorrect:**
```typescript
import { FileInterceptor } from '@nestjs/platform-express';
@Controller('upload')
@UseInterceptors(FileInterceptor('file')) // ❌ Express-only
export class UploadController {}
```

**Correct:**
```typescript
import fastifyMultipart from '@fastify/multipart';

await app.register(fastifyMultipart, {
  limits: { fileSize: 10 * 1024 * 1024 }, // 10 MB
});

// raw route handler — multipart is async-streamed
@Post('upload')
@UseInterceptors(UploadInterceptor) // custom; see below
async upload(@Req() req: FastifyRequest) {
  const data = await req.file(); // Fastify multipart API
  // process data
}
```

**Why:** `@fastify/multipart` streams to disk/memory with explicit limits. The
NestJS `@nestjs/platform-express` `FileInterceptor` does not work on Fastify.

---

## 7. Rate Limiting via `@fastify/rate-limit`

**Impact:** HIGH
**Tags:** rate-limit, fastify, dos

For Fastify, prefer `@fastify/rate-limit` over `@nestjs/throttler`. It integrates
with Fastify's lifecycle and Redis store out of the box.

**Correct:**
```typescript
import rateLimit from '@fastify/rate-limit';

await app.register(rateLimit, {
  global: false, // per-route opt-in
  redis: process.env.REDIS_URL,
});

// apply on specific routes
app.get('/auth/login', {
  preHandler: rateLimit({ max: 5, timeWindow: '1 minute' }),
}, loginHandler);

// or in NestJS controller
@Get('login')
@UseGuards(RateLimitGuard) // wraps @fastify/rate-limit
async login() { /* ... */ }
```

**Why:** `@fastify/rate-limit` uses Fastify hooks natively (no per-request middleware
overhead) and supports Redis as the store for distributed deployments.

---

## 8. Compression via `@fastify/compress`

**Impact:** MEDIUM
**Tags:** compression, bandwidth, fastify

`@fastify/compress` auto-negotiates gzip/brotli/deflate based on `Accept-Encoding`.

**Correct:**
```typescript
import compress from '@fastify/compress';

await app.register(compress, { encodings: ['gzip', 'br', 'deflate'] });
```

**Why:** Bare `compression` package targets Express. `@fastify/compress` uses
Fastify's `onSend` hook for proper streaming compression.

---

## 9. CORS via `@fastify/cors`

**Impact:** MEDIUM
**Tags:** cors, fastify

For Fastify, prefer `@fastify/cors` over `app.enableCors()` (which uses the
internal adapter wrapper).

**Correct:**
```typescript
import cors from '@fastify/cors';

await app.register(cors, {
  origin: (origin, cb) => {
    if (!origin || ALLOWED_ORIGINS.includes(origin)) cb(null, true);
    else cb(new Error('Origin not allowed'), false);
  },
  credentials: true,
});
```

**Why:** `@fastify/cors` hooks into Fastify's preflight handling and supports
dynamic origin callbacks more cleanly.

---

## 10. Schema-Based Serialization (Fastify Exclusive)

**Impact:** MEDIUM
**Tags:** fastify, serialization, performance

Fastify supports **JSON Schema** for response serialization, which is 2–5x
faster than manual serialization. Use `@nestjs/swagger` schemas or hand-written
JSON schemas.

**Incorrect:**
```typescript
@Get()
async findAll() {
  return this.users.findAll(); // serialized via class-transformer — slow path
}
```

**Correct:**
```typescript
@Get('/', {
  schema: {
    response: {
      200: {
        type: 'array',
        items: {
          type: 'object',
          properties: {
            id: { type: 'string' },
            email: { type: 'string' },
          },
          required: ['id', 'email'],
        },
      },
    },
  },
})
async findAll() { return this.users.findAll(); }
```

**Why:** Fastify compiles JSON Schema to a fast serializer; Express equivalent
runs `JSON.stringify` for every response.

---

## 11. Use Fastify Lifecycle Hooks Instead of NestJS Middleware When Possible

**Impact:** MEDIUM
**Tags:** fastify, hooks, performance

Fastify hooks (`onRequest`, `preParsing`, `preValidation`, `preHandler`,
`preSerialization`, `onSend`, `onResponse`) run faster than NestJS middleware
and access Fastify primitives directly.

**Incorrect:**
```typescript
@Injectable()
export class RequestIdMiddleware implements NestMiddleware {
  use(req, res, next) { /* Express-style */ }
}
```

**Correct:**
```typescript
await app.register(async (fastify) => {
  fastify.addHook('onRequest', async (req) => {
    req.requestId = req.headers['x-request-id'] ?? randomUUID();
    fastify.log.child({ requestId: req.requestId });
  });
});
```

**Why:** Fastify hooks run in the native request lifecycle, before NestJS's
middleware abstraction layer — measurably faster.

---

## 12. Body Limit and Request Size at Adapter Level

**Impact:** MEDIUM
**Tags:** fastify, body-limit, security

Set body size and timeouts at the adapter level for production safety.

**Correct:**
```typescript
const adapter = new FastifyAdapter({
  bodyLimit: 1_000_000, // 1 MB; increase only for upload endpoints
  requestTimeout: 30_000, // 30s
  keepAliveTimeout: 5_000,
});
```

**Why:** Default `bodyLimit` is fine for JSON APIs but too generous if you accept
arbitrary payloads.

---

## Reference

- https://docs.nestjs.com/techniques/performance
- https://fastify.dev/docs/latest/
- https://github.com/fastify/fastify/tree/main/plugins
- https://github.com/fastify/fastify-jwt
