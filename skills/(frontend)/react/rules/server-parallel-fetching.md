# server-parallel-fetching

**Impact: CRITICAL | eliminates server-side waterfalls**

## Parallel Data Fetching with Component Composition

RSC execute sequentially. Move fetches into child components to parallelize.

```tsx
// ❌ Page fetches, Sidebar waits — sequential
export default async function Page() {
  const header = await fetchHeader()
  return (
    <div>
      <div>{header}</div>
      <Sidebar /> {/* waits for fetchHeader */}
    </div>
  )
}

// ✅ Each component fetches — parallel
async function Header() {
  const data = await fetchHeader()
  return <div>{data}</div>
}
async function Sidebar() {
  const items = await fetchSidebarItems()
  return <nav>{items.map(renderItem)}</nav>
}
export default function Page() {
  return (
    <div>
      <Header />
      <Sidebar />
    </div>
  )
}
```
