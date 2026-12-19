# server-cache-react

**Impact: MEDIUM | deduplicates within request**

## Per-Request Deduplication with React.cache()

Use `React.cache()` for DB queries, auth, heavy computations.

```typescript
import { cache } from 'react'

export const getCurrentUser = cache(async () => {
  const session = await auth()
  if (!session?.user?.id) return null
  return await db.user.findUnique({ where: { id: session.user.id } })
})

// Multiple calls within a request = single query
const [user1, user2] = await Promise.all([getCurrentUser(), getCurrentUser()])
// ✅ Only 1 DB query
```

**Avoid inline objects** — cache uses `Object.is` equality:

```typescript
// ❌ Always miss — new object each call
const getUser = cache(async (params: { uid: number }) => ...)
getUser({ uid: 1 }) // miss
getUser({ uid: 1 }) // miss — different reference

// ✅ Primitive args = value equality
const getUser = cache(async (uid: number) => ...)
getUser(1) // hit
getUser(1) // hit
```
