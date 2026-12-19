# server-hoist-static-io

**Impact: MEDIUM | faster TTFB**

## Hoist Static I/O to Module Level

Static data (fonts, logos, config) fetched once, reused across requests.

```typescript
// ❌ Fetches on every request
async function Page() {
  const fonts = await fetchFonts()
  return <Layout fonts={fonts}>{children}</Layout>
}

// ✅ Fetched once at module load
const fonts = await fetchFonts() // top-level, outside component
function Page() {
  return <Layout fonts={fonts}>{children}</Layout>
}
```
