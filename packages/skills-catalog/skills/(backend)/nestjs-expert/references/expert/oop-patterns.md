# OOP & Design Patterns (NestJS Context)

SOLID principles and recurring patterns applied to NestJS code. These are the rules
the framework doesn't enforce by itself.

---

## 1. Single Responsibility per Service

**Impact:** HIGH
**Tags:** solid, srp, services

One service = one business capability. If `UsersService` is over 300 lines and owns
auth, profile, preferences, and billing logic, split it.

**Incorrect:**
```typescript
@Injectable()
export class UsersService {
  register() { /* 50 lines */ }
  login() { /* auth concerns */ }
  resetPassword() { /* auth concerns */ }
  updateProfile() { /* profile */ }
  getPreferences() { /* preferences */ }
  chargeSubscription() { /* billing */ }
}
```

**Correct:**
```typescript
@Injectable()
export class UsersService { register(); updateProfile(); }

@Injectable()
export class AuthService { login(); resetPassword(); }

@Injectable()
export class BillingService { chargeSubscription(); }
```

**Why:** Single responsibility makes services testable in isolation and lets them
evolve independently.

---

## 2. Open/Closed via Strategy Pattern

**Impact:** MEDIUM
**Tags:** solid, ocp, strategy

When business rules branch by type/condition, prefer injecting strategies over
`switch` statements in services.

**Incorrect:**
```typescript
@Injectable()
export class PaymentService {
  pay(method: 'stripe' | 'paypal' | 'pix', amount: number) {
    switch (method) {
      case 'stripe': return this.stripe(amount);
      case 'paypal': return this.paypal(amount);
      case 'pix': return this.pix(amount);
    }
  }
}
```

**Correct:**
```typescript
export interface PaymentStrategy {
  readonly name: string;
  pay(amount: number): Promise<PaymentReceipt>;
}

@Injectable()
export class PaymentService {
  constructor(@Inject(PAYMENT_STRATEGIES) private strategies: PaymentStrategy[]) {}

  async pay(method: string, amount: number) {
    const strategy = this.strategies.find(s => s.name === method);
    if (!strategy) throw new UnknownPaymentMethodError(method);
    return strategy.pay(amount);
  }
}
```

**Why:** Strategies are independently testable and pluggable. New payment methods don't
touch `PaymentService`.

---

## 3. Liskov: Subclasses Honor the Base Contract

**Impact:** MEDIUM
**Tags:** solid, lsp, inheritance

If you extend a base class (e.g., a custom `AuthGuard`), don't narrow the contract or
throw where the base expected success.

**Incorrect:**
```typescript
export class JwtAuthGuard extends AuthGuard('jwt') {
  handleRequest(err, user) {
    if (!user) throw new UnauthorizedException();
    return user; // drops the err argument that base class may handle
  }
}
```

**Correct:**
```typescript
export class JwtAuthGuard extends AuthGuard('jwt') {
  handleRequest(err: any, user: any, info: any) {
    if (err || !user) throw err || new UnauthorizedException();
    return user;
  }
}
```

**Why:** Liskov violations break frameworks that rely on the base contract — NestJS's
own guards and interceptors depend on it.

---

## 4. Interface Segregation: Narrow Repository Contracts

**Impact:** MEDIUM
**Tags:** solid, isp, repositories

Don't make consumers depend on a fat `UserRepository` if they only need `findById`.
Split by capability.

**Incorrect:**
```typescript
export interface UserRepository {
  findById(id: string): Promise<User>;
  findByEmail(email: string): Promise<User>;
  create(data: CreateUserInput): Promise<User>;
  delete(id: string): Promise<void>;
  changePassword(id: string, hash: string): Promise<void>;
  uploadAvatar(id: string, file: Buffer): Promise<string>;
  // 12 more methods...
}
```

**Correct:**
```typescript
export interface UserReader { findById(id: string): Promise<User | null>; }
export interface UserWriter { create(data: CreateUserInput): Promise<User>; }
export interface UserCredentialStore { changePassword(id: string, hash: string): Promise<void>; }
```

**Why:** Segregated interfaces make mocks trivial (each consumer depends on 2–3
methods) and clarify what each module actually needs.

---

## 5. Dependency Inversion: Depend on Abstractions

**Impact:** HIGH
**Tags:** solid, dip, testing

Services depend on repository **interfaces**, not concrete Prisma/TypeORM classes.

**Incorrect:**
```typescript
@Injectable()
export class UsersService {
  constructor(private prisma: PrismaClient) {} // depends on concrete ORM
  async findOne(id: string) { return this.prisma.user.findUnique({ where: { id } }); }
}
```

**Correct:**
```typescript
// users.repository.ts (abstract)
export const USER_REPOSITORY = 'USER_REPOSITORY';
export interface UserRepository {
  findById(id: string): Promise<User | null>;
  create(data: CreateUserInput): Promise<User>;
}

// users.repository.prisma.ts (concrete)
@Injectable()
export class PrismaUserRepository implements UserRepository { /* prisma impl */ }

// users.service.ts
@Injectable()
export class UsersService {
  constructor(@Inject(USER_REPOSITORY) private repo: UserRepository) {}
}
```

