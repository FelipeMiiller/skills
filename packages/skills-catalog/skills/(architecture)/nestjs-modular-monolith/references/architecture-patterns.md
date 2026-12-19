# Architecture Patterns

## Table of Contents

1. Clean Architecture Layers (line ~15)
2. DDD Building Blocks (line ~80)
3. CQRS Pattern — Optional (line ~140)
4. Simple Service Pattern — Default (line ~200)
5. NX Workspace Configuration (line ~240)
6. TypeScript Strict Configuration (line ~310)

---

## 1. Clean Architecture Layers

Each module follows four layers, with dependencies pointing inward:

```
Presentation → Application → Domain ← Infrastructure
```

**Domain Layer** (innermost — no external dependencies):

```typescript
// shared/[module]/domain/entities/billing-plan.entity.ts
export class BillingPlan {
  constructor(
    public readonly id: string,
    public readonly name: string,
    public readonly priceInCents: number,
    public readonly interval: BillingInterval,
    public readonly createdAt: Date,
  ) {}

  isActive(): boolean {
    return this.priceInCents > 0
  }

  canUpgradeTo(target: BillingPlan): boolean {
    return target.priceInCents > this.priceInCents
  }
}

export enum BillingInterval {
  MONTHLY = 'MONTHLY',
  YEARLY = 'YEARLY',
}
```

**Domain Layer — Repository Interface:**

```typescript
// shared/[module]/domain/repositories/billing-plan.repository.ts
export interface BillingPlanRepository {
  findById(id: string): Promise<BillingPlan | null>
  findAll(): Promise<BillingPlan[]>
  save(plan: BillingPlan): Promise<BillingPlan>
  delete(id: string): Promise<void>
}

export const BILLING_PLAN_REPOSITORY = Symbol('BillingPlanRepository')
```

**Application Layer** (orchestrates domain, defines use cases):

```typescript
// shared/[module]/application/services/billing-plan.service.ts
@Injectable()
export class BillingPlanService {
  constructor(
    @Inject(BILLING_PLAN_REPOSITORY)
    private readonly repository: BillingPlanRepository,
    private readonly eventPublisher: EventPublisher,
  ) {}

  async create(name: string, priceInCents: number, interval: BillingInterval): Promise<BillingPlan> {
    const plan = new BillingPlan(generateId(), name, priceInCents, interval, new Date())
    const saved = await this.repository.save(plan)
    await this.eventPublisher.publish('billing.plan.created', { planId: saved.id, name: saved.name })
    return saved
  }

  async findById(id: string): Promise<BillingPlan> {
    const plan = await this.repository.findById(id)
    if (!plan) throw new BillingPlanNotFoundError(id)
    return plan
  }
}
```

**Infrastructure Layer** (implements domain interfaces):

```typescript
// shared/[module]/infrastructure/repositories/prisma-billing-plan.repository.ts
@Injectable()
export class PrismaBillingPlanRepository implements BillingPlanRepository {
  constructor(private readonly prisma: PrismaService) {}

  async findById(id: string): Promise<BillingPlan | null> {
    const data = await this.prisma.billingPlan.findUnique({ where: { id } })
    return data ? this.toDomain(data) : null
  }

  async save(plan: BillingPlan): Promise<BillingPlan> {
    const data = await this.prisma.billingPlan.upsert({
      where: { id: plan.id },
      update: { name: plan.name, priceInCents: plan.priceInCents },
      create: { id: plan.id, name: plan.name, priceInCents: plan.priceInCents, interval: plan.interval },
    })
    return this.toDomain(data)
  }

  async delete(id: string): Promise<void> {
    await this.prisma.billingPlan.delete({ where: { id } })
  }

  async findAll(): Promise<BillingPlan[]> {
    const data = await this.prisma.billingPlan.findMany()
    return data.map(this.toDomain)
  }

  private toDomain(data: PrismaBillingPlanRecord): BillingPlan {
    return new BillingPlan(data.id, data.name, data.priceInCents, data.interval as BillingInterval, data.createdAt)
  }
}
```

**Presentation Layer** (HTTP interface):

