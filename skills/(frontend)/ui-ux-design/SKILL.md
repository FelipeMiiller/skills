---
name: ui-ux-design
description: UI/UX design direction and craft — visual identity, layout, typography, color, motion, accessibility (WCAG 2.2), design-system search, critique/audit/polish playbooks. Use when the user asks "deixa bonito", "tá feio", "melhora essa tela", "design dessa landing", "acessibilidade dessa tela", or wants a screen designed, redesigned, critiqued, or polished. Do NOT use for React library/performance rules (use react), folder/data-layer organization (use frontend-architecture), SEO metadata (use nextjs-seo), E2E/visual-regression proof (use qa-frontend-playwright), or consolidating project docs (use living-docs).
license: Apache-2.0 AND MIT
metadata:
  author: pbakaus (impeccable); Next Level Builder (UI/UX Pro Max); improvements by Felipe Miiller
  version: '1.1.0'
---

# UI/UX Design & Engineering

A unified, project-agnostic discipline for designing, building, critiquing, and polishing interfaces—from marketing pages and editorial docs to data-dense dashboards, SaaS apps, mobile apps, and high-frequency operational terminals.

Work as both a **design director** (distinctive visual POV, grounded in the subject) and a **principal UI engineer** (WCAG 2.2 accessibility, zero-jargon ergonomics, resilient layout, verified output).

---

## 1. Surface Modes

Choose the mode from the **requested surface**, not the overall product:

| Mode | Visitor Goal | Ambition & Execution |
|---|---|---|
| **Persuade** | Decide and act (landing pages, marketing, pricing, campaigns) | Full creative commitment: bold, distinct POV, real imagery, deliberate hero thesis. |
| **Operate** | Complete a task (dashboards, editors, admin, settings, POS/terminals) | Precision, scanability, consistency, keyboard/touch ergonomics, familiar patterns. |
| **Read** | Understand something (docs, guides, articles, changelogs, help) | Structure for comprehension, generous rhythm, effortless reading experience. |
| **Experience** | Immerse in the artifact (portfolios, galleries, showcases) | Artifact leads from the first viewport; the chrome recedes. |

See [reference/new-work.md](reference/new-work.md) and [reference/operate.md](reference/operate.md) for deep guidance.

---

## 2. Core Design Principles

1. **Ground it in the subject**: Pin down the concrete subject, audience, and the surface's single job. Draw palette, typography, materials, and layout from the subject's own world—never from generic templates.
2. **Avoid AI defaults**: Unless the brief explicitly asks for them, do not default to (a) warm cream + high-contrast serif + terracotta, (b) near-black + single acid-green/vermilion accent, or (c) broadsheet hairline grids.
3. **Typography carries personality**: Pair display and body faces intentionally with a clear scale, deliberate weights, and spacing.
4. **Structure is information**: Dividers, numbering (`01 / 02`), eyebrows, and badges must encode real meaning, never empty decoration.
5. **Spend boldness in one place**: Pick one memorable signature element and keep everything around it disciplined. Cut any decoration that doesn't serve the brief.
6. **The brief wins**: Honor pinned aesthetics, eras, materials, fonts, and brand palettes even when they conflict with general pattern warnings.

---

## 3. Non-Negotiable Craft Floor (Universal UX & Engineering Rules)

### 3.1 Priority Matrix (1 → 10)

