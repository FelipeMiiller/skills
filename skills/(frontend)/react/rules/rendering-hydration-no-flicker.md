# rendering-hydration-no-flicker

**Impact: MEDIUM | prevents hydration mismatch**

## Use Inline Script for Client-Only Data

Prevents flash of wrong content during hydration.

```tsx
// In layout.tsx
<script
  dangerouslySetInnerHTML={{
    __html: `window.__DATA__ = ${JSON.stringify(data)}`,
  }}
/>

// In client component
const data = window.__DATA__
```

Use for: user-specific data that shouldn't render SSR content first.