```typescript
// shared/[module]/presentation/billing-plan.controller.ts
@Controller('billing/plans')
@ApiTags('billing-plans')
export class BillingPlanController {
  constructor(private readonly billingPlanService: BillingPlanService) {}

  @Post()
  @ApiOperation({ summary: 'Create billing plan' })
  @ApiResponse({ status: 201, type: BillingPlanResponseDto })
  async create(@Body() dto: CreateBillingPlanDto): Promise<BillingPlanResponseDto> {
    const plan = await this.billingPlanService.create(dto.name, dto.priceInCents, dto.interval)
    return BillingPlanResponseDto.from(plan)
  }
}
```

---

## 2. DDD Building Blocks

### Entities

Objects with identity and lifecycle. Use module-prefixed names.

```typescript
// ✅ Correct: Module-prefixed entity
export class IdentityUser {
  constructor(
    public readonly id: string,
    public email: string,
    public name: string,
    private passwordHash: string,
  ) {}

  updateProfile(name: string): void {
    if (!name?.trim() || name.trim().length < 2) {
      throw new InvalidUserNameError('Name must be at least 2 characters')
    }
    this.name = name.trim()
  }

  verifyPassword(hasher: PasswordHasher, plainPassword: string): boolean {
    return hasher.verify(this.passwordHash, plainPassword)
  }
}

// ❌ Wrong: Generic name without module prefix
export class User {
  /* ... */
}
```

### Value Objects

Immutable objects defined by their attributes, not identity.

```typescript
export class Money {
  constructor(
    public readonly amount: number,
    public readonly currency: string,
  ) {
    if (amount < 0) throw new Error('Amount cannot be negative')
    if (!currency || currency.length !== 3) throw new Error('Invalid currency code')
  }

  add(other: Money): Money {
    if (this.currency !== other.currency) throw new Error('Currency mismatch')
    return new Money(this.amount + other.amount, this.currency)
  }

  equals(other: Money): boolean {
    return this.amount === other.amount && this.currency === other.currency
  }
}
```

### Aggregates

Cluster of entities and value objects with a root entity. External access only through the root.

```typescript
export class OrderAggregate {
  private items: OrderItem[] = []

  constructor(
    public readonly id: string,
    public readonly customerId: string,
    private status: OrderStatus = OrderStatus.PENDING,
  ) {}

  addItem(productId: string, quantity: number, price: Money): void {
    if (this.status !== OrderStatus.PENDING) {
      throw new OrderNotModifiableError(this.id)
    }
    const existing = this.items.find((i) => i.productId === productId)
    if (existing) {
      existing.updateQuantity(existing.quantity + quantity)
    } else {
      this.items.push(new OrderItem(generateId(), productId, quantity, price))
    }
  }

  confirm(): void {
    if (this.items.length === 0) throw new EmptyOrderError(this.id)
    this.status = OrderStatus.CONFIRMED
  }

  get total(): Money {
    return this.items.reduce((sum, item) => sum.add(item.subtotal), new Money(0, 'USD'))
  }
}
```

### Domain Exceptions

Domain-specific errors that map to HTTP status codes via exception filters.

```typescript
// shared/[module]/domain/exceptions/
export class DomainException extends Error {
  constructor(message: string) {
    super(message)
    this.name = this.constructor.name
  }
}

export class OrderNotFoundError extends DomainException {
  constructor(id: string) {
    super(`Order ${id} not found`)
  }
}

export class OrderNotModifiableError extends DomainException {
  constructor(id: string) {
    super(`Order ${id} cannot be modified`)
  }
}

export class EmptyOrderError extends DomainException {
  constructor(id: string) {
    super(`Order ${id} has no items`)
  }
}
```

---

## 3. CQRS Pattern — Optional

> ⚠️ **CQRS is NOT the default.** Use it only when the domain genuinely benefits from separating read and write models. For most modules, the simple service pattern (section 4) is sufficient.

**When to use CQRS:**

- Read and write patterns differ significantly
- Read-heavy workloads need optimized queries
- Complex domain logic in writes, simple data retrieval in reads
- Different scaling needs for reads vs writes

**When NOT to use CQRS:**

- Simple CRUD operations
- Read and write models are identical
- Small dataset with uniform access patterns
- The team is not familiar with the pattern

### Command Side

