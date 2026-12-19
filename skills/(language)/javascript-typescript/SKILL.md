---
name: javascript-typescript
description: JavaScript/TypeScript language rules — async combinators and waterfalls, bundle/module loading, collections and iteration idioms, browser storage/listeners, strict type modeling (unknown, discriminated unions, satisfies). Use when the user asks "otimiza esse JavaScript", "esse TypeScript está certo", "Promise.all ou allSettled", "any ou unknown", or writes/reviews framework-free JS/TS, async code, imports, or types. Do NOT use for React components/hooks/rerender (use react), folder/data-layer organization (use frontend-architecture), Next server modules (use nextjs-bff), or UI design (use ui-ux-design).
metadata:
  author: Felipe Miiller
  version: '1.0.1'
---

# JavaScript / TypeScript (language rules)

The language layer, framework-free: idioms that hold in browser, Node,
React, or Nest code alike. Lean core — load **one** reference/rule piece
per task, never the whole folder. A coordinator delegating passes this
pointer plus only the needed reference.

## Cross-cutting rules

1. **Independent async runs in parallel; partial failure is explicit.**
   `Promise.all` only when every result is required; `allSettled` when
   partial results matter; start promises early, await late.
   `rules/async-*.md`, `references/async-and-bundle.md`.
2. **Cancellation is a signal, not a flag.** Pass `AbortSignal`
   (caller signal composed with timeout) into fetch/listeners; aborted
   work stops, it does not finish in background.
3. **Collections match the lookup.** Repeated membership/lookup means
   `Set`/`Map` built once, not `includes`/`find` in a loop; one pass
   beats chained filter+map when the list is hot. `rules/js-*.md`.
4. **Imports are a bundle decision.** Direct imports over barrels,
   dynamic `import()` for heavy/rare modules, statically analyzable
   paths. `rules/bundle-*.md`.
5. **Types model reality, never silence it.** `strict` on; `unknown`
   at boundaries narrowed before use, never `any` leaking inward;
   discriminated unions over bags of optional fields; `satisfies`
   checks shape without widening; `as` only where the checker cannot
   express the fact. `references/typescript-modeling.md`.
6. **Validate at boundaries, infer inside.** External data (JSON, env,
   storage) is parsed/validated once (Zod where the project uses it);
   internal types are inferred, not hand-duplicated.
7. **Versions verified, never assumed:** read installed `typescript`
   and runtime (Node/browser target) from `package.json`/lockfile and
   `tsconfig` before version-sensitive advice.

## Lanes (load one piece, not the folder)

| Need | Load |
|---|---|
| Async waterfall, combinators, cancellation | `references/async-and-bundle.md` + `rules/async-*.md` |
| Bundle size, imports, lazy modules | `references/async-and-bundle.md` + `rules/bundle-*.md` |
| Iteration, lookups, caching idioms | `rules/_index.md` (js-*) |
| Storage schema, passive listeners, resource hints | `rules/client-*.md`, `rules/rendering-*.md` here |
| Type modeling, tsconfig strictness | `references/typescript-modeling.md` |

Full rule index: `rules/_index.md`.

## Handoffs (by name)

**Redirect protocol (mandatory, every handoff):** name the sibling skill,
do not do its job, and end by offering to help with this skill's own lane
once that decision is made.

- React components, hooks, rerender, state tiers -> `react`
- Where files live, services/hooks layers, fetch wrapper -> `frontend-architecture`
- Route Handlers, server modules, server actions -> `nextjs-bff`
- Visual design, accessibility craft -> `ui-ux-design`
- Final audit -> `qa-auditor-core`

## Examples

- "Three sequential awaits, independent" -> start all, `Promise.all`;
  if one may fail alone, `allSettled` + per-result handling.
- "`data: any` from JSON.parse" -> `unknown`, validate at boundary,
  discriminated union for the states that follow.

## Error handling

- Never swallow a rejection: handle, wrap with `cause`, or let it
  propagate typed — no empty catch, no floating promise.
- Abort is not an error to report to the user; distinguish
  `AbortError`/timeout from real failure before surfacing.
