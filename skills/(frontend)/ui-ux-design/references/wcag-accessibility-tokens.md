# WCAG 2.2 Accessibility, Contrast Ratios & Semantic Tokens

> **Standards:** WCAG 2.2 (Level AA / AAA) + DTCG Design Tokens + Modern CSS / Tailwind.

---

## 1. Dark Mode Without Pure Black (`#000000`)

Pure `#000000` causes OLED smearing and harsh contrast fatigue during extended sessions. Use deep slate, zinc, or neutral surfaces with subtle border separation:

- **Main Background (`background`)**: `hsl(240 10% 3.9%)` (`#09090b`)
- **Card / Panel Surface (`card`)**: `hsl(240 5.9% 10%)` (`#18181b`)
- **Secondary / Hover (`muted`)**: `hsl(240 3.7% 15.9%)` (`#27272a`)
- **Structural Borders (`border`)**: `border-border/60` or `white/10`
- **Primary Text (`foreground`)**: `hsl(0 0% 98%)` (`#fafafa`)
- **Secondary Text (`muted-foreground`)**: `hsl(240 5% 64.9%)` (`#a1a1aa`)

---

## 2. WCAG 2.2 Contrast Ratios

| Element | Minimum (AA) | Recommended (AAA) | Notes |
|---|---|---|---|
| **Normal Text (< 18pt / 24px)** | 4.5 : 1 | 7.0 : 1 | `text-foreground` on `bg-background` |
| **Large Text (≥ 18pt or 14pt bold)** | 3.0 : 1 | 4.5 : 1 | Headings, KPIs |
| **UI Controls & Active Borders** | 3.0 : 1 | 3.0 : 1 | Inputs, focus rings, active states |
| **Critical Numeric / Financial Values** | 4.5 : 1 | 7.0 : 1 | High-contrast tabular/monospace figures |
| **Status Badges** | 4.5 : 1 | 7.0 : 1 | Tinted background + high-contrast text |

### Accessible Status Badges
```tsx
// Success
<Badge className="bg-emerald-500/15 text-emerald-700 dark:text-emerald-400 border border-emerald-500/30 font-medium">
  Active
</Badge>

// Warning
<Badge className="bg-amber-500/15 text-amber-800 dark:text-amber-300 border border-amber-500/30 font-medium">
  Pending
</Badge>

// Error / Destructive
<Badge className="bg-destructive/15 text-destructive dark:text-red-400 border border-destructive/30 font-medium">
  Failed
</Badge>
```

---

## 3. Visible Focus & Keyboard Navigation

Never remove `outline` without providing an explicit, high-contrast replacement:

```css
focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background
```

Mandatory rules:
1. Every interactive element (`button`, `input`, `select`, `a`) must be reachable via `Tab` in natural reading order.
2. Icon-only buttons **must** have a descriptive `aria-label`:
   ```tsx
   <Button variant="ghost" size="icon" aria-label="Remove item" onClick={onRemove}>
     <Trash2 className="h-4 w-4 text-destructive" />
   </Button>
   ```
3. Announce dynamic status updates (cart changes, async completion, network alerts) with `aria-live="polite"` (`role="status"`) or `aria-live="assertive"` (`role="alert"`).

---

## 4. Preventing Cumulative Layout Shift (CLS < 0.1)

- Reserve space for media with explicit `aspect-ratio` or `width`/`height`.
- Render `<Skeleton>` placeholders matching the approximate dimensions of incoming content instead of blank screens or sudden jumps.
