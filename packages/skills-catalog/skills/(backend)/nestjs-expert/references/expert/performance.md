# Performance — Caching, Async, Fastify

Practical performance wins for NestJS apps. Most wins come from architecture choices,
not micro-optimizations.

---

## 1. Use Fastify Adapter by Default

**Impact:** HIGH
**Tags:** fastify, performance, http-adapter

Fastify is 2–3x faster than Express on equivalent workloads. Default to it.

**Incorrect:**
```typescript
const app = await NestFactory.create(AppModule); // default Express
```

**Correct:**
```typescript
import { FastifyAdapter } from '@nestjs/platform-fastify';
const app = await NestFactory.create(AppModule, new FastifyAdapter({ logger: true }));
```

**Why:** Fastify has lower per-request overhead, schema-based serialization, and
better TypeScript support.

> Fastify-specific things (decorators, hooks, plugins) differ from Express. Validate
> libraries that hook into the request/response lifecycle.

---

## 2. Cache Read-Heavy Endpoints with `CacheInterceptor`

**Impact:** HIGH
**Tags:** caching, http, performance

Cache GET endpoints with `@UseInterceptors(CacheInterceptor)` and explicit TTL.

**Incorrect:**
```typescript
@Get('popular')
async popular() {
  return this.posts.findTop({ limit: 50 }); // hits DB on every request
}
```

**Correct:**
```typescript
@Controller('posts')
export class PostsController {
  @Get('popular')
  @CacheKey('posts:popular')
  @CacheTTL(60) // 60s
  @UseInterceptors(CacheInterceptor)
  async popular() {
    return this.posts.findTop({ limit: 50 });
  }
}
```

**Why:** Caching one endpoint can drop DB load by 90%+. Always cache read-heavy GETs.

---

## 3. Use `@nestjs/cache-manager` with Redis Backend

**Impact:** HIGH
**Tags:** cache-manager, redis, distributed-cache

For multi-instance deployments, use Redis as the cache store. In-memory caches don't
share between pods.

**Incorrect:**
```typescript
// default in-memory cache — each pod has its own
CacheModule.register({ ttl: 60 });
```

**Correct:**
```typescript
import { redisStore } from 'cache-manager-redis-yet';
CacheModule.registerAsync({
  isGlobal: true,
  useFactory: async () => ({
    store: await redisStore({ url: process.env.REDIS_URL, ttl: 60 * 1000 }),
  }),
});
```

**Why:** In-memory caches diverge between pods. Redis gives consistent cache state.

---

## 4. Batch DB Queries; Avoid N+1

**Impact:** CRITICAL
**Tags:** n+1, performance, eager-loading

When loading a list of items with related data, eager-load in one query. See
`database.md` for full pattern.

**Correct:**
```typescript
// BAD
const users = await this.users.findAll();
for (const u of users) u.posts = await this.posts.findByUserId(u.id); // N+1

// GOOD
const users = await this.users.findAll({ include: { posts: true } });
```

**Why:** N+1 turns 1 query into 100+ for a list endpoint. Eager-loading is one query.

---

## 5. Stream Large Responses

**Impact:** MEDIUM
**Tags:** streaming, large-responses, memory

For large file or export endpoints, stream the response instead of loading the full
payload in memory.

**Incorrect:**
```typescript
@Get('export.csv')
async export() {
  const rows = await this.db.findAll(); // loads millions of rows in memory
  return rows.map(r => `${r.id},${r.email}\n`).join('');
}
```

**Correct:**
```typescript
@Get('export.csv')
async export(@Res() res: Response) {
  res.setHeader('Content-Type', 'text/csv');
  const stream = this.db.exportStream(); // NodeJS.ReadableStream
  stream.pipe(res);
}
```

**Why:** Loading millions of rows in memory crashes the process.

---

## 6. Use `Promise.all` for Independent Async Work

**Impact:** HIGH
**Tags:** async, parallelism, performance

Independent async operations should run in parallel via `Promise.all`, not serial
`await`.

**Incorrect:**
```typescript
async getDashboard(userId: string) {
  const user = await this.users.findById(userId);
  const orders = await this.orders.findByUserId(userId);
  const prefs = await this.prefs.findByUserId(userId);
  return { user, orders, prefs }; // serial, ~3x latency
}
```

**Correct:**
```typescript
async getDashboard(userId: string) {
  const [user, orders, prefs] = await Promise.all([
    this.users.findById(userId),
    this.orders.findByUserId(userId),
    this.prefs.findByUserId(userId),
  ]);
  return { user, orders, prefs }; // parallel
}
```

**Why:** Serial awaits stack latencies. `Promise.all` overlaps them.

---

## 7. Use `@fastify/compress` for Compression

**Impact:** MEDIUM
**Tags:** compression, bandwidth, fastify, performance

Register `@fastify/compress` to enable gzip/brotli/deflate auto-negotiation for
JSON and HTML responses. The bare `compression` package targets Express and is
not used on Fastify.

**Correct:**
```typescript
import compress from '@fastify/compress';
await app.register(compress, { encodings: ['gzip', 'br', 'deflate'] });
```

**Why:** JSON compresses 5–10x. Network bandwidth and TTFB drop dramatically.

---

## 8. Disable ETag When Streaming

**Impact:** LOW
**Tags:** etag, streaming

Streaming endpoints shouldn't generate ETag — it requires buffering the full body.
Use `@Header('Cache-Control', 'no-cache')` for streams.

**Correct:**
```typescript
@Get('export.csv')
@Header('Cache-Control', 'no-cache')
async export(@Res() res: Response) { /* stream */ }
```

**Why:** ETag calculation buffers the response, defeating streaming.

---

## 9. Connection Pooling for Outgoing HTTP

**Impact:** MEDIUM
**Tags:** http-client, undici, keep-alive

When making outbound HTTP calls, use `undici` Agent with `keepAlive: true`. Default
Node `http` opens a new connection per request.

**Incorrect:**
```typescript
import fetch from 'node-fetch';
const res = await fetch('https://api.example.com/x');
```

**Correct:**
```typescript
import { Agent, fetch } from 'undici';
const agent = new Agent({ keepAliveTimeout: 5_000, connections: 50 });
const res = await fetch('https://api.example.com/x', { dispatcher: agent });
```

**Why:** TCP setup is ~50–200ms; keep-alive drops it to < 5ms.

---

## 10. Profile Before Optimizing

**Impact:** HIGH
**Tags:** profiling, measurement, performance

Don't optimize blindly. Use `clinic.js`, `0x`, or `node --prof` to find the real
bottleneck. 80% of latency is in 20% of the code.

**Correct:**
```bash
# Generate flame graph
clinic doctor -- node dist/main.js
clinic flame -- node dist/main.js

# Or simple:
node --prof dist/main.js
node --prof-process isolate-*.log | head -100
```

**Why:** Premature optimization often targets the wrong layer. Profiling finds the
real hot path.

---

## Reference

- https://docs.nestjs.com/techniques/caching
- https://docs.nestjs.com/performance
- https://fastify.dev/docs/latest/
- https://nodejs.org/en/docs/guides/simple-profiling/
