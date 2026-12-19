# server-parallel-nested

**Impact: HIGH | parallelizes nested fetches**

## Parallelize Nested Fetching Per Item

When each list item needs data, chain promises in `Promise.all`.

```typescript
// ❌ Sequential per item — N requests
const items = await fetchItems()
for (const item of items) {
  item.reviews = await fetchReviews(item.id)
}

// ✅ Parallel — still N requests but no waiting between
const items = await fetchItems()
const itemsWithReviews = await Promise.all(
  items.map(item => fetchReviews(item.id).then(reviews => ({ ...item, reviews })))
```
