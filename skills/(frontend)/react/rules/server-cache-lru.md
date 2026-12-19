# server-cache-lru

**Impact: MEDIUM | cross-request caching**

## Use LRU Cache for Cross-Request Caching

For data that changes infrequently, use an LRU cache.

```typescript
import { LRUCache } from 'lru-cache'

const cache = new LRUCache<string, Data>({
  max: 500,
  maxAge: 1000 * 60 * 5, // 5 minutes
  stale: true, // return stale while revalidating
})

async function getData(key: string) {
  const cached = cache.get(key)
  if (cached) return cached

  const fresh = await fetchFromDB(key)
  cache.set(key, fresh)
  return fresh
}
```
