# Security — Auth, Validation, Hardening

Authentication, authorization, rate limiting, CORS, helmet, secrets management. The
practical security baseline for any NestJS service.

---

## 1. JWT with Short-Lived Access + Long-Lived Refresh

**Impact:** HIGH
**Tags:** jwt, auth, refresh-tokens

Issue short-lived (5–15 min) access tokens and long-lived (7–30 day) refresh tokens.
Refresh tokens go in httpOnly secure cookies, not localStorage.

**Incorrect:**
```typescript
// Single long-lived JWT in localStorage
const token = jwt.sign({ sub: user.id }, SECRET, { expiresIn: '30d' });
localStorage.setItem('token', token); // XSS-leakable
```

**Correct:**
```typescript
// AuthService
async login(email, password) {
  const user = await this.users.validate(email, password);
  const accessToken = this.jwt.sign({ sub: user.id }, { expiresIn: '15m' });
  const refreshToken = this.jwt.sign({ sub: user.id, type: 'refresh' }, { expiresIn: '30d' });
  await this.refreshTokens.save(refreshToken, user.id); // persist for revocation
  return { accessToken, refreshToken };
}

// Controller sets refresh in httpOnly cookie
@Post('login')
async login(@Body() dto: LoginDto, @Res({ passthrough: true }) res: Response) {
  const tokens = await this.auth.login(dto);
  res.cookie('refresh', tokens.refreshToken, {
    httpOnly: true, secure: true, sameSite: 'strict', path: '/auth/refresh',
  });
  return { accessToken: tokens.accessToken };
}
```

**Why:** Long-lived tokens in localStorage are XSS-extractable. Short access +
rotated refresh limits blast radius.

---

## 2. Passport Strategies Live in `src/auth/strategies/`

**Impact:** MEDIUM
**Tags:** passport, organization, strategies

Each auth strategy (JWT, local, OAuth) is a dedicated file in `auth/strategies/`.
The strategy is registered via `PassportModule.register({...})` per feature.

**Incorrect:**
```typescript
// Single bloated auth.module.ts with all strategies inline
```

**Correct:**
```typescript
// auth/strategies/jwt.strategy.ts
@Injectable()
export class JwtStrategy extends PassportStrategy(Strategy, 'jwt') {
  constructor(config: ConfigService) { super({ jwtFromRequest: ExtractJwt.fromAuthHeaderAsBearerToken(), secretOrKey: config.get('JWT_SECRET') }); }
  validate(payload: JwtPayload) { return this.users.findById(payload.sub); }
}

// auth.module.ts
@Module({
  imports: [PassportModule, JwtModule.register({...})],
  providers: [JwtStrategy, AuthService],
  controllers: [AuthController],
})
export class AuthModule {}
```

**Why:** One strategy per file keeps Passport flows reviewable and easy to test in
isolation.

---

## 3. Roles / Permissions via `@Roles()` Decorator + Guard

**Impact:** HIGH
**Tags:** rbac, guards, decorators

Encode authorization as metadata; one `RolesGuard` reads it. Avoid scattering
`if (user.role === 'admin')` checks across controllers.

**Incorrect:**
```typescript
@Post()
@UseGuards(JwtAuthGuard)
async create(@Body() dto: CreatePostDto, @Req() req) {
  if (req.user.role !== 'admin' && req.user.id !== dto.authorId) throw new ForbiddenException();
  return this.posts.create(dto);
}
```

**Correct:**
```typescript
// decorators/roles.decorator.ts
export const ROLES_KEY = 'roles';
export const Roles = (...roles: UserRole[]) => SetMetadata(ROLES_KEY, roles);

// guards/roles.guard.ts
@Injectable()
export class RolesGuard implements CanActivate {
  constructor(private reflector: Reflector) {}
  canActivate(ctx: ExecutionContext): boolean {
    const required = this.reflector.getAllAndOverride<UserRole[]>(ROLES_KEY, [ctx.getHandler(), ctx.getClass()]);
    if (!required) return true;
    const { user } = ctx.switchToHttp().getRequest();
    return required.includes(user?.role);
  }
}

// controller
@Post()
@Roles('admin', 'editor')
async create(@Body() dto: CreatePostDto) { return this.posts.create(dto); }
```

