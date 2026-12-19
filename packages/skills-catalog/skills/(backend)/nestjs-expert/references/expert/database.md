> **Conflict resolved (merged skill):** Drizzle + PostgreSQL is the
> default stack. Prisma/TypeORM/MikroORM content below is relegated
> to legacy/existing-codebase use only — do not introduce it in new
> code. Schema/query/migration depth: hand off to `sql-expert`.

# Database Access — Prisma, TypeORM, MikroORM

Repository pattern + ORM specifics. ORM is an implementation detail of the
infrastructure layer.

---

## 1. Always Use the Repository Pattern

**Impact:** CRITICAL
**Tags:** repository-pattern, dip, orm

Services depend on repository interfaces, not the concrete ORM client. This rule
applies regardless of ORM choice.

**Incorrect:**
```typescript
// users.service.ts
import { PrismaClient } from '@prisma/client';

@Injectable()
export class UsersService {
  constructor(private prisma: PrismaClient) {} // ❌ service tied to Prisma
}
```

**Correct:**
```typescript
// domain/repositories/user.repository.ts (interface)
export const USER_REPOSITORY = 'USER_REPOSITORY';
export interface UserRepository {
  findById(id: string): Promise<User | null>;
  findByEmail(email: string): Promise<User | null>;
  create(data: CreateUserInput): Promise<User>;
}

// infrastructure/persistence/prisma-user.repository.ts
@Injectable()
export class PrismaUserRepository implements UserRepository {
  constructor(private prisma: PrismaService) {}
  async findById(id: string) { return this.prisma.user.findUnique({ where: { id } }); }
  // ...
}

// users.module.ts
@Module({
  providers: [
    PrismaService,
    { provide: USER_REPOSITORY, useClass: PrismaUserRepository },
    UsersService,
  ],
  exports: [USER_REPOSITORY],
})
export class UsersModule {}
```

**Why:** DIP keeps services unit-testable, ORM-swappable, and free of `prisma.*`
calls leaking everywhere.

---

## 2. Use `PrismaService` Extending `PrismaClient`

**Impact:** HIGH
**Tags:** prisma, nestjs-prisma, lifecycle

When using Prisma, extend `PrismaClient` with `@Injectable()` and implement
`OnModuleInit` / `OnModuleDestroy` to manage the connection.

**Incorrect:**
```typescript
// creating new PrismaClient per request or service
@Injectable()
export class UsersService {
  private prisma = new PrismaClient(); // ❌ leaks connections
}
```

**Correct:**
```typescript
@Injectable()
export class PrismaService extends PrismaClient implements OnModuleInit, OnModuleDestroy {
  async onModuleInit() { await this.$connect(); }
  async onModuleDestroy() { await this.$disconnect(); }
}

// users.module.ts
@Module({
  providers: [PrismaService, { provide: USER_REPOSITORY, useClass: PrismaUserRepository }, UsersService],
  exports: [PrismaService], // share across modules
})
export class UsersModule {}
```

**Why:** A single Prisma client per app, properly closed on shutdown.

---

## 3. Transactions via Unit-of-Work / `$transaction`

**Impact:** CRITICAL
**Tags:** transactions, prisma, consistency

Multi-row writes must be wrapped in a transaction. Use Prisma's `$transaction`
interactive mode for read-modify-write flows.

**Incorrect:**
```typescript
async transfer(fromId: string, toId: string, amount: number) {
  await this.prisma.account.update({ where: { id: fromId }, data: { balance: { decrement: amount } } });
  await this.prisma.account.update({ where: { id: toId }, data: { balance: { increment: amount } } });
  // ❌ if second update fails, first already committed — money disappears
}
```

**Correct:**
```typescript
async transfer(fromId: string, toId: string, amount: number) {
  return this.prisma.$transaction(async (tx) => {
    const from = await tx.account.findUniqueOrThrow({ where: { id: fromId } });
    if (from.balance < amount) throw new InsufficientFundsError(fromId);
    await tx.account.update({ where: { id: fromId }, data: { balance: { decrement: amount } } });
    await tx.account.update({ where: { id: toId }, data: { balance: { increment: amount } } });
    await tx.auditLog.create({ data: { kind: 'TRANSFER', amount, fromId, toId } });
  }, { isolationLevel: Prisma.TransactionIsolationLevel.Serializable });
}
```

**Why:** Without transactions, partial failures leave the database in an inconsistent
state.

---

## 4. N+1 Queries: Use `include` / `select` Eagerly

**Impact:** HIGH
**Tags:** performance, n+1, eager-loading

When the response needs related entities, fetch them in one query. Default to
eager-loading on read paths.

**Incorrect:**
```typescript
async findAllWithOrders() {
  const users = await this.repo.findAll(); // 1 query
  for (const user of users) {
    user.orders = await this.ordersRepo.findByUserId(user.id); // N queries
  }
}
```

**Correct:**
```typescript
async findAllWithOrders() {
  return this.repo.findAll({ include: { orders: true } }); // 1 query
}
// Prisma:
// return this.prisma.user.findMany({ include: { orders: true } });
```

