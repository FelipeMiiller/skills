# js-batch-dom-css

**Impact: MEDIUM | fewer reflows**

## Group CSS Changes via Classes

```tsx
// ❌ Multiple style mutations — multiple reflows
element.style.width = '100px'
element.style.height = '200px'
element.style.color = 'red'

// ✅ Single class change — one reflow
element.classList.add('expanded')
```
