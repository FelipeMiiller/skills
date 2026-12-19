# rerender-lazy-state-init

**Impact: MEDIUM | expensive computation runs once**

## Pass Function to useState for Expensive Values

```tsx
// ❌ Expensive computation runs on every render
const [data] = useState(expensiveComputation())

// ✅ Runs once, result cached
const [data] = useState(() => expensiveComputation())
```
