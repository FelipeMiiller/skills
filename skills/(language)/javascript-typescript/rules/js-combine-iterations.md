# js-combine-iterations

**Impact: MEDIUM | fewer iterations**

## Combine filter + map into a Single Loop

```typescript
// ❌ Two iterations
const filtered = items.filter(item => item.active)
const mapped = filtered.map(item => item.id)

// ✅ One iteration
const ids = items.reduce((acc, item) => {
  if (item.active) acc.push(item.id)
  return acc
}, [])

// ✅ Or flatMap
const ids = items.flatMap(item => item.active ? [item.id] : [])
```
