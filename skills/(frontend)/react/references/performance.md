# Performance Optimization (React)

> Plain JS/TS, async-combinator, and bundle/module performance moved to
> `javascript-typescript` (`references/async-and-bundle.md` + its rules).
> This file keeps React rendering/rerender/server-pointer material only.

## Streaming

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
