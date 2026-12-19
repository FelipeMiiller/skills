# rendering-animate-svg-wrapper

**Impact: LOW | avoids animation bugs**

## Animate Wrapper div, Not SVG Element

```tsx
// ❌ Animation on SVG element
<svg style={{ transition: 'transform 200ms' }}>
  <rect />
</svg>

// ✅ Animate div wrapper
<div style={{ transition: 'transform 200ms' }}>
  <svg>
    <rect />
  </svg>
</div>
```
