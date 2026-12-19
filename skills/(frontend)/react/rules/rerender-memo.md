# rerender-memo

**Impact: MEDIUM | enables early returns**

## Extract to Memoized Components

Extract expensive components so they don't re-render when parent state changes.

```tsx
// ❌ Avatar recomputes even when only name changes
function Profile({ user, showAvatar }) {
  const avatar = useMemo(() => <Avatar id={user.id} />, [user])
  if (showAvatar) return avatar
  return <div>{user.name}</div>
}

// ✅ Extracted component only re-renders when its props change
const UserAvatar = memo(function UserAvatar({ id }: { id: string }) {
  return <Avatar id={id} />
})
function Profile({ user, showAvatar }) {
  if (showAvatar) return <UserAvatar id={user.id} />
  return <div>{user.name}</div>
}
```

If using React Compiler, `memo()` is automatic.
