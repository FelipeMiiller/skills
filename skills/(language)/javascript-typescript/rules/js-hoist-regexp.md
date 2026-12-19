# js-hoist-regexp

**Impact: MEDIUM | avoids recompiling**

## Hoist RegExp Creation Outside Loops

```typescript
// ❌ Compiled on every iteration
for (const text of texts) {
  if (/^\d{4}-\d{2}-\d{2}$/.test(text)) { ... }
}

// ✅ Compiled once
const dateRegex = /^\d{4}-\d{2}-\d{2}$/
for (const text of texts) {
  if (dateRegex.test(text)) { ... }
}
```
