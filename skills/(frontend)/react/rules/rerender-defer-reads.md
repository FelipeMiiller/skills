# rerender-defer-reads

**Impact: MEDIUM | subscribe only to what's needed**

## Don't Subscribe to State Only Used in Callbacks

```tsx
// ❌ Subscribes to entire user — re-renders on any change
function Component() {
  const user = useUser()
  return <button onClick={() => save(user.name)} />
}

// ✅ Subscribe only to the field needed
function Component() {
  const name = useUser(u => u.name) // or useSelector
  return <button onClick={() => save(name)} />
}
```
