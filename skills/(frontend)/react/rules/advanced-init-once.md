# advanced-init-once

**Impact: LOW | initialization**

## Initialize App Once Per App Load

```typescript
// ❌ Called on every render
function App() {
  const config = loadConfig() // runs every render
  return <Layout config={config}>{children}</Layout>
}

// ✅ Module-level initialization
const config = loadConfig() // runs once
function App() {
  return <Layout config={config}>{children}</Layout>
}
```
