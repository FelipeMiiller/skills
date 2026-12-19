# Errors — Exception Filters & Error Contracts

A single error contract across HTTP, GraphQL, RPC, and WebSockets. Domain exceptions
stay transport-agnostic; filters translate.

---

## 1. Throw Domain Exceptions, Not `HttpException`

**Impact:** CRITICAL
**Tags:** errors, separation-of-concerns, transport-agnostic

Services and controllers throw domain exceptions (`UserNotFoundError`,
`PaymentDeclinedError`). Filters map them to transport-specific responses. The service
never imports `HttpException`.

**Incorrect:**
```typescript
// users.service.ts
import { NotFoundException, ConflictException } from '@nestjs/common';

@Injectable()
export class UsersService {
  async findById(id: string) {
    const user = await this.repo.findById(id);
    if (!user) throw new NotFoundException(); // ❌ service knows HTTP
  }
}
```

**Correct:**
```typescript
// users.errors.ts (domain)
export class UserNotFoundError extends Error {
  constructor(public readonly id: string) {
    super(`User ${id} not found`);
    this.name = 'UserNotFoundError';
  }
}
export class UserAlreadyExistsError extends Error {
  constructor(public readonly email: string) {
    super(`User with email ${email} already exists`);
    this.name = 'UserAlreadyExistsError';
  }
}

// users.service.ts
@Injectable()
export class UsersService {
  async findById(id: string) {
    const user = await this.repo.findById(id);
    if (!user) throw new UserNotFoundError(id);
  }
}

// domain-exception.filter.ts
@Catch(UserNotFoundError, UserAlreadyExistsError)
export class UsersExceptionFilter implements ExceptionFilter {
  catch(exception: unknown, host: ArgumentsHost) {
    const res = host.switchToHttp().getResponse();
    if (exception instanceof UserNotFoundError) {
      return res.status(404).json({ statusCode: 404, message: exception.message });
    }
    if (exception instanceof UserAlreadyExistsError) {
      return res.status(409).json({ statusCode: 409, message: exception.message });
    }
  }
}
```

**Why:** Domain exceptions work identically across HTTP, GraphQL, RPC, and queue
consumers. The service can be reused for any transport without modification.

---

## 2. Base Domain Exception with HTTP Hint

**Impact:** MEDIUM
**Tags:** errors, base-class, mapping

When the same exception class must serve multiple transports, encode the transport
hint on the exception itself (status code, error code) so filters can map uniformly.

**Incorrect:**
```typescript
export class DomainError extends Error {
  constructor(message: string) {
    super(message); // filter has to if/else on every subclass to map to status
  }
}
```

**Correct:**
```typescript
export abstract class DomainError extends Error {
  abstract readonly httpStatus: number;
  abstract readonly errorCode: string;
}

export class UserNotFoundError extends DomainError {
  readonly httpStatus = 404;
  readonly errorCode = 'USER_NOT_FOUND';
  constructor(public readonly id: string) { super(`User ${id} not found`); }
}

// catch-all filter
@Catch(DomainError)
export class DomainExceptionFilter implements ExceptionFilter {
  catch(exception: DomainError, host: ArgumentsHost) {
    const res = host.switchToHttp().getResponse();
    res.status(exception.httpStatus).json({
      statusCode: exception.httpStatus,
      errorCode: exception.errorCode,
      message: exception.message,
    });
  }
}
```

**Why:** A single filter handles every domain exception. Adding a new exception just
requires extending `DomainError`.

---

## 3. Stable Error Codes for Clients

**Impact:** MEDIUM
**Tags:** errors, api-contract, client-ux

Public APIs return a stable `errorCode` string (`USER_NOT_FOUND`, `PAYMENT_DECLINED`)
that clients can switch on. Status code alone is too coarse.

**Incorrect:**
```json
{ "statusCode": 409, "message": "User with email foo@bar.com already exists" }
```

**Correct:**
```json
{
  "statusCode": 409,
  "errorCode": "USER_ALREADY_EXISTS",
  "message": "User with email foo@bar.com already exists",
  "details": { "email": "foo@bar.com" }
}
```

**Why:** Clients (especially mobile and SPAs) want machine-readable codes to drive UX
without parsing messages.

---

## 4. Filter Errors Globally, with Per-Exception Specialization

**Impact:** HIGH
**Tags:** filters, errors, layering

Use a hierarchy:
1. **Global catch-all** filter for `Error` → 500.
2. **Domain filter** for `DomainError` subclasses.
3. **Built-in filter** for `HttpException`, `ValidationPipe` errors.

**Incorrect:**
```typescript
// One filter does everything
@Catch() catch(exception, host) { /* if/else for every error */ }
```

**Correct:**
```typescript
// domain filter
@Catch(DomainError) export class DomainExceptionFilter { /* ... */ }
// HttpException already handled by NestJS default filter
// catch-all for safety
@Catch() export class AllExceptionsFilter implements ExceptionFilter {
  catch(exception: unknown, host: ArgumentsHost) {
    if (exception instanceof DomainError) return; // domain filter handles
    if (exception instanceof HttpException) return; // default filter handles
    // log + 500
    this.logger.error('Unhandled exception', exception);
    const res = host.switchToHttp().getResponse();
    res.status(500).json({ statusCode: 500, message: 'Internal server error' });
  }
}
```

**Why:** Layered filters compose cleanly. New exception types just need a new filter
or extend the domain one.

---

