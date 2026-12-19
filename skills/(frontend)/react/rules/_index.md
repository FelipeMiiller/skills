# Rules Index

> JavaScript/TypeScript, async-combinator, and bundle/module rules moved
> to `javascript-typescript` (split 2026-12-19); load that skill's one
> needed reference instead of this index for those.
>
> Lane classification: `server-*` and `async-api-routes` are **server/BFF
> rules kept as pointers** — apply via `nextjs-bff` /
> `frontend-architecture`, not as a React client lane. Registry rules
> (`http-routes-registry`, `ui-navigation-registry`) consume registries
> whose placement/config belongs to `frontend-architecture`.

> **Composition Patterns** — 7 new rules from `composition-patterns` skill. See [Composition section](#-composition--architecture) below.

## CRITICAL Impact

### Async — Eliminating Waterfalls
| Rule | File | Description |
|------|-------|-------------|
| `async-api-routes` | [async-api-routes.md](async-api-routes.md) | Start promises early in API routes |

### Bundle — Size Optimization
| Rule | File | Description |
|------|-------|-------------|

### Server — pointer lane (`nextjs-bff` / `frontend-architecture`)
| Rule | File | Description |
|------|-------|-------------|
| `server-parallel-fetching` | [server-parallel-fetching.md](server-parallel-fetching.md) | Move fetches to child components |

### Architecture — HTTP Routes
| Rule | File | Description |
|------|-------|-------------|
| `http-routes-registry` | [http-routes-registry.md](http-routes-registry.md) | Consume per-backend route registry via communication service + fetch wrapper (placement: `frontend-architecture`) |
| `ui-navigation-registry` | [ui-navigation-registry.md](ui-navigation-registry.md) | Centralize dashboard navigation in `appRoutes` (no `href="/..."` in page/component) |

---

## HIGH Impact

### Async
| Rule | File | Description |
|------|-------|-------------|
| `async-suspense-boundaries` | [async-suspense-boundaries.md](async-suspense-boundaries.md) | Strategic Suspense boundaries |

### Bundle
| Rule | File | Description |
|------|-------|-------------|

### Server — pointer lane (`nextjs-bff` / `frontend-architecture`)
| Rule | File | Description |
|------|-------|-------------|
| `server-auth-actions` | [server-auth-actions.md](server-auth-actions.md) | Always authenticate Server Actions |
| `server-parallel-nested` | [server-parallel-nested.md](server-parallel-nested.md) | Promise.all per list item |

### Re-render
| Rule | File | Description |
|------|-------|-------------|
| `rerender-no-inline-components` | [rerender-no-inline-components.md](rerender-no-inline-components.md) | Define components outside parent |
| `rerender-memo` | [rerender-memo.md](rerender-memo.md) | Extract expensive components |
| `rerender-use-deferred-value` | [rerender-use-deferred-value.md](rerender-use-deferred-value.md) | Defer expensive renders |
| `rerender-transitions` | [rerender-transitions.md](rerender-transitions.md) | startTransition for non-urgent updates |
| `rerender-ref-transient-values` | [rerender-ref-transient-values.md](rerender-ref-transient-values.md) | Refs for frequent non-render values |
| `rerender-memo-with-default-value` | [rerender-memo-with-default-value.md](rerender-memo-with-default-value.md) | Hoist default non-primitive props |

---

## MEDIUM Impact

### Async
| Rule | File |
|------|------|

### Bundle
| Rule | File |
|------|------|

### Server — pointer lane (`nextjs-bff` / `frontend-architecture`)
| Rule | File |
|------|------|
| `server-cache-react` | [server-cache-react.md](server-cache-react.md) |
| `server-cache-lru` | [server-cache-lru.md](server-cache-lru.md) |
| `server-after-nonblocking` | [server-after-nonblocking.md](server-after-nonblocking.md) |
| `server-dedup-props` | [server-dedup-props.md](server-dedup-props.md) |
| `server-no-shared-module` | [server-no-shared-module.md](server-no-shared-module.md) |
| `server-serialization` | [server-serialization.md](server-serialization.md) |
| `server-hoist-static-io` | [server-hoist-static-io.md](server-hoist-static-io.md) |

### Client
| Rule | File |
|------|------|
| `client-event-listeners` | [client-event-listeners.md](client-event-listeners.md) |

### Re-render
| Rule | File |
|------|------|
| `rerender-defer-reads` | [rerender-defer-reads.md](rerender-defer-reads.md) |
| `rerender-lazy-state-init` | [rerender-lazy-state-init.md](rerender-lazy-state-init.md) |
| `rerender-derived-state` | [rerender-derived-state.md](rerender-derived-state.md) |
| `rerender-derived-state-no-effect` | [rerender-derived-state-no-effect.md](rerender-derived-state-no-effect.md) |
| `rerender-functional-setstate` | [rerender-functional-setstate.md](rerender-functional-setstate.md) |
| `rerender-split-combined-hooks` | [rerender-split-combined-hooks.md](rerender-split-combined-hooks.md) |
| `rerender-move-effect-to-event` | [rerender-move-effect-to-event.md](rerender-move-effect-to-event.md) |
| `rerender-dependencies` | [rerender-dependencies.md](rerender-dependencies.md) |

### Rendering
| Rule | File |
|------|------|
| `rendering-hoist-jsx` | [rendering-hoist-jsx.md](rendering-hoist-jsx.md) |
| `rendering-conditional-render` | [rendering-conditional-render.md](rendering-conditional-render.md) |
| `rendering-usetransition-loading` | [rendering-usetransition-loading.md](rendering-usetransition-loading.md) |

### JavaScript
| Rule | File |
|------|------|

---

## LOW Impact

### Rendering
| Rule | File |
|------|------|
| `rendering-animate-svg-wrapper` | [rendering-animate-svg-wrapper.md](rendering-animate-svg-wrapper.md) |
| `rendering-hydration-no-flicker` | [rendering-hydration-no-flicker.md](rendering-hydration-no-flicker.md) |
| `rendering-hydration-suppress-warning` | [rendering-hydration-suppress-warning.md](rendering-hydration-suppress-warning.md) |
| `rendering-activity` | [rendering-activity.md](rendering-activity.md) |
| `rendering-svg-precision` | [rendering-svg-precision.md](rendering-svg-precision.md) |

### JavaScript
| Rule | File |
|------|------|

### Re-render
| Rule | File |
|------|------|
| `rerender-simple-expression` | [rerender-simple-expression.md](rerender-simple-expression.md) |

### Advanced
| Rule | File |
|------|------|
| `advanced-effect-event-deps` | [advanced-effect-event-deps.md](advanced-effect-event-deps.md) |
| `advanced-event-handler-refs` | [advanced-event-handler-refs.md](advanced-event-handler-refs.md) |
| `advanced-init-once` | [advanced-init-once.md](advanced-init-once.md) |
| `advanced-use-latest` | [advanced-use-latest.md](advanced-use-latest.md) |

---

## 🏗 Composition & Architecture (7 rules)

> Source: `composition-patterns` skill (Vercel). Compound components, state lifting, context interfaces.

### CRITICAL
| Rule | File | Description |
|------|-------|-------------|
| `comp-avoid-boolean-props` | [comp-avoid-boolean-props.md](comp-avoid-boolean-props.md) | Boolean props double states; use composition instead |

### HIGH
| Rule | File | Description |
|------|-------|-------------|
| `comp-compound-components` | [comp-compound-components.md](comp-compound-components.md) | Shared context for subcomponents |
| `comp-context-interface` | [comp-context-interface.md](comp-context-interface.md) | `{ state, actions, meta }` for DI |
| `comp-lift-state` | [comp-lift-state.md](comp-lift-state.md) | State in provider for sibling access |

### MEDIUM
| Rule | File | Description |
|------|-------|-------------|
| `comp-decouple-state` | [comp-decouple-state.md](comp-decouple-state.md) | Provider owns implementation; UI owns view |
| `comp-explicit-variants` | [comp-explicit-variants.md](comp-explicit-variants.md) | `ThreadComposer`, `EditComposer` > boolean props |
| `comp-children-over-render-props` | [comp-children-over-render-props.md](comp-children-over-render-props.md) | `children` for structure; render props only for data |
| `comp-react19-apis` | [comp-react19-apis.md](comp-react19-apis.md) | `ref` is prop; `use()` replaces `useContext()` |

---

