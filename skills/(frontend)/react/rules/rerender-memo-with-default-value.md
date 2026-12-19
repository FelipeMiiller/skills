# rerender-memo-with-default-value

**Impact: MEDIUM | stable default props**

## Hoist Default Non-Primitive Props

```tsx
// ❌ New object every render — memo ineffective
const Avatar = memo(({ user }) => <img src={user.avatar} />)
<Avatar user={{ name: 'John', avatar: '/img.png' }} />

// ✅ Default passed separately — primitive is stable
function Avatar({ src, name }: { src: string; name: string }) {
  return <img src={src} alt={name} />
}
const defaultUser = { src: '/default.png', name: 'Guest' }
<Avatar {...defaultUser} />
```
