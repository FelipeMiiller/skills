# DevOps — Healthchecks, Logging, Config, Docker

Production-readiness concerns: graceful shutdown, structured logging, validated config,
healthchecks, container build.

---

## 1. Enable Shutdown Hooks

**Impact:** HIGH
**Tags:** shutdown, lifecycle, graceful

`app.enableShutdownHooks()` makes NestJS listen for SIGTERM/SIGINT and run
`OnModuleDestroy` / `beforeApplicationShutdown` / `onApplicationShutdown`.

**Incorrect:**
```typescript
// No shutdown hooks — kill -9 leaves DB connections, in-flight requests
const app = await NestFactory.create(AppModule);
await app.listen(3000);
```

**Correct:**
```typescript
const app = await NestFactory.create(AppModule, new FastifyAdapter());
app.enableShutdownHooks(); // SIGTERM → graceful shutdown
await app.listen(3000);
```

**Why:** Kubernetes sends SIGTERM before SIGKILL. Shutdown hooks drain in-flight
requests, close DB connections, and ack queue messages.

---

## 2. Use `ConfigModule` with Schema Validation

**Impact:** HIGH
**Tags:** config, env-validation, fail-fast

Validate env at boot via Joi or Zod. Missing or malformed config crashes the app
*before* serving traffic.

**Incorrect:**
```typescript
process.env.DATABASE_URL // undefined → runtime error on first query
```

**Correct:**
```typescript
import * as Joi from 'joi';

ConfigModule.forRoot({
  isGlobal: true,
  validationSchema: Joi.object({
    NODE_ENV: Joi.string().valid('development', 'production', 'test').default('development'),
    PORT: Joi.number().default(3000),
    DATABASE_URL: Joi.string().uri().required(),
    JWT_SECRET: Joi.string().min(32).required(),
    REDIS_URL: Joi.string().uri().optional(),
  }),
});
```

**Why:** Config bugs should crash boot, not first request.

---

## 3. Structured JSON Logs in Production

**Impact:** HIGH
**Tags:** logging, observability, json-logs

Production logs are JSON. Local dev can be pretty. Use Pino for performance, or
`nestjs-pino` for integration.

**Incorrect:**
```typescript
// default Nest Logger — string output, slow in prod
this.logger.log(`User ${id} created at ${new Date().toISOString()}`);
```

**Correct:**
```typescript
// nestjs-pino
const app = await NestFactory.create(AppModule, { bufferLogs: true });
app.useLogger(app.get(Logger));
// in service
this.logger.info({ userId, action: 'created' }, 'user created');
```

**Output (production):**
```json
{"level":30,"time":1700000000000,"context":"UsersService","msg":"user created","userId":"...","action":"created","requestId":"..."}
```

**Why:** JSON logs parse into Loki/Elasticsearch/Datadog for search and alerts.

---

## 4. Healthchecks via `@nestjs/terminus`

**Impact:** HIGH
**Tags:** healthcheck, kubernetes, terminus

Expose `/health` (liveness) and `/health/readiness` (readiness) with dependency
checks. Kubernetes uses these to route traffic and restart pods.

**Incorrect:**
```typescript
@Get('health')
async health() { return { ok: true }; } // ❌ doesn't actually check DB or broker
```

**Correct:**
```typescript
@Controller('health')
export class HealthController {
  constructor(
    private health: HealthCheckService,
    private db: TypeOrmHealthIndicator,
    private memory: MemoryHealthIndicator,
    private microservice: MicroserviceHealthIndicator,
  ) {}

  @Get('liveness')
  @HealthCheck()
  liveness() {
    return this.health.check([() => this.memory.checkHeap('memory_heap', 200 * 1024 * 1024)]);
  }

  @Get('readiness')
  @HealthCheck()
  readiness() {
    return this.health.check([
      () => this.db.pingCheck('database'),
      () => this.microservice.pingCheck('redis', { transport: Transport.REDIS, options: { url: process.env.REDIS_URL } }),
    ]);
  }
}
```

**Why:** Without real checks, Kubernetes routes traffic to a broken pod.

