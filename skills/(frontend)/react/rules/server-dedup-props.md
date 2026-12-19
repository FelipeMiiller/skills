# server-dedup-props

**Impact: MEDIUM | reduces serialization overhead**

## Avoid Duplicate Serialization in RSC Props

Pass primitive IDs over full objects to avoid re-serializing the same data.

```tsx
// ❌ Re-serializes entire user object
async function Dashboard({ user }: { user: User }) {
  const posts = await fetchUserPosts(user)
  return <UserProfile user={user} posts={posts} />
}

// ✅ Only pass what's needed
async function Dashboard({ userId }: { userId: string }) {
  const [user, posts] = await Promise.all([
    fetchUser(userId),
    fetchUserPosts(userId),
  ])
  return <UserProfile user={user} posts={posts} />
}
```
