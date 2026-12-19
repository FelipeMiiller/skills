# API Design — REST, GraphQL, tRPC, Versioning

API contract design choices for NestJS services. Pick the transport that matches the
audience, then apply the patterns consistently.

---

## 1. RESTful Resource Modeling

**Impact:** HIGH
**Tags:** rest, resource-modeling, contract

URLs model resources (`/users`, `/users/:id`, `/users/:id/orders`). Actions that
don't fit CRUD go in sub-resources (`/users/:id/avatar`, `/orders/:id/cancel`).

**Incorrect:**
```typescript
@Controller()
export class UsersController {
  @Post('createUser') create() {}
  @Post('deleteUser') delete(@Body() id: string) {}
  @Post('updateUserEmail') updateEmail(@Body() dto: any) {}
}
```

**Correct:**
```typescript
@Controller('users')
export class UsersController {
  @Post() create(@Body() dto: CreateUserDto) {}
  @Get(':id') findOne(@Param('id') id: string) {}
  @Patch(':id') update(@Param('id') id: string, @Body() dto: UpdateUserDto) {}
  @Delete(':id') remove(@Param('id') id: string) {}

  @Post(':id/avatar') uploadAvatar(@Param('id') id: string, @Body() file: ...) {}
}
```

**Why:** RESTful URLs map cleanly to HTTP semantics. Actions like `createUser` waste
the verb slot of POST.

---

## 2. API Versioning via URI Prefix

**Impact:** HIGH
**Tags:** versioning, backward-compatibility, contract

Version breaking changes via URI prefix (`/v1/users`, `/v2/users`). Avoid header-based
versioning — harder to debug, cache, and reason about.

**Incorrect:**
```typescript
// header-based versioning — invisible in logs and tools
app.enableVersioning({ type: VersioningType.HEADER, header: 'X-API-Version' });
```

**Correct:**
```typescript
app.enableVersioning({ type: VersioningType.URI, defaultVersion: '1' });
// OR explicit prefix on the controller
@Controller({ path: 'users', version: '1' })
export class UsersV1Controller {}
@Controller({ path: 'users', version: '2' })
export class UsersV2Controller {}
```

**Why:** URI versioning is cacheable, loggable, and visible in tools. Header
versioning hides the version behind configuration.

---

## 3. Cursor Pagination for Lists

**Impact:** HIGH
**Tags:** pagination, cursor, performance

Use cursor pagination for collections. `?cursor=xyz&limit=20` instead of `?page=5`.

**Incorrect:**
```typescript
@Get()
async list(@Query('page') page = 1, @Query('size') size = 20) {
  return this.posts.findMany({ skip: (page - 1) * size, take: size });
  // page 1000 → skip 20000 rows
}
```

**Correct:**
```typescript
@Get()
async list(@Query('cursor') cursor?: string, @Query('limit') limit = 20) {
  return this.posts.findMany({
    take: limit,
    ...(cursor ? { cursor: { id: cursor }, skip: 1 } : {}),
    orderBy: { createdAt: 'desc' },
  });
}

export class PaginatedResponseDto<T> {
  data!: T[];
  nextCursor!: string | null;
}
```

**Why:** Offset pagination is O(n) per page; cursor is O(1). At scale, this is the
difference between snappy and broken.

---

## 4. Standardized Response Envelope (Optional)

**Impact:** MEDIUM
**Tags:** response-shape, envelope

For public APIs, wrap responses in `{ data, meta }`. Internal APIs can return raw.

**Incorrect:**
```typescript
// Inconsistent shapes per endpoint
@Get(':id') findOne() { return this.user; }
@Get() findAll() { return { users: this.users }; }
```

**Correct:**
```typescript
// global interceptor
@Injectable()
export class EnvelopeInterceptor<T> implements NestInterceptor<T, { data: T; meta?: any }> {
  intercept(_, next: CallHandler) {
    return next.handle().pipe(map(data => ({ data, meta: { requestId: getRequestId() } })));
  }
}
```

**Why:** Envelope makes the API predictable. Skip for internal RPC.

---

## 5. Use DTOs for Request and Response, Not Entities

**Impact:** CRITICAL
**Tags:** dtos, separation, contracts

Request and response DTOs are part of the public contract. Entities are internal.
Mapping happens in the controller or via a dedicated mapper.

**Incorrect:**
```typescript
@Get(':id')
async findOne(@Param('id') id: string) {
  return this.users.findById(id); // returns User entity with password hash, internal flags
}
```

**Correct:**
```typescript
@Get(':id')
async findOne(@Param('id') id: string): Promise<UserResponseDto> {
  const user = await this.users.findById(id);
  return UserResponseDto.from(user); // strips sensitive fields
}
```

