# js-cache-function-results

**Impact: MEDIUM | memoize expensive calls**

## Cache Function Results in Module-Level Map

```typescript
// ❌ Computed every call
function getConfig(env: string) {
  return JSON.parse(process.env[env] || '{}')
}

// ✅ Cached
const configCache = new Map<string, Config>()
function getConfig(env: string): Config {
  if (!configCache.has(env)) {
    configCache.set(env, JSON.parse(process.env[env] || '{}'))
  }
  return configCache.get(env)!
}
```
