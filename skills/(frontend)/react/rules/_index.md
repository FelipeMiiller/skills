# Rules Index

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
| `async-parallel` | [async-parallel.md](async-parallel.md) | Promise.all for independent operations |
| `async-dependencies` | [async-dependencies.md](async-dependencies.md) | Partial deps with chained promises |
| `async-api-routes` | [async-api-routes.md](async-api-routes.md) | Start promises early in API routes |

### Bundle — Size Optimization
| Rule | File | Description |
|------|-------|-------------|
| `bundle-barrel-imports` | [bundle-barrel-imports.md](bundle-barrel-imports.md) | Direct imports over barrel files |
| `bundle-dynamic-imports` | [bundle-dynamic-imports.md](bundle-dynamic-imports.md) | Lazy-load heavy components |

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
| `async-defer-await` | [async-defer-await.md](async-defer-await.md) | Move await into branch where needed |
| `async-suspense-boundaries` | [async-suspense-boundaries.md](async-suspense-boundaries.md) | Strategic Suspense boundaries |
| `async-cheap-condition` | [async-cheap-condition.md](async-cheap-condition.md) | Check cheap conditions before async |

### Bundle
| Rule | File | Description |
|------|-------|-------------|
| `bundle-analyzable-paths` | [bundle-analyzable-paths.md](bundle-analyzable-paths.md) | Explicit paths for bundler optimization |
| `bundle-conditional` | [bundle-conditional.md](bundle-conditional.md) | Load modules only when feature activated |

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
| `async-cheap-condition` | [async-cheap-condition.md](async-cheap-condition.md) |

### Bundle
| Rule | File |
|------|------|
| `bundle-defer-third-party` | [bundle-defer-third-party.md](bundle-defer-third-party.md) |
| `bundle-preload` | [bundle-preload.md](bundle-preload.md) |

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
| `client-passive-event-listeners` | [client-passive-event-listeners.md](client-passive-event-listeners.md) |
| `client-localstorage-schema` | [client-localstorage-schema.md](client-localstorage-schema.md) |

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
| `rendering-content-visibility` | [rendering-content-visibility.md](rendering-content-visibility.md) |
| `rendering-hoist-jsx` | [rendering-hoist-jsx.md](rendering-hoist-jsx.md) |
| `rendering-conditional-render` | [rendering-conditional-render.md](rendering-conditional-render.md) |
| `rendering-usetransition-loading` | [rendering-usetransition-loading.md](rendering-usetransition-loading.md) |
| `rendering-script-defer-async` | [rendering-script-defer-async.md](rendering-script-defer-async.md) |
| `rendering-resource-hints` | [rendering-resource-hints.md](rendering-resource-hints.md) |

### JavaScript
| Rule | File |
|------|------|
| `js-batch-dom-css` | [js-batch-dom-css.md](js-batch-dom-css.md) |
| `js-combine-iterations` | [js-combine-iterations.md](js-combine-iterations.md) |
| `js-hoist-regexp` | [js-hoist-regexp.md](js-hoist-regexp.md) |
| `js-set-map-lookups` | [js-set-map-lookups.md](js-set-map-lookups.md) |
| `js-cache-function-results` | [js-cache-function-results.md](js-cache-function-results.md) |
| `js-cache-storage` | [js-cache-storage.md](js-cache-storage.md) |
| `js-index-maps` | [js-index-maps.md](js-index-maps.md) |
| `js-min-max-loop` | [js-min-max-loop.md](js-min-max-loop.md) |
| `js-length-check-first` | [js-length-check-first.md](js-length-check-first.md) |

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
| `js-early-exit` | [js-early-exit.md](js-early-exit.md) |
| `js-flatmap-filter` | [js-flatmap-filter.md](js-flatmap-filter.md) |
| `js-tosorted-immutable` | [js-tosorted-immutable.md](js-tosorted-immutable.md) |
| `js-request-idle-callback` | [js-request-idle-callback.md](js-request-idle-callback.md) |
| `js-cache-property-access` | [js-cache-property-access.md](js-cache-property-access.md) |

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

