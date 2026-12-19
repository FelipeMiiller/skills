# server-auth-actions

**Impact: HIGH | security**

## Authenticate Server Actions

Always authenticate Server Actions — they run on the server but are exposed to the client.

```tsx
'use server';
import { auth } from '@/auth';

export async function createOrder(data: OrderData) {
  const session = await auth();
  if (!session) throw new Error('Unauthorized');

  // ... process order
}
```

**Also:** Always validate user permissions inside the Server Action, not just in Client Components.
