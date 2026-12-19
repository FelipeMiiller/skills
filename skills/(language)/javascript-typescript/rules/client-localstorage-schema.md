# client-localstorage-schema

**Impact: MEDIUM | prevents stale data bugs**

## Version and Validate localStorage Data

```typescript
const STORAGE_KEY = 'app_state'
const STORAGE_VERSION = 1

function saveState(state: AppState) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify({
    version: STORAGE_VERSION,
    data: state,
  }))
}

function loadState(): AppState | null {
  const raw = localStorage.getItem(STORAGE_KEY)
  if (!raw) return null
  const parsed = JSON.parse(raw)
  if (parsed.version !== STORAGE_VERSION) return null
  return parsed.data
}
```
