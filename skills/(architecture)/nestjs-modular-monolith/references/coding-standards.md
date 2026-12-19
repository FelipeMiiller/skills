# Coding Standards

> **Source:** SKILL.md § 5.6 (Folder Structures) + § 5.8 (Naming) + § 5.9 (Anti-patterns)
> Consolidated here for easy reference when implementing modules.

## Folder Structure — Pattern 1 (Flat Module)

```
package/{module-name}/
├── core/
│   ├── enum/
│   ├── interface/
│   └── service/
├── http/
│   ├── client/                    # external APIs
│   │   └── {service}-api/
│   │       └── {service}.client.ts
│   └── rest/
│       ├── controller/
│       └── dto/
│           ├── request/
│           └── response/
├── persistence/
│   ├── entity/
│   ├── repository/
│   ├── migration/
│   ├── {module}-persistence.module.ts
│   ├── typeorm-datasource.ts
│   └── typeorm-datasource.factory.ts
├── health/
├── public-api/                    # if needed by other modules
│   └── facade/
│       └── {module}.facade.ts
├── {module}.module.ts
└── package.json
```

## Folder Structure — Pattern 2 (Subdomain-Based)

```text
packages/{module-name}/
├── {subdomain-a}/                  # subdomain A (e.g., account, product)
│   ├── {subdomain}.controller.ts
│   ├── {subdomain}.service.ts
│   ├── {subdomain}.repository.ts
│   ├── {subdomain}.module.ts       # Declares its controllers, providers and exports
│   ├── __tests__/                  # Co-located unit/integration tests for fast feedback
│   └── domain/                     # Pure domain entities, value objects, exceptions
├── {subdomain-b}/                  # subdomain B (e.g., role, inventory)
│   └── ...same as above
├── shared/                         # cross-subdomain kernel
│   └── persistence/
│       ├── {module}-database.module.ts   # @Global() within package context
│       └── {module}-database.service.ts
├── {module-name}.schema.ts         # Unified Drizzle schema with namespaced tables ({module}_*)
├── {module-name}.module.ts         # Root module importing & re-exporting all subdomains
└── index.ts                        # Barrel: exports ONLY public facades, services and DTOs
```

**Rule 1: Dedicated Subdomain Modules.** Each subdomain folder SHOULD declare its own NestJS module (`{subdomain}.module.ts`) explicitly declaring its controllers, providers and exported services. The root `{module-name}.module.ts` imports and re-exports all subdomain modules.

**Rule 2: Package Database Module is `@Global()`.** The package's persistence module (`shared/persistence/{module}-database.module.ts`) MUST be decorated with `@Global()`. This eliminates repetitive imports across all subdomains and ensures isolated integration test suites resolve database access effortlessly.

**Rule 3: Co-located Tests.** Unit and integration tests are co-located per subdomain (`{subdomain}/__tests__/`), allowing sub-second targeted test runs without executing the entire package suite.

**Rule 4: Mandatory Canonical Package README & Modular Docs.** Every package MUST maintain an exhaustive, structured `README.md` at its root explaining its bounded context, subdomains, persistence/soft-delete rules, public API integration guide, and developer onboarding instructions. Deep technical reference specifications (endpoints table, complex domain algorithms, state machines) must be modularized into a co-located `docs/` folder within the package to keep the root README readable and AI-friendly. (See detailed standard: [`references/package-documentation.md`](package-documentation.md)).

## Cross-subdomain communication (priority order)

1. **Shared persistence injection** — Subdomains inject `DatabaseService` directly from the `@Global()` shared persistence module.
2. **Subdomain service injection** — Subdomains import sibling modules (via module `exports`) for coordinated in-process orchestration.
3. **Events (Outbox)** — For async cross-subdomain flows or cross-package notifications (e.g., `catalog.product.published` → search index update).
4. **NEVER** — External packages import internal controllers, repositories or private entities directly. Communication across packages MUST pass through the barrel `index.ts` (public facades/services and DTOs).

## Naming Conventions

**Files & folders:**
- PascalCase for classes (`BillingService`), kebab-case for files (`billing-service.ts`)
- Folders match their content (`core/service/`, `http/rest/controller/`)
- `__tests__/` for tests; `<feature>.spec.ts` naming