| Priority | Category | Impact | Key Must-Haves | Anti-Patterns to Avoid |
|---|---|---|---|---|
| 1 | **Accessibility** | CRITICAL | Contrast ≥ 4.5:1 (3:1 large, 7:1 critical numbers), keyboard nav, `focus-visible` rings, `aria-label` on icon-only controls | Removing focus outlines, icon buttons without labels |
| 2 | **Touch & Interaction** | CRITICAL | Min 44×44px targets (48–56px for touch terminals), 8px+ gap, explicit loading feedback | Hover-only affordances, 0ms instant state jumps |
| 3 | **Performance & CLS** | HIGH | `CLS < 0.1`, `<Skeleton>` matching final dimensions, fixed `aspect-ratio`, WebP/AVIF, lazy loading | Blank flashes, layout thrashing, shifting content |
| 4 | **Human-First Identifiers** | HIGH | Resolve internal IDs/UUIDs to human labels (Name, Code, Email, SKU); plain user-facing copy | Exposing raw UUIDs, internal engineering jargon (ADR numbers, HTTP headers like `x-tenant-id`, framework decorators, internal theme codenames), SQL/stack traces, or bare "Error 500" |
| 5 | **Layout & Responsive** | HIGH | Mobile-first breakpoints, viewport meta, no horizontal scroll | Fixed-px containers causing overflow, disabled zoom |
| 6 | **Dark Mode & Color** | MEDIUM | Semantic color tokens (`primary`, `background`, `card`, `muted`, `destructive`, `success`, `warning`); no pure `#000000` dark surfaces | Raw hex in components, `#000000` OLED smearing, gray-on-gray |
| 7 | **Motion** | MEDIUM | Context-aware timing, `prefers-reduced-motion` respected, GPU-composited properties | Animating `width`/`height`, uniform duration everywhere |
| 8 | **Forms & Feedback** | MEDIUM | Visible `<label>`, inline validation near field, active-voice CTAs, guided empty states, ATM cent-by-cent currency mask | Placeholder-only labels, top-only error dumps, raw `type="number"` float currency inputs |
| 9 | **Navigation** | HIGH | Semantic `<Link>`/`<a>` for routes, predictable back behavior, deep linking | Div-onClick navigation, overloaded nav (>5 mobile tabs) |
| 10 | **Charts & Data** | LOW | Legends, tooltips, accessible palettes, tabular numerals (`font-mono` / `tabular-nums`) | Color-only meaning |

### 3.2 Monetary Inputs — ATM / Right-to-Left Mask (Mandatory)

- **Component Discipline:** Every monetary input field MUST use an ATM-style right-to-left cent-by-cent input mask (e.g., `<CurrencyInput />`) — NEVER raw `<input type="number" step="0.01">` or free-form float text parsing.
- **Behavior:** Digits enter right-to-left shifting decimal places by cents (`1` → `0,01`, `12` → `0,12`, `125` → `1,25`, `1250` → `12,50`, `125000` → `1.250,00`); `Backspace` deletes the rightmost digit (`12,50` → `1,25` → `0,12` → `0,01` → `0,00`). Lock the caret at the end on `ArrowLeft`/`ArrowUp`/`ArrowDown`/`Home` so mid-string cursor moves cannot scramble cent order.
- **Data Contract:** State and form submission MUST remain in integer cents (`number`, zero IEEE-754 float arithmetic). Display formatted currency (e.g., `pt-BR` `1.250,00`) with a currency prefix (`R$` inside an adornment or label), `inputMode="numeric"`, `tabular-nums`, and right-aligned or crisp numeric/mono typography.
- **Paste & Resilience:** Parse pasted values with pure integer-string parsing (NEVER `parseFloat` or blind `\D` stripping that turns `"12.5"` into `125` or `"-10,00"` into `+1000`). Reject negative signs anywhere, avoid `NaN`, and clamp to a safe upper bound.

---

## 4. Design Dials & Surface Archetypes

Calibrate intensity per surface using three 1–10 dials:

```
VISUAL_DENSITY:    [ 1 ── 5 ── 10 ]  (4: Marketing/Landing, 6: Forms/Settings, 8–9: Dashboards/Terminals)
MOTION_INTENSITY:  [ 1 ── 5 ── 10 ]  (1: Reduced/Accessible, 3: 150ms micro-transitions, 8: Expressive choreography)
KEYBOARD_PRIORITY: [ 1 ── 5 ── 10 ]  (5: Standard web, 8–10: Power tools, editors, operational terminals)
```

