# rerender-ref-transient-values

**Impact: MEDIUM | avoids unnecessary renders**

## Use Refs for Transient Frequent Values

Values that update frequently but shouldn't trigger renders should use refs.

```typescript
// ❌ Triggers re-render on every mouse move
function Component() {
  const [position, setPosition] = useState({ x: 0, y: 0 })

  useEffect(() => {
    const onMove = (e: MouseEvent) => setPosition({ x: e.clientX, y: e.clientY })
    window.addEventListener('mousemove', onMove)
    return () => window.removeEventListener('mousemove', onMove)
  }, [])

  return <div>{position.x}, {position.y}</div> // renders constantly!
}

// ✅ Ref for tracking — render only when displayed
function Component() {
  const positionRef = useRef({ x: 0, y: 0 })
  const [render, setRender] = useState(false)

  useEffect(() => {
    const onMove = (e: MouseEvent) => {
      positionRef.current = { x: e.clientX, y: e.clientY }
      setRender(r => !r) // trigger render when needed
    }
    window.addEventListener('mousemove', onMove)
    return () => window.removeEventListener('mousemove', onMove)
  }, [])

  return <div>{positionRef.current.x}, {positionRef.current.y}</div>
}
```
