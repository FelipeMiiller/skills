# rerender-dependencies

**Impact: MEDIUM | stable effects**

## Use Primitive Dependencies in Effects

Object/function dependencies cause unnecessary re-runs.

```tsx
// ❌ New object every render — effect runs every time
useEffect(() => {
  fetchData({ page, limit }) // { page, limit } is new each time
}, [{ page, limit }])

// ✅ Primitives
useEffect(() => {
  fetchData({ page, limit })
}, [page, limit])
```
