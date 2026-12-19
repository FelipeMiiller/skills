# bundle-defer-third-party

**Impact: MEDIUM | loads after hydration**

## Defer Non-Critical Third-Party Libraries

Analytics and logging don't block interaction — load after hydration.

```tsx
// ❌ Blocks initial bundle
import { Analytics } from '@vercel/analytics/react'

// ✅ Load after hydration
import dynamic from 'next/dynamic'
const Analytics = dynamic(
  () => import('@vercel/analytics/react').then(m => m.Analytics),
  { ssr: false }
)
```
