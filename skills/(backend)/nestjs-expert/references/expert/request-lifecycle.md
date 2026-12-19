# Request Lifecycle — Middleware, Guards, Interceptors, Pipes, Filters

The NestJS request pipeline is layered. Use the right layer for each concern.

Order of execution for an HTTP request:
**Middleware → Guards → Interceptors (before) → Pipes → Controller → Service → Interceptors (after) → Filters (on error)**

---

## 1. Middleware = Cross-Cutting Express/Fastify Concerns

**Impact:** MEDIUM
**Tags:** middleware, low-level

Use middleware only for things that don't need DI (request ID, raw body parsing,
compression, CORS at the framework level). Anything that needs providers goes into
an interceptor or guard.

**Incorrect:**
```typescript
@Injectable()
export class AuthMiddleware implements NestMiddleware {
  use(req: Request, res: Response, next: NextFunction) {
    const token = req.headers.authorization;
    // manually parse, verify, and attach user — bypasses DI
  }
}
```

**Correct:**
```typescript
// request-id only — middleware is fine
@Injectable()
export class RequestIdMiddleware implements NestMiddleware {
  use(req: Request, res: Response, next: NextFunction) {
    req['requestId'] = req.headers['x-request-id'] ?? randomUUID();
    res.setHeader('x-request-id', req['requestId']);
    next();
  }
}

// auth → guard, NOT middleware
@Injectable()
export class JwtAuthGuard extends AuthGuard('jwt') {}
```

**Why:** Middleware runs before DI is fully wired and has no access to providers. Guards
have DI and are the right place for auth.

---

## 2. Guards = "Should this request proceed?"

**Impact:** HIGH
**Tags:** guards, authorization

Guards return `boolean | Promise<boolean>` and decide whether to let the request reach
the handler. Use for **auth** and **role/permission** checks.

**Incorrect:**
```typescript
@Injectable()
export class AdminGuard implements CanActivate {
  canActivate(context: ExecutionContext): boolean {
    const req = context.switchToHttp().getRequest();
    return req.user?.role === 'admin'; // synchronous, throws nothing useful
  }
}
```

**Correct:**
```typescript
@Injectable()
export class RolesGuard implements CanActivate {
  constructor(private reflector: Reflector) {}

  canActivate(context: ExecutionContext): boolean {
    const required = this.reflector.getAllAndOverride<UserRole[]>('roles', [
      context.getHandler(),
      context.getClass(),
    ]);
    if (!required) return true;
    const { user } = context.switchToHttp().getRequest();
    return required.includes(user.role);
  }
}
```

**Why:** Guards compose with metadata (decorators like `@Roles('admin')`) and fail
through the same exception filter pipeline as other errors.

---

## 3. Interceptors = "Transform the result or the call"

**Impact:** HIGH
**Tags:** interceptors, transformation, observability

Interceptors wrap the handler with `Observable`. Use for: response shaping, caching,
logging latency, retry, timeout.

**Incorrect:**
```typescript
@Injectable()
export class UsersService {
  async findAll() {
    const users = await this.repo.find();
    return { data: users, count: users.length }; // shaping business data at service
  }
}
```

**Correct:**
```typescript
// interceptor
@Injectable()
export class TransformInterceptor<T> implements NestInterceptor<T, { data: T; count: number }> {
  intercept(ctx: ExecutionContext, next: CallHandler): Observable<{ data: T; count: number }> {
    return next.handle().pipe(map(data => ({ data, count: Array.isArray(data) ? data.length : 1 })));
  }
}

// service returns raw
async findAll() { return this.repo.find(); }

// apply globally
{ provide: APP_INTERCEPTOR, useClass: TransformInterceptor }
```

**Why:** Services stay close to the data; transport concerns (envelope shape,
caching, timing) live in interceptors.

---

## 4. Pipes = "Transform and validate the input"

**Impact:** HIGH
**Tags:** pipes, validation

Pipes run **after guards, before the handler**. Use for input validation, type
transformation, and sanitization. Never put business validation in pipes.

**Incorrect:**
```typescript
@Injectable()
export class CreateUserPipe implements PipeTransform {
  transform(dto: CreateUserDto) {
    if (dto.age < 18) throw new BadRequestException('too young'); // business rule
    return dto;
  }
}
```

**Correct:**
```typescript
// global pipe
{ provide: APP_PIPE, useClass: ValidationPipe }

// per-route pipe for parsing
@Param('id', ParseUUIDPipe) id: string

// custom pipe only for parsing/transformation
@Injectable()
export class StripTagsPipe implements PipeTransform<string, string> {
  transform(value: string) { return value.replace(/<[^>]*>/g, ''); }
}
```

**Why:** `ValidationPipe` is the canonical way to enforce DTO validation via
`class-validator`. Mixing business rules into pipes makes them un-reusable and hides
domain logic.

---

## 5. Filters = "Handle exceptions at the edge"

**Impact:** HIGH
**Tags:** filters, errors

Filters catch exceptions thrown anywhere in the request pipeline and translate them
into transport-specific responses. See `errors.md` for the full pattern.

**Incorrect:**
```typescript
@Post()
async create(@Body() dto: CreateUserDto) {
  try {
    return await this.usersService.create(dto);
  } catch (e) {
    if (e instanceof SomeError) throw new BadRequestException(e.message);
    if (e instanceof AnotherError) throw new ConflictException(e.message);
    throw new InternalServerErrorException();
  } // controller knows too much
}
```

