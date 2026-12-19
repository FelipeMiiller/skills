# server-serialization

**Impact: MEDIUM | reduces payload size**

## Minimize Data Passed to Client Components

Only serialize what's needed — the entire object travels over the network.

```tsx
// ❌ Serializes full object including internal fields
<ClientComponent user={fullUser} />

// ✅ Only pass what's needed
<ClientComponent userId={user.id} userName={user.name} />
```

Check `JSON.stringify` output — if internal fields appear, you're sending too much.
