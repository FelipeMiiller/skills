# State Management

## Decision Matrix

| State type | Solution | When |
|---|---|---|
| Server data (API calls) | TanStack Query v5 | Fetching, caching, sync with server |
| Shared UI / client state | **Zustand** | Multiple components/routes need same client state |
| Navigation / filters | URL query params (`nuqs`) | Shareable, bookmarkable, browser history |
| Local component state | `useState` | Single component, ephemeral |
| Compound-component local state | React Context (**exception**) | Subcomponents of one compound component only |

## TanStack Query — Global Config

```typescript
// src/services/query-client.ts (placement: frontend-architecture)
export function getQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 1000 * 60 * 5,     // 5 min — data stays fresh
        gcTime: 1000 * 60 * 60,        // 1h  — garbage collection
        refetchOnWindowFocus: false,
        refetchOnMount: false,
        refetchOnReconnect: false,
        retry: 1,
      },
    },
  });
}
```

Wrap root layout with `<QueryClientProvider client={queryClient}>`.

## Zustand — Shared Client State (default)

Zustand owns client state shared across components/routes: UI preferences,
shell/dialog state, multi-step flow state that is not in the URL. It never
holds server data (that is the React Query cache) and never duplicates URL
state. Stores live in `stores/` (placement: `frontend-architecture`), one
store per concern — no single mega-store.

```typescript
// stores/use-shell-store.ts
import { create } from 'zustand';

type ShellState = {
  sidebarOpen: boolean;
  toggleSidebar: () => void;
};

export const useShellStore = create<ShellState>()((set) => ({
  sidebarOpen: true,
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
}));
```

- **Selectors, always:** subscribe to the smallest slice —
  `useShellStore((state) => state.sidebarOpen)` — never the whole store,
  or every store change rerenders every consumer. For object/array
  selectors use the shallow comparison the installed zustand version
  provides (verify version first); actions selected individually are
  stable and need no memo.
- **Actions live in the store**, next to the state they change; components
  call actions, they do not `setState` from outside or mutate state.
- **Persist only what must survive reload** (theme, sidebar, preferences)
  via the persist middleware with an explicit `partialize` allowlist and
  a versioned key; never persist tokens, server data, or dialog/flow
  state. Rehydration is async — render a neutral default until hydrated
  instead of flashing persisted values during SSR/hydration.
- **When not to use Zustand:** server data (React Query), shareable
  navigation/filters (URL/`nuqs`), single-component state (`useState`),
  form state (the form library + Zod), and compound-component internals
  (Context, below). Reaching for a store to avoid prop passing one level
  is overkill — colocate state first.

## React Context — legacy / compound-component exception

Context is **not** the shared-UI-state tier anymore; Zustand is. Context
remains correct in exactly one shape: the internal state of a compound
component, shared only by its own subcomponents
(`comp-compound-components` / `comp-context-interface` rules), and for
dependency injection of stable, rarely-changing values. Legacy Context
providers for app-wide UI state migrate to a Zustand store when touched;
do not create new ones.

```typescript
const TabsContext = createContext<TabsContextValue | undefined>(undefined);

export function useTabsContext() {
  const ctx = use(TabsContext); // React 19; useContext on older versions
  if (!ctx) throw new Error('useTabsContext must be used within <Tabs>');
  return ctx;
}
```

## URL State — Navigation

Use **`nuqs`** (`useQueryState` / `useQueryStates`) para filtros e
navigation state tipados. Substitui `useSearchParams` + `URLSearchParams`
manual por hooks com parser/serializer automático.

```typescript
'use client';
import { useQueryState, parseAsInteger, parseAsString } from 'nuqs';

const [cnpjBasico, setCnpjBasico] = useQueryState('cnpjbasico', parseAsString);
const [page, setPage] = useQueryState('page', parseAsInteger.withDefault(1));
```

**Server-side** (RSC) usa `createSearchParamsCache` + `await cache.parse(searchParams)`.

Detalhes completos em [`nuqs.md`](nuqs.md). Benefícios: tipado,
shareable, bookmarkable, browser history, SSR-compatible.

> Não use `useSearchParams` cru para filtros. Use `nuqs` para ter tipos.
>
> + parse automático + sincronia URL ↔ state.

## Cache Invalidation & Prefetch

```typescript
const queryClient = useQueryClient();

// Invalidate by factory prefix — every list/detail variant refreshes
await queryClient.invalidateQueries({ queryKey: entitiesKeys.all });

// Prefetch on hover for instant navigation (same factory key as the hook)
queryClient.prefetchQuery({
  queryKey: entitiesKeys.detail(identifier),
  queryFn: () => getEntity(identifier),
  staleTime: 1000 * 60 * 60,
});
```
