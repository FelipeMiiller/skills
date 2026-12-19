# rerender-transitions

**Impact: MEDIUM | non-blocking updates**

## Use startTransition for Non-Urgent Updates

Mark state updates as non-urgent to keep the UI responsive.

```tsx
// ❌ Typing blocked by filter computation
function Search() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])

  function handleChange(value: string) {
    setQuery(value)
    setResults(filterExpensive(results)) // blocks typing
  }
}

// ✅ Filter marked non-urgent — typing stays smooth
import { startTransition } from 'react'

function Search() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])

  function handleChange(value: string) {
    setQuery(value)
    startTransition(() => {
      setResults(filterExpensive(value))
    })
  }
}
```
