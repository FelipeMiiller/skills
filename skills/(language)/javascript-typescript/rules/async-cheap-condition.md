# async-cheap-condition

**Impact: HIGH | avoids unnecessary async work**

## Check Cheap Conditions Before Async Flags

Evaluate cheap sync conditions **first** — skip the async call when the compound condition can never be true.

```typescript
// ❌ Pays for async even when condition is false
const flag = await getFlag()
if (flag && someCondition) { ... }

// ✅ Async only when needed
if (someCondition) {
  const flag = await getFlag()
  if (flag) { ... }
}
```
