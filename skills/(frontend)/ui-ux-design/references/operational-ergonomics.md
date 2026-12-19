# Operational Ergonomics, Touch Targets & Keyboard Accelerators

> **Standards:** Fitts's Law + Nielsen Norman Heuristic #7 (Flexibility & Efficiency of Use) + Heuristic #1 (Visibility of System Status).  
> **Applies to:** High-frequency operational UIs, dashboards, editors, touch terminals, kiosks, and power-user workflows.

---

## 1. Touch Ergonomics & Fitts's Law

Acquisition time depends on target size and distance. For touch-enabled or high-speed interfaces:

1. **Minimum Touch Targets**:
   - Standard interactive controls: **≥ 44px × 44px**.
   - High-frequency primary actions (confirm, add, pay, submit): **48px – 56px height**.
   - Grid/tile selectors: **≥ 64px × 64px**.
   - Spacing (`gap`) between adjacent critical actions: **≥ 8px – 12px** to prevent mis-taps.
2. **Isolate Destructive Actions**:
   - Never place destructive actions ("Delete", "Cancel", "Reset") directly adjacent to or styled identically to primary progression actions ("Save", "Confirm", "Next").
   - Require confirmation dialogs or two-step confirmation for irreversible actions.
3. **Ergonomic Reach Zone**:
   - Anchor primary completion CTAs in predictable, low-effort positions (e.g., bottom-right on desktop/touch terminals, thumb zone on mobile).

---

## 2. Keyboard-First Accelerators

Power users and operators rely on keyboard navigation rather than pointer travel:

| Key | Canonical Role | Expected Behavior |
|---|---|---|
| `F1` / `?` | Shortcut Help | Opens a visual cheat-sheet of available shortcuts. |
| `F2` / `Cmd+Enter` | Primary Commit | Triggers the primary workflow action (save, confirm, checkout). |
| `F3` / `/` / `Cmd+K` | Focus Search | Immediately focuses the primary search or command input. |
| `Esc` | Dismiss / Clear | Closes the topmost modal/popover, or clears active selection. |
| `Enter` | Confirm / Select | Submits the focused input or selects the highlighted list item. |
| `↑` / `↓` | List Navigation | Moves active selection across table rows, menus, or search results. |

---

## 3. Continuous Input & Scanner Focus Loops

For workflows driven by rapid sequential input (barcodes, quick-entry lists, command palettes):

1. **Predictable Autofocus**:
   - Focus the primary input on mount (`autoFocus`).
   - Restore focus (`inputRef.current?.focus()`) after item submission or modal dismissal.
2. **Zero Input Drop**:
   - Avoid heavy synchronous re-renders on every keystroke.
   - Handle `Enter` immediately via `onKeyDown` when complete tokens/codes are entered instead of waiting on an artificial debounce.
3. **Immediate Feedback**:
   - Provide crisp visual confirmation (e.g., subtle border highlight `ring-2 ring-emerald-500/50 transition-all duration-300` or optional audio cue in terminal environments).

---

## 4. High-Legibility Numeric & Status Displays

When critical figures must be read at a glance or from a distance:
- Use `font-mono tabular-nums` so numbers align vertically and don't jitter on update.
- Scale primary totals/metrics (`text-3xl` to `text-5xl font-bold`) with high contrast (target 7:1).
