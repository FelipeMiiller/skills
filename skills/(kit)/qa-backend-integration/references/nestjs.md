# NestJS backend integration tests

Load only when writing or fixing a NestJS integration/E2E test.
Philosophy and inventory rules live in `../SKILL.md` and
`qa-auditor-core`; this file is stack mechanics only.

## Wiring

- Boot the real application module (`Test.createTestingModule` importing
  the root module, or the feature module with its real providers) against
  the ephemeral database. Overriding the repository/ORM provider with a
  mock turns the test into a unit test — do not.
- The only providers replaced are extreme-edge externals (payment,
  e-mail, third-party HTTP). Replace them with a recording fake and
  assert the outgoing contract.
- Apply the same global pipes, guards, interceptors and prefix the real
  bootstrap applies. A test app without the production
  `ValidationPipe`/auth guard proves a flow production does not have.
  Extract a shared `createTestApp()` used by every spec so this cannot
  drift per file.
- Drive HTTP with supertest against the booted app
  (`request(app.getHttpServer())`), including real auth tokens issued
  through the real login flow or the real token service — never a
  hand-forged payload the guard would reject in production.

## Database and isolation

- Ephemeral Postgres (testcontainers or compose service) per suite or
  per Jest/Vitest worker; run the project's real migrations from zero in
  global setup. `synchronize: true` in tests while production uses
  migrations hides migration defects — match production.
- Isolate by tenant/user per test or per worker, with unique ids from
  factories. Truncation between tests is acceptable only when it cannot
  race a parallel worker sharing the same database; prefer separate
  databases/schemas per worker over global truncation.
- Re-apply essential seed (roles, plans) in global setup; another suite
  truncating shared tables must not break this one.

## Runner notes

- Jest: `*.e2e-spec.ts` with its own config (`test:e2e`), `maxWorkers`
  matched to the number of ephemeral databases, `--runInBand` only with
  a named shared constraint.
- Vitest: same isolation rules; use projects/workspaces to separate unit
  from integration so the fast suite stays fast and the real-infra suite
  is never silently skipped.
- Check installed versions before using runner APIs
  (`npx jest --version` / `npx vitest --version`); propose upgrades
  instead of writing code that cannot run.

## Asserting effects

- After the HTTP call, read persisted state through the real repository/
  ORM or a fresh query — row exists, tenant correct, amounts/state exact,
  outbox row present. Status code alone is not the proof.
- Concurrency proofs fire real parallel requests
  (`Promise.all` of supertest calls) and assert the invariant in the
  database afterwards, not the order of responses.
- Queue consumers: publish to the real broker (or its testcontainer),
  poll persisted state with timeout, assert dead-letter behaviour for
  poison pills. Never `setTimeout` and hope.
