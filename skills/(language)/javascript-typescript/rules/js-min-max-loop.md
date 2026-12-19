# js-min-max-loop

**Impact: LOW | O(n) instead of O(n log n)**

## Use Loop for min/max Instead of sort

```typescript
// ❌ Sort is O(n log n)
const max = values.sort((a, b) => b - a)[0]

// ✅ Single pass O(n)
const max = values.reduce((acc, v) => v > acc ? v : acc, values[0])
```