**Why:** N+1 kills performance. Eager loading is one round-trip.

---

## 5. Soft Delete via `deletedAt` Column

**Impact:** MEDIUM
**Tags:** soft-delete, queries, schema

For auditable data, soft delete via `deletedAt: DateTime?` and a global query filter.
Hard delete only for compliance/GDPR cases.

**Incorrect:**
```typescript
async delete(id: string) {
  return this.prisma.user.delete({ where: { id } }); // gone forever
}
```

**Correct:**
```typescript
// schema
model User {
  id        String    @id
  email     String    @unique
  deletedAt DateTime?
}

// repo
async softDelete(id: string) {
  return this.prisma.user.update({ where: { id }, data: { deletedAt: new Date() } });
}

async findActive(id: string) {
  return this.prisma.user.findFirst({ where: { id, deletedAt: null } });
}
```

**Why:** Auditing, undo, and compliance reporting need soft deletes. Hard deletes are
irreversible.

---

## 6. Index Columns Used in WHERE/ORDER BY

**Impact:** HIGH
**Tags:** performance, indexing, schema

Add indexes on columns that appear in WHERE clauses and ORDER BY for hot paths. Check
query plans with `EXPLAIN`.

**Incorrect:**
```prisma
model Order {
  id        String   @id
  userId    String
  createdAt DateTime
  status    String
  // queries filter by userId+status, sort by createdAt — all unindexed
}
```

**Correct:**
```prisma
model Order {
  id        String   @id
  userId    String
  createdAt DateTime
  status    String

  @@index([userId, status])
  @@index([createdAt(sort: Desc)])
}
```

**Why:** Missing indexes turn sub-millisecond queries into seconds as data grows.

---

## 7. TypeORM: Use Repository Injection, Not `getRepository`

**Impact:** HIGH
**Tags:** typeorm, repositories

When using TypeORM, inject `@InjectRepository(Entity)` rather than calling
`getRepository()` at runtime.

**Incorrect:**
```typescript
@Injectable()
export class UsersService {
  async findAll() {
    return getRepository(UserEntity).find(); // ❌ bypasses DI, hard to test
  }
}
```

**Correct:**
```typescript
@Injectable()
export class UsersService {
  constructor(@InjectRepository(UserEntity) private repo: Repository<UserEntity>) {}
}
```

**Why:** Constructor injection lets tests swap the repository with a mock.

---

## 8. Never Trust DB Defaults for Validation

**Impact:** HIGH
**Tags:** validation, database, defense-in-depth

Validate at the application boundary (DTO). Don't rely on DB NOT NULL or CHECK
constraints as the only defense.

**Incorrect:**
```typescript
@CreateDateColumn() createdAt: Date; // DB fills it, but no app-level check
// passing undefined email and relying on DB to reject is OK? No.
```

**Correct:**
```typescript
// schema
@Column({ unique: true, nullable: false }) email: string;

// dto
export class CreateUserDto {
  @IsEmail() email!: string;
  @IsString() @Length(8) password!: string;
}
```

**Why:** Defense in depth. DB constraints catch bugs; DTO validation catches user
errors and prevents wasted round-trips.

---

## 9. Pagination with Cursor, Not Offset

**Impact:** MEDIUM
**Tags:** pagination, performance, cursor

Cursor-based pagination scales better than `OFFSET/LIMIT` for large tables.

**Incorrect:**
```typescript
async findAll({ skip = 0, take = 20 }) {
  return this.prisma.user.findMany({ skip, take });
  // offset 1M skips 1M rows on every page
}
```

**Correct:**
```typescript
async findAll({ cursor, limit = 20 }) {
  return this.prisma.user.findMany({
    take: limit,
    ...(cursor ? { cursor: { id: cursor }, skip: 1 } : {}),
    orderBy: { createdAt: 'desc' },
  });
}
```

**Why:** Offset-based pagination is O(n) on each page. Cursor is O(1).

---

## 10. Connection Pool Sizing for the Workload

**Impact:** MEDIUM
**Tags:** performance, connections, pool

Tune pool size to (CPU count × 2) + spindle count. Don't use the default of 10 for
production — usually too high or too low.

**Incorrect:**
```typescript
new PrismaClient(); // default pool of `num_physical_cpus * 2 + 1` — often wrong for app
```

**Correct:**
```typescript
new PrismaClient({
  datasources: { db: { url: process.env.DATABASE_URL } },
  log: ['warn', 'error'],
  // Prisma 5: connection_limit goes in DATABASE_URL: ?connection_limit=10
});
// DATABASE_URL=postgres://...&connection_limit=10&pool_timeout=20
```

**Why:** Pool too large → DB overload. Pool too small → request queueing.

---

## Reference

- https://www.prisma.io/docs/orm/prisma-client
- https://typeorm.io/
- https://mikro-orm.io/
- https://docs.nestjs.com/techniques/database