```typescript
// Command
export class PlaceOrderCommand {
  constructor(
    public readonly customerId: string,
    public readonly items: Array<{ productId: string; quantity: number }>,
  ) {}
}

// Handler
@CommandHandler(PlaceOrderCommand)
export class PlaceOrderHandler implements ICommandHandler<PlaceOrderCommand> {
  constructor(
    @Inject(ORDER_REPOSITORY) private readonly repo: OrderRepository,
    private readonly eventBus: EventBus,
  ) {}

  async execute(command: PlaceOrderCommand): Promise<string> {
    const order = new OrderAggregate(generateId(), command.customerId)
    for (const item of command.items) {
      const price = await this.pricingService.getPrice(item.productId)
      order.addItem(item.productId, item.quantity, price)
    }
    order.confirm()
    await this.repo.save(order)
    this.eventBus.publish(new OrderPlacedEvent(order.id, order.total))
    return order.id
  }
}
```

### Query Side

```typescript
// Query
export class GetOrderSummaryQuery {
  constructor(public readonly orderId: string) {}
}

// Handler — can bypass domain model for read performance
@QueryHandler(GetOrderSummaryQuery)
export class GetOrderSummaryHandler implements IQueryHandler<GetOrderSummaryQuery> {
  constructor(private readonly prisma: PrismaService) {}

  async execute(query: GetOrderSummaryQuery) {
    return this.prisma.order.findUnique({
      where: { id: query.orderId },
      include: { items: true },
    })
  }
}
```

---

## 4. Simple Service Pattern — Default

This is the recommended default approach. Use `@Injectable()` services that encapsulate business logic and interact with repositories via DI.

```typescript
// shared/orders/application/services/order.service.ts
@Injectable()
export class OrderService {
  constructor(
    @Inject(ORDER_REPOSITORY) private readonly repo: OrderRepository,
    @Inject(EVENT_PUBLISHER) private readonly events: EventPublisher,
  ) {}

  async placeOrder(customerId: string, items: Array<{ productId: string; quantity: number }>): Promise<string> {
    const order = new OrderAggregate(generateId(), customerId)
    for (const item of items) {
      const price = await this.pricingService.getPrice(item.productId)
      order.addItem(item.productId, item.quantity, price)
    }
    order.confirm()
    await this.repo.save(order)
    await this.events.publish('orders.order.placed', { orderId: order.id, total: order.total })
    return order.id
  }

  async getById(id: string): Promise<OrderAggregate> {
    const order = await this.repo.findById(id)
    if (!order) throw new OrderNotFoundError(id)
    return order
  }
}
```

The controller injects the service directly:

```typescript
@Controller('orders')
@ApiTags('orders')
export class OrderController {
  constructor(private readonly orderService: OrderService) {}

  @Post()
  async create(@Body() dto: CreateOrderDto) {
    const orderId = await this.orderService.placeOrder(dto.customerId, dto.items)
    return { id: orderId }
  }

  @Get(':id')
  async findOne(@Param('id', ParseUUIDPipe) id: string) {
    return this.orderService.getById(id)
  }
}
```

**When to upgrade to CQRS:** If you notice that your service is growing large with very different read and write logic, or you need to optimize reads independently (e.g., denormalized views, caching layers), consider extracting the service into separate command handlers and query handlers.

---

## 5. NX Workspace Configuration

### nx.json

```json
{
  "$schema": "./node_modules/nx/schemas/nx-schema.json",
  "defaultBase": "main",
  "namedInputs": {
    "default": ["{projectRoot}/**/*", "sharedGlobals"],
    "sharedGlobals": ["{workspaceRoot}/tsconfig.base.json"],
    "production": ["default", "!{projectRoot}/**/*.spec.ts", "!{projectRoot}/jest.config.ts"]
  },
  "targetDefaults": {
    "build": { "dependsOn": ["^build"], "inputs": ["production", "^production"] },
    "test": { "inputs": ["default", "^production"] },
    "lint": { "inputs": ["default"] }
  }
}
```

### Module Boundaries (eslint or project.json tags)

Use NX tags to enforce module boundaries:

```json
// project.json for packages/billing
{ "tags": ["scope:billing", "type:domain-lib"] }

// project.json for packages/identity
{ "tags": ["scope:identity", "type:domain-lib"] }

// project.json for shared/shared
{ "tags": ["scope:shared", "type:shared-lib"] }
```

Boundary rules:

- `scope:billing` can only import from `scope:packages`
- `scope:identity` can only import from `scope:packages`
- No direct imports between domain scopes

---

## 6. TypeScript Strict Configuration

### tsconfig.base.json

