# bundle-barrel-imports

**Impact: CRITICAL | 200-800ms import cost, slow builds**

## Avoid Barrel File Imports

Import directly from source files — barrel files can have 10,000 re-exports.

```tsx
// ❌ Loads entire library — ~200-800ms extra
import { Button, Dialog } from '@/components/ui'
import { Check, Menu } from 'lucide-react'

// ✅ Direct imports — tree-shakes unused
import { Button } from '@/components/ui/button'
import { Check } from 'lucide-react/dist/esm/icons/check'

// ✅ Or Next.js: enable auto-optimization
// next.config.js:
module.exports = {
  experimental: { optimizePackageImports: ['lucide-react', '@mui/material'] }
}
```

Affected libraries: `lucide-react`, `@mui/material`, `react-icons`, `@radix-ui/react-*`, `lodash`, `date-fns`.
