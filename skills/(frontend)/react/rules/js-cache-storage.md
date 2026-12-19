# js-cache-storage

**Impact: MEDIUM | avoid repeated parse**

## Cache localStorage/sessionStorage Reads

```typescript
// ❌ Parse every access
const user = JSON.parse(localStorage.getItem('user') || 'null')

// ✅ Cached in closure
const getUser = (() => {
  let cached: User | null = null
  return () => {
    if (!cached) {
      cached = JSON.parse(localStorage.getItem('user') || 'null')
    }
    return cached
  }
})()
```
