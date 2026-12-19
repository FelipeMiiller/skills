# js-request-idle-callback

**Impact: LOW | defers non-critical work**

## Defer Non-Critical Work to Browser Idle Time

```typescript
// ❌ Heavy work blocks interaction
function processAll(items: Item[]) {
  items.forEach(item => processHeavy(item))
}

// ✅ Runs during browser idle time
function processAll(items: Item[]) {
  const queue = [...items]
  function processNext(deadline: IdleDeadline) {
    while (queue.length > 0 && deadline.timeRemaining() > 0) {
      processHeavy(queue.shift()!)
    }
    if (queue.length > 0) {
      requestIdleCallback(processNext)
    }
  }
  requestIdleCallback(processNext)
}
```