**Why:** DIP makes services unit-testable without a real database. The interface lives
in the domain, the implementation in infrastructure.

---

## 6. Composition over Inheritance for Behaviors

**Impact:** MEDIUM
**Tags:** solid, composition, decorators

NestJS interceptors, guards, pipes, and filters are functions composed at runtime.
Prefer composing them over deep inheritance hierarchies.

**Incorrect:**
```typescript
export class SuperGuardThatDoesAuthAndLoggingAndRateLimit extends AuthGuard {
  // god class
}
```

**Correct:**
```typescript
@Controller('users')
@UseGuards(JwtAuthGuard)
@UseInterceptors(LoggingInterceptor)
@UseFilters(HttpExceptionFilter)
export class UsersController {}
```

**Why:** Composition is reusable, testable in isolation, and matches NestJS's design
intent.

---

## 7. Factory Pattern for Complex Object Construction

**Impact:** MEDIUM
**Tags:** creational, factory

Use `useFactory` providers when construction depends on async work or runtime values.

**Incorrect:**
```typescript
@Injectable()
export class EmailService {
  constructor() {
    this.transporter = nodemailer.createTransport(/* complex config */);
    // hard to test, hard to swap
  }
}
```

**Correct:**
```typescript
{
  provide: 'MAIL_TRANSPORTER',
  useFactory: async (config: ConfigService): Promise<Transporter> => {
    return nodemailer.createTransport({
      host: config.get('SMTP_HOST'),
      port: config.get('SMTP_PORT'),
      auth: { user: config.get('SMTP_USER'), pass: config.get('SMTP_PASS') },
    });
  },
  inject: [ConfigService],
}
```

**Why:** Factories defer construction until DI runs, keep config-driven setup typed,
and support async initialization.

---

## 8. Observer Pattern via Event Emitter for Domain Events

**Impact:** MEDIUM
**Tags:** behavioral, events, decoupling

Use `@nestjs/event-emitter` for cross-module side effects. Avoid reaching into another
module's service to react to its state change.

**Incorrect:**
```typescript
// orders.service.ts
async create(order: Order) {
  const saved = await this.repo.save(order);
  await this.notificationsService.sendOrderConfirmation(saved); // tight coupling
  await this.inventoryService.decrement(saved); // tight coupling
  return saved;
}
```

**Correct:**
```typescript
// orders.service.ts
async create(order: Order) {
  const saved = await this.repo.save(order);
  this.events.emit('order.created', new OrderCreatedEvent(saved));
  return saved;
}

// notifications.listener.ts
@OnEvent('order.created')
async handle(event: OrderCreatedEvent) { /* send email */ }
```

**Why:** Events decouple modules, make side effects testable, and let new listeners
join without changing the emitter.

> For complex event sourcing across modules, defer to `nestjs-modular-monolith`.

---

## 9. Don't Smuggle Logic into DTOs

**Impact:** MEDIUM
**Tags:** solid, srp, dtos

DTOs are data containers. Business rules belong in services or domain entities.

**Incorrect:**
```typescript
export class CreateUserDto {
  @IsEmail() email: string;
  @IsString() @Length(8) password: string;

  toEntity(): User {
    const hash = bcrypt.hashSync(this.password, 10); // business logic in DTO
    return new User(this.email, hash);
  }
}
```

**Correct:**
```typescript
// dto
export class CreateUserDto {
  @IsEmail() email: string;
  @IsString() @Length(8) password: string;
}

// service
@Injectable()
export class UsersService {
  async create(dto: CreateUserDto) {
    const hash = await bcrypt.hash(dto.password, 10);
    return this.repo.create({ email: dto.email, passwordHash: hash });
  }
}
```

**Why:** DTOs are reused across validation, serialization, and Swagger. Embedding
logic in them creates surprises and side effects.

---

## 10. Repository Pattern for All Persistence

**Impact:** HIGH
**Tags:** solid, dip, repositories

All DB access flows through a repository abstraction. Services never call `prisma.*`
or `dataSource.getRepository()` directly.

**Incorrect:**
```typescript
@Injectable()
export class OrdersService {
  constructor(private prisma: PrismaClient) {} // ❌
}
```

**Correct:**
```typescript
@Injectable()
export class OrdersService {
  constructor(@Inject(ORDER_REPOSITORY) private orders: OrderRepository) {}
}
```

**Why:** Centralizes persistence concerns (transactions, caching, soft delete) and
keeps services unit-testable.

---

## Reference

- https://docs.nestjs.com/fundamentals/custom-providers
- https://docs.nestjs.com/techniques/events
- https://refactoring.guru/design-patterns (general patterns reference)
