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

# Frontend Architecture Guidelines (Generic & Framework-Agnostic)

> **Universal Frontend Architectural Principles** applicable to any modern frontend application (React, Next.js, Vite, Vue, Electron).
> Defines clean component hierarchy, state management tiers, layout shells, and separation of concerns without hardcoding project-specific business logic.

> 🔒 **Golden rule #0:** the routes directory is owned by the router generator.
> Never place non-route files inside it. See §1.0.

> 🔴 **Golden rule #1:** three layers, strictly separated — **HTTP clients** (`services/`),
> **React Query hooks** (`hooks/`), **business rules** (`layouts/<route>/business/`).
> A component never imports a service; it imports a hook. See §1.1.1.

---

## 1. The Golden Rule of Component Hierarchy

> **Keep components as local as possible, and only promote to global when used in multiple orthogonal areas.**

### 1.0 ⚠️ CRITICAL: never put non-route files inside the routes directory

File-based routers (TanStack Router, Next.js App Router, Vue Router, SvelteKit)
**scan the routes directory and treat its contents as the routing contract**.
Any file placed there can be interpreted as a route and will either:

- generate a phantom/duplicate route, or
- break the build when the file does not export the expected shape, or
- silently require an ignore-prefix hack (`routeFileIgnorePrefix`, `(group)`, `_layout`).

**Rule: the routes directory is reserved for route files only.**
`page.tsx`, `route.tsx`, `layout.tsx`, `route.ts`, and the generator's own config file
(e.g. `__root.tsx`, `routeTree.gen.ts`) are the only legitimate contents.

Everything else — components, hooks, sub-tables, dialogs, test helpers — lives elsewhere.

### 1.1 Preferred layout: `layouts/<route>/{components,business}/`

When you want route-scoped code, mirror the route tree in a **dedicated,
router-inert directory**:

```text
src/
├── routes/                          ← 🔒 ROUTER-OWNED. Route files only.
│   ├── __root.tsx                   ← Root route (generator contract)
│   ├── pos.tsx                      ← Thin controller: no fetch, no queryKey
│   └── __tests__/                   ← Route-level tests (not scanned as routes)
│
├── hooks/                           ← 🔵 REACT QUERY LAYER (global)
│   ├── use-categories.ts            ← queryKey + enabled + mutations
│   ├── use-catalog.ts               ← products (used by 2+ routes)
│   └── use-inventory-batches.ts     ← FEFO batches
│
├── services/                        ← 🔵 HTTP CLIENTS (global, reusable)
│   ├── categories.service.ts        ← fetchClient + Zod
│   ├── catalog.service.ts
│   ├── catalog.schema.ts            ← Zod contract shared by 2+ routes
│   └── __tests__/
│
├── layouts/                         ← 🟢 ROUTE-SCOPED (never scanned by router)
│   ├── base-layout.tsx
│   ├── workspace.products/
│   │   ├── components/              ← products-table, product-create-dialog
│   │   └── business/                ← csv-parser, csv-exporter (pure rules)
│   └── workspace.categories/
│       └── components/              ← categories-table, category-form-dialog
│
└── components/                      ← 🔵 GLOBAL REUSABLE ONLY
    ├── ui/                          ← Primitives (button, input, table, dialog, badge)
    ├── providers/                   ← Global context providers
    ├── sidebar/                     ← App shell navigation
    └── sync/                        ← Cross-area features (pos-sync-badge)
```

**Naming:** name the `layouts/<route>` folder after the route file's path segment
(`workspace.products.tsx` → `layouts/workspace.products/`).

### 1.1.1 🔴 The three-layer rule (services vs hooks vs business)

This is the most common source of architectural confusion. **Three layers, three
rules:**

