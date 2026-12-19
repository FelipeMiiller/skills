# client-event-listeners

**Impact: MEDIUM | deduplicate global listeners**

## Deduplicate Global Event Listeners

Global listeners (resize, scroll) should be deduplicated to avoid memory leaks.

```tsx
// ❌ Listener added on every render
useEffect(() => {
  window.addEventListener('resize', handleResize)
  return () => window.removeEventListener('resize', handleResize)
})

// ✅ Singleton pattern — single listener
const handleResize = useCallback(() => { ... }, [])
useEffect(() => {
  window.addEventListener('resize', handleResize, { passive: true })
  return () => window.removeEventListener('resize', handleResize)
}, [handleResize])
```
