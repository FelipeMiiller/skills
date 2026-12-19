# rerender-functional-setstate

**Impact: MEDIUM | avoid stale closures**

## Use Functional SetState for Accumulated Values

```tsx
// ❌ May use stale value with rapid updates
const [count, setCount] = useState(0)
setCount(count + 1) // if called in rapid succession, may miss updates

// ✅ Functional update — always correct
setCount(c => c + 1) // always increments correctly
```
