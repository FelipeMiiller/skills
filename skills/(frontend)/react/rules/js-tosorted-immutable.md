# js-tosorted-immutable

**Impact: LOW | immutability**

## Use toSorted() for Immutability

```typescript
// ❌ Mutates original
const sorted = items.sort((a, b) => a.name.localeCompare(b.name))
console.log(items === sorted) // true!

// ✅ Returns new array
const sorted = items.toSorted((a, b) => a.name.localeCompare(b.name))
console.log(items === sorted) // false
```