| Layer | Lives in | Contains | Imported by |
|---|---|---|---|
| **HTTP client** | `src/services/` | `fetchClient()` calls, Zod response parsing, envelope handling | **hooks only** |
| **React Query hook** | `src/hooks/` | `queryKey`, `enabled`, `staleTime`, invalidation, `mutateAsync` | **components only** |
| **Business rule** | `src/layouts/<route>/business/` | Pure logic: CSV parsing, price math, validation rules, formatting | components, services |

> **⚠️ Components MUST NOT import from `src/services/`** — not even for a mutation.
> They import the **hook**. This is what makes query keys, cache invalidation and
> `enabled` centralized in one place instead of copy-pasted across screens.

```tsx
// ❌ Component reaching into the service layer
const { data } = useQuery({
  queryKey: ['categories', includeInactive],   // key duplicated per screen
  queryFn: () => categoriesService.fetchTree({ includeInactive }),
});
await categoriesService.update(id, input);     // no cache invalidation

// ✅ Component consumes the hook; all React Query concerns live there
const { data, isLoading } = useCategoriesTree(includeInactive);
const update = useUpdateCategory();
await update.mutateAsync({ id, input });       // invalidation is the hook's job
```

**Why services must be global, not route-scoped:**

A service is an *interface to the API*. The API is a single, global surface — so
`categories.service.ts` is reachable from the categories screen, the product form,
the CSV importer and the POS search. Scoping it to one layout would create
inverted dependencies (`layouts/products/` importing from `layouts/categories/`).

The same applies to hooks: a `useCategories()` used in both `/workspace/categories`
and the product form must not live inside either layout.

> **Test:** if a file contains `fetchClient(`, it belongs in `src/services/`.
> If it contains `useQuery(` / `useMutation(`, it belongs in `src/hooks/`.
> If it has neither, it's pure business logic and may stay route-scoped.

#### Anatomy of a hook file

A hook is the single place where a domain's React Query concerns live. Keep it
predictable so any screen can consume the domain the same way:

```ts
// src/hooks/use-categories.ts
'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { categoriesService } from '@/services/categories.service';
import { useSessionStore } from '@/store/session.store';

/** 1. Exported query-key factory — never inline the array at call sites. */
export const categoriesKeys = {
  all: ['categories'] as const,
  tree: (includeInactive: boolean) => ['categories', 'tree', includeInactive] as const,
  picker: ['categories', 'picker'] as const,
};

/** 2. Reads — gated on auth, with a sane staleTime. */
export function useCategoriesTree(includeInactive = false) {
  const isAuthenticated = useSessionStore((s) => s.isAuthenticated);
  return useQuery({
    queryKey: categoriesKeys.tree(includeInactive),
    queryFn: () => categoriesService.fetchTree({ includeInactive }),
    enabled: isAuthenticated,          // ← never fire before the cookie session exists
    staleTime: 5 * 60 * 1000,
  });
}

/** 3. Writes — invalidate the shared `all` prefix so every consumer refreshes. */
export function useUpdateCategory() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, input }: { id: string; input: UpdateCategoryInput }) =>
      categoriesService.update(id, input),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: categoriesKeys.all });
    },
  });
}

/** 4. Optional pure helpers used by several consumers (no React). */
export function flattenCategoryOptions(nodes: readonly CategoryNode[]) { /* ... */ }
```

Checklist for a well-formed hook:

| Rule | Why |
|---|---|
| Export a `xxxKeys` factory | Prevents typo'd / duplicated query keys |
| Every read has `enabled: isAuthenticated` | Avoids 401 storms before hydration |
| Mutations invalidate the `all` prefix | Keeps every screen consistent |
| Never call `refetch` to "refresh" after a write | Invalidation is the correct tool |
| Pure helpers live in the same file only if tiny | Otherwise move to `business/` or a util |

> 💡 A hook may import types from the service — `import type` keeps the dependency
> one-directional and erases at compile time. What it must not do is expose the raw
> service object to callers.

### 1.2 Placement Decision Tree

