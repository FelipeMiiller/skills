# server-no-shared-module

**Impact: HIGH | prevents stale data between requests**

## Avoid Module-Level Mutable State in RSC/SSR

Module-level variables persist across requests — don't store request-specific data there.

```typescript
// ❌ Shared across all requests
const userCache: Record<string, User> = {}

export async function getUser(id: string) {
  if (!userCache[id]) userCache[id] = await db.user.find(id)
  return userCache[id]
}

// ✅ React.cache() — per-request deduplication
import { cache } from 'react'
export const getUser = cache(async (id: string) => {
  return await db.user.find(id)
})
```
