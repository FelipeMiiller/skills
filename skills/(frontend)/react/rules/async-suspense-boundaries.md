# async-suspense-boundaries

**Impact: HIGH | faster initial paint**

## Strategic Suspense Boundaries

Use Suspense to show wrapper UI while data loads — don't block the whole page.

```tsx
// ❌ Blocks entire layout
async function Page() {
  const data = await fetchData()
  return (
    <div>
      <Header />
      <DataDisplay data={data} /> {/* only needs data */}
      <Footer />
    </div>
  )
}

// ✅ Wrapper renders immediately
function Page() {
  return (
    <div>
      <Header />
      <Suspense fallback={<Skeleton />}>
        <DataDisplay />
      </Suspense>
      <Footer />
    </div>
  )
}

async function DataDisplay() {
  const data = await fetchData() // only blocks this component
  return <div>{data.content}</div>
}
```
