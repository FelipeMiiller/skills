# Performance Optimization

## Rule Priority

| Priority | Category | Impact | Rules |
|----------|---------|--------|-------|
| CRITICAL | Eliminating Waterfalls | Request serialization | `async-*` |
| CRITICAL | Bundle Size | JS payload | `bundle-*` |
| HIGH | Server-Side Performance | TTFB, RSC | `server-*` |
| MEDIUM-HIGH | Client-Side Data | Hydration, cache | `client-*` |
| MEDIUM | Re-renders | FPS, CPU | `rerender-*` |
| MEDIUM | Rendering | Layout, paint | `rendering-*` |

---

## Eliminating Waterfalls (CRITICAL)

Sequential requests that wait for each other — the #1 performance killer.

### `async-parallel` — Promise.all for independent operations

```tsx
// ❌ Sequential (waterfall)
const user = await fetchUser(id);
const posts = await fetchPosts(id);

// ✅ Parallel
const [user, posts] = await Promise.all([
  fetchUser(id),
  fetchPosts(id),
]);
```

### `async-defer-await` — Move await into branches

```tsx
// ❌ Await before it's needed
const data = await fetchData();
if (condition) {
  use(data);
}

// ✅ Await only when needed
if (condition) {
  const data = await fetchData();
  use(data);
}
```

### `async-suspense-boundaries` — Stream content

```tsx
// ❌ Blocking — wait for all data
const data = await Promise.all([fetchHero(), fetchList()]);

// ✅ Streaming — show what loads first
<Suspense fallback={<Skeleton />}>
  <HeroSection />
</Suspense>
<Suspense fallback={<Skeleton />}>
  <ListSection />
</Suspense>
```

---

## Bundle Size (CRITICAL)

### `bundle-dynamic-imports` — Lazy load heavy components

```tsx
// ❌ Heavy component imported immediately
import { HeavyChart } from './chart';

// ✅ Dynamic import
const HeavyChart = dynamic(() => import('./chart'), {
  loading: () => <Skeleton />,
});
```

### `bundle-barrel-imports` — Direct imports

```tsx
// ❌ Barrel file — imports entire module
import { Button, Input, Dialog } from '@/components/ui';

// ✅ Direct import — tree-shakes unused
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
```

### `bundle-defer-third-party` — Load analytics/libraries after hydration

```tsx
// Load after page is interactive
import { lazy } from 'react';
const Analytics = lazy(() => import('@/lib/analytics'));
```

---

## Server-Side Performance

> Classified, not owned by `react`: these `server-*` rules are server/BFF
> lane — apply them via `nextjs-bff` (handlers/actions/modules) and
> `frontend-architecture` (Server-or-Client placement). They stay here
> only as a pointer so the performance audit does not lose them.

### `server-parallel-fetching` — Parallel data fetching in Server Components

```tsx
// ❌ Sequential
const user = await fetchUser(id);
const entity = await fetchEntity(user.id);

// ✅ Parallel
const [user, entity] = await Promise.all([
  fetchUser(id),
  fetchEntity(user.id),
]);
```

### `server-cache-react` — React.cache() for deduplication

```tsx
import { cache } from 'react';

export const getUser = cache(async (id: string) => {
  return db.user.findUnique({ where: { id } });
});

// Multiple calls with same ID = single DB query
const [user1, user2] = await Promise.all([
  getUser('123'),
  getUser('123'),  // cached — no second query
]);
```

### `server-after-nonblocking` — after() for non-critical ops

```tsx
import { after } from 'react/server';

after(() => {
  // Runs after response is sent — doesn't block the user
  analytics.track('page_view', { path });
});
```

### `server-no-shared-module-state` — No module-level mutable state in RSC

```tsx
// ❌ Shared mutable state in RSC
let cache: Record<string, User> = {};

export async function getUser(id: string) {
  if (!cache[id]) cache[id] = await db.user.find(id);
  return cache[id];
}

// ✅ Use React.cache()
export const getUser = cache(async (id: string) => {
  return db.user.find(id);
});
```

---

## Client-Side Data Fetching

### Request deduplication — TanStack Query

