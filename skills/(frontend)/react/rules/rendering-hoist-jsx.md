# rendering-hoist-jsx

**Impact: MEDIUM | avoids recreating static elements**

## Extract Static JSX Outside Components

Static elements should be defined outside the component to avoid recreation.

```tsx
// ❌ Recreated on every render
function Component() {
  return (
    <div>
      <StaticNav /> {/* same every render */}
      <DynamicContent />
    </div>
  )
}

// ✅ Defined once
const StaticNav = () => <nav>...</nav>
function Component() {
  return (
    <div>
      <StaticNav />
      <DynamicContent />
    </div>
  )
}
```
