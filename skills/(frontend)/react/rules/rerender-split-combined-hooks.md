# rerender-split-combined-hooks

**Impact: MEDIUM | independent re-renders**

## Split Hooks with Independent Dependencies

When hooks have different dependencies, separate them so changes don't cause unnecessary re-renders.

```tsx
// ❌ Combined — changing filter re-renders components using sort
const [filter, sort] = useState({ filter: '', sort: 'name' })

// ✅ Separated — filter change doesn't re-render sort-dependent components
const [filter, setFilter] = useState('')
const [sort, setSort] = useState('name')
```