### Surface Archetypes
- **High-Frequency Operational / Terminal UI**: Touch targets 48–56px (`gap-2`/`gap-3`), continuous primary input autofocus loop, predictable `F1`–`F12` / `Esc` / `Enter` shortcuts, isolated destructive actions, high-contrast tabular numbers readable at arm's length.
- **Data-Dense Dashboard / Backoffice**: Strict 4pt/8pt spacing grid, semantic `<Link>` quick actions, inline or lightweight bulk editing, focused dialogs with sticky footers and zero horizontal scroll.
- **Content / Marketing / Showcase**: Strong hero thesis, expressive type pairing, generous whitespace, purposeful scroll/load choreography.

---

## 5. Workflow: Search → Plan → Build → Verify

### Step 1: Gather Context & Design Intelligence
1. **Detect the project stack** from `package.json`, `pubspec.yaml`, `*.xcodeproj`, `composer.json`, etc. Never assume a stack.
2. **Load project context (if available)**:
   - Run `<skill-base-dir>/scripts/impeccable context --target <path>` once per session if `PRODUCT.md` / `DESIGN.md` exist or when executing an Impeccable command playbook. If the launcher is unavailable, read `PRODUCT.md` and `DESIGN.md` directly and continue.
3. **Query the local Design Intelligence DB** (`<skill-base-dir>/scripts/search.py`, Python 3, zero external deps):
   - **New surface / system-wide direction**:
     ```bash
     python3 "<skill-base-dir>/scripts/search.py" "<product_type> <industry> <keywords>" --design-system -p "Project Name"
     ```
     Optional dials: `--variance <1-10> --motion <1-10> --density <1-10>`.
     Persist Master + per-page overrides: add `--persist --output-dir "<project-root>"` (creates `design-system/<slug>/MASTER.md` and `pages/`). Read existing `MASTER.md` before regenerating; never pass `--force` without explicit user approval.
   - **Focused UX / domain concern**:
     ```bash
     python3 "<skill-base-dir>/scripts/search.py" "<2-5 terms>" --domain <product|style|color|sanzo|typography|google-fonts|chart|ux|landing|icons|gsap|react|web>
     ```
     Use `--domain sanzo` for curated 2-, 3-, and 4-color harmonies from Sanzo Wada's *Dictionary of Color Combinations* (read [references/sanzo-wada-palettes.md](references/sanzo-wada-palettes.md) before mapping a harmony into Light/Dark UI tokens).
   - **Stack implementation**:
     ```bash
     python3 "<skill-base-dir>/scripts/search.py" "<2-5 terms>" --stack <react|nextjs|vue|svelte|astro|nuxtjs|nuxt-ui|angular|laravel|swiftui|react-native|flutter|jetpack-compose|html-tailwind|shadcn|threejs|...>
     ```
   - *Query Contract*: One dominant intent per query, 2–5 meaningful terms. Retry once with a narrower query if 0 results; if still empty, fall back to Section 3 and explicitly note it's a built-in default.

### Step 2: Two-Pass Design Plan
1. **Brainstorm a compact token system**:
   - **Color**: 4–6 named hex/semantic values (background, surface, primary, muted, semantic states).
   - **Typography**: 2+ roles (characterful display + readable body + optional mono/utility).
   - **Layout**: One-sentence concept + ASCII wireframe.
   - **Signature**: The single memorable element embodying the brief.
2. **Self-critique before coding**: If any part reads like a generic default for any similar app, revise it and note why.

### Step 3: Craft Floor & Implementation
- Read [reference/craft-floor.md](reference/craft-floor.md) immediately before writing UI code.
- **UX Writing**: Write from the user's side of the screen. Use active voice ("Save changes", not "Submit"), consistent action names across buttons and toasts, inline field errors, and empty states that explain + educate + offer a primary CTA.
- Watch CSS specificity so utility/layout classes don't cancel each other.

