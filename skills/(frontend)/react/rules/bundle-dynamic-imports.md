# bundle-dynamic-imports

**Impact: CRITICAL | affects TTI and LCP**

## Dynamic Imports for Heavy Components

Lazy-load large components not needed on initial render.

```tsx
// ❌ Monaco bundles with main chunk (~300KB)
import { MonacoEditor } from './monaco-editor'

// ✅ Load on demand
import dynamic from 'next/dynamic'
const MonacoEditor = dynamic(
  () => import('./monaco-editor').then(m => m.MonacoEditor),
  { ssr: false }
)
```
