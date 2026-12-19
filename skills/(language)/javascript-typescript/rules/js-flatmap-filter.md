# js-flatmap-filter

**Impact: LOW | single pass**

## Use flatMap to Map and Filter in One Pass

```typescript
// ❌ Filter then map — two iterations
const ids = items.filter(item => item.active).map(item => item.id)

// ✅ Single pass
const ids = items.flatMap(item => item.active ? [item.id] : [])
```
