# js-set-map-lookups

**Impact: MEDIUM | O(1) lookups**

## Use Set/Map for O(1) Lookups

```typescript
// ❌ O(n) — scans array each time
if (allowedEmails.includes(email)) { ... }

// ✅ O(1) — hash lookup
const allowedSet = new Set(allowedEmails)
if (allowedSet.has(email)) { ... }
```
