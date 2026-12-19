> **Conflict resolved (merged skill):** the testing philosophy in the
> main SKILL.md wins over this reference. Integration/E2E against a
> real database comes first; unit tests are the minority, for pure
> logic only. Do NOT unit-test every service with mocked repositories.
> The canonical test playbook is `references/tests/create-tests.md`.

# Testing — Unit, Integration, E2E

Three layers of tests for NestJS apps: unit (service/handler), integration (module via
`@nestjs/testing`), E2E (full HTTP via `supertest` or transport clients).

---

## 1. Unit Test Every Service and Handler

**Impact:** HIGH
**Tags:** unit-tests, jest, services

Each service gets at least one `*.spec.ts` next to the file. Test business rules,
boundary conditions, and thrown exceptions.

**Incorrect:**
```typescript
// No spec file at all
@Injectable()
export class UsersService {
  async create(dto: CreateUserDto) { /* 80 lines */ }
}
```

**Correct:**
```typescript
describe('UsersService', () => {
  let service: UsersService;
  let repo: jest.Mocked<UserRepository>;

  beforeEach(() => {
    repo = { findByEmail: jest.fn(), create: jest.fn() } as any;
    service = new UsersService(repo);
  });

  it('throws UserAlreadyExistsError on duplicate email', async () => {
    repo.findByEmail.mockResolvedValue(existingUser);
    await expect(service.create({ email: 'a@b.com', password: '12345678' }))
      .rejects.toThrow(UserAlreadyExistsError);
  });

  it('hashes password and creates user', async () => {
    repo.findByEmail.mockResolvedValue(null);
    repo.create.mockResolvedValue({ id: '1', email: 'a@b.com' });
    await service.create({ email: 'a@b.com', password: '12345678' });
    expect(repo.create).toHaveBeenCalledWith(expect.objectContaining({ passwordHash: expect.any(String) }));
  });
});
```

**Why:** Pure unit tests are fast (< 5ms), have no DI overhead, and catch logic bugs
early.

---

## 2. Use `@nestjs/testing` for Integration Tests

**Impact:** HIGH
**Tags:** integration-tests, nestjs-testing, modules

For module-level behavior (controllers wired with services, pipes, guards), use
`Test.createTestingModule`. This catches DI misconfiguration and module-boundary bugs.

**Incorrect:**
```typescript
// Testing controller directly bypasses DI
const controller = new UsersController(mockService);
await controller.create(dto);
```

**Correct:**
```typescript
describe('UsersController (integration)', () => {
  let app: TestingModule;
  let controller: UsersController;
  let service: UsersService;

  beforeEach(async () => {
    app = await Test.createTestingModule({
      controllers: [UsersController],
      providers: [
        UsersService,
        { provide: USER_REPOSITORY, useValue: mockRepo },
      ],
    }).compile();
    controller = app.get(UsersController);
    service = app.get(UsersService);
  });

  it('POST /users validates body', async () => {
    await expect(controller.create({ email: 'invalid' } as any))
      .rejects.toThrow();
  });
});
```

**Why:** Integration tests prove the wiring works. Pure controller instantiation
misses missing providers, wrong scopes, and pipe misconfiguration.

---

## 3. E2E via `supertest` (HTTP) or Transport Client (RPC)

**Impact:** HIGH
**Tags:** e2e-tests, supertest, contract-tests

For end-to-end HTTP behavior (request → guards → pipes → handler → response), use
`supertest`. For microservices, use the transport client.