```json
{
  "compileOnSave": false,
  "compilerOptions": {
    "rootDir": ".",
    "sourceMap": true,
    "declaration": false,
    "moduleResolution": "node",
    "emitDecoratorMetadata": true,
    "experimentalDecorators": true,
    "importHelpers": true,
    "target": "es2022",
    "module": "esnext",
    "lib": ["es2022"],
    "skipLibCheck": true,
    "skipDefaultLibCheck": true,
    "baseUrl": ".",
    "strict": true,
    "noImplicitReturns": true,
    "noImplicitOverride": true,
    "noPropertyAccessFromIndexSignature": true,
    "noImplicitAny": true,
    "strictNullChecks": true,
    "strictFunctionTypes": true,
    "noUncheckedIndexedAccess": true,
    "paths": {
      "@shared/domain": ["shared/domain/index.ts"],          // FLAT — sem src/
      "@shared/contracts": ["shared/contracts/index.ts"],   // FLAT
      "@shared/infrastructure": ["shared/infrastructure/index.ts"], // FLAT
      "@shared": ["shared/index.ts"],                        // FLAT
      "@project/billing": ["packages/billing/index.ts"],                      // FLAT
      "@project/identity": ["packages/identity/index.ts"],                    // FLAT
      "@project/orders": ["packages/orders/index.ts"]                         // FLAT
    }
  },
  "exclude": ["node_modules", "tmp", "dist"]
}
```

**Non-negotiable flags:** `strict`, `strictNullChecks`, `noImplicitAny`, `noUncheckedIndexedAccess`. These catch real bugs and enforce domain correctness.

---

## 7. Pragmatic Bounded Context Aggregation (Pattern 2 - Subdomain-Based)

### The Martin Fowler "Product/Customer Dilemma"

In enterprise commerce, concepts like "Product" or "Customer" naturally span multiple conceptual domains:
- **Catalog / Presentation**: titles, descriptions, brand, photos, customer-facing attributes.
- **Inventory / Warehouse**: physical stock balances, locations, reservations, restock alerts.
- **Pricing / Commercial Offers**: cost price, retail price per store, promos, margin.
- **Commerce / Orders**: immutable transaction snapshots (frozen title, price, and tax at time of purchase).
- **Logistics / Delivery**: volumetric cubing (H x W x D), gross weight, package restrictions.

Trying to build a single "Product" entity or database table with 150 nullable columns leads to the **Enterprise Model anti-pattern**. Conversely, splitting everything into separate standalone Nx/Yarn packages on day one causes **Micro-Package Explosion**, build friction, and fragile inter-package transactions.

### The Solution: Cohesive Subdomain Aggregation within a Single Package

Aggregate related subdomains within one cohesive package (e.g. `packages/catalog` or `packages/iam`):

```text
packages/catalog/
├── product/          # Product Master (title, brand, status, description)
├── variant/          # Concrete SKUs (GTIN/EAN, dimensions, attributes)
├── category/         # Hierarchical category tree (parent-child)
├── media/            # Photos, galleries, variant asset mappings
├── inventory/        # Physical stock balances, store locations, atomic reservations (ADR-011)
├── pricing/          # Cost price, store offers, price per channel
├── shared/
│   └── persistence/
│       ├── catalog-database.module.ts  # Decorated with @Global()
│       └── catalog-database.service.ts
├── catalog.schema.ts # Unified Drizzle schema with catalog_* and inventory_* tables
├── catalog.module.ts # Imports and re-exports all submodules
└── index.ts          # Barrel exporting ONLY public facades and DTOs
```

### Key Rules for Pattern 2

1. **Package Persistence Module is `@Global()`:**
   Mark `CatalogDatabaseModule` with `@Global()`. Subdomains and isolated unit/integration tests can inject `CatalogDatabaseService` without repeating imports in every sub-module.
2. **Subdomain Independence:**
   Each folder (`product/`, `inventory/`, `pricing/`) encapsulates its own controllers, services, repositories, and domain models. If logistical scale demands extracting `inventory/` into a standalone service later, the folder boundary is already 100% clean.
3. **Immutable Snapshots in Commerce:**
   External packages like `Commerce` (Checkout/PDV) NEVER query the catalog retroactively for historical sales. During checkout, Commerce reserves stock via `InventoryService.reserveStock()`, and records an immutable `OrderLineItem` containing the frozen name, SKU, price, and tax at that instant.