**Why:** Metadata + guard compose cleanly. Adding a new role = one line.

---

## 4. Rate Limiting via `@fastify/rate-limit`

**Impact:** HIGH
**Tags:** rate-limit, fastify, dos

On Fastify, prefer `@fastify/rate-limit` over `@nestjs/throttler`. It uses Fastify's
native lifecycle (faster) and supports Redis for distributed deployments. Stricter
limits on auth and write endpoints; default 60 req/min is too generous for
`/auth/login`.

**Incorrect:**
```typescript
// No rate limit anywhere — login endpoint brute-forceable
@Post('login')
async login(@Body() dto: LoginDto) { /* ... */ }
```

**Correct:**
```typescript
import rateLimit from '@fastify/rate-limit';

// main.ts (before app.listen)
await app.register(rateLimit, {
  global: false, // opt-in per route
  redis: process.env.REDIS_URL, // shared across pods
  max: 100, timeWindow: '1 minute',
});

// per-route (Fastify-style)
app.get('/auth/login', {
  preHandler: rateLimit({ max: 5, timeWindow: '1 minute' }),
}, loginHandler);

// or in a NestJS controller via a guard
@Post('login')
@UseGuards(FastifyRateLimitGuard({ max: 5, window: '1m' }))
async login(@Body() dto: LoginDto) { /* ... */ }
```

**Why:** Without rate limits, login endpoints are brute-forceable.
`@fastify/rate-limit` integrates with Fastify hooks natively (no per-request
middleware overhead) and uses Redis when configured for cluster safety.

---

## 5. Apply `@fastify/helmet` for HTTP Hardening Headers

**Impact:** MEDIUM
**Tags:** helmet, security-headers, fastify

Register `@fastify/helmet` early in bootstrap to set X-Frame-Options,
Strict-Transport-Security, X-Content-Type-Options, etc. On Fastify, **don't** use
the bare `helmet` package — it expects Express's `res.setHeader`.

**Incorrect:**
```typescript
// No helmet — relying on CDN to set headers
const app = await NestFactory.create(AppModule);
await app.listen(3000);
```

**Correct:**
```typescript
import helmet from '@fastify/helmet';

const app = await NestFactory.create<NestFastifyApplication>(AppModule, new FastifyAdapter());
await app.register(helmet, {
  contentSecurityPolicy: {
    directives: { defaultSrc: [`'self'`] },
  },
});
```

**Why:** Missing security headers enable clickjacking, MIME sniffing, and protocol
downgrade attacks. `@fastify/helmet` integrates with Fastify's reply API.

---

## 6. Validate Origin via `@fastify/cors`

**Impact:** HIGH
**Tags:** cors, fastify, security, csrf

For browser APIs, validate `Origin` against an allowlist. Never use `origin: '*'`
with credentials.

**Incorrect:**
```typescript
app.enableCors({ origin: '*', credentials: true }); // ❌ insecure combo
```

**Correct:**
```typescript
import cors from '@fastify/cors';

await app.register(cors, {
  origin: (origin, cb) => {
    if (!origin || ALLOWED_ORIGINS.includes(origin)) cb(null, true);
    else cb(new Error('Origin not allowed'), false);
  },
  credentials: true,
  methods: ['GET', 'POST', 'PUT', 'PATCH', 'DELETE'],
});
```

**Why:** `*` with credentials is ignored by browsers AND signals weak validation.

---

## 7. Hash Passwords with `argon2id` or `bcrypt` (Cost ≥ 12)

**Impact:** CRITICAL
**Tags:** password-hashing, argon2, bcrypt

Use a memory-hard KDF. Never MD5, SHA1, SHA256, or bcrypt cost < 10.

**Incorrect:**
```typescript
import * as crypto from 'crypto';
const hash = crypto.createHash('sha256').update(password).digest('hex'); // ❌
```

