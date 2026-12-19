# server-after-nonblocking

**Impact: MEDIUM | faster response times**

## Use after() for Non-Blocking Operations

Schedule non-critical work (logging, analytics) to run after response is sent.

```tsx
import { after } from 'next/server'

export async function POST(request: Request) {
  await updateDatabase(request)

  // ✅ Non-blocking — runs after response
  after(async () => {
    const userAgent = request.headers.get('user-agent')
    await logUserAction({ userAgent })
  })

  return Response.json({ status: 'success' })
}
```

Use for: analytics, audit logging, notifications, cache invalidation, cleanup.
