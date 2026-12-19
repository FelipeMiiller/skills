# js-cache-property-access

**Impact: MEDIUM | avoids repeated lookups**

## Cache Object Properties in Loops

```typescript
// ❌ Repeated property access
for (const item of items) {
  process(item.id, item.name, item.price)
}

// ✅ Cached
for (const item of items) {
  const { id, name, price } = item
  process(id, name, price)
}
```
