# Sanzo Wada Curated Color Harmonies (`--domain sanzo`)

Load this reference when selecting distinctive, non-generic color harmonies from the bundled Sanzo Wada dataset (*A Dictionary of Color Combinations* — 159 base colors, 348 curated 2-, 3-, and 4-color combinations).

## When to Use `sanzo` vs. `color`

| Need | Domain | Why |
|---|---|---|
| Full semantic UI token set by product vertical (SaaS, fintech, healthcare, ERP) | `--domain color` | Returns ready-to-use semantic tokens (`Primary`, `Background`, `Card`, `Muted`, `Destructive`, `Ring`). |
| Distinctive brand, editorial, storefront, or custom palette direction (escaping generic AI/Tailwind defaults) | `--domain sanzo` | Returns historically proven 2-, 3-, or 4-color harmonies with pre-computed color families, temperature, and best WCAG contrast pair. |

## Querying the Dataset

```bash
python3 "<skill-base-dir>/scripts/search.py" "<hue/mood/size>" --domain sanzo
```

Good query patterns (2–5 terms):
- By hue + size: `"blue slate 3-color"`, `"olive warm 2-color"`, `"teal pink 4-color"`
- By tone + temperature: `"muted cool 3-color"`, `"deep warm 2-color"`, `"pastel green"`
- By combination ID or color name: `"SW-125"`, `"Dark Tyrian Blue"`, `"Raw Sienna"`

## Translating a Sanzo Wada Harmony into UI Tokens

Historical print harmonies are pigment combinations, not full UI surface systems. Never dump all 3–4 colors onto backgrounds and text indiscriminately:

1. **Keep UI surfaces neutral**: Use tinted near-white / cool-or-warm slate surfaces in Light mode and deep slate (`#0B1120`–`#18181B`, never `#000000`) in Dark mode.
2. **Assign clear semantic roles**:
   - **Primary / Brand Anchor**: Pick the highest-character dark or mid-saturated color from the combination; adjust lightness if needed so text on it reaches **≥ 4.5:1** (`WCAG AA`).
   - **Secondary / Accent**: Use the second color sparingly (badges, highlights, charts, active states, editorial accents).
   - **Supporting Tint** (3- or 4-color combos): Tint at 8–15% opacity (or composite over the surface) for subtle callouts, tags, or illustration accents.
3. **Never compromise semantic states**: Keep `destructive`, `success`, and `warning` unmistakably readable and distinct from decorative brand accents.
4. **Verify contrast**: Check the `Best WCAG Pair` field returned by `search.py`. If a pair is `decorative-only (<3:1)`, do not place one as text on top of the other — pair each with a neutral light or dark surface instead.

## Regenerating the CSV

`data/sanzo-wada.csv` is generated deterministically from `data/colors.json` (stdlib-only):

```bash
python3 "<skill-base-dir>/scripts/build_sanzo_csv.py"
```
