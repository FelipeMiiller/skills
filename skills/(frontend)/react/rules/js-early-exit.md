# js-early-exit

**Impact: LOW | cleaner code**

## Return Early from Functions

```typescript
// ❌ Deep nesting
function process(data: Data) {
  if (data) {
    if (data.valid) {
      if (data.items.length > 0) {
        // ...
      }
    }
  }
}

// ✅ Early returns
function process(data: Data) {
  if (!data) return
  if (!data.valid) return
  if (data.items.length === 0) return
  // ...
}
```
