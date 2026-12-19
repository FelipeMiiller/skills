# rerender-simple-expression

**Impact: LOW | avoid memo for simple cases**

## Avoid Memo for Simple Primitives

```tsx
// ❌ Unnecessary memo — string is cheap to recreate
const memoized = useMemo(() => 'hello', [])

// ✅ No memo needed
const value = 'hello'
```
