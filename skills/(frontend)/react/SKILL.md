---
name: react
description: React 19 framework rules — composition patterns, hooks discipline, rerender/rendering rules, TanStack Query v5 usage, forms, state choices (Zustand client state vs React Query server cache), shadcn/ui, animations, error boundaries. Use when the user asks "como faço esse componente React", "React performance", "esse hook está certo", "rerender demais", or builds/reviews React components, hooks, or client state. Do NOT use for folder organization/data-layer architecture (use frontend-architecture), plain JavaScript/TypeScript language, async, or bundle rules (use javascript-typescript), server-only BFF code (use nextjs-bff), SEO (use nextjs-seo), or E2E tests (use qa-frontend-playwright).
metadata:
  author: Felipe Miiller
  version: '1.2.1'
---

# React (framework rules)

This skill is **the library**: how React must work so it stays correct and
fast. Do not invent patterns against the library — composition, hooks, and
rendering rules here exist because breaking them costs performance.
Organization (where files live, service/hook layers, fetch wrapper) belongs
to `frontend-architecture`; this skill assumes that structure. Plain
language rules (JS/TS idioms, async combinators, bundle/module loading)
belong to `javascript-typescript` — load only the piece a task needs.

## Cross-cutting rules

1. **Composition over boolean props.** Compound components with shared
   context; explicit variants over prop flags. `rules/comp-*.md`.
2. **Hooks discipline.** No effects for derived state (compute in render),
   functional setState, lazy initializers, refs for transient values.
   `rules/rerender-*.md`, `references/hooks.md`.
3. **Server state is React Query; client state is Zustand.** Never copy
   server data into Zustand/Context; never fetch in a component — consume
   the domain hook from `frontend-architecture`'s data layer. QueryKeys
   are a factory in the hook file (`xxxKeys.all/list/detail`), never
   `lib/constants`, never inline strings; auth/tenant-dependent queries
   gate with `enabled`, writes invalidate by the `xxxKeys.all` prefix.
   Context is legacy/exception only (compound-component local state),
   never the default shared-UI-state tier — that is Zustand.
4. **Native fetch only via the wrapper.** No axios; no raw `fetch()` in
   components/hooks (gate: `frontend-architecture`'s `lint_fetch.py`).
5. **Zod at boundaries:** forms and API contracts validated with Zod;
   types inferred from schemas, never hand-duplicated.
6. **Client-first; styling/accessibility defaults.** App screens are
   Client Components; Server Components only for SEO/public surfaces
   (placement: `frontend-architecture`, content: `nextjs-seo`). No inline
   styles, no CSS modules — Tailwind + `cn()`. Icon-only controls carry
   ARIA labels; interactive elements keep visible focus (`focus:ring`).
7. **Versions verified, never assumed:** read installed `react`,
   `@tanstack/react-query`, `zustand`, `zod` from `package.json`/lockfile
   before version-sensitive advice (React 19 APIs: `ref` as prop, `use()`).

## Lanes (load one reference, not the folder)

| Need | Load |
|---|---|
| Composition, compound components | `rules/_index.md` (comp-*) + `references/components.md` |
| Rerender/rendering audit | `rules/_index.md` by impact + `references/performance.md` |
| JS/TS idiom, async waterfall, bundle/module loading | `javascript-typescript` (load its one needed reference) |
| Hooks patterns | `references/hooks.md` |
| TanStack Query v5 | `references/react-query.md` |
| Forms + Zod | `references/forms.md` |
| State tiers, Zustand, Context exception | `references/state-management.md` |
| UI navigation consumption (`appRoutes`, Link/redirect/guards) | `references/ui-navigation.md` (registry placement/config: `frontend-architecture`) |
| Global dialog consumption | `references/hooks.md` (host `components/dialogs/`, provider `components/providers/`: `frontend-architecture`) |
| Animations, error boundaries, URL state | `references/animations.md`, `error-boundary.md`, `nuqs.md` |
| Component/unit testing | `references/testing.md` (E2E proof -> `qa-frontend-playwright`) |

Full rule index by impact: `rules/_index.md`. Server/API rules
(`rules/server-*.md`, `rules/async-api-routes.md`) are **classified, not
owned here**: they stay in the index only as a pointer — load them via
`nextjs-bff` (server modules/handlers/actions) or
`frontend-architecture` (placement/rendering decision), never as a React
client lane.

## Handoffs (by name)

**Redirect protocol (mandatory, every handoff):** name the sibling skill,
do not do its job, and end by offering to help with this skill's own lane
once that decision is made (e.g. "once frontend-architecture decides the
placement, I can build the component/hook inside it").

- Where files live, services/hooks layers, fetch wrapper -> `frontend-architecture`
- JavaScript/TypeScript language, async, bundle/module rules -> `javascript-typescript`
- Route Handlers, server modules, server actions -> `nextjs-bff`
- Metadata/sitemap/JSON-LD -> `nextjs-seo`
- E2E/integration tests of the real flow -> `qa-frontend-playwright`
- Final audit -> `qa-auditor-core`

## Examples

- "Modal with 6 boolean props" -> compound component (`Modal.Root/Trigger/
  Content`) with context interface `{state, actions, meta}`.
- "List rerenders on every keystroke" -> derived state in render, split
  components, memo only where the rule index says it pays.

## Error handling

- Error boundaries per route/feature; query errors surface through the
  hook's error state — never blank screen, never swallowed promise.
- Hydration mismatch: find the server/client divergence (dates, random,
  browser APIs in render); never silence with `suppressHydrationWarning`
  as a first resort.
