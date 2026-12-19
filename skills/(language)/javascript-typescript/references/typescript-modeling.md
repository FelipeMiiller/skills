# TypeScript modeling

Load condition: type design, `any`/`unknown`/`as` question, or
tsconfig strictness. Ideas from the official TypeScript Handbook and
TSConfig reference, own words (see NOTICE).

## Modeling

- Illegal states unrepresentable: discriminated union with a literal
  tag (`status: 'loading' | 'error' | 'ready'`, each variant carrying
  only its data) instead of optional-field bags / boolean triples.
  Exhaustive `switch` with a `never` default turns a missed variant
  into a compile error.
- `unknown` is the boundary type (JSON, env, catch variables): narrow
  with typeof/in/instanceof, a type predicate, or a schema parse
  before use. `any` disables checking for everything it touches —
  keep it out of application code.
- `satisfies` validates a literal against a shape while keeping its
  narrow inferred type (config objects, route tables, lookup maps);
  annotation widens, `as` silences. Prefer `satisfies`, then a guard,
  `as` last and justified.
- Literal unions + `as const` over loose `string` and over enums for
  closed sets; derive the union from the value array when both exist.
- Generics constrained to what the body uses; if a type parameter
  appears once, it is probably not a generic. Utility types
  (`Pick`/`Omit`/`Record`/`Awaited`) derive instead of duplicating.
- `readonly` for data that must not mutate; immutable array methods
  (`toSorted`) over in-place `sort` on shared data.

## tsconfig

- `strict: true` is the baseline; add `noUncheckedIndexedAccess`
  (indexing yields `T | undefined`) when the codebase can take it —
  it catches the commonest runtime crash class.
- Match `module`/`moduleResolution` to the runtime/bundler actually
  used; verify installed TypeScript version before recommending
  newer flags or syntax — never assume.
- Types are erased: runtime validation at external boundaries is
  still required no matter how good the types are.