**Correct:**
```typescript
import * as argon2 from 'argon2';
const hash = await argon2.hash(password, { type: argon2.argon2id });
const valid = await argon2.verify(hash, password);
```

**Why:** SHA-family hashes are GPU-crackable in seconds. Argon2id is memory-hard and
the OWASP recommendation.

---

## 8. Secrets via Environment, Never Source

**Impact:** CRITICAL
**Tags:** secrets, env, dotenv

Read secrets via `ConfigService` (validated at boot), never `process.env.X` inline.
Add `.env*` to `.gitignore`.

**Incorrect:**
```typescript
@Injectable()
export class AuthService {
  private secret = process.env.JWT_SECRET; // ❌ no validation, no type
}
```

**Correct:**
```typescript
// config.schema.ts (Joi)
export const configSchema = Joi.object({
  JWT_SECRET: Joi.string().min(32).required(),
  DATABASE_URL: Joi.string().uri().required(),
  STRIPE_KEY: Joi.string().required(),
});

// module
ConfigModule.forRoot({ isGlobal: true, validationSchema: configSchema });

// service
@Injectable()
export class AuthService {
  constructor(private config: ConfigService) {
    this.secret = config.getOrThrow<string>('JWT_SECRET'); // throws if missing
  }
}
```

**Why:** `process.env.X` can be undefined or malformed. Validation at boot prevents
production crashes.

---

## 9. Don't Roll Your Own JWT — Use `@fastify/jwt` or `@nestjs/jwt`

**Impact:** HIGH
**Tags:** jwt, fastify, library

On Fastify, register `@fastify/jwt` as a plugin (faster, schema-aware) and use
`req.jwtSign()` / `req.jwtVerify()`. `@nestjs/jwt` still works as a service-layer
helper for signing, but transport-level verification goes through the Fastify
plugin. Always set `algorithm` explicitly and never accept `alg: none`.

**Incorrect:**
```typescript
import * as jwt from 'jsonwebtoken';
const token = jwt.sign(payload, SECRET); // ❌ default algorithm, no Fastify integration
```

**Correct:**
```typescript
// main.ts
import fastifyJwt from '@fastify/jwt';
await app.register(fastifyJwt, { secret: config.get('JWT_SECRET') });

// sign in service
@Injectable()
export class JwtTokenService {
  constructor(private jwt: JwtService) {}
  sign(payload: object) { return this.jwt.sign(payload, { algorithm: 'HS256', expiresIn: '15m' }); }
}

// verify in controller / preHandler
const authHook: preHandlerHookHandler = async (req) => {
  try { await req.jwtVerify(); } catch { throw new UnauthorizedException(); }
};
```

**Why:** Library defaults are safer; explicit algorithm prevents the `alg: none`
attack. `@fastify/jwt` runs in the native request lifecycle (faster) and exposes
typed helpers on the request object.

---

## 10. Audit Log for Sensitive Operations

**Impact:** MEDIUM
**Tags:** audit-log, compliance, observability

Log every state-changing operation (login, password change, role change, payment).
Include user ID, action, target, timestamp, IP, request ID.

**Incorrect:**
```typescript
async changePassword(userId: string, newPassword: string) {
  await this.users.updatePassword(userId, newPassword); // no audit trail
}
```

**Correct:**
```typescript
async changePassword(userId: string, newPassword: string, ctx: RequestContext) {
  await this.users.updatePassword(userId, newPassword);
  this.auditLog.record({
    userId,
    action: 'PASSWORD_CHANGED',
    ip: ctx.ip,
    requestId: ctx.requestId,
    timestamp: new Date(),
  });
}
```

**Why:** Auditing is required by SOC2, LGPD/GDPR, and PCI-DSS. Without it, you can't
investigate breaches or prove compliance.

---

## Reference

- https://docs.nestjs.com/security/authentication
- https://docs.nestjs.com/security/authorization
- https://docs.nestjs.com/security/rate-limiting
- https://docs.nestjs.com/security/helmet
- https://docs.nestjs.com/security/cors
- https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html
