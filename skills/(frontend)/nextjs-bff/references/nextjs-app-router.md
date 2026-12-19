# Next.js App Router — Special Files

> Este arquivo descreve os **arquivos especiais** do App Router e suas
> convenções. A árvore canônica completa do `src/` está em
> [`project-structure.md`](project-structure.md) — os dois arquivos são
> sincronizados. Qualquer mudança de estrutura aqui deve refletir lá e
> vice-versa.

## File Hierarchy

```
app/
├── layout.tsx          # Root layout — persists across pages
├── page.tsx            # Home page
├── loading.tsx         # Loading UI for this segment
├── error.tsx           # Error UI for this segment
├── not-found.tsx       # 404 UI for this segment
├── global-error.tsx    # Root error boundary (includes html/body)
├── route.ts            # API route at root (rare)
│
├── (group)/            # Route group (parens hide from URL)
│   ├── layout.tsx      # Shared layout for the group
│   ├── page.tsx
│   ├── loading.tsx
│   ├── error.tsx
│   └── not-found.tsx
│
├── {feature}/          # Feature segment
│   ├── page.tsx        # Feature page
│   ├── loading.tsx     # Loading for feature
│   ├── error.tsx       # Error for feature
│   └── not-found.tsx
│
└── api/                # BFF API routes (server-only)
    └── {feature}/
        └── route.ts
```

**Route groups** (`(group)/`) são convenções do App Router que organizam
rotas por contexto (ex.: `(public)`, `(auth)`, `(authenticated)`,
`(marketing)`) sem afetar a URL. O projeto decide os nomes.

**Regra**: cada segmento do App Router que tiver `page.tsx` deve ter
`loading.tsx`, `error.tsx` e `not-found.tsx` como siblings. Segmentos
sem `page.tsx` (ex.: `global-error.tsx`) seguem as convenções específicas
do Next.js. Detalhes de implementação em cada arquivo abaixo.

## layout.tsx — Root Layout

```tsx
import type { Metadata } from 'next';
import './globals.css';
import { QueryProvider } from '@/components/providers/query-provider';
import { GlobalDialog } from '@/components/providers/global-dialog';

export const metadata: Metadata = {
  title: {
    default: 'App',
    template: '%s | App',
  },
  description: 'Application description',
  openGraph: {
    type: 'website',
    locale: 'pt_BR',
    url: 'https://example.com',
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="pt-BR">
      <body>
        <QueryProvider>
          {children}
          <GlobalDialog />
        </QueryProvider>
      </body>
    </html>
  );
}
```

## layout.tsx — Nested Layout

```tsx
export default function FeatureLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: { featureId: string };
}) {
  return (
    <div className="container mx-auto py-8">
      <FeatureSidebar featureId={params.featureId} />
      <main>{children}</main>
    </div>
  );
}
```

## page.tsx — Server Component (default)

```tsx
// ✅ Server Component — can fetch data directly
export default async function CompaniesPage({
  searchParams,
}: {
  searchParams: Promise<{ identifier?: string }>;
}) {
  const { identifier } = await searchParams;
  const {resource} = identifier ? await getEntities(identifier) : [];

  return <EntityList initialData={{resource}} />;
}
```

## loading.tsx — Loading State

```tsx
// Shows while page is streaming / loading data
export default function Loading() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-8 w-64" />
      <div className="grid gap-4 md:grid-cols-3">
        {Array.from({ length: 6 }).map((_, i) => (
          <Skeleton key={i} className="h-48 w-full" />
        ))}
      </div>
    </div>
  );
}
```

## error.tsx — Error Boundary

```tsx
'use client';  // Must be client component

import { useEffect } from 'react';

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    // Log to error tracking (Sentry, etc.)
    console.error('Page error:', error);
  }, [error]);

  return (
    <div className="flex flex-col items-center justify-center py-16">
      <h2 className="text-2xl font-bold text-destructive">Algo deu errado</h2>
      <p className="text-muted-foreground mt-2">
        {error.digest && <span className="text-xs">[Erro: {error.digest}]</span>}
      </p>
      <Button onClick={reset} className="mt-4">
        Tentar novamente
      </Button>
    </div>
  );
}
```

