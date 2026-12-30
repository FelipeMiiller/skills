> **Legacy note (merged skill):** Felipe no longer uses the Fastify
> adapter. Default is `@nestjs/platform-node` (`NodeAdapter`); Express and Fastify are legacy only (
> Nest >= 12.3). This reference is preserved for existing Fastify projects;
> translate plugin/middleware specifics to Express equivalents in new code.


# NestJS Platform Pragmas — the project

> Skill **pragmática** (não de design). Resolve os problemas de **build,
> módulos ESM, paths e decorators** que aparecem ao montar o backend real da
> do projeto. A skill irmã `nestjs-modular-monolith` cuida do **design**
> (DDD, Clean Architecture, bounded contexts).

---

## Stack fixa (NÃO inventar versões)

- **NestJS 12.0+** com `@nestjs/platform-fastify` (NÃO Express)
- **Fastify 5** (HTTP adapter)
- **Zod 3** (`nestjs-zod`) — única fonte de validação, **sem `class-validator`**
- **Drizzle ORM 0.39+** + **pg 8.13+**
- **Argon2** (`argon2@^0.43`) para password hashing
- **@nestjs/jwt 11 + @nestjs/passport 11 + passport 0.7 + passport-jwt 4 + passport-local 1**
- **Swagger 12** (`@nestjs/swagger`) em `/docs` com `@fastify/static` (obrigatório para Fastify)
- **ULID** para IDs
- **ioredis 5** + BullMQ (filas/outbox)
- **Yarn 4** via corepack, `nodeLinker: node-modules` (sem PnP), `packageManager: "yarn@4.18.0"`

---

## Estrutura mínima do backend (estado atual — estável)

```text
backend/
├── src/
│   ├── main.ts             # bootstrap Fastify + Zod + Swagger + helmet/cors/cookie/compress
│   ├── app.module.ts       # root module (importa bounded contexts)
│   ├── app.controller.ts   # health + info
│   └── <bounded-context>/
│       └── <feature>.module.ts
├── dist/                   # saída do nest build
├── test/                   # vitest e2e
├── nest-cli.json           # monorepo: true (single project por enquanto)
├── tsconfig.json           # base
├── tsconfig.build.json     # build config com rootDir + outDir
├── package.json            # workspaces: ["apps/*", "packages/*"] (quando monorepo)
├── .yarnrc.yml             # nodeLinker: node-modules
└── vitest.config.ts        # unit tests
```

**Decisão atual (2026-08-29):** backend é **single-package** (não monorepo).
Os bounded contexts ficam em `src/<bounded-context>/` até o momento que
justificar extrair para packages. Ver [references/when-to-monorepo.md](references/when-to-monorepo.md).

---

## Configuração crítica (não quebrar)

### `package.json`

```json
{
  "name": "app-backend",
  "type": "module",
  "packageManager": "yarn@4.18.0",
  "engines": { "node": ">=22" },
  "scripts": {
    "build": "nest build",
    "start": "nest start",
    "start:dev": "nest start --watch",
    "start:prod": "node dist/main"
  }
}
```

> ⚠️ `type: "module"` é **obrigatório** com `module: nodenext`. Sem ele, o
> Nest compila em CommonJS e dá `exports is not defined`.

### `nest-cli.json` (single-project)

```json
{
  "$schema": "https://json.schemastore.org/nest-cli",
  "collection": "@nestjs/schematics",
  "sourceRoot": "src",
  "compilerOptions": {
    "deleteOutDir": true,
    "tsConfigPath": "tsconfig.build.json"
  }
}
```

### `nest-cli.json` (monorepo multi-package — Fase 2+)

```json
{
  "sourceRoot": "apps/monolith/src",
  "monorepo": true,
  "root": ".",
  "projects": {
    "monolith": {
      "type": "application",
      "root": "apps/monolith",
      "entryFile": "main",
      "sourceRoot": "apps/monolith/src",
      "compilerOptions": { "tsConfigPath": "tsconfig.build.json" }
    }
  }
}
```

