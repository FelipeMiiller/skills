# advanced-use-latest

**Impact: LOW | stable callback**

## useLatest for Stable Callback Refs

```typescript
// Custom hook for stable callback
function useLatest<T>(value: T): Readonly<{ current: T }> {
  const ref = useRef(value)
  useLayoutEffect(() => {
    ref.current = value
  })
  return ref
}

// Usage
function Component({ onEvent }) {
  const latestEvent = useLatest(onEvent)
  useEffect(() => {
    const id = setInterval(() => {
      latestEvent.current() // always calls latest
    }, 1000)
    return () => clearInterval(id)
  }, []) // stable deps
}
```
