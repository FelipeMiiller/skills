# URL Query State — nuqs

> [`nuqs`](https://github.com/47ng/nuqs) é a forma **tipada** de
> gerenciar estado em URL search params. Substitui `useSearchParams`
> + `URLSearchParams` manual por hooks tipados com parser/serializer
> automático.

## Por que nuqs (e não useSearchParams cru)?

| Aspecto | `useSearchParams` cru | `nuqs` |
|---|---|---|
| Tipo | sempre `string \| null` | inferido do parser |
| Parse num/date/json | manual | `parseAsInteger`, `parseAsTimestamp`, etc. |
| Serialize | manual | automático via parser |
| Default value | `null` em falta | `.withDefault(...)` |
| Sincronia URL ↔ state | manual (useEffect) | automática |
| Back/Forward do browser | manual (push/replace) | `history: 'push'` |
| Server-side (RSC) | N/A | `createSearchParamsCache` |
| URL canônica p/ SEO | manual | `createSerializer` |

## Setup (Next.js App Router)

```bash
yarn add nuqs
```

```tsx
// src/app/layout.tsx
import { NuqsAdapter } from 'nuqs/adapters/next/app';

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>
        <NuqsAdapter>{children}</NuqsAdapter>
      </body>
    </html>
  );
}
```

`NuqsAdapter` envolve o app inteiro uma vez. Sem ele, todos os hooks
`useQueryState` lançam erro.

## Hooks principais

### `useQueryState<T>(key, parser?)`

```tsx
'use client';
import { useQueryState, parseAsInteger, parseAsString } from 'nuqs';

// 1. String simples
const [name, setName] = useQueryState('name');

// 2. Com parser tipado
const [page, setPage] = useQueryState('page', parseAsInteger.withDefault(1));

// 3. Boolean
const [dark, setDark] = useQueryState('dark', parseAsBoolean.withDefault(false));

// 4. JSON
type Point = { lat: number; lng: number };
const [point, setPoint] = useQueryState('point', parseAsJson<Point>());
```

Retorno: `[value, setValue]` onde `setValue` é **assíncrono**
(retorna `Promise<URLSearchParams>`).

### `useQueryStates({...})` — batching

Para múltiplas chaves relacionadas, agrupe para evitar 3 pushes de
history em sequência rápida:

```tsx
const [{ from, to, page }, setFilters] = useQueryStates({
  from: parseAsString,
  to: parseAsString,
  page: parseAsInteger.withDefault(1),
});

setFilters({ from: '2024-01-01', page: 2 });
// → 1 push só na history
```

## Parsers disponíveis

| Parser | Tipo |
|---|---|
| (sem parser) | `string \| null` |
| `parseAsString` | `string \| null` |
| `parseAsInteger` | `number \| null` |
| `parseAsFloat` | `number \| null` |
| `parseAsBoolean` | `boolean \| null` |
| `parseAsTimestamp` | `Date \| null` (epoch ms) |
| `parseAsArrayOf(parser)` | `T[] \| null` |
| `parseAsJson<T>()` | `T \| null` |
| `parseAsStringEnum(['a','b'])` | enum union |

Custom parser:

```tsx
import { createParser } from 'nuqs';

const parseAsCnpj = createParser({
  parse: (v) => (/^\d{14}$/.test(v ?? '') ? v : null),
  serialize: (v) => v ?? '',
});
```

## Opções

| Opção | Default | Quando usar |
|---|---|---|
| `history: 'push'` | `'replace'` | Quer que Back/Forward navegue entre estados (filtros, paginação) |
| `shallow: false` | `false` | Em Next.js: notifica o server (RSC re-executa); use `true` p/ filtragem client-only |
| `throttleMs` | 50 | Inputs de texto (debounce). Safari precisa ~340ms |
| `clearOnDefault: true` | `true` | URL não fica poluída com `?page=1` quando no default |
| `startTransition` | (none) | Wrap em `useTransition()` p/ loading states no React 19 |

## Server-side (RSC)

Para ler os search params em Server Components sem precisar serializar
manualmente:

```typescript
// src/lib/searchParams.ts
import { createSearchParamsCache, parseAsInteger, parseAsString } from 'nuqs/server';

export const searchParamsCache = createSearchParamsCache({
  q: parseAsString.withDefault(''),
  page: parseAsInteger.withDefault(1),
});
```

```tsx
// src/app/(dashboard)/operacao/clientes/page.tsx
import { searchParamsCache } from '@/lib/searchParams';

type Props = { searchParams: Promise<Record<string, string | string[] | undefined>> };

export default async function Page({ searchParams }: Props) {
  await searchParamsCache.parse(searchParams);  // ⚠️ await obrigatório
  const { q, page } = searchParamsCache.all();
  const list = await clientesService.list({ q, page });
  return <ClientesPanel initialList={list} />;
}
```

Use também `createSerializer` para gerar `<Link href={...}>` com
URL canônica:

```tsx
import { createSerializer } from 'nuqs';

const serialize = createSerializer(searchParamsCache);

<Link href={serialize({ page: 2, q: 'foo' })}>Próxima</Link>
// → /operacao/clientes?q=foo&page=2
```

## Loading states (React 19)

```tsx
'use client';
import { useQueryState, parseAsString } from 'nuqs';
import { useTransition } from 'react';

const [q, setQ] = useQueryState('q', parseAsString.withDefault(''));
const [isPending, startTransition] = useTransition();

const onChange = (value: string) => {
  startTransition(() => {
    setQ(value);
  });
};
```

## Testes

```tsx
import { withNuqsTestingAdapter } from 'nuqs/adapters/testing';

it('updates q when typing', () => {
  const { rerender } = render(
    <MyComponent />,
    {
      wrapper: withNuqsTestingAdapter({ searchParams: '?q=initial' }),
    },
  );

  rerender(<MyComponent />);
  // ...assert
});
```

## SEO — canonical URL

URL com filtros locais **não devem** ser indexadas. Use canonical:

```tsx
// src/app/(dashboard)/operacao/clientes/page.tsx
import type { Metadata } from 'next';

export const metadata: Metadata = {
  alternates: {
    canonical: '/operacao/clientes',  // ignora ?q=...&page=...&sort=...
  },
};
```

## Anti-patterns (PR blocker)

- ❌ Usar `useSearchParams` cru + `URLSearchParams` manual onde nuqs cabe.
- ❌ Esquecer `<NuqsAdapter>` no root layout → hooks explodem em runtime.
- ❌ Esquecer `await` em `searchParamsCache.parse(searchParams)` no RSC.
- ❌ Hardcodar `history: 'push'` em inputs de texto (spam de pushes). Use
 throttleMs + 'replace'.
- ❌ Indexar URLs com filtros (`?page=2&sort=asc`) sem canonical.
- ❌ Misturar nuqs (URL state) com Zustand (client state) sem critério
 claro. nuqs = compartilhável/bookmarkable; Zustand = efêmero local.

## Quando usar nuqs vs Zustand (Context = exceção)

| Caso | Solução |
|---|---|
| Filtros, paginação, ordenação (compartilhável, bookmarkable) | **nuqs** |
| Modal aberto/fechado (não precisa URL) | Zustand ou `useState` local |
| Sessão do usuário, preferências persistentes | TanStack Query + localStorage |
| Tema dark/light (quer persistir) | localStorage / cookie |
| Multi-step form state (não URL) | Zustand (Context só interno de compound component) |

## Debug

```tsx
// Adicione UMA vez no app (dev only):
import 'nuqs/debug';

// No DevTools console:
localStorage.debug = 'nuqs';
// → logs prefixados com [nuqs <subsystem>]
```

## Cross-references

- SKILL.md → "State Management" (URL state via nuqs)
- `references/state-management.md` → seção URL Query State
- `references/forms.md` → filtros de formulário persistem via nuqs
- `references/testing.md` → withNuqsTestingAdapter