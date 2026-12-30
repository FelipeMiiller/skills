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

# Providers + Root Layout

## Root layout (Server Component)

```tsx
// src/app/layout.tsx
import type { Metadata, Viewport } from "next";
import "./globals.css";
import { Providers } from "@/components/providers";

export const metadata: Metadata = {
  title: "App Name",
  description: "...",
};

export const viewport: Viewport = {
  themeColor: "#7c3aed",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
```

## Providers globais (Client Component)

```tsx
// src/components/providers/index.tsx
"use client";
import * as React from "react";
import ProviderQuery from "@/infra/reactQuery/provider";
import { GlobalDialog } from "./global-dialog";
import { Toaster } from "@/components/ui/toaster";

export function Providers({ children }: { children: React.ReactNode }) {
  return (
    <ProviderQuery>
      {children}
      <GlobalDialog />
      <Toaster />
    </ProviderQuery>
  );
}
```

## Ordem dos providers

1. `ProviderQuery` (TanStack Query) — sempre o mais externo (cache compartilhado)
2. `GlobalDialog` (Zustand + Base UI/Dialog) — pode ser envolvido por Suspense
3. `Toaster` (sonner) — depende do estado de toasts
4. `children`

## Anti-patterns

❌ `Providers` no meio da árvore (não no root) — perde cache global
❌ Cada layout criando `QueryClient` novo — quebra cache compartilhado
❌ `'use client'` em `app/layout.tsx` — deve ser Server Component