| Scope | Where it lives | Examples |
|---|---|---|
| **HTTP client** | `src/services/` (always global) | `categories.service.ts`, `catalog.service.ts`, `stores.service.ts` |
| **React Query hook** | `src/hooks/` (always global) | `use-categories.ts`, `use-catalog.ts`, `use-users-list.ts` |
| **Route-Exclusive UI** | `layouts/{route}/components/` | `products-table.tsx`, `categories-table.tsx` |
| **Route-Exclusive business rule** | `layouts/{route}/business/` | `csv-parser.ts`, `csv-exporter.ts` |
| **Shared by 2+ routes (UI)** | `components/{domain}/` | `users-table.tsx` used by `/workspace/users` **and** `/workspace/stores` |
| **Shared Zod contract** | `services/{domain}.schema.ts` | `catalog.schema.ts` shared by `products` **and** `inventory` |
| **Global UI Primitives** | `components/ui/` | `button.tsx`, `input.tsx`, `table.tsx`, `badge.tsx` |
| **Global Shell / Providers** | `components/providers/`, `components/sidebar/`, `layouts/base-layout.tsx` | `global-dialog.tsx`, `app-sidebar.tsx` |

> **Promotion rule:** hooks and services start global — they are infrastructure.
> Components and business rules start route-scoped in `layouts/<route>/`. Promote a
> component to `components/{domain}/` **only** when a second, unrelated route
> imports it. Two routes is enough — do not wait for a third.
>
> ⚠️ **Schemas are contracts, not implementation.** A Zod schema referenced by two
> different routes' services belongs in `services/` even though it is "domain logic".
> Scoping it to one route creates an inverted dependency (route B importing from
> route A's folder), which is worse than a flat `services/`.

### 1.3 Framework variants

| Framework | Route dir | Route-scoped components go in |
|---|---|---|
| **TanStack Router** (file-based) | `src/routes/` — **flat files only**, sub-dirs create nested paths | `src/layouts/<route>/components/` |
| **Next.js App Router** | `src/app/**` — folders ARE routes, but arbitrary subfolders are safe if not `page/layout/route` files | `src/app/{route}/components/` (safe: no `page.tsx` inside) or `src/features/{f}/components/` |
| **Vue Router** | `src/views/`, `src/router/` — explicit, not scanned | `src/components/{feature}/` or `src/features/{f}/` |
| **Vite + manual routing** | wherever you choose | `src/components/{feature}/` |

**TanStack Router caveat:** its generator recurses through the routes directory and
honours only `routeFileIgnorePrefix` (default `-`) for directories. Files inside a
directory are always scanned regardless of name. There is no safe way to co-locate
components there — hence the separate `layouts/` directory.

### 1.4 If you already have a `routes/` sub-directory

If a project already nests `routes/<name>/components/`, migrating is mechanical:

```bash
# 1. mirror the structure
mkdir -p "src/layouts/workspace.products/components"

# 2. move the component folder out of the router-owned tree
mv "src/routes/workspace.products/-components/." \
   "src/layouts/workspace.products/components/"
rmdir "src/routes/workspace.products/-components"

# 3. rewrite imports (verify nothing is left behind)
grep -rl "@/routes/[a-zA-Z0-9._-]*/-components/" --include=*.ts --include=*.tsx src \
  | xargs sed -i "s|@/routes/\([a-zA-Z0-9._-]*\)/-components/|@/layouts/\1/components/|g"

# 4. update the test runner globs, or suites silently stop being collected
#    (vitest/jest include: src/routes/**/-components/** -> src/layouts/**/components/**)

# 5. verify: no leftovers, typecheck, full test count unchanged, route list identical
```

> ⚠️ **Always capture the baseline before refactoring** (test file count, test case
> count, generated route list). After moving, re-run and compare — a moved test that
> falls outside the runner's `include` globs fails *silently*, not loudly.

### 1.5 Extracting a route that grew `useQuery` + services

**Symptom of the anti-pattern:** a route file contains `useQuery({ queryKey: [...] })`
and its components import `*.service.ts` directly. Same for a layout that owns
`apiClient.ts` / `*.service.ts`.

**The fix — move the concerns to the correct layer:**

```bash
ROUTE=workspace.products

# 1. HTTP clients (if any live in the layout) → src/services/
mkdir -p src/services
mv "src/layouts/$ROUTE/services/foo.service.ts" src/services/
mv "src/layouts/$ROUTE/services/__tests__/foo.service.spec.ts" src/services/__tests__/

# 2. Pure business rules (no fetch, no React) → layouts/<route>/business/
mkdir -p "src/layouts/$ROUTE/business/__tests__"
mv "src/layouts/$ROUTE/services/csv-parser.ts" "src/layouts/$ROUTE/business/"

# 3. Extract the React Query layer → src/hooks/use-<domain>.ts
#    (move queryKey + enabled + mutations OUT of the route and components)

# 4. Rewrite imports — BOTH the alias form and relative "./x" form
grep -rl "layouts/$ROUTE/services/" --include=*.ts --include=*.tsx src \
  | xargs sed -i "s|layouts/$ROUTE/services/|src/services/|g"

# 5. Update the test-runner globs
#    vitest.config.ts: src/layouts/**/services/** -> src/layouts/**/business/**
#    plus src/hooks/__tests__/** if you add hook tests

# 6. Verify: tsc --noEmit, test COUNT unchanged, route list unchanged
```

> ⚠️ **Gotcha 1 — relative imports break silently.** A service that imported a sibling
> via `from './catalog.schema'` is not caught by the `@/services/...` rewrite.
> `tsc --noEmit` is the only thing that catches it. Always run it.
>
> ⚠️ **Gotcha 2 — test-runner globs fail silently.** Renaming/moving folders out of
> the `include` globs makes suites vanish *without any error*. Capture the baseline
> (file count + test count) BEFORE moving, and compare after.
>
> ⚠️ **Gotcha 3 — hooks with `enabled` need session mocking.** A hook guarded by
> `enabled: isAuthenticated` renders nothing in tests. Mock the store:
> ```ts
> vi.mock("@/store/session.store", () => ({
>   useSessionStore: (sel: (s: { isAuthenticated: boolean }) => unknown) =>
>     sel({ isAuthenticated: true }),
> }));
> ```
>
> ⚠️ **Gotcha 4 — components using mutation hooks need a QueryClient.** Without a
> provider you get `No QueryClient set, use QueryClientProvider to set one`.
> Share one helper instead of repeating the wrapper in every spec:
> ```tsx
> // src/tests/test-utils.tsx
> export function renderWithProviders(ui: ReactElement) {
>   const queryClient = new QueryClient({
>     defaultOptions: { queries: { retry: false, gcTime: 0 } },
>   });
>   return render(ui, {
>     wrapper: ({ children }) => (
>       <QueryClientProvider client={queryClient}>
>         <I18nextProvider i18n={i18n}>{children}</I18nextProvider>
>       </QueryClientProvider>
>     ),
>   });
> }
> ```

> 🛑 **`*/` inside a block comment terminates it.** When documenting glob-shaped paths
> in a JSDoc comment, write `layouts/<route>/components/` — not `layouts/*/components/`.
> The latter ends the comment block and corrupts the rest of the file.

---

## 2. State Management Tiers

Architecture demands clear separation of state responsibility:

```
┌─────────────────────────────────────────────────────────────┐
│ 1. URL State (searchParams, pathParams)                      │
│    -> Search queries, active page, filter tabs, sorting     │
├─────────────────────────────────────────────────────────────┤
│ 2. Server State (TanStack Query, SWR, RTK Query)            │
│    -> API data, caching, invalidation, optimistic updates   │
├─────────────────────────────────────────────────────────────┤
│ 3. Global App State (Zustand, Redux, React Context)         │
│    -> Active tenant/store, auth session, global dialog store│
├─────────────────────────────────────────────────────────────┤
│ 4. Local Component State (useState, useReducer)             │
│    -> Form field inputs, toggle dropdowns, hover states     │
└─────────────────────────────────────────────────────────────┘
```

### Rules for State:
1. **Prefer URL State for Shareable View Controls:** Filter inputs, search queries, and tab selections should reflect in URL parameters so pages can be bookmarked or shared.
2. **Never Duplicate Server Data in Local State:** Consume server responses directly from the Query/Server Cache. Use local state only for transient edits before submission.
3. **Isolate Global Client State:** Keep Zustand/Context stores small, single-purpose, and selector-optimized (`useShallow` or specific field selectors).

---

## 3. Global Dialog System Pattern

Avoid rendering `<Dialog>` elements conditionally inside every view component. Use a centralized **Global Dialog Store** (`useGlobalDialog`):

### Benefits:
- Keeps view component trees clean.
- Handles entry/exit animations smoothly without unmounting DOM elements prematurely.
- Provides accessible screen reader title boundaries globally.

### Usage Pattern:
```tsx
const { open, close } = useGlobalDialogControls();

open({
  title: 'Edit Item',
  description: 'Update the item details below.',
  size: 'lg',
  children: <ItemEditForm onSuccess={close} onCancel={close} />,
});
```

---

## 4. Layout Shells & Route Isolation

Separate application layouts cleanly by access scope:

1. **Public Shell (`PublicLayout`):**
   - Clean background, no sidebar or top navigation.
   - Used for Login, Registration, Onboarding, and Public landing pages.

2. **Authenticated Shell (`BackofficeLayout` / `AppShell`):**
   - Sidebar Provider + Collapsible App Sidebar.
   - Header with breadcrumbs, tenant/store selector, theme toggle, and user profile menu.
   - Encloses `<Outlet />` or `children` in a responsive scroll container.

---

## 5. Separation of Concerns (Layering)

```text
┌──────────────────────────────────────────────────────────────┐
│ 1. UI Layer (Routes & Components)                             │
│    routes/<route>.tsx + layouts/<route>/components/          │
│    -> Renders markup, handles gestures. NO fetch, NO queryKey│
├──────────────────────────────────────────────────────────────┤
│ 2. Hook Layer (src/hooks/)                                   │
│    use-categories.ts, use-catalog.ts, use-inventory-batches  │
│    -> queryKey, enabled, staleTime, invalidation, mutations   │
├──────────────────────────────────────────────────────────────┤
│ 3. Service Layer (src/services/)                             │
│    *.service.ts -> fetchClient + Zod envelope parsing        │
│    *.schema.ts  -> shared contracts                          │
├──────────────────────────────────────────────────────────────┤
│ 4. Business Layer (src/layouts/<route>/business/)            │
│    -> Pure rules: CSV parsing, price math, formatting        │
│    -> No HTTP, no React                                      │
└──────────────────────────────────────────────────────────────┘
```

**Dependency direction (strictly downward):**

```
Component → Hook → Service → fetchClient
     ↓
Business rule (pure, imported by component or service)
```

- **Components MUST NOT import from `src/services/`** — only from `src/hooks/`.
- **Services MUST NOT import from `src/hooks/`** — the hook depends on the service, not vice versa.
- **Business rules MUST NOT import either** — they stay pure and unit-testable.

| Smell | Symptom | Fix |
|---|---|---|
| `useQuery` inside a component | `queryKey` copy-pasted in 3 screens | Extract to `src/hooks/use-<domain>.ts` |
| Component calls `service.update()` directly | Cache never invalidates | Add a mutation hook; call `mutateAsync` |
| `service` inside `layouts/<route>/services/` | Other routes import across layouts | Move to `src/services/` |
| Price/CSV math inside a component | Can't unit-test without rendering | Move to `layouts/<route>/business/` |