## 5. Don't Leak Internal Details to Clients

**Impact:** CRITICAL
**Tags:** errors, security, information-disclosure

Never return stack traces, internal paths, or DB messages to clients in production.
Log full detail server-side, return generic message client-side.

**Incorrect:**
```typescript
catch(exception, host) {
  host.switchToHttp().getResponse().status(500).json({
    message: exception.message, // leaks DB constraint name, file paths, etc.
    stack: exception.stack, // ❌ public stack trace
  });
}
```

**Correct:**
```typescript
catch(exception, host) {
  this.logger.error('Unhandled exception', { exception, requestId: getRequestId() });
  if (process.env.NODE_ENV === 'production') {
    return host.switchToHttp().getResponse().status(500).json({
      statusCode: 500,
      errorCode: 'INTERNAL_ERROR',
      message: 'Something went wrong',
    });
  }
  return host.switchToHttp().getResponse().status(500).json({
    statusCode: 500,
    errorCode: 'INTERNAL_ERROR',
    message: exception.message,
    stack: exception.stack, // only in non-prod
  });
}
```

**Why:** Stack traces and DB error text leak schemas, file paths, and credentials.

---

## 6. Validation Errors Return Structured Field Map

**Impact:** HIGH
**Tags:** errors, validation, ux

`ValidationPipe` failures should return a per-field map so forms can highlight the
exact problem.

**Incorrect:**
```json
{ "statusCode": 400, "message": "Bad Request" }
```

**Correct:**
```json
{
  "statusCode": 400,
  "errorCode": "VALIDATION_ERROR",
  "message": "Validation failed",
  "errors": [
    { "field": "email", "constraints": ["must be a valid email"] },
    { "field": "password", "constraints": ["must be at least 8 characters"] }
  ]
}
```

**Implementation:**
```typescript
{ provide: APP_PIPE, useFactory: () =>
  new ValidationPipe({
    exceptionFactory: (errors) => new ValidationException(errors),
    whitelist: true,
    forbidNonWhitelisted: true,
    transform: true,
  })
}
```

**Why:** Clients can render inline field errors instead of guessing.

---

## 7. Log Every Error with Request Context

**Impact:** HIGH
**Tags:** errors, observability, logging

Every error log must include request ID, user ID, method, path. Structured JSON logs
in production; pretty logs in dev.

**Incorrect:**
```typescript
catch(exception, host) {
  console.error(exception); // ❌ no context
}
```

**Correct:**
```typescript
catch(exception, host) {
  const req = host.switchToHttp().getRequest();
  this.logger.error({
    requestId: req['requestId'],
    userId: req.user?.id,
    method: req.method,
    path: req.url,
    message: exception.message,
    stack: exception.stack,
    name: exception.name,
  });
}
```

**Why:** Without request context, debugging a production incident is archaeology.

---

## 8. Catch Async Errors in Interceptors

**Impact:** MEDIUM
**Tags:** errors, interceptors, async

When calling `Promise`-returning code in an interceptor (e.g., enriching the
response), wrap in `from().pipe(catchError(...))` so errors flow to the filter.

**Incorrect:**
```typescript
intercept(ctx, next) {
  const result = next.handle().toPromise(); // ❌ unhandled rejection
  // enrich with metadata synchronously
  return result;
}
```

**Correct:**
```typescript
intercept(ctx, next) {
  return next.handle().pipe(
    mergeMap(async (data) => ({ data, meta: await this.buildMeta(data) })),
    catchError(err => { throw err; }), // forward to filter
  );
}
```

**Why:** RxJS `pipe` + `catchError` is the canonical way to keep async errors in the
filter pipeline.

---

## 9. GraphQL Errors Use Same Domain Hierarchy

**Impact:** MEDIUM
**Tags:** errors, graphql

For GraphQL, use `@nestjs/graphql`'s `GraphQLExceptionFilter` to map domain errors
to GraphQL `extensions.code`. Same domain exception, different transport shape.

**Correct:**
```typescript
@Catch(DomainError)
export class GraphQLDomainFilter implements ExceptionFilter {
  catch(exception: DomainError, host: ArgumentsHost) {
    const gqlHost = GqlArgumentsHost.create(host);
    return throwError(() => new GraphQLError(exception.message, {
      extensions: {
        code: exception.errorCode,
        status: exception.httpStatus,
      },
    }));
  }
}
```

**Why:** Same domain exception, different transport — that's the whole point of the
domain/transport separation.

---

## 10. Don't Swallow Errors

**Impact:** HIGH
**Tags:** errors, anti-pattern

Never `catch (e) {}` or `catch (e) { return null; }` in services. If you must
suppress, log explicitly and rethrow or convert to a domain error.

**Incorrect:**
```typescript
async charge(data) {
  try {
    return await this.stripe.charge(data);
  } catch (e) {
    return null; // ❌ caller can't tell success from failure
  }
}
```

**Correct:**
```typescript
async charge(data) {
  try {
    return await this.stripe.charge(data);
  } catch (e) {
    this.logger.warn('Stripe charge failed', { error: e });
    throw new PaymentDeclinedError(data.amount, e.message); // explicit failure
  }
}
```

**Why:** Silent failures are the #1 cause of "the data is wrong but no error in logs"
incidents.

---

## Reference

- https://docs.nestjs.com/exception-filters
- https://docs.nestjs.com/pipes (validation pipe)
- https://docs.nestjs.com/graphql/errors