Use TanStack Query (the stack's server cache) for automatic request
deduplication. No SWR: one server-cache library only.

### `client-passive-event-listeners` — Passive scroll listeners

```tsx
// ❌ Blocks scroll
window.addEventListener('scroll', handler);

// ✅ Doesn't block scroll
window.addEventListener('scroll', handler, { passive: true });
```

---

## Re-render Optimization

### `rerender-memo` — Extract expensive components

```tsx
// ❌ Re-renders on every parent update
function Parent({ data }) {
  return <ExpensiveChart data={data} />;
}

// ✅ Memoized — only re-renders when data changes
const MemoizedChart = memo(ExpensiveChart);
function Parent({ data }) {
  return <MemoizedChart data={data} />;
}
```

### `rerender-use-deferred-value` — Defer expensive renders

```tsx
const [search, setSearch] = useState('');
const deferredSearch = useDeferredValue(search);

// Typing is instant, filtering is deferred
const filtered = useMemo(() => items.filter(i => i.name.includes(deferredSearch)), [deferredSearch]);
```

### `rerender-transitions` — startTransition for non-urgent updates

```tsx
startTransition(() => {
  setFilter(newFilter);  // UI stays responsive
});
```

### `rerender-lazy-state-init` — Function in useState

```tsx
// ❌ Expensive computation runs on every render
const [data] = useState(expensiveComputation());

// ✅ Runs once
const [data] = useState(() => expensiveComputation());
```

### `rerender-no-inline-components` — Never define components inside components

```tsx
// ❌ Bad — new function every render
function Parent() {
  function handleClick() { }  // new function each render
  return <Child onClick={handleClick} />;
}

// ✅ Defined outside
function handleClick() { }
function Parent() {
  return <Child onClick={handleClick} />;
}
```

---

## Rendering Performance

### `rendering-content-visibility` — content-visibility for long lists

```tsx
// CSS — browser skips rendering off-screen items
<div style={{ contentVisibility: 'auto' }}>
  {items.map(item => <LargeRow item={item} />)}
</div>
```

### `rendering-hoist-jsx` — Extract static JSX

```tsx
// ❌ Static elements recreated each render
function Component() {
  return (
    <div>
      <StaticNav />      // same every render
      <DynamicContent />
    </div>
  );
}

// ✅ Extracted outside
const StaticNav = () => <nav>...</nav>;
function Component() {
  return <div><StaticNav /><DynamicContent /></div>;
}
```

### `rendering-conditional-render` — Ternary, not &&

```tsx
// ❌ && can cause subtle bugs with falsy values
{show && <Component />}  // if show=0, renders 0

// ✅ Ternary — explicit
{show ? <Component /> : null}
```

---

## Server Actions Performance

### Auth in Server Actions

```tsx
'use server';
import { auth } from '@/auth';

export async function createOrder(data: OrderData) {
  const session = await auth();  // Always authenticate
  if (!session) throw new Error('Unauthorized');
  // ...
}
```

### `after()` for Non-Blocking Operations

```tsx
import { after } from 'react/server';

export async function createItem(data: ItemData) {
  const item = await db.item.create({ data });

  after(() => {
    revalidatePath('/items');
    sendWebhook(item);
  });

  return item;  // Returns immediately
}
```

---

## Anti-Patterns

```tsx
// ❌ Waterfall in Server Component
const user = await getUser(id);
const settings = await getSettings(user.preferencesId);

// ✅ Parallel
const [user, settings] = await Promise.all([
  getUser(id),
  getSettings(user.preferencesId),
]);

// ❌ Barrel imports
import { Button, Dialog } from '@/components/ui';

// ✅ Direct imports
import { Button } from '@/components/ui/button';

// ❌ Component defined inside component
function Parent() {
  const Child = () => <div />;  // ❌ new function every render
  return <Child />;
}
```

---

## Quick Checklist

- [ ] No waterfalls — use `Promise.all` for independent fetches
- [ ] Heavy components lazy-loaded with `dynamic()`
- [ ] Direct imports (no barrel files)
- [ ] Server Components fetch in parallel
- [ ] `React.cache()` for repeated server fetches with same args
- [ ] `startTransition` for non-urgent state updates
- [ ] `useMemo` / `useCallback` for expensive computations
- [ ] No inline component definitions
- [ ] `content-visibility: auto` for long off-screen lists
