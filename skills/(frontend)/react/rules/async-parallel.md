# async-parallel

**Impact: CRITICAL | 2-10× improvement**

## Promise.all for Independent Operations

When async ops have no interdependencies, execute concurrently.

```typescript
// ❌ Sequential — 3 round trips
const user = await fetchUser()
const posts = await fetchPosts()
const comments = await fetchComments()

// ✅ Parallel — 1 round trip
const [user, posts, comments] = await Promise.all([
  fetchUser(),
  fetchPosts(),
  fetchComments(),
])
```
