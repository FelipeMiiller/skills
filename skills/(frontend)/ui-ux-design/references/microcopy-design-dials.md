# Microcopy, Empty States & Design Dials

> **Standards:** Human-Centered UX Writing + Guided Empty States + Dynamic Design Dials.

---

## 1. UX Writing Principles

Words are design material. Write from the **end user's side of the screen**—name things by what people recognize and control, never by internal architecture or HTTP/DB jargon.

### Conversion Table: System Jargon → Human Copy

| ❌ Avoid (Technical / Passive) | ✅ Prefer (Actionable / Human) | Context |
|---|---|---|
| "Submit form" | "Save changes" | Primary form CTA |
| "Invalid payload" | "Enter a valid email address." | Inline validation |
| "Resource ID (UUID)" | "Assigned owner" / "Project" | Form label |
| "HTTP 409 Conflict" | "An item with this code already exists." | Toast / error banner |
| "Operation completed" | "Published! Your changes are now live." | Success toast (matches CTA verb) |
| "No records found" | "No projects yet. Create your first one to get started." | Empty state |
| "Error 500 Internal Server Error" | "We couldn't save your changes. Check your connection and try again." | Error recovery |

Rules:
- **Active voice**: Controls state exactly what happens ("Publish", "Export CSV", "Delete account").
- **Consistent vocabulary**: The button verb matches the confirmation toast ("Publish" → "Published").
- **Inline errors**: Place validation messages directly beneath the offending input (`text-xs text-destructive`).
- **Actionable failures**: Errors explain what happened and how to recover—no apologies, no vague "Something went wrong".

---

## 2. Guided Empty States

An empty state is never a blank void. It must:
1. **Explain** why nothing is here.
2. **Educate** what this view is for.
3. **Invite action** with a clear primary CTA.

```tsx
import { FolderPlus } from "lucide-react";
import { Button } from "@/components/ui/button";

interface EmptyStateProps {
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
}

export function EmptyState({ title, description, actionLabel, onAction }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center p-12 text-center rounded-xl border border-dashed border-border/60 bg-muted/20">
      <div className="h-14 w-14 rounded-full bg-primary/10 flex items-center justify-center text-primary mb-4">
        <FolderPlus className="h-7 w-7" />
      </div>
      <h3 className="text-lg font-semibold tracking-tight text-foreground">{title}</h3>
      <p className="text-sm text-muted-foreground max-w-sm mt-1 mb-6">{description}</p>
      {onAction && actionLabel && (
        <Button onClick={onAction}>{actionLabel}</Button>
      )}
    </div>
  );
}
```

---

## 3. Calibrating Interfaces with Design Dials

| Surface Type | `VISUAL_DENSITY` (1–10) | `MOTION_INTENSITY` (1–10) | `KEYBOARD_PRIORITY` (1–10) | Rationale |
|---|---|---|---|---|
| **Marketing / Landing** | **3–4** (Generous whitespace) | **6–8** (Expressive reveals) | **3** (Standard tab/scroll) | Narrative pacing and visual impact. |
| **Forms & Settings** | **6** (Comfortable spacing) | **4** (Smooth dialogs) | **6** (`Tab` + `Enter` submit) | Error prevention and low cognitive load. |
| **Data-Dense Dashboard** | **8** (Compact 44px rows) | **3** (Crisp 150ms hover/state) | **7** (Table nav & filters) | High scanability across many records. |
| **Operational Terminal / POS** | **9** (Dense, large key metrics) | **2** (Minimal, ≤ 100ms) | **10** (`F1`–`F12`, autofocus loop) | Maximum speed; zero animation lag. |