> ⚠️ No monorepo Nest, `entryFile: "main"` (sem `.js` ou `.ts`). O `nest build`
> gera `dist/apps/monolith/src/main.js` automaticamente.

### `tsconfig.json` (base)

```json
{
  "compilerOptions": {
    "module": "nodenext",
    "moduleResolution": "nodenext",
    "esModuleInterop": true,
    "isolatedModules": true,
    "emitDecoratorMetadata": true,
    "experimentalDecorators": true,
    "allowSyntheticDefaultImports": true,
    "target": "ES2023",
    "strict": true,
    "strictPropertyInitialization": false,
    "skipLibCheck": true,
    "baseUrl": "."
  }
}
```

### `tsconfig.build.json`

```json
{
  "extends": "./tsconfig.json",
  "compilerOptions": {
    "rootDir": "./src",          // OBRIGATÓRIO no TS 6+ quando sourceRoot != cwd
    "outDir": "./dist"
  },
  "include": ["src/**/*"],
  "exclude": ["node_modules", "test", "dist", "**/*spec.ts", "**/*.test.ts", "**/__tests__/**"]
}
```

> ⚠️ `rootDir` é **obrigatório** desde TS 6 (`error TS5011: The common source
> directory of 'tsconfig.build.json' is './src'. The 'rootDir' setting must be
> explicitly set...`). Sem isso, o `nest build` falha.

### `.yarnrc.yml`

```yaml
nodeLinker: node-modules
enableTelemetry: false
enableImmutableInstalls: false
```

> ⚠️ `nodeLinker: node-modules` (NÃO PnP). O Next 16 + Turbopack quebra com
> PnP e o Nest monorepo também prefere `node-modules` para workspaces previsíveis.

---

## Bootstrap — `src/main.ts` (referência estável 2026-08-29)

```ts
import "reflect-metadata";

import { NestFactory } from "@nestjs/core";
import {
  FastifyAdapter,
  NestFastifyApplication,
} from "@nestjs/platform-fastify";
import helmet from "@fastify/helmet";
import cors from "@fastify/cors";
import cookie from "@fastify/cookie";
import compress from "@fastify/compress";
import { Logger } from "@nestjs/common";
import { DocumentBuilder, SwaggerModule } from "@nestjs/swagger";
import { ZodValidationPipe } from "nestjs-zod";

import { AppModule } from "./app.module.js";

async function bootstrap() {
  const adapter = new FastifyAdapter({ logger: false, trustProxy: true });

  const app = await NestFactory.create<NestFastifyApplication>(
    AppModule,
    adapter,
    { bufferLogs: true },
  );

  await app.register(helmet, { contentSecurityPolicy: false });
  await app.register(cors, { origin: true, credentials: true });
  await app.register(cookie);
  await app.register(compress);

  // Único pipe global: Zod. SEM class-validator.
  app.useGlobalPipes(new ZodValidationPipe());

  const swaggerConfig = new DocumentBuilder()
    .setTitle("the project — API")
    .setDescription("Backend NestJS monólito modular (Fastify + Zod + Drizzle).")
    .setVersion("0.0.1")
    .addBearerAuth()
    .build();
  const document = SwaggerModule.createDocument(app, swaggerConfig);
  SwaggerModule.setup("docs", app, document);

  const port = Number(process.env.PORT ?? 3000);
  await app.listen(port, "0.0.0.0");

  Logger.log(
    `API ouvindo em http://localhost:${port} · Swagger em /docs`,
    "Bootstrap",
  );
}

