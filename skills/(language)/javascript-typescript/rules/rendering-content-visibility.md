# rendering-content-visibility

**Impact: MEDIUM | faster rendering of long lists**

## Use content-visibility for Long Lists

Browser skips rendering off-screen content.

```tsx
// ✅ Browser skips off-screen items
<div style={{ contentVisibility: 'auto' }}>
  {items.map(item => <LargeRow key={item.id} item={item} />)}
</div>
```
