# advanced-event-handler-refs

**Impact: LOW | stable callbacks**

## Store Event Handlers in Refs

For callbacks passed to child components, store in ref to avoid re-renders.

```tsx
// ❌ New function each render — child re-renders
<Child onClick={() => handleClick(id)} />

// ✅ Stable reference
const handlerRef = useRef<(id: string) => void>()
handlerRef.current = handleClick
<Child onClick={handlerRef.current} />
```