void bootstrap();
```

> ✅ **Decisão crítica:** `class-validator`/`class-transformer` foram
> **removidos**. A única validação é via `@Z Body()` + `ZodValidationPipe`
> global. Sem `ValidationPipe` do Nest.

---

## 10 Armadilhas reais (postmortem 2026-08-29)

> Cada armadilha abaixo quebrou o bootstrap pelo menos uma vez. Está aqui
> para o próximo subagent não repetir.

### 1. **`tsc` emitindo `.ts` em vez de `.js` no output**

**Sintoma:** `Error: Cannot find module '.../packages/shared/auth/src/index.ts'`
quando `node dist/apps/monolith/main.js` tenta carregar.

**Causa:** `nest build` usa `tsc` que, com `module: nodenext` + `moduleResolution: nodenext`,
mantém a extensão `.ts` no output ESM quando os imports de origem usam `.ts`.

**Solução:** no source, sempre importar com **`.js`** (não `.ts`):

```ts
// ✅ Correto
import { AppController } from "./app.controller.js";
import { SharedAuthModule } from "@app/shared-auth"; // package.json define ./src/index.ts

// ❌ Quebra
import { AppController } from "./app.controller";
import { SharedAuthModule } from "@app/shared-auth/src/index.ts";
```

### 2. **Mix ESM/CJS entre packages do monorepo**

**Sintoma:** erro `does not provide an export named 'X'` em runtime, mesmo com o decorator existindo.

**Causa:** packages do monorepo Nest podem ser compilados como CJS
(`require`) enquanto o app principal fica ESM (`import`). O Node 24 falha em
mixar.

**Solução:** garantir que **todos** os packages + app principal tenham:

- `package.json` com `"type": "module"` em todos
- `tsconfig.json` com `module: nodenext` + `moduleResolution: nodenext` em todos
- Sem nenhum `tsconfig.json` sem `nodenext`

### 3. **Decorators cross-package sem export**

**Sintoma:** `Error: The requested module '...' does not provide an export named 'Public'`.

**Causa:** o controller importa `Public` do package `@app/shared-auth`,
mas o `index.ts` do package tenta reexportar de `./decorators/public.decorator.js`
(com `.js` no source `.ts`) — TS não consegue resolver.

**Solução no source:** sempre reexportar sem `.js` ou `.ts`:

```ts
// packages/shared/auth/src/index.ts
export { Public, IS_PUBLIC_KEY } from "./decorators/public.decorator";
//                                                ^ sem extensão
```

### 4. **Symlinks manuais quebram com `node_modules` linker**

**Sintoma:** `ln -sf ../../dist/packages/shared/auth/src node_modules/@app/auth`
funciona no shell mas `yarn install` remove na próxima instalação.

**Causa:** yarn workspaces nativos precisam de `package.json` próprio com `name: "@app/shared-..."`
em cada package + yarn 4 com `nodeLinker: node-modules` cria os symlinks
automaticamente.

**Solução:** configurar workspaces no `package.json` raiz do monorepo:

```json
{
  "workspaces": ["apps/*", "packages/*"]
}
```

E em cada `packages/<name>/package.json`:

```json
{
  "name": "@app/shared-<name>",
  "main": "./dist/index.js",
  "types": "./dist/index.d.ts",
  "exports": {
    ".": "./dist/index.js"
  }
}
```

> ⚠️ Manual symlinks são apenas para desenvolvimento rápido. **Não commitar.**

### 5. **`rootDir` faltando no `tsconfig.build.json` (TS 6+)**

**Sintoma:** `error TS5011: The common source directory of 'tsconfig.build.json' is './src'. The 'rootDir' setting must be explicitly set...`

**Causa:** TypeScript 6 exige `rootDir` explícito quando há múltiplos includes.

**Solução:** sempre declarar `rootDir` no `tsconfig.build.json`:

```json
{
  "extends": "./tsconfig.json",
  "compilerOptions": {
    "rootDir": "./src",
    "outDir": "./dist"
  },
  "include": ["src/**/*"]
}
```

### 6. **`@nestjs/swagger` exige `@fastify/static` no Fastify**

**Sintoma:** `ERROR [PackageLoader] The "@fastify/static" package is missing. Please, make sure to install it to use SwaggerModule.`

**Causa:** Swagger UI no Fastify precisa de `@fastify/static` para servir
os assets.

**Solução:** adicionar `@fastify/static` como `dependencies` (não devDependency):

```bash
yarn add @fastify/static
```

### 7. **`ValidationPipe` exige `class-validator`**

**Sintoma:** `ERROR [PackageLoader] The "class-validator" package is missing. Please, make sure to install it to use ValidationPipe.`

**Causa:** `new ValidationPipe({ ... })` do `@nestjs/common` usa o schema
do `class-validator`. Removido do stack.

**Solução:** **nunca** usar `ValidationPipe` do Nest. Apenas `ZodValidationPipe`:

```ts
app.useGlobalPipes(new ZodValidationPipe());
```

### 8. **`entryFile` no `nest-cli.json` aceita só o nome (sem extensão)**

**Sintoma:** `nest start` não acha o arquivo.

**Solução:**

```json
{
  "projects": {
    "monolith": {
      "entryFile": "main",        // sem .ts nem .js
      "sourceRoot": "apps/monolith/src"
    }
  }
}
```

### 9. **Output path `node dist/main.js` (sem `src/`)**

**Sintoma:** `Cannot find module '/.../dist/main.js'` quando o build foi
gerado em `dist/src/main.js`.

**Causa:** TS coloca o output mantendo a estrutura do source. Com
`sourceRoot: "src"` e `rootDir: "./src"`, o output fica `dist/main.js`.
Sem `rootDir`, fica `dist/src/main.js`.

**Solução:** sempre usar `rootDir: "./src"` em `tsconfig.build.json` e
`"start:prod": "node dist/main"` (sem `/src`).

### 10. **`reactCompiler: true` no Next trava o build in the point-of-sale app**

**Sintoma:** o Next compila mas gera warning sobre o React Compiler.

**Solução:** não habilitar `reactCompiler` na MVP — esperar o React Compiler
estabilizar. For the point-of-sale app, deixar **off**.

### 11. **drizzle-kit 0.31 + `uniqueIndex().on().where()` com `sql` template**

**Sintoma:** `SyntaxError: "undefined" is not valid JSON` em
`node_modules/drizzle-orm/src/pg-core/indexes.ts:122` ao rodar
`drizzle-kit generate`.

**Causa:** drizzle-kit 0.31.x tem bug ao processar `uniqueIndex().on().where(sql\`...\`)`
— o `.where()` com template tag em `uniqueIndex` retorna `undefined` no map
interno de colunas.

**Solução:** não usar `.where()` em `uniqueIndex`. Fazer queries com
`WHERE` no repository (runtime), ou usar `index()` simples + filtro manual
no repository:

```ts
// ❌ Quebra com drizzle-kit 0.31
export const iamAccountsEmailActiveIdx = uniqueIndex("idx_accounts_email_active")
  .on(iamAccounts.email)
  .where(sql`deleted_at IS NULL`);

// ✅ Funciona — filtro no repository
export const iamAccountsEmailActiveIdx = uniqueIndex("idx_accounts_email_active")
  .on(iamAccounts.email);
```

### 12. **`drizzle.config.ts` — `schema` é relativo à workspace root, não ao .tsconfig**

**Sintoma:** `Error: No schema files found for path config ['./iam.schema.ts']`
ao rodar `drizzle-kit generate` via task NX.

**Causa:** mesmo o config estando em `packages/iam/drizzle.config.ts`, drizzle-kit
resolve `schema: "./iam.schema.ts"` a partir da **raiz do workspace**
(`/`), não do diretório do config. Resulta em `/iam.schema.ts` (inexistente).

**Solução:** usar caminho completo a partir da workspace root:

```ts
// drizzle.config.ts em packages/iam/
export default defineConfig({
  schema: "./packages/iam/iam.schema.ts",   // relativo à workspace root
  out: "./packages/iam/migrations",
  dialect: "postgresql",
  // ...
});
```

### 13. **TS6059 rootDir + imports cross-package em packages NX com `rootDir: "."`**

**Sintoma:** `error TS6059: Cannot write to '/.../shared/auth/...'
because the rootDir 'packages/iam' does not contain 'shared/auth'`.

**Causa:** quando um package NX tem `rootDir: "."` no `tsconfig.lib.json`,
**qualquer** import de outro package (ex: `shared/auth`) viola a restrição
`rootDir` — o output do build ficaria fora do `outDir` do package.

**Solução de arquitetura:** cada package NX que precisa de utilities de
autenticação (password hasher, cookies, decorators públicos) deve ter
**cópias locais** dessas utilities, mesmo que o código seja idêntico ao
`shared/auth`. Exemplo em `packages/iam/authentication/domain/`:

```
authentication/domain/
├── password-hasher.ts    # Argon2PasswordHasher (cópia local)
├── auth-cookies.ts       # setAuthCookies/clearAuthCookies (cópia local)
└── public.decorator.ts  # @Public() (cópia local)
```

> Isso vale para qualquer import de `shared/*` dentro de um package com
> `rootDir: "."`. Nunca importar utilities cross-package diretamente.

### 14. **Flat layout — import paths com profundidade errada (`../../` vs `../`)**

**Sintoma:** `error TS2307: Cannot find module '../../iam.schema'`
mesmo o arquivo existindo em `packages/iam/iam.schema.ts`.

**Causa:** em layout flat (sem `src/`), `packages/iam/account/account.repository.ts`
faz `../../iam.schema`. De `account/`, `../../` sobe para `packages/`
(não `packages/iam/`). Resulta em `packages/iam.schema` (inexistente).

**Regra de profundidade (flat layout):**

| De | Para | Path |
|---|---|---|
| `packages/iam/account/` | `packages/iam/iam.schema.ts` | `../iam.schema` |
| `packages/iam/shared/domain/` | `packages/iam/iam.schema.ts` | `../../iam.schema` |
| `packages/iam/account/domain/` | `packages/iam/iam.schema.ts` | `../../iam.schema` |

**Verificação com `--traceResolution`:**

```bash
npx tsc --noEmit -p packages/iam/tsconfig.lib.json --traceResolution 2>&1 | grep "iam.schema"
```

Se aparecer `packages/iam.schema` (sem o segmento `iam/` intermediário),
o import está com um nível a mais de `../`.

### 11. **`ON CONFLICT` em índice único PARCIAL** (postmortem 2026-09-28)

**Sintoma:** HTTP 500 com
`there is no unique or exclusion constraint matching the ON CONFLICT specification`
em endpoints de upsert (ex.: `POST /api/v1/catalog/products/composite`).

**Causa:** índices únicos **parciais** (soft-delete) exigem que o predicado
`WHERE` seja repetido no `ON CONFLICT`. O Postgres só faz inferência se as
colunas do `target` casarem com um índice *não* parcial.

```ts
// catalog.schema.ts — índice PARCIAL (soft-delete)
uniqueIndex("idx_inventory_balances_tenant_variant_store")
  .on(t.tenantId, t.variantId, t.storeId)
  .where(sql`deleted_at IS NULL`);
```

**Solução — `onConflictDoUpdate` usa `targetWhere`:**

```ts
.onConflictDoUpdate({
  target: [tb.tenantId, tb.variantId, tb.storeId],
  targetWhere: sql`deleted_at IS NULL`,   // ← obrigatório
  set: { ... },
})
```

**Solução — `onConflictDoNothing` usa `where` (NÃO `targetWhere`):**

```ts
.onConflictDoNothing({
  target: [tb.tenantId, tb.code],
  where: sql`deleted_at IS NULL`,         // ← atenção: `where`, não `targetWhere`})
```

> ⚠️ **A propriedade difere entre os dois métodos** — `targetWhere` é exclusivo
> do `onConflictDoUpdate`. Passar `targetWhere` no `onConflictDoNothing` é
> **silenciosamente ignorado** e o bug persiste.

**Como auditar (o banco é a fonte da verdade, não o schema):**

```bash
# lista todos os índices únicos PARCIAIS
psql "$DATABASE_URL" -c "SELECT tablename, indexname FROM pg_indexes
  WHERE schemaname='public' AND indexdef ILIKE '%UNIQUE%' AND indexdef ILIKE '%WHERE%';"
```

Depois, para cada tabela listada, conferir se o código faz `insert().onConflict*`
e se declarou o predicado. No projeto isso equates 24 índices parciais
(`catalog`, `orders`, `billing`, `finance`, `platform`) — os `onConflict` de
`iam` NÃO são afetados (índices não-condicionais).

> 🔍 **Por que os testes não pegaram:** suítes de repositório usam fixtures com
> tabelas já criadas por migration, mas o `ON CONFLICT` só é avaliado pelo
> Postgres em tempo de execução do statement. Sem um teste que **realmente
> insira** em tabela com índice parcial, o caminho passa. Só o E2E/integração
> real expõe — foi o que encontrou os 2 casos (`product.repository.ts` e
> `ledger.repository.ts`).

---

## Comandos úteis (verificação)

```bash
# Build limpo
rm -rf dist && yarn build

# Verificar que main.js existe no local certo
ls dist/main.js 2>&1

# Subir e validar
PORT=4000 node dist/main.js &
sleep 3
curl -s http://localhost:3001/health
curl -s http://localhost:3001/
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:3001/docs

# Matar
pkill -f 'dist/main.js'
```

---

## Anti-patterns (PR blocker)

❌ `new ValidationPipe(...)` — usar só `ZodValidationPipe`
❌ `import { AppController } from "./app.controller"` (sem `.js` em ESM)
❌ `class-validator` ou `class-transformer` em `package.json`
❌ `nest-cli.json` sem `monorepo: true` quando há múltiplos packages
❌ `rootDir` faltando em `tsconfig.build.json` (TS 6+ quebra)
❌ Decorators do shared package sem export correto no `index.ts`
❌ Symlinks manuais em `node_modules/@app/*` sem workspaces no `package.json`
❌ Misturar ESM (app) e CJS (package) no monorepo
❌ `uniqueIndex().on().where(sql\`...\`) ` — drizzle-kit 0.31 quebra
❌ `schema: "./iam.schema.ts"` no drizzle.config.ts — usar path completo da workspace root
❌ Importar `shared/auth` ou `shared/*` dentro de package NX com `rootDir: "."` — criar cópia local
❌ `../../iam.schema` de `packages/iam/account/` — sobe demais; usar `../iam.schema`

---

## Referências

- [references/when-to-monorepo.md](references/when-to-monorepo.md) — Quando extrair bounded contexts para packages
- [references/fastify-bootstrap.md](references/fastify-bootstrap.md) — Detalhes do `main.ts` Fastify
- [references/zod-only-validation.md](references/zod-only-validation.md) — Como usar `nestjs-zod` + `@Z` nos controllers

## Skills vizinhas (mesmo monorepo)

| Skill | Quando usar |
|---|---|
| [`nestjs-modular-monolith`](../nestjs-modular-monolith/SKILL.md) | **Design** DDD, bounded contexts, Clean Architecture, CQRS, state isolation. Esta skill cuida do **build/runtime**. |
| [`nestjs-swagger-complete`](../nestjs-swagger-complete/SKILL.md) | Garantir 100% de cobertura Swagger/OpenAPI em controllers e DTOs. Use `audit-dtos.sh` antes de gerar o OpenAPI YAML. |
| [`nestjs-create-tests`](../nestjs-create-tests/SKILL.md) | Padrões de testes (unit, integração, e2e) com banco real (Postgres), factories com `@faker-js/faker`, helpers em 3 camadas. |
| [`bff-nextjs`](../bff-nextjs/SKILL.md) | Quando o BFF vive no Next.js (apps/pos) consumindo este backend. |

## Scripts auxiliares (copiados para `backend/scripts/`)

| Script | Uso |
|---|---|
| `validate-isolation.sh` | Valida isolamento de estado entre módulos (rodar antes de PR). |
| `audit-dtos.sh` | Audita completude dos DTOs para Swagger (description, example, format). |