## not-found.tsx — 404 Page

```tsx
export default function NotFound() {
  return (
    <div className="flex flex-col items-center justify-center py-24">
      <h1 className="text-6xl font-bold text-muted-foreground">404</h1>
      <h2 className="text-2xl font-semibold mt-4">Página não encontrada</h2>
      <p className="text-muted-foreground mt-2">
        A página que você procura não existe.
      </p>
      <Button asChild className="mt-6">
        <Link href="/">Voltar ao início</Link>
      </Button>
    </div>
  );
}
```

## global-error.tsx — Root Error Boundary

Different from `error.tsx` — wraps the entire root including `<html>` and `<body>`.

```tsx
'use client';

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <html lang="pt-BR">
      <body>
        <div className="flex h-screen flex-col items-center justify-center gap-4">
          <h1 className="text-4xl font-bold">Erro crítico</h1>
          <Button onClick={reset}>Recarregar</Button>
        </div>
      </body>
    </html>
  );
}
```

## Metadata API

```tsx
import type { Metadata } from 'next';

// Static metadata
export const metadata: Metadata = {
  title: 'Lista de Empresas',
  description: 'Busque empresas por Identifier',
};

// Dynamic metadata from params
export async function generateMetadata({
  params,
}: {
  params: Promise<{ id: string }>;
}): Promise<Metadata> {
  const { id } = await params;
  const entity = await getEntity(id);

  return {
    title: entity.name,
    description: `Detalhes da empresa ${entity.name}`,
    openGraph: {
      title: entity.name,
      images: [entity.logoUrl],
    },
  };
}
```

## Route Params (async)

```tsx
// Next.js 15+ — params are Promises
export default async function EntityPage({
  params,
}: {
  params: Promise<{ identifier: string }>;
}) {
  const { identifier } = await params;
  const entity = await getEntity(identifier);
  return <EntityDetail entity={entity} />;
}
```

## Parallel Routes

```tsx
// @analytics/page.tsx and @marketing/page.tsx
// Rendered in parallel slots alongside the parent

export default function DashboardLayout({
  children,
  analytics,
  marketing,
}: {
  children: React.ReactNode;
  analytics: React.ReactNode;
  marketing: React.ReactNode;
}) {
  return (
    <div className="grid grid-cols-3">
      <div className="col-span-2">{children}</div>
      <aside>
        <div>{analytics}</div>
        <div>{marketing}</div>
      </aside>
    </div>
  );
}
```

## Intercepting Routes

```tsx
// For modal-style UX (photo gallery, etc.)
// app/photos/page.tsx — list view
// app/@modal/(.)photos/[id]/page.tsx — intercepts, shows modal

export default function InterceptedPhotoPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  // Shows as modal overlay on /photos page
  // Falls back to dedicated page when directly accessed
}
```

## Anti-Patterns

```tsx
// ❌ Client component where server would work
'use client';
export default function Page() {  // Can't use async/await directly
  return <div>Hello</div>;
}

// ✅ Server component — no directive needed for server data fetching
export default async function Page() {
  const data = await fetchData();  // Works!
  return <div>{data}</div>;
}

// ❌ Fetching in client without TanStack Query
'use client';
export default function Page() {
  const [data, setData] = useState();
  useEffect(() => { fetch('/api').then(r => r.json()).then(setData); }, []);
  return <div>{data}</div>;  // Manual fetch = no caching
}

// ✅ Use TanStack Query or Server Component
```

## Rules

- Server Components by default — add `'use client'` only when needed
- `layout.tsx` persists — `page.tsx` re-renders
- `error.tsx` catches errors in its segment — wrap higher to catch more
- `loading.tsx` shows during streaming/suspense
- `not-found.tsx` for 404 within the segment
- Metadata in Server Components only — not in Client Components
- Params are async in Next.js 15+ — always `await params`
