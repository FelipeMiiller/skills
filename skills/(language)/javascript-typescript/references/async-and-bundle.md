# Async and bundle (language layer)

Load condition: async waterfall/combinator/cancellation or
import/bundle/module-loading question. Rule files in `../rules/`
(`async-*`, `bundle-*`) carry the per-rule detail; this piece is the
decision index.

## Async decisions

- All results required, fail fast: `Promise.all` — siblings keep
  running after first rejection unless cancelled via shared signal.
- Every outcome matters / partial success acceptable:
  `Promise.allSettled`, handle each `{status, value|reason}`.
- First success wins: `Promise.any` (rejects `AggregateError`).
- Partial dependencies: start every promise immediately, await in
  dependency order (`rules/async-dependencies.md`).
- Cheap sync guard first; defer `await` into the branch that uses it.
- Cancellation: one `AbortController` per unit of work; compose caller
  signal + `AbortSignal.timeout(ms)` where supported; pass the signal
  to fetch and `addEventListener(..., {signal})` so listeners die with
  the work. Check runtime support before recommending newer helpers.

## Bundle / module decisions

- Barrel imports pull whole libraries into the graph: import the
  source file directly (`rules/bundle-barrel-imports.md`).
- Heavy or rarely used module: dynamic `import()` at the point of
  need; preload on intent (hover/focus/route proximity), not eagerly.
- Dynamic paths the bundler cannot analyze widen the traced file set:
  keep paths explicit and enumerable.
- Third-party non-critical code loads after first interaction/idle
  (`requestIdleCallback` where supported), never blocking first paint.
- Framework lazy-component APIs (React `lazy`, Next `dynamic`) are
  the framework lane: `react` / `frontend-architecture` decide
  placement; the module split itself is decided here.
