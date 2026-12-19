> **Precedence — read first:** the canonical tree in `SKILL.md` wins on any
> conflict with this preserved reference. Map old paths: `app/{route}/components`
> and `app/<route>/_components` -> `layouts/<route>/components/` (canonical);
> `src/services/<domain>` -> `communication/<module>/`; `src/infra/fetch` ->
> `services/fetch/`; `src/infra/reactQuery` and `@/infra/reactQuery/provider` ->
> `services/query-client.ts` + `components/providers/`; a single
> `config/back.routes.ts` -> `config/routes/<backend>.routes.ts` +
> `config/backends.ts`; the front registry covers ALL UI routes including
> public ones (no `href` literals); promotion goes to `components/shared/`
> (domain-free) or `components/domain/<domain>/` (domain component);
> queryKeys in `lib/constants` -> the hook file's `xxxKeys` factory;
> components importing services is forbidden — components consume hooks only.

# Monorepo — configuração Next.js

Quando o Next.js vive dentro de um monorepo (yarn workspaces), alguns
detalhes precisam ser configurados explicitamente.

## `package.json`

```json
{
  "packageManager": "yarn@4.x.y",
  "engines": { "node": ">=22" }
}
```

## `.yarnrc.yml`

```yaml
nodeLinker: node-modules
enableTelemetry: false
```

> Use `node-modules` em vez de `PnP` — Next.js + Turbopack ainda tem
> incompatibilidades pontuais com PnP no Next 16.

## `next.config.ts`

```ts
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  typedRoutes: true,
  transpilePackages: [], // adicionar pacotes locais que precisam ser transpilados
  experimental: {
    turbopack: {
      root: process.cwd(),
    },
  },
};

export default nextConfig;
```

- `turbopack.root: process.cwd()` resolve o aviso *"Next.js ignored
  package-lock.json above workspace root"*.
- `typedRoutes: true` (estável no Next 16, não precisa de
  `experimental.typedRoutes`).
- `transpilePackages: [...]` para pacotes locais que precisam ser
  transpilados pelo Next (ex.: `packages/ui`).

## `tsconfig.json` — paths

```json
{
  "compilerOptions": {
    "baseUrl": ".",
    "paths": {
      "@/*": ["src/*"]
    }
  }
}
```

## Portas por app

Para rodar vários apps sem conflito, uma porta distinta por app (exemplo):

| App | Porta |
|---|---|
| app-a | 3001 |
| app-b | 3002 |
| app-c | 3003 |
| app-d | 3004 |

```json
{
  "scripts": {
    "dev": "next dev -p 3001",
    "start": "next start -p 3001"
  }
}
```

## `eslint.config.mjs` (flat config)

```js
import { FlatCompat } from "@eslint/eslintrc";

const compat = new FlatCompat({ baseDirectory: import.meta.dirname });

export default [
  ...compat.config({ extends: ["next/core-web-vitals", "next/typescript"] }),
];
```