**Incorrect:**
```typescript
// Spinning up a real server on a random port
const app = await NestFactory.create(AppModule);
await app.listen(0);
const res = await fetch(`http://localhost:${port}/users`, ...);
await app.close(); // slow + flaky
```

**Correct:**
```typescript
describe('Users E2E', () => {
  let app: INestApplication;

  beforeAll(async () => {
    const moduleRef = await Test.createTestingModule({ imports: [AppModule] })
      .overrideProvider(USER_REPOSITORY).useValue(testRepo)
      .compile();
    app = moduleRef.createNestApplication();
    await app.init();
  });

  it('POST /users returns 201', () => {
    return request(app.getHttpServer())
      .post('/users')
      .send({ email: 'a@b.com', password: '12345678' })
      .expect(201)
      .expect(res => expect(res.body.id).toBeDefined());
  });

  afterAll(() => app.close());
});
```

**Why:** `supertest` reuses NestJS's HTTP server (no port, no race condition) and
runs E2E in milliseconds.

---

## 4. Mock at the Repository Boundary, Not at the ORM

**Impact:** HIGH
**Tags:** testing, mocks, repository-pattern

Mock the repository interface, not the ORM client. This keeps tests fast and free of
DB schema coupling.

**Incorrect:**
```typescript
const prismaMock = {
  user: {
    findUnique: jest.fn().mockResolvedValue({ id: '1', email: 'a@b.com' }),
  },
};
// Service depends on prisma.user — mocks drift when schema changes
```

**Correct:**
```typescript
const repoMock: jest.Mocked<UserRepository> = {
  findByEmail: jest.fn().mockResolvedValue({ id: '1', email: 'a@b.com' }),
  create: jest.fn().mockResolvedValue({ id: '1', email: 'a@b.com' }),
};
// Service depends on UserRepository interface — stable
```

**Why:** Repository mocks survive schema changes; ORM mocks don't.

---

## 5. Test Guards, Pipes, Filters Independently

**Impact:** MEDIUM
**Tags:** guards, pipes, filters, isolated-tests

A guard that checks roles is just a `canActivate(context) → boolean`. Test it with a
fake `ExecutionContext`, not a real HTTP request.

**Incorrect:**
```typescript
// Slow: spins up the whole app
it('blocks unauthenticated', async () => {
  const res = await request(app.getHttpServer()).get('/admin');
  expect(res.status).toBe(403);
});
```

**Correct:**
```typescript
describe('RolesGuard', () => {
  const ctx = (role?: UserRole) => ({
    switchToHttp: () => ({ getRequest: () => ({ user: { role } }) }),
    getHandler: () => undefined,
    getClass: () => undefined,
  } as ExecutionContext);
  const reflector = { getAllAndOverride: () => ['admin'] } as any;

  it('returns false when role missing', () => {
    expect(new RolesGuard(reflector).canActivate(ctx(undefined))).toBe(false);
  });
});
```

**Why:** Unit-level guard tests run in < 1ms and cover edge cases E2E misses.

---

## 6. Use `jest-mock-extended` for Deep Mocking

**Impact:** MEDIUM
**Tags:** testing, deep-mocks, libraries

For complex interfaces, `jest-mock-extended` generates deep mocks automatically.

**Incorrect:**
```typescript
const repoMock = {
  findByEmail: jest.fn(),
  findById: jest.fn(),
  create: jest.fn(),
  update: jest.fn(),
  delete: jest.fn(),
  // every method needs manual setup
};
```

**Correct:**
```typescript
import { mock } from 'jest-mock-extended';
const repoMock = mock<UserRepository>();
// Every method is a typed jest.fn() — no manual list
```

**Why:** Deep mocks reduce boilerplate and surface unused methods when interfaces
shrink.

---

## 7. Separate Unit, Integration, and E2E Configs

**Impact:** MEDIUM
**Tags:** jest, configuration, ci

Use separate Jest configs for fast unit tests vs slower integration/E2E. CI can run
them in stages.

**Incorrect:**
```json
// Single jest.config.js runs everything in one go
{ "testRegex": ".*\\.spec\\.ts$" } // 30 min CI run
```

**Correct:**
```json
// jest.config.js — unit tests only
{ "testRegex": ".*\\.spec\\.ts$", "testPathIgnorePatterns": ["/e2e/"] }
// test/jest-e2e.config.js — E2E only
{ "testRegex": ".*\\.e2e-spec\\.ts$" }
```

**Why:** Splitting gives quick feedback during dev (unit only) and full coverage in
CI.

---

## 8. Test Errors, Not Just Success Paths

**Impact:** HIGH
**Tags:** testing, error-paths, coverage

A service that only tests the happy path has 30% real coverage. Test every domain
exception path.

**Incorrect:**
```typescript
describe('findById', () => {
  it('returns user', async () => { /* happy */ });
});
```

**Correct:**
```typescript
describe('findById', () => {
  it('returns user', async () => { /* happy */ });
  it('throws UserNotFoundError when missing', async () => {
    repo.findById.mockResolvedValue(null);
    await expect(service.findById('x')).rejects.toThrow(UserNotFoundError);
  });
  it('throws InvalidIdError for malformed id', async () => {
    await expect(service.findById('')).rejects.toThrow(InvalidIdError);
  });
});
```

**Why:** Errors are part of the API contract. Untested error paths leak as production
500s.

---

## 9. Use Testcontainers for Real DB Integration

**Impact:** MEDIUM
**Tags:** testing, integration, testcontainers, real-db

When ORM behavior matters (transactions, query results, migrations), test against a
real DB via testcontainers. Don't mock the ORM client itself.

**Incorrect:**
```typescript
// Unit-only tests miss: N+1 queries, transaction bugs, unique-constraint errors
```

**Correct:**
```typescript
import { PostgreSqlContainer, StartedPostgreSqlContainer } from '@testcontainers/postgresql';

let pg: StartedPostgreSqlContainer;
beforeAll(async () => {
  pg = await new PostgreSqlContainer().start();
  process.env.DATABASE_URL = pg.getConnectionUri();
  await runMigrations();
}, 60_000);
```

**Why:** ORM mocks miss transaction semantics, query builder bugs, and constraint
errors. Testcontainers gives a real DB per test run.

---

## 10. Avoid `beforeAll` with Shared State

**Impact:** MEDIUM
**Tags:** testing, isolation, parallel

`beforeAll` shares state across tests in a file. Prefer `beforeEach` for clean state,
or carefully scope shared fixtures.

**Incorrect:**
```typescript
let app: INestApplication;
beforeAll(async () => { app = await Test.createTestingModule({...}).compile(); });
// app reused across tests — order-dependent bugs
```

**Correct:**
```typescript
let app: INestApplication;
beforeEach(async () => { app = await Test.createTestingModule({...}).compile(); });
afterEach(async () => { await app.close(); });
```

**Why:** Order-dependent tests fail mysteriously in CI when Jest parallelizes.

---

## Reference

- https://docs.nestjs.com/fundamentals/testing
- https://github.com/jest-community/jest-mock-extended
- https://github.com/testcontainers/testcontainers-node
