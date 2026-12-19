# rerender-move-effect-to-event

**Impact: MEDIUM | faster response to user**

## Put Interaction Logic in Event Handlers

Move side effects from `useEffect` to event handlers.

```tsx
// ❌ useEffect runs after render — delay before action
useEffect(() => {
  if (data) fetchRelated(data.id)
}, [data])

// ✅ Runs immediately when user acts
async function handleClick() {
  await fetchRelated(data.id)
}
```