---

## 5. Multi-Stage Docker Build

**Impact:** HIGH
**Tags:** docker, build, security

Use multi-stage builds: `deps` → `build` → `runtime`. Final image has only the
compiled output and prod deps.

**Incorrect:**
```dockerfile
FROM node:20
COPY . .
RUN npm install
RUN npm run build
CMD ["node", "dist/main.js"] // ❌ includes devDeps, source, .env, .git
```

**Correct:**
```dockerfile
# Stage 1: deps
FROM node:20-alpine AS deps
WORKDIR /app
COPY package*.json ./
RUN npm ci --omit=dev

# Stage 2: build
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build && npm prune --production

# Stage 3: runtime
FROM node:20-alpine AS runtime
WORKDIR /app
ENV NODE_ENV=production
COPY --from=deps /app/node_modules ./node_modules
COPY --from=build /app/dist ./dist
COPY --from=build /app/package.json ./
USER node
EXPOSE 3000
CMD ["node", "dist/main.js"]
```

**Why:** Smaller images, fewer CVEs, faster deploys.

---

## 6. Run as Non-Root in Container

**Impact:** HIGH
**Tags:** docker, security, non-root

Container runs as `USER node` (built-in non-root in Node alpine images). Avoid root
in production.

**Incorrect:**
```dockerfile
# Default user is root
CMD ["node", "dist/main.js"]
```

**Correct:**
```dockerfile
USER node
CMD ["node", "dist/main.js"]
```

**Why:** Root in container = root on host if there's a breakout. Non-root limits
blast radius.

---

## 7. Request ID Propagation

**Impact:** MEDIUM
**Tags:** observability, request-id, tracing

Every request gets a request ID, included in logs and responses. See
`request-lifecycle.md` for the implementation pattern.

**Correct:**
```typescript
// middleware sets X-Request-Id
@Injectable()
export class RequestIdMiddleware implements NestMiddleware {
  use(req, res, next) {
    const id = req.headers['x-request-id'] ?? randomUUID();
    req['requestId'] = id;
    res.setHeader('x-request-id', id);
    next();
  }
}
// Logger automatically includes requestId via async-local-storage
```

**Why:** Without request IDs, debugging across services is impossible.

---

## 8. Use `nest start --watch` Only in Dev

**Impact:** MEDIUM
**Tags:** build, watch-mode, ci

`nest start --watch` (or `npm run start:dev`) is for local dev. Production builds
use `npm run build` then `node dist/main.js`.

**Why:** `webpack --watch` and HMR have overhead and shouldn't run in production.

---

## 9. Pin Node and Lockfile

**Impact:** MEDIUM
**Tags:** node-version, package-lock, reproducibility

Pin Node version in `package.json` `engines` and use `npm ci` (not `npm install`)
in CI/Dockerfile. Commit `package-lock.json`.

**Correct:**
```json
// package.json
{
  "engines": { "node": ">=20.0.0 <21.0.0" }
}
```

```dockerfile
RUN npm ci # uses package-lock.json exactly
```

**Why:** Floating versions break builds. `npm ci` enforces the lockfile.

---

## 10. Configure CORS, Body Size, and Timeouts at the Edge

**Impact:** MEDIUM
**Tags:** edge, timeouts, body-size, security

Set body size limit (default 100kb is fine, increase for uploads) and request timeouts.
Don't trust framework defaults for prod.

**Correct:**
```typescript
// Fastify
await app.register(require('@fastify/multipart'), { limits: { fileSize: 10 * 1024 * 1024 } });
// Body limit
await app.register(require('@fastify/body-limit'), { maxSize: 1_000_000 }); // 1MB
// Global timeout via interceptor or middleware
```

**Why:** Unbounded body size = DoS vector. Missing timeout = hung connections.

---

## Reference

- https://docs.nestjs.com/fundamentals/lifecycle-events
- https://docs.nestjs.com/techniques/configuration
- https://docs.nestjs.com/recipes/terminus
- https://github.com/pinojs/pino
- https://nodejs.org/en/docs/guides/nodejs-docker-webapp/
