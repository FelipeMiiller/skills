# rendering-conditional-render

**Impact: MEDIUM | avoids subtle rendering bugs**

## Use Ternary, Not &&, for Conditionals

`&&` can render falsy values (0, false) as actual content.

```tsx
// ❌ If show=0, renders 0
{show && <Component />}

// ✅ Explicit
{show ? <Component /> : null}
```

Exception: safe when the left side is always boolean (`!!data && <Component />`).
