# FastAPI backend integration tests

Load only when writing or fixing a FastAPI integration/E2E test.
Philosophy and inventory rules live in `../SKILL.md` and
`qa-auditor-core`; this file is stack mechanics only.

## Wiring

- Drive the real ASGI app: `httpx.AsyncClient` with
  `ASGITransport(app=app)` for async flows, or `TestClient` when the app
  is sync. Enter through real routes with real auth (token from the real
  login flow or token service), never by calling endpoint functions or
  services directly.
- Dependency overrides (`app.dependency_overrides`) only for extreme-edge
  externals (payment, e-mail, third-party HTTP), replaced by a recording
  fake whose outgoing contract is asserted. Overriding the database
  session dependency with a mock invalidates the integration proof.
- Keep middleware, exception handlers and validation exactly as
  production wires them; a test app assembled differently proves a flow
  production does not have.

## Database and isolation

- Ephemeral Postgres (testcontainers or compose service) per suite or
  per pytest-xdist worker; run Alembic migrations from zero in session
  setup. `Base.metadata.create_all` while production migrates with
  Alembic hides migration defects — match production.
- Async sessions: one session/engine per test (or per worker) bound to
  the test database; never share an `AsyncSession` across tests or
  across concurrent requests inside one test — concurrency proofs need
  independent sessions/connections, like production.
- Isolate by tenant/user per test with factory-built data and unique
  ids. Transaction-rollback-per-test is acceptable only when the flow
  itself does not commit across boundaries the test must observe
  (outbox, consumers, background tasks); then use real commits with
  per-test data ownership and cleanup.
- Re-apply essential seed (roles, plans) in session setup; another suite
  truncating shared tables must not break this one.

## Runner notes

- pytest with `pytest-asyncio` (mode matching the project config) and
  `pytest-xdist` for parallelism once isolation holds; `-p no:cacheprovider`
  and friends belong to project config, not per-test hacks.
- Check installed versions before using APIs (`pytest --version`,
  `pip show fastapi httpx`); propose upgrades instead of writing code
  that cannot run.

## Asserting effects

- After the HTTP call, read persisted state with a fresh session/query —
  row exists, tenant correct, amounts/state exact, outbox row present.
  Status code alone is not the proof.
- Concurrency proofs fire real parallel requests
  (`asyncio.gather` of client calls) and assert the invariant in the
  database afterwards, not the order of responses.
- Consumers/background work: publish to the real broker (or its
  testcontainer), poll persisted state with timeout, assert dead-letter
  behaviour for poison pills. Never `asyncio.sleep` and hope.
