# rerender-use-deferred-value

**Impact: MEDIUM | keeps input responsive**

## Use useDeferredValue for Expensive Derived Renders

Defer expensive computations so the input stays responsive.

```tsx
function Search({ items }: { items: Item[] }) {
  const [query, setQuery] = useState('')
  const deferredQuery = useDeferredValue(query)

  // Expensive computation uses deferred value
  const filtered = useMemo(
    () => items.filter(item => fuzzyMatch(item, deferredQuery)),
    [items, deferredQuery]
  )
  const isStale = query !== deferredQuery

  return (
    <>
      <input value={query} onChange={e => setQuery(e.target.value)} />
      <div style={{ opacity: isStale ? 0.7 : 1 }}>
        <ResultsList results={filtered} />
      </div>
    </>
  )
}
```

Input updates instantly — expensive filter runs when React is idle.