### Step 4: Verify & Pre-Delivery QA Gate
- Inspect the rendered result at shipped viewports (mobile 375px, tablet 768px, desktop 1440px; or `<skill-base-dir>/scripts/impeccable shot <page>`).
- **Pre-Delivery Checklist**:
  - [ ] No raw UUIDs, internal technical IDs, or internal engineering jargon (ADR numbers, HTTP headers like `x-tenant-id`, framework decorators, internal theme codenames) exposed in visible UI copy.
  - [ ] Contrast verified in Light & Dark modes (no `#000000` dark surfaces).
  - [ ] Full keyboard navigation (`Tab` / `Shift+Tab`, `Esc`, visible focus rings) and `aria-label` on icon-only buttons.
  - [ ] `<Skeleton>` placeholders and fixed `aspect-ratio` prevent layout shift (`CLS < 0.1`).
  - [ ] Async actions show loading indicators and disable duplicate submits.
  - [ ] Responsive with zero unintended horizontal scroll.
  - [ ] `prefers-reduced-motion` respected.
  - [ ] Monetary inputs use an ATM right-to-left cent-by-cent mask (`<CurrencyInput />`) backed by integer cents (`inputMode="numeric"`, `tabular-nums`), never raw `type="number"`.

---

## 6. Command Playbooks (On-Demand)

When the user requests (explicitly or implicitly) one of these workflows, load its playbook from `reference/<command>.md` (or `.native.md` on native iOS/Android):

| Command | Category | Purpose | Reference |
|---|---|---|---|
| `shape` | Build | Plan UX/UI before writing code | [reference/shape.md](reference/shape.md) |
| `init` | Build | Capture durable product context in `PRODUCT.md` | [reference/init.md](reference/init.md) |
| `document` | Build | Generate `DESIGN.md` from existing code | [reference/document.md](reference/document.md) |
| `extract` | Build | Pull reusable tokens & components into design system | [reference/extract.md](reference/extract.md) |
| `critique` | Evaluate | UX design review with heuristic scoring | [reference/critique.md](reference/critique.md) |
| `audit` | Evaluate | Technical quality checks (a11y, perf, responsive) | [reference/audit.md](reference/audit.md) · [native](reference/audit.native.md) |
| `polish` | Refine | Final quality pass before shipping | [reference/polish.md](reference/polish.md) |
| `bolder` / `quieter` | Refine | Amplify bland UI or tone down overstimulating UI | [reference/bolder.md](reference/bolder.md) · [reference/quieter.md](reference/quieter.md) |
| `distill` / `harden` | Refine | Strip complexity / harden errors, i18n, edge cases | [reference/distill.md](reference/distill.md) · [reference/harden.md](reference/harden.md) |
| `onboard` | Refine | First-run flows, empty states, activation | [reference/onboard.md](reference/onboard.md) |
| `animate` / `colorize` / `typeset` / `layout` / `delight` / `overdrive` | Enhance | Targeted motion, color, typography, layout, delight, or push | [reference/animate.md](reference/animate.md), [colorize](reference/colorize.md), [typeset](reference/typeset.md), [layout](reference/layout.md), [delight](reference/delight.md), [overdrive](reference/overdrive.md) |
| `clarify` / `adapt` / `optimize` | Fix | UX copy, responsive adaptation, UI performance | [reference/clarify.md](reference/clarify.md), [adapt](reference/adapt.md), [optimize](reference/optimize.md) |
| `live` / `generate` | Iterate | Live browser variant picking / generating alternatives | [reference/live.md](reference/live.md) · [reference/generate.md](reference/generate.md) |

---

## 7. Deep-Dive References

