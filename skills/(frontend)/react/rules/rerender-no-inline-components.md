# rerender-no-inline-components

**Impact: HIGH | prevents remount on every render**

## Don't Define Components Inside Components

Defining a component inside another creates a new type on every render — React unmounts/remounts, losing state.

```tsx
// ❌ New component type each render — loses all state
function UserProfile({ user }) {
  const Avatar = () => <img src={user.avatar} />
  const Stats = () => <span>{user.followers}</span>
  return (
    <div>
      <Avatar />
      <Stats />
    </div>
  )
}

// ✅ Defined at module level — stable identity
function Avatar({ src }: { src: string }) {
  return <img src={src} />
}
function Stats({ followers }: { followers: number }) {
  return <span>{followers}</span>
}
function UserProfile({ user }) {
  return (
    <div>
      <Avatar src={user.avatar} />
      <Stats followers={user.followers} />
    </div>
  )
}
```

**Symptoms of this bug:** Input loses focus, animations restart, `useEffect` runs on every keystroke.
