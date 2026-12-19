# rendering-script-defer-async

**Impact: MEDIUM | faster page load**

## Use defer or async on Script Tags

```tsx
// ❌ Blocks HTML parsing
<script src="analytics.js" />

// ✅ Downloads in parallel, executes after parse
<script src="analytics.js" defer />

// ✅ Downloads in parallel, executes when ready (may block)
<script src="analytics.js" async />
```
