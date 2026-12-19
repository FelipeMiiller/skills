# js-length-check-first

**Impact: LOW | avoid unnecessary work**

## Check Array Length Before Expensive Comparison

```typescript
// ❌ Expensive comparison runs even on empty array
const hasMatch = items.every(item => isExpensiveCheck(item))

// ✅ Short-circuit on empty
if (items.length === 0) return true
const hasMatch = items.every(item => isExpensiveCheck(item))
```
