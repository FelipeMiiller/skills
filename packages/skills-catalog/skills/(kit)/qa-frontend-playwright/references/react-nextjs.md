# React 19, Vite PWA and Next.js App Router specializations

## 1. Mandatory hydration-mismatch and runtime-error detector

Attach a reusable hook (`beforeEach`/`afterEach` or a fixture) to capture
silent rendering errors:

```ts
const consoleErrors: string[] = [];
page.on("console", (msg) => {
  if (msg.type() === "error") consoleErrors.push(msg.text());
});
page.on("pageerror", (err) => consoleErrors.push(err.message));

// At the end of the flow:
const hydrationErrors = consoleErrors.filter((e) =>
  /hydration|did not match|text content does not match/i.test(e),
);
expect(hydrationErrors, `Hydration errors: ${hydrationErrors.join(" | ")}`).toHaveLength(0);
```

## 2. Next.js App Router (SaaS admin app)

- **Server Actions and revalidation:** after a mutation via Server Action
  (e.g. toggling a `feature.<id>` add-on or a plan), wait for the UI to
  update and run `await page.reload()` to confirm SSR/cache
  (`revalidatePath` / `revalidateTag`) is not serving stale state.
- **Redirects and auth guards:** assert protected routes redirect an
  unauthenticated user (`307`/`/login`) with no flash of restricted
  content, and that a user without the Platform Admin role gets a proper
  block (`403`).

## 3. React 19 + TanStack Query / Zustand (point-of-sale/back-office PWA)

- **API failure without freezing the UI:** when injecting `500` or a
  timeout via `page.route()` into a mutation, assert the spinner turns
  off, the error message is readable, and the store/cart is not left in
  an incoherent state.
- **Offline sync / PWA:** when validating an offline queue at the point
  of sale, fire the action with the network offline
  (`context.setOffline(true)`), restore it
  (`context.setOffline(false)`) and confirm sync without duplication
  using `Idempotency-Key`.
- **Brazilian fiscal fixtures:** CNPJ/CPF and NF-e keys in real forms
  must have a valid check digit (DV) — never use random strings that
  fail schema validation (e.g. Zod) before reaching the main flow.
