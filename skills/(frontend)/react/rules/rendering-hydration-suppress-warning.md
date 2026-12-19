# rendering-hydration-suppress-warning

**Impact: LOW | suppress expected mismatches**

## Suppress Expected Hydration Mismatches

For time-based content that differs between SSR and client.

```tsx
// ❌ Hydration mismatch warning
<span>{new Date().toLocaleTimeString()}</span>

// ✅ Suppress with suppressHydrationWarning
<span suppressHydrationWarning>
  {typeof window !== 'undefined' ? new Date().toLocaleTimeString() : ''}
</span>
```

Use sparingly — only for truly unavoidable mismatches.
