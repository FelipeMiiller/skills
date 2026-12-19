# async-defer-await

**Impact: HIGH | avoids blocking unused code paths**

## Defer Await Until Needed

Move `await` into the branch where it's actually used.

```typescript
// ❌ Always waits — blocks even when skipping
async function handle(skip: boolean) {
  const data = await fetchData()
  if (skip) return { skipped: true }
  return process(data)
}

// ✅ Only waits when needed
async function handle(skip: boolean) {
  if (skip) return { skipped: true }
  const data = await fetchData()
  return process(data)
}
```
