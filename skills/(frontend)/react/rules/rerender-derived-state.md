# rerender-derived-state

**Impact: MEDIUM | avoids stale derived state**

## Subscribe to Derived Booleans, Not Raw Values

```tsx
// ❌ Subscribes to entire object — re-renders on any change
if (user) { ... }

// ✅ Subscribes only to boolean
const hasUser = !!user
if (hasUser) { ... }
```
