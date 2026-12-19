# client-passive-event-listeners

**Impact: MEDIUM | scroll stays smooth**

## Use Passive Event Listeners for Scroll

```tsx
// ❌ Blocks scroll
window.addEventListener('scroll', handler)

// ✅ Doesn't block scroll
window.addEventListener('scroll', handler, { passive: true })
```

Always use passive for scroll, touch, and wheel events.
