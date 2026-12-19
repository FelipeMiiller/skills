# bundle-analyzable-paths

**Impact: HIGH | avoids accidental broad bundles**

## Prefer Statically Analyzable Paths

Explicit paths let bundlers optimize. Dynamic paths widen traced file sets.

```typescript
// ❌ Bundler can't analyze
const mod = await import(PAGE_MODULES[pageName])

// ✅ Explicit — bundler knows exact files
const PAGE_MODULES = {
  home: () => import('./pages/home'),
  settings: () => import('./pages/settings'),
} as const
const Page = await PAGE_MODULES[pageName]()
```

```typescript
// ❌ Dynamic path widens file tracing
path.join(process.cwd(), 'content/' + kind)

// ✅ Literal paths at callsite
kind === 'blog'
  ? path.join(process.cwd(), 'content/blog')
  : path.join(process.cwd(), 'content/docs')
```
