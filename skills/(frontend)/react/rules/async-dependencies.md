# async-dependencies

**Impact: CRITICAL | 2-10× improvement**

## Dependency-Based Parallelization

For ops with partial dependencies, start all promises immediately.

```typescript
// ❌ Sequential — profile waits unnecessarily
const [user, config] = await Promise.all([fetchUser(), fetchConfig()])
const profile = await fetchProfile(user.id)

// ✅ Config + profile start immediately
const userPromise = fetchUser()
const profilePromise = userPromise.then(u => fetchProfile(u.id))
const [user, config, profile] = await Promise.all([
  userPromise, fetchConfig(), profilePromise,
])
```
