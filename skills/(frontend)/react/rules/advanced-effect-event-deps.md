# advanced-effect-event-deps

**Impact: LOW | stable dependencies**

## Don't Put useEffectEvent Results in Effect Dependencies

`useEffectEvent` returns a stable function — don't add it to deps.

```tsx
// ❌ EffectEvent in deps causes stale closure
useEffect(() => {
  onComplete(data) // added to deps below
}, [data, onComplete])

// ✅ EffectEvent — stable reference, no deps needed
const onComplete = useEffectEvent((result) => {
  analytics.track('complete', result)
})
useEffect(() => {
  onComplete(data)
}, [data]) // onComplete not in deps
```
