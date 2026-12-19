# Quando extrair para monorepo (apps/ + packages/)

> Decisão arquitetural para o backend NestJS of the project Regional de
> Comércio. Hoje (2026-08-29) o backend é **single-package**. Esta referência
> documenta quando migrar para monorepo multi-package.

## Estado atual

```text
backend/
├── src/
│   ├── main.ts
│   ├── app.module.ts
│   ├── app.controller.ts
│   └── <bounded-context>/
│       └── <feature>.module.ts
└── dist/
```

Tudo num único `package.json`, single `nest build`, sem workspaces.

## Quando migrar para monorepo

Migre quando **pelo menos 2** destes critérios forem verdade:

| # | Critério |
|---|---|
| 1 | Mais de 3 bounded contexts com ciclos de release independentes (ex.: Identity muda muito, Catalog quase nunca) |
| 2 | Equipes diferentes trabalhando em bounded contexts diferentes |
| 3 | Necessidade de publicar um bounded context como pacote interno para outros apps/serviços |
| 4 | Tempo de build > 30s no CI (precisa cachear builds por package) |
| 5 | Mais de 5 packages compartilhados (`shared/auth`, `shared/persistence`, `shared/queue`, ...) que múltiplos bounded contexts importam |

**Hoje (MVP, ≤ 3 bounded contexts):** NÃO migrar. Single-package é mais
simples e o custo de migração não compensa.

## Layout alvo (quando migrar)

```text
backend/
├── apps/
│   └── monolith/                  # entry point único
│       └── src/
│           ├── main.ts
│           └── app.module.ts
├── packages/
│   ├── identity/                  # bounded context (Clean Architecture)
│   │   ├── application/
│   │   ├── domain/
│   │   ├── infrastructure/
│   │   └── presentation/
│   ├── organization/
│   ├── catalog/
│   ├── commerce/
│   └── shared/                    # cross-cutting
│       ├── auth/                  # JWT strategy, guards, decorators
│       ├── persistence/            # Drizzle, tenant_id helper
│       ├── queue/                  # BullMQ
│       ├── logger/                 # Pino
│       ├── outbox/                 # Transactional Outbox (project outbox ADR)
│       └── identity-core/          # ULID, validadores
├── nest-cli.json                   # monorepo: true
├── tsconfig.build.json             # rootDir: "./apps/monolith/src"
├── package.json                    # workspaces: ["apps/*", "packages/*"]
└── .yarnrc.yml                     # nodeLinker: node-modules
```

## Configuração necessária no monorepo

1. **Workspaces no `package.json` raiz:**

```json
{
  "workspaces": ["apps/*", "packages/*"]
}
```

2. **Cada package com `package.json` próprio + `exports`:**

```json
// packages/shared/auth/package.json
{
  "name": "@app/shared-auth",
  "version": "0.0.1",
  "private": true,
  "main": "./dist/index.js",
  "types": "./dist/index.d.ts",
  "exports": {
    ".": "./dist/index.js"
  },
  "scripts": {
    "build": "tsc -p tsconfig.build.json"
  }
}
```

3. **`tsconfig.json` base com paths:**

```json
{
  "compilerOptions": {
    "baseUrl": ".",
    "paths": {
      "@app/shared-auth": ["packages/shared/auth/src/index.ts"],
      "@app/shared-persistence": ["packages/shared/persistence/src/index.ts"]
    }
  }
}
```

> Paths apontam para `src/` em dev (TS resolve), e para `dist/` em runtime
> (Node resolve via `exports` no `package.json`).

4. **`nest-cli.json` com `monorepo: true`:**

```json
{
  "monorepo": true,
  "root": ".",
  "projects": {
    "monolith": {
      "type": "application",
      "root": "apps/monolith",
      "entryFile": "main",
      "sourceRoot": "apps/monolith/src"
    }
  }
}
```

5. **Build cada package antes do app:**

```bash
yarn workspaces foreach -A run build
yarn build  # nest build monolith (encontra dist/ dos packages via exports)
```

## Anti-patterns (NÃO migrar prematuramente)

❌ Criar `packages/` com 1 bounded context só
❌ Criar `shared/` com 1 helper só (fica dentro de `src/shared/` do single-package)
❌ Usar Nx/Lerna/Turborepo sem ter ciclos de release independentes
❌ Publicar packages no npm privado interno antes de ter 3+ packages

## Quando NÃO migrar (permanecer single-package)

- ≤ 3 bounded contexts
- Equipe pequena (1-3 devs full-stack)
- Mesma cadência de release para todos os módulos
- Build time < 30s
- Sem dependência cross-team

## Critério de saída do single-package

Saia quando:

1. Build time > 30s (medir com `time yarn build`)
2. Equipe crescer > 5 devs full-stack
3. Bounded contexts começarem a ter cadências diferentes (ex.: Identity precisa de release diário, Catalog mensal)

Aí migrar para o layout acima seguindo os passos da seção anterior.