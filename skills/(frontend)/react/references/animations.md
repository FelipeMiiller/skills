# Animations — View Transitions API

Native browser animations using `<ViewTransition>` component. No third-party animation libraries needed.

## Priority Pattern Order

Implement in this order — every pattern that fits:

| Priority | Pattern | What it communicates |
|----------|---------|---------------------|
| 1 | **Shared element** (`name`) | "Same thing — going deeper" |
| 2 | **Suspense reveal** | "Data loaded" |
| 3 | **List identity** (per-item `key`) | "Same items, new arrangement" |
| 4 | **State change** (`enter`/`exit`) | "Something appeared/disappeared" |
| 5 | **Route change** (layout-level) | "Going to a new place" |

## Core Component

```tsx
import { ViewTransition } from 'react';

// Auto-assigns view-transition-name, calls startViewTransition behind the scenes
<ViewTransition>
  <Component />
</ViewTransition>
```

## Animation Triggers

| Trigger | When it fires |
|---------|--------------|
| `enter` | `<ViewTransition>` first inserted during a Transition |
| `exit` | `<ViewTransition>` first removed during a Transition |
| `update` | DOM mutations inside, or boundary changing size/position |
| `share` | Named VT unmounts and another with same `name` mounts |

Only `startTransition`, `useDeferredValue`, or `Suspense` activate VTs.

## Pattern 1: Shared Element

Same `name` on two VTs creates a morph:

```tsx
// List page
<ViewTransition name={`hero-${item.id}`}>
  <Image src={item.thumb} onClick={() => startTransition(() => onSelect(item.id))} />
</ViewTransition>

// Detail page — same name
<ViewTransition name={`hero-${id}`}>
  <Image src={fullImage} />
</ViewTransition>
```

**Rules:**
- Unique names per item (`photo-${id}`)
- `share` takes precedence over `enter`/`exit`
- Never use fade-out exit on pages with shared morphs — use directional slide instead

## Pattern 2: Suspense Reveal

Content loading with animation:

```tsx
<ViewTransition>
  <Suspense fallback={<Skeleton />}>
    <Content />
  </Suspense>
</ViewTransition>

// Directional reveal
<Suspense fallback={<ViewTransition exit="slide-down"><Skeleton /></ViewTransition>}>
  <ViewTransition enter="slide-up" default="none"><Content /></ViewTransition>
</Suspense>
```

## Pattern 3: List Identity

```tsx
{items.map(item => (
  <ViewTransition key={item.id}><ItemCard item={item} /></ViewTransition>
))}
```

List items animate their position when reordered. Trigger inside `startTransition`.

## Pattern 4: Enter/Exit

```tsx
{show && (
  <ViewTransition enter="fade-in" exit="fade-out"><Panel /></ViewTransition>
)}
```

## Pattern 5: Route Change

```tsx
<ViewTransition
  enter={{ 'nav-forward': 'slide-from-right', 'nav-back': 'slide-from-left', default: 'none' }}
  exit={{ 'nav-forward': 'slide-to-left', 'nav-back': 'slide-to-right', default: 'none' }}
>
  <Page />
</ViewTransition>
```

## Directional Transition Wrapper

Extract into reusable component:

```tsx
export function DirectionalTransition({ children }: { children: React.ReactNode }) {
  return (
    <ViewTransition
      enter={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
      exit={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
      default="none"
    >
      {children}
    </ViewTransition>
  );
}
```

Add transition types on navigation:

```tsx
import { addTransitionType } from 'react';

startTransition(() => {
  addTransitionType('nav-forward');
  router.push('/detail/1');
});
```

## CSS Recipes (copy to global stylesheet)

```css
:root {
  --duration-exit: 150ms;
  --duration-enter: 210ms;
  --duration-move: 400ms;
}

@keyframes fade {
  from { filter: blur(3px); opacity: 0; }
  to { filter: blur(0); opacity: 1; }
}

/* Fade */
::view-transition-old(.fade-out) {
  animation: var(--duration-exit) ease-in fade reverse;
}
::view-transition-new(.fade-in) {
  animation: var(--duration-enter) ease-out var(--duration-exit) both fade;
}

/* Directional slide */
::view-transition-old(.nav-forward) {
  animation: var(--duration-exit) ease-in both fade;
}
::view-transition-new(.nav-forward) {
  animation: var(--duration-move) ease-out var(--duration-exit) both fade;
}
```

## Critical Placement Rule

`<ViewTransition>` must be the **outermost element** — never wrapped in a `<div>`:

```tsx
// ✅ Works
<ViewTransition enter="auto" exit="auto">
  <div>Content</div>
</ViewTransition>

// ❌ Broken — div wraps the VT
<div>
  <ViewTransition enter="auto" exit="auto">
    <div>Content</div>
  </ViewTransition>
</div>
```

## Next.js Integration

Enable in `next.config.ts`:

```typescript
const nextConfig = {
  experimental: {
    viewTransition: true,
  },
};
```

For `next/link`, add `transitionTypes`:

```tsx
<Link href="/detail" transitionNames={['nav-forward']}>
  Go to detail
</Link>
```

## Browser Support

- Chromium 125+, Firefox 144+, Safari 18.2+
- Graceful degradation on unsupported browsers (no animation)

## Reduced Motion

Always add to global stylesheet:

```css
@media (prefers-reduced-motion: reduce) {
  ::view-transition-group(*),
  ::view-transition-old(*),
  ::view-transition-new(*) {
    animation: none !important;
  }
}
```

## Anti-Patterns

```tsx
// ❌ Fade-out exit on shared morph pages
// Use directional slide instead — fade breaks the morph

// ❌ Shared element with static name (all items share same name!)
<ViewTransition name="item-image">  // ❌ all items morph into each other!
  <Image src={item.thumb} />
</ViewTransition>

// ✅ Unique per item
<ViewTransition name={`item-image-${item.id}`}>

// ❌ default="none" on list items (turns off update animations)
// List items WANT update — leave bare or set update="auto"
<ViewTransition key={item.id}>  // ✅ bare is fine
  <ItemCard />
</ViewTransition>

// ❌ Multiple named VTs with same name in different contexts
// If component renders in both modal AND page, both mount simultaneously
```

## Rules

- Every `<ViewTransition>` should communicate a spatial relationship or continuity
- `default="none"` on named/shared elements — prevents browser cross-fade on every transition
- Type-keyed slides only for hierarchical navigation (list → detail)
- Never use directional slides for lateral navigation (tab-to-tab) — no spatial depth
- `router.back()` and browser back button carry no transition types — use `router.push()` with explicit URL
