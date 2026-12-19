# async-api-routes

**Impact: CRITICAL | 2-10× improvement**

## Prevent Waterfall Chains in API Routes

Start independent operations immediately, even before awaiting.

```typescript
// ❌ Sequential — config waits for auth
export async function GET() {
  const session = await auth()
  const config = await fetchConfig()
  const data = await fetchData(session.user.id)
  return Response.json({ data, config })
}

// ✅ Parallel — start all immediately
export async function GET() {
  const sessionPromise = auth()
  const configPromise = fetchConfig()
  const session = await sessionPromise
  const [config, data] = await Promise.all([
    configPromise, fetchData(session.user.id)
  ])
  return Response.json({ data, config })
}
```
