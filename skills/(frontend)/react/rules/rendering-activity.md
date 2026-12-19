# rendering-activity

**Impact: MEDIUM | efficient show/hide**

## Use Activity for Show/Hide

```tsx
import { Activity } from 'react' // experimental

// ❌ Mount/unmount on every toggle
{isVisible && <HeavyComponent />}

// ✅ Hides/shows without unmounting
<Activity active={isVisible}>
  <HeavyComponent />
</Activity>
```