**Correct (Fastify reply API):**
```typescript
import type { FastifyReply } from 'fastify';

@Catch()
export class DomainExceptionFilter implements ExceptionFilter {
  catch(exception: unknown, host: ArgumentsHost) {
    const reply = host.switchToHttp().getResponse<FastifyReply>();
    if (exception instanceof UserAlreadyExistsError) {
      return reply.code(409).send({ statusCode: 409, message: 'user exists', error: 'Conflict' });
    }
    if (exception instanceof UserNotFoundError) {
      return reply.code(404).send({ statusCode: 404, message: 'user not found' });
    }
    throw exception; // let default filter handle unknown
  }
}
```

**Why:** Filters centralize error-to-transport mapping. Controllers stay clean and
the same filter can serve HTTP, RPC, and GraphQL.

---

## 6. Register Globals via `APP_*` Tokens

**Impact:** HIGH
**Tags:** di, global, lifecycle

Use `APP_GUARD`, `APP_PIPE`, `APP_INTERCEPTOR`, `APP_FILTER` providers to register
cross-cutting concerns globally. This keeps them in the DI tree and testable.

**Incorrect:**
```typescript
async function bootstrap() {
  const app = await NestFactory.create(AppModule);
  app.useGlobalGuards(new JwtAuthGuard()); // not in DI
  app.useGlobalInterceptors(new LoggingInterceptor());
}
```

**Correct:**
```typescript
@Module({
  providers: [
    { provide: APP_GUARD, useClass: JwtAuthGuard },
    { provide: APP_INTERCEPTOR, useClass: LoggingInterceptor },
    { provide: APP_FILTER, useClass: DomainExceptionFilter },
  ],
})
export class AppModule {}
```

**Why:** Global providers via DI can be replaced per-module, can use `ConfigService`,
and participate in test setup.

---

## 7. Interceptor for Caching (Cache Module)

**Impact:** MEDIUM
**Tags:** caching, interceptors, performance

Use `@nestjs/cache-manager` + interceptor for GET endpoints. Don't hand-roll cache
inside services.

**Incorrect:**
```typescript
@Injectable()
export class UsersService {
  private cache = new Map<string, any>();

  async findAll() {
    if (this.cache.has('all')) return this.cache.get('all');
    const users = await this.repo.find();
    this.cache.set('all', users);
    return users;
  } // shared across all users, never invalidates
}
```

**Correct:**
```typescript
@Controller('users')
@UseInterceptors(CacheInterceptor)
export class UsersController {
  @Get()
  @CacheKey('users:all')
  @CacheTTL(60)
  findAll() { return this.usersService.findAll(); }
}
```

**Why:** Cache invalidation is a hard problem; `CacheInterceptor` handles per-route
TTL, key, and store swap. Manual caches leak memory and break under load.

---

## 8. Timeout via Interceptor

**Impact:** MEDIUM
**Tags:** interceptors, reliability

Wrap third-party calls with `TimeoutInterceptor` to prevent hung requests.

**Incorrect:**
```typescript
@Injectable()
export class PaymentsService {
  async charge(data) {
    return this.stripe.charge(data); // can hang indefinitely
  }
}
```

**Correct:**
```typescript
@Injectable()
export class TimeoutInterceptor implements NestInterceptor {
  intercept(ctx: ExecutionContext, next: CallHandler): Observable<any> {
    return next.handle().pipe(timeout(5000), catchError(err => {
      if (err instanceof TimeoutError) throw new RequestTimeoutException();
      throw err;
    }));
  }
}
```

**Why:** A single hung upstream can exhaust the Node event loop. Timeouts turn silent
failures into visible 504s.

---

## 9. Request Context via AsyncLocalStorage

**Impact:** MEDIUM
**Tags:** context, async-local-storage, observability

For request ID, tenant ID, and user propagation, use `AsyncLocalStorage` and an
interceptor — avoid request-scoped providers.

**Incorrect:**
```typescript
@Injectable({ scope: Scope.REQUEST })
export class LoggerService { /* request-scoped just to access user */ }
```

**Correct:**
```typescript
// request-context.middleware.ts
const als = new AsyncLocalStorage<RequestContext>();
@Injectable()
export class RequestContextMiddleware implements NestMiddleware {
  use(req, res, next) {
    const ctx = { requestId: req['requestId'], userId: null };
    als.run(ctx, () => next());
  }
}
export const getRequestContext = () => als.getStore();
```

**Why:** Request scope is 5–10x slower and breaks DI. Async-local storage is the
zero-cost way to propagate request context.

---

## 10. Order Matters: Guards Before Pipes

**Impact:** MEDIUM
**Tags:** guards, pipes, ordering

Guards run **before** pipes. That means an unauthenticated request never reaches the
`ValidationPipe` — important for both security (don't validate requests you wouldn't
process anyway) and performance (skip parsing for rejected requests).

**Incorrect:**
```typescript
@Post()
@UsePipes(ValidationPipe) // ❌ validates BEFORE auth check
async create(@Body() dto: CreateUserDto) { /* ... */ }
```

**Correct:**
```typescript
@Controller('users')
@UseGuards(JwtAuthGuard) // runs first
export class UsersController {
  @Post()
  // ValidationPipe runs only after JwtAuthGuard passes
  async create(@Body() dto: CreateUserDto) { /* ... */ }
}
```

**Why:** Validation is wasted work for unauthenticated requests. Auth first, validate
second.

---

## Reference

- https://docs.nestjs.com/middleware
- https://docs.nestjs.com/guards
- https://docs.nestjs.com/interceptors
- https://docs.nestjs.com/pipes
- https://docs.nestjs.com/exception-filters
