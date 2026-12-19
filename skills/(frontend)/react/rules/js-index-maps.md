# js-index-maps

**Impact: MEDIUM | O(1) lookups**

## Build Map for Repeated Lookups

```typescript
// ❌ Linear search each time
if (items.find(i => i.id === id)) { ... }

// ✅ Pre-build index — O(1)
const byId = new Map(items.map(i => [i.id, i]))
if (byId.has(id)) { ... }
```
