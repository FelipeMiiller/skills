# rerender-derived-state-no-effect

**Impact: MEDIUM | avoid derived state entirely**

## Derive State During Render, Not Effects

```tsx
// ❌ useEffect + useState — double render
const [items, setItems] = useState<Item[]>([])
const [filtered, setFiltered] = useState<Item[]>([])

useEffect(() => {
  setFiltered(items.filter(i => i.active))
}, [items])

// ✅ Derived during render — single render
const [items, setItems] = useState<Item[]>([])
const filtered = useMemo(() => items.filter(i => i.active), [items])
```
