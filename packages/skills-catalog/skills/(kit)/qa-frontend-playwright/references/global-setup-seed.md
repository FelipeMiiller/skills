# Automatic seed via `globalSetup` (.mts) in Playwright

Frontend E2E tests against a real API depend on system seeds in the
database (e.g. default IAM roles with `tenant_id IS NULL`). Running the
backend test suite truncates those tables; if Playwright runs afterwards
without its own seed, signup/login flows fail with a misleading HTTP
`500`.

## Canonical config (`playwright.config.ts`)

```ts
import { defineConfig } from "@playwright/test";

export default defineConfig({
  globalSetup: "./src/tests/e2e/global-setup.mts", // .mts required in Vite/Next ESM
  // Parallel by default: each worker owns an ephemeral tenant/user.
  // Drop to workers: 1 only for a named shared-state constraint,
  // recorded in the project context (SKILL.md §3).
  fullyParallel: true,
  retries: process.env.CI ? 2 : 0,
  use: {
    trace: "on-first-retry",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
  },
});
```

## Implementation (`src/tests/e2e/global-setup.mts`)

```ts
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

function findBackendRoot(start: string): string {
  let dir = start;
  for (let i = 0; i < 8; i++) {
    const candidate = path.join(dir, "backend");
    if (existsSync(path.join(candidate, "scripts/seed-system-roles.ts"))) {
      return candidate;
    }
    const parent = path.dirname(dir);
    if (parent === dir) break;
    dir = parent;
  }
  throw new Error(`backend/ not found from ${start}`);
}

export default async function globalSetup() {
  const backendRoot = findBackendRoot(path.dirname(fileURLToPath(import.meta.url)));
  const envPath = existsSync(path.join(backendRoot, ".env.test"))
    ? path.join(backendRoot, ".env.test")
    : path.join(backendRoot, ".env");

  const line = readFileSync(envPath, "utf8")
    .split(/\r?\n/)
    .find((l) => l.startsWith("DATABASE_URL="));
  const url = line?.slice("DATABASE_URL=".length).trim().replace(/^["']|["']$/g, "");

  if (!url) throw new Error(`DATABASE_URL not found in ${envPath}`);

  execFileSync("npx", ["tsx", "scripts/seed-system-roles.ts"], {
    cwd: backendRoot,
    env: { ...process.env, DATABASE_URL: url },
    stdio: "pipe",
  });
}
```

Never print the database URL or commit a real `.env` value into a test
or fixture; read it from the environment at runtime only.

## E2E checklist before running

- [ ] Flow creates/reads seed data? System seed applied in `.mts`
      `globalSetup`; test data arranged per test via API factories.
- [ ] Each worker/test owns its tenant/user; no test reads another
      test's data. `workers: 1` only with a named shared constraint.
- [ ] Locators follow `getByRole` → `getByLabel` → `getByText` →
      `getByTestId` (zero fragile CSS / `waitForTimeout`).
- [ ] Session preserved via per-role `storageState` (except in the
      login/signup spec); tenant-B state exists for IDOR proofs.
- [ ] Fiscal documents in fixtures have a valid check digit.