**Why:** Entities leak password hashes, internal IDs, and future schema. DTOs are
stable contracts.

---

## 6. Swagger via `@nestjs/swagger` (OpenAPI 3)

**Impact:** MEDIUM
**Tags:** swagger, openapi, documentation

Document with `@nestjs/swagger`. Annotate controllers with `@ApiTags`,
`@ApiOperation`, `@ApiResponse`. DTOs use `@ApiProperty`.

**Incorrect:**
```typescript
// No docs — clients guess fields
@Get(':id') findOne(@Param('id') id: string) { ... }
```

**Correct:**
```typescript
@ApiTags('users')
@Controller('users')
export class UsersController {
  @Get(':id')
  @ApiOperation({ summary: 'Get user by ID' })
  @ApiResponse({ status: 200, type: UserResponseDto })
  @ApiResponse({ status: 404, description: 'User not found' })
  findOne(@Param('id', ParseUUIDPipe) id: string) { ... }
}

// main.ts
const config = new DocumentBuilder().setTitle('My API').setVersion('1.0').build();
const document = SwaggerModule.createDocument(app, config);
SwaggerModule.setup('docs', app, document);
```

**Why:** Swagger is the contract. Clients integrate against typed examples.

---

## 7. GraphQL: Code-First with `@nestjs/graphql`

**Impact:** MEDIUM
**Tags:** graphql, code-first, schema-first

For GraphQL, prefer code-first (TypeScript decorators generate the schema). It keeps
schema and types in sync.

**Incorrect:**
```typescript
// schema-first — SDL and resolvers drift over time
// schema.graphql
type User { id: ID!, email: String! }
// user.resolver.ts — types must be re-declared
```

**Correct:**
```typescript
@ObjectType()
export class UserModel {
  @Field(() => ID) id!: string;
  @Field() email!: string;
}

@Resolver(() => UserModel)
export class UsersResolver {
  @Query(() => UserModel)
  async user(@Args('id', { type: () => ID }) id: string) {
    return this.users.findById(id);
  }
}
```

**Why:** Code-first eliminates schema/resolver drift. Use schema-first only for very
large federated graphs.

---

## 8. tRPC for Full-Stack TypeScript

**Impact:** MEDIUM
**Tags:** trpc, full-stack, types

When frontend and backend are both TS, tRPC gives end-to-end types without code
generation. Use `nestjs-trpc` or build a thin adapter.

**Correct:**
```typescript
import { initTRPC } from '@trpc/server';
import { z } from 'zod';

const t = initTRPC.create();
export const router = t.router;
export const publicProcedure = t.procedure;

const appRouter = router({
  user: router({
    byId: publicProcedure.input(z.object({ id: z.string() })).query(({ input }) => usersService.findById(input.id)),
    create: publicProcedure.input(CreateUserSchema).mutation(({ input }) => usersService.create(input)),
  }),
});

export type AppRouter = typeof appRouter;
```

**Why:** End-to-end types eliminate contract drift between server and client.

---

## 9. Use HTTP Status Codes Correctly

**Impact:** HIGH
**Tags:** http, status-codes, rest

Status codes are part of the contract. Use 2xx for success, 4xx for client errors,
5xx for server errors.

**Incorrect:**
```typescript
// 200 for everything
@Post() async create(@Body() dto: CreateUserDto) {
  const user = await this.users.create(dto);
  return { status: 'created', user }; // should be 201
}
```

**Correct:**
```typescript
@Post()
@HttpCode(201) // NestJS default for POST is 201, this is explicit
async create(@Body() dto: CreateUserDto): Promise<UserResponseDto> {
  return this.users.create(dto);
}

@Delete(':id')
@HttpCode(204) // no content
async remove(@Param('id') id: string) {
  await this.users.remove(id);
}
```

**Why:** Status codes drive client behavior (retries, error handling). 200 for
everything defeats the point.

---

## 10. Consistent Error Response Shape

**Impact:** HIGH
**Tags:** errors, response-shape, contracts

Errors return the same shape across endpoints. See `errors.md` for the full pattern.

**Correct:**
```json
{
  "statusCode": 422,
  "errorCode": "INVALID_EMAIL",
  "message": "Email is already registered",
  "details": { "field": "email" },
  "requestId": "01HXYZ..."
}
```

**Why:** Consistent shape lets clients build a single error handler.

---

## Reference

- https://docs.nestjs.com/controllers
- https://docs.nestjs.com/openapi/introduction
- https://docs.nestjs.com/graphql/quick-start
- https://trpc.io/docs
- https://restfulapi.net/http-status-codes/