- **UX Rules & Pre-Delivery Polish**: [references/quick-reference.md](references/quick-reference.md) (119 UX guidelines) & [references/pro-rules.md](references/pro-rules.md)
- **Human-First Identifiers**: [references/human-first-identifiers.md](references/human-first-identifiers.md)
- **Operational Ergonomics & Shortcuts**: [references/operational-ergonomics.md](references/operational-ergonomics.md)
- **WCAG 2.2 & Semantic Tokens**: [references/wcag-accessibility-tokens.md](references/wcag-accessibility-tokens.md)
- **Sanzo Wada Curated Color Harmonies** (read when using `--domain sanzo` to translate curated 2/3/4-color harmonies into WCAG-safe UI tokens): [references/sanzo-wada-palettes.md](references/sanzo-wada-palettes.md)
- **Microcopy, Empty States & Design Dials**: [references/microcopy-design-dials.md](references/microcopy-design-dials.md)

---

## Boundaries (handoffs)

This skill owns **how the interface looks, reads, and feels**: direction,
hierarchy, tokens, typography, color, motion, microcopy, accessibility.
It does not own the code structure around it:

- React composition/hooks/performance/forms/state -> `react`.
- Where files live, data layers, fetch wrapper, config -> `frontend-architecture`.
- Metadata/sitemap/robots/indexing -> `nextjs-seo` (public surfaces only).
- E2E proof, screenshot/axe regression gates -> `qa-frontend-playwright`.
- Consolidating finished specs/ADRs into project docs -> `living-docs`
  (this skill's `PRODUCT.md`/`DESIGN.md` are design context, not living docs).

## Launcher security

`scripts/impeccable` is a shell launcher: on first use it downloads a native
engine binary from `github.com/pbakaus/impeccable` releases and caches it.
Reviewed 2026-12-19: download is **fail-closed** — no recorded sha256 in
`scripts/engine-checksums.txt`, no download; checksum mismatch refuses;
no sha256 tool refuses. `IMPECCABLE_DOWNLOAD_BASE` can override the origin,
so never set it to an untrusted mirror. No `allowed-tools` auto-approval is
declared: running the launcher (and any `npx impeccable`) needs the host's
normal approval. If the launcher is unavailable or refused, read
`PRODUCT.md`/`DESIGN.md` directly and continue — design work never blocks
on the binary. Installed path convention: `.agents/skills/ui-ux-design/`.

## Deterministic gate

Before delivering UI code, run the bundled lint on changed files:

```bash
python3 "<skill-base-dir>/scripts/lint_design.py" <files-or-dirs>
```

It flags removed focus outlines, raw hex in components (tokens instead),
touch targets under 44px, low-contrast color/background pairs, animation
without `prefers-reduced-motion`, raw UUIDs in UI, and `<img>` without alt.
Fix findings or state why each is intentional; never silence by deleting
the check. Data files (`data/*.csv`, font/icon catalogs) are searched
on demand by `scripts/search.py` — never load them into context wholesale.

## Examples

- "Tá feio esse dashboard, melhora aí" -> Operate mode: load
  `reference/polish.md` + `reference/craft-floor.md`, keep identity, fix
  hierarchy/spacing/contrast, verify at 375/768/1440, run `lint_design.py`.
- "Cria a landing do produto X" -> Persuade mode: search design system
  (`scripts/search.py --design-system`), two-pass plan, signature element,
  then build; SEO metadata handed to `nextjs-seo`.
- "Acessibilidade dessa tela tá ruim" -> `reference/audit.md` scoring,
  contrast/keyboard/focus fixes first, proof via `qa-frontend-playwright`.

## Error handling

- Launcher download refused/fails -> do not retry in a loop; read
  `PRODUCT.md`/`DESIGN.md` directly, note context was loaded manually.
- `search.py` returns 0 results -> retry once narrower; still empty, fall
  back to Section 3 craft floor and say it is a built-in default.
- Brief conflicts with a pattern warning -> the brief wins; note the
  conflict once, do not redesign against pinned brand decisions.
- Contrast/target cannot reach the floor (brand color, dense terminal) ->
  report the measured value and the tradeoff; never claim AA unverified.
