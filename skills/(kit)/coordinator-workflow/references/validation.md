# Independent Validation

The Validator is always a different agent from the Executor. Green tests
reported by the Executor never equal acceptance.

## Pre-execution validation

When an agent produces design plus tasks, a different Validator audits them
against the spec, ADRs, and real payloads or contracts of neighboring
modules before execution is released. Defects here are cheap; the same
defects after implementation are not.

## Black-box critic (output-only)

Use for observable surfaces: interfaces, CLI, APIs, generated content,
dashboards, multi-step flows. Judging outputs only removes confirmation
bias: a verifier who reads code accepts intentions instead of results.

The critic receives: captures in fixed states (initial, loaded, empty,
error, target themes or resolutions), continuous-flow capture or trace,
raw execution logs, observed metrics (`avg`/`p95`/`p99`/`max`, artifact
size), acceptance criteria and expected references.

The critic never receives: the diff or source code, the Executor's
explanations or reasoning, or claims like "unit tests already cover it".
The critic does not suggest internal implementation; it states what fails
for the user or contract and what must become true.

Coverage is static plus temporal: fixed states catch overlap, contrast,
layout cuts, placeholder data, contract violations. Continuous flow catches
flicker, shimmer, popping, layout shift, state loss, async errors.

## Tests against spec (one-to-one audit)

The Validator reads the spec and the test files one-to-one: every acceptance
criterion, edge case, negative path (client and server errors, timeouts,
concurrency, revocation, documentation drift), and isolation rule proven by
a real test. No disguised mocks, no weakened assertions, no skipped proof.
Use the QA audit skill installed (for example `qa-auditor-core`) when
available. An unproven requirement is `Major` and blocks acceptance.

## Gates: static and dynamic

Static: formatting and lint (0 errors), typecheck and production build
(exit 0), unit and contract tests (100% pass, 0 unjustified skips), artifact
budget strictly inside the TARGET ceiling.

Dynamic: real end-to-end flows in the target runtime (100% pass, 0 console,
runtime, or network errors), continuous instrumented execution with `avg`,
`p95`/`p99`, and `max` inside SLA, lifecycle checks (startup, reload,
shutdown, no leaked processes, locks, or temp files).

Tail rule: never accept the average alone. Excellent `avg` with `max` above
SLA is FAIL until the tail is fixed. Check allocations in hot paths when
temporal stability is a requirement.

Anti-shortcut audit before acceptance: no assertion removed, weakened, or
skipped to pass; no real end-to-end check silently replaced by a stub; no
build artifact, log, or temp test data left in the workspace.

## Severity and loop

- `Blocker`: main use broken, critical invariant violated, hard gate breached
  (blank screen, fatal error, data or permission leak, rigid limit exceeded,
  core function inoperant).
- `Major`: serious degradation, misleading signal, tail breach, or
  requirement without real proof.
- `Minor`: cosmetic, no functional impact.

Acceptance requires `Blocker = 0` and `Major = 0`. Otherwise: structured
correction report in a scratch file outside version control (verdict,
severity, `spec:line` versus `file:line` evidence, what must become true),
path passed to the next Executor, fresh independent validation. Maximum 3
rounds; then stop and escalate to the user with remaining defects.

If no independent Validator is available, mark the result
`self-validated (degraded)` and say so. Never present self-validation as
independent.