**Code:**
- All entities prefixed by module name: `BillingPlan`, not `Plan`
- All services suffixed: `BillingService`, `InvoiceService`
- All controllers suffixed: `BillingController`, `InvoiceController`
- All DTOs suffixed: `CreateBillingDto`, `BillingResponseDto`
- No `any` type — leverage TypeScript strict mode

## 7 Anti-Patterns to Avoid

### ❌ 1. Generic Entity Names

```typescript
// ❌ WRONG
@Entity({ name: 'users' }) class User {}
@Entity({ name: 'plans' }) class Plan {}
@Entity({ name: 'items' }) class Item {}

// ✅ CORRECT — module-prefixed
@Entity({ name: 'billing_plans' }) class BillingPlan {}
@Entity({ name: 'catalog_items' }) class CatalogItem {}
```

### ❌ 2. Fat Controllers

Controllers should be **thin**. Delegate to services. If `controller.ts`
exceeds 100 lines, extract logic to a service.

### ❌ 3. Repository Injection in Controllers

Controllers depend on **services**, never on `Repository<T>`. Coupling
presentation to persistence bypasses business logic.

### ❌ 4. Missing `@Transactional` Decorators

All write operations (`create`, `update`, `delete`, `save`, `remove`)
must run inside `@Transactional()` for ACID safety.

### ❌ 5. Missing `connectionName`

Each module declares a named TypeORM connection: `TypeOrmModule.forRoot({
name: 'billing-db', ... })`. Without this, multi-DB isolation breaks.

### ❌ 6. Extending TypeORM Repository

```typescript
// ❌ WRONG — extends Repository, couples domain to ORM
export class BillingPlanRepository extends Repository<BillingPlan> {}

// ✅ CORRECT — wraps with custom methods, fully reversible
@Injectable()
export class BillingPlanRepository {
  constructor(
    @InjectRepository(BillingPlan, 'billing-db')
    private readonly repo: Repository<BillingPlan>,
  ) {}
  // custom methods here
}
```

### ❌ 7. Cross-Module Entity Imports

```typescript
// ❌ WRONG
import { User } from '@app/identity/persistence/entity';

// ✅ CORRECT — use events or shared contracts
// Emit OrderPlaced event with `accountId: string` payload
// Identity consumer fetches its own User by id
```

## 12 Component Generation Instructions

When asked to scaffold a module, generate these 12 in order:

1. **`config.ts`** — typed config from env (`DATABASE_URL`, `JWT_SECRET`, etc.)
2. **Entities** (`persistence/entity/`) — module-prefixed names (e.g., `BillingPlan`)
3. **Repositories** (`persistence/repository/`) — wrap TypeORM `Repository<Entity>`, NEVER extend it
4. **Persistence Module** (`persistence/{module}-persistence.module.ts`) — declares `TypeOrmModule.forRoot({ name: '<module>-db', ... })`
5. **TypeORM DataSource Factory** — multi-DB support, named connections
6. **TypeORM DataSource** — the actual connection config
7. **Services** (`core/service/`) — one per cohesive business capability
8. **Controllers** (`http/rest/controller/`) — thin, delegate to services
9. **DTOs** (`http/rest/dto/`) — with `class-validator` + Swagger decorators
10. **Main Module** (`{module}.module.ts`) — explicit `imports`/`exports`, NO circular deps
11. **Public Exports** (`index.ts`) — only facades + module class
12. **NX Configuration** (`project.json`, `tsconfig.json`, `tsconfig.lib.json`)

## Generation Process

1. Ask requirements (5.1)
2. Pick pattern (5.2)
3. Generate README + ROADMAP first (5.3) — sets the contract
4. Generate folder skeleton (5.6) without files
5. Generate components in dependency order: config → entities → repositories → persistence module → services → DTOs → controllers → main module → public exports
6. Run verification commands (5.10)
7. Generate initial migration
8. Update `apps/api/app.module.ts` (FLAT — raiz de apps/api/) to wire the new module

## Success Criteria

- ✅ `npx nx test <module>` passes (unit + integration)
- ✅ `npx nx run <module>:build` succeeds
- ✅ No duplicate entity names across modules
- ✅ All controllers are < 100 lines
- ✅ Every write method is `@Transactional()`
- ✅ Module exports only public API (facades + module class)
- ✅ README + ROADMAP updated
- ✅ Initial migration generated and committed
