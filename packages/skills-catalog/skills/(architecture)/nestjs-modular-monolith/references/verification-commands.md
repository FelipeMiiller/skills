# Verification Commands

> **Source:** SKILL.md § 5.10 + § 7.2 Phase C
> Run after generation or during maturity assessment.

## State Isolation (Principle 8 — most critical)

```bash
# 1. Duplicate entity names (CRITICAL — must be empty)
grep -r "@Entity.*name:" shared/ | grep -o "name: '[^']*'" | sort | uniq -d

# 2. Named DataSources (should appear for every module)
grep -r "TypeOrmModule.forRoot" packages/ | grep -c "name:"

# 3. @Transactional on write methods
grep -rL "@Transactional" packages/*/**/service/    # FLAT em NX monorepo

# 4. No repository injection in controllers
grep -r "Repository" packages/*/**/*controller*    # FLAT em NX monorepo

# 7. Migrations are module-scoped (no cross-module migration imports)
grep -r "import.*migration" packages/ --include="*.ts" \
  | grep -v "\.spec\." | awk -F'packages/' '{print $2}' | awk -F'/' '{print $1}' \
  | sort | uniq -c                                    # each module owns its own migrations

# 8. migrationsTableName is module-prefixed (no plain 'migrations')
grep -r "migrationsTableName" packages/ --include="*.config.ts" \
  | grep -v "_{module}_migrations"                    # should be empty
```

## Configuration (Zod Validation)

```bash
# 9. Every package has config/ folder with Zod usage
find packages/ shared/ -type d -name "config" -not -path "*/node_modules/*"
grep -r "z.object" packages/*/config/ shared/*/config/ --include="*.ts" | wc -l

# 10. No class-validator in configs (we use Zod)
grep -r "@IsString\|@IsNumber\|class-validator" packages/*/config/ shared/*/config/ \
  --include="*.ts"                                          # should be empty

# 11. No direct process.env in services
grep -r "process\.env\[" packages/*/src/ shared/*/src/ apps/api/src/ \
  --include="*.service.ts" --include="*.controller.ts"     # should be empty
```

## Cross-Cutting Packages

```bash
# 12. Standard cross-cutting packages exist
for pkg in auth loggers cache event http-client database common config; do
  test -d "shared/$pkg" && echo "✓ shared/$pkg" || echo "✗ MISSING shared/$pkg"
done

# 13. No winston in deps (we use pino)
grep -r "\"winston\"" package.json backend/package.json  # should be empty
grep "nestjs-pino" package.json backend/package.json       # should exist

# 14. loggers module is @Global()
grep -l "@Global()" shared/loggers/logger.module.ts        # should exist
```

## Controller Pattern Violations

```bash
# Controllers injecting repositories
rg "constructor\([^)]*Repository[^)]*\)" packages/*/**/*controller*    # FLAT em NX monorepo

# Fat controllers (>100 lines)
find packages -name "*controller*.ts" -exec wc -l {} \; | awk '$1 > 100'
```

## Transaction Management

```bash
# Write operations without @Transactional
rg "async (create|update|delete|save|remove)" packages/*/**/service*.ts -A 3 | rg -v "@Transactional"    # FLAT em NX monorepo
```

## Repository Pattern Compliance

```bash
# Services extending TypeORM Repository (violation)
rg "extends Repository" packages/*/**/service/    # FLAT em NX monorepo

# Direct TypeORM imports in services
rg "from ['\"]typeorm['\"]" packages/*/**/*service*.ts    # FLAT em NX monorepo
```

## Build + Test

```bash
# 5. Build + lint
npx nx run-many --target=build --all
npx nx run-many --target=lint --all

# 6. Initial migration
npx nx run <module>:typeorm:migration:generate -- \
  --name=init-<module>
```

## Quick Anti-Pattern Detection (cross-cutting)

```bash
# Duplicate entity names (CRITICAL)
grep -r "@Entity.*name:" shared/ | grep -o "name: '[^']*'" | sort | uniq -d

# Direct cross-module imports (should only import from index)
grep -r "from.*@scope.*/" shared/ | grep -v shared | grep -v index

# Shared mutable state
grep -r "export.*=.*new" shared/ | grep -v test

# Synchronous inter-module calls
grep -r "await.*\..*Service" shared/ | grep -v "this\."
```

If any check finds violations, fix them before proceeding.
