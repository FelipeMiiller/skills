# Playwright surface patterns

On-demand reference for `qa-frontend-playwright`. Everything here is
written for this skill; check the installed Playwright version before
using an API (§2 of SKILL.md) — several of these arrived in specific
releases.

## Clock and time

- Freeze or fast-forward time with `page.clock` instead of waiting:
  install the clock before navigation, then `fastForward` /
  `runFor` to cross expiry, debounce or polling boundaries.
- Assert the user-visible effect (session-expired banner, countdown
  reached zero), not the internal timer.
- Server time still rules business logic: clock control proves the UI
  reaction, the real backend proves the rule.

## Upload and download

- Upload: set files through the input (`setInputFiles`) or intercept
  the file chooser when the input is hidden; use small committed
  fixtures with valid content (check digits, real headers), never
  random bytes that fail validation before the flow starts.
- Download: wait for the download event while triggering the action,
  save to the test output directory, and assert on the file itself —
  name, and content parsed back (CSV rows, PDF text) — not merely
  that a download started.

## Dialogs, popups, iframes

- Register the dialog handler before the action that opens it; assert
  the dialog message and the consequence of accept vs dismiss. A
  dialog auto-dismissed by default can silently change the flow.
- Popups/new tabs: wait for the page event on the context, then assert
  in the new page; close it explicitly so workers stay clean.
- Iframes: scope locators with `frameLocator`; payment/embedded frames
  from third parties are stubbed at the network boundary, while
  first-party frames are tested for real.

## Tags and suite slicing

- Tag in the title or via test options: `@smoke` (critical path, gates
  PRs), untagged full suite (merge/nightly), `@visual` / `@a11y` when
  those runs need their own schedule or environment.
- Keep the smoke set small and business-critical; a smoke suite that
  grows to half the tests gates nothing.

## HAR record and replay

- Record a HAR only to replay a third party you do not own (paid API,
  partner sandbox) deterministically; the integrated backend stays
  real. A recorded HAR is a fixture with an expiry date: note when it
  was captured and re-record when the contract changes, or it becomes
  a tautology with a timestamp.
- Scrub credentials and personal data from HAR files before committing.

## CI environment

- Secrets and base URLs come from CI environment variables; never
  commit real credentials, tokens or `.env` values into specs,
  fixtures or `storageState` files. Generated auth state is a build
  artifact, not source.
- Pin the browser install to the Playwright version
  (`playwright install --with-deps` in the image/CI step) and cache
  the browser directory keyed by that version.
- Upload `test-results/` (traces, screenshots, videos) and the merged
  HTML report as CI artifacts on failure; a red pipeline without
  traces forces blind reruns.
- Shard with the blob reporter and merge; keep shard count matched to
  available runners so wall-clock, not queueing, dominates.

## Steps and soft assertions

- Group meaningful phases with `test.step` so reports read as the
  business flow (arrange → act → prove), not a locator dump.
- Soft assertions (`expect.soft`) collect several independent checks
  in one pass (form validation messages); the test still fails at the
  end. Never soften the assertion that carries the business rule.
