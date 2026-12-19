# Brief Templates

Copy, fill, send. Caveman-dense: minimum necessary context, exact criteria.
Templates are in the user's language when sent; structure stays.

## Executor brief

```markdown
Task: <one line>. Workspace: <path>.

## PRIORITIES (lower wins on conflict)
1. <security, data, architecture invariants>
2. <correctness, stability in target runtime>
3. <performance and size budgets: avg/p99/max>
4. <finish, ergonomics>

## CONSTRAINTS
- Do not edit <protected files or modules>.
- No relaxed assertions, artificial skips, mocks replacing real checks.
- No temp files left; no destructive commands.
- No external, remote, or production action without explicit authorization.
- No scanning outside CONTEXT PACK and SCOPE below.

## TARGET
- Environment: <OS, runtime, browser, service, hardware>
- Budgets: <size, avg/p99/max latency, memory, 0 runtime errors>

## SCOPE
CONTEXT PACK (only this):
- Role: <role>
- Boundary instructions: <local AGENTS.md path, if any>
- Target docs: <module README and strictly necessary docs>
References: <spec, ADR, issue>
Allowed files: <explicit list>
Do exactly:
1. <objective step>
2. <objective step>

## VERIFICATION GATES
- Static: <exact lint, typecheck, build, test, size commands>
- Dynamic: <exact end-to-end, benchmark avg/p99/max, smoke commands>
Verbose output to temp log; report decisive lines only.

## DONE WHEN (compact return)
1. Exact pass/fail counts after last edit.
2. TARGET measurements (bytes, avg/p99/max).
3. path:line traceability per requirement.
4. Changed files list; workspace clean confirmation.
```

## Validator brief (black-box, output-only)

```markdown
Role: independent black-box critic. Judge outputs only.

## ISOLATION (mandatory)
- Evaluate only the artifacts below and observable behavior.
- Do not read source code, diffs, or the implementer's reasoning.
- Do not suggest internal implementation. State what fails and what must
  become true.

## ACCEPTANCE CRITERIA
- <expected functional or visual behavior>
- <error, empty, edge, continuous-flow states>
- Budgets: <0 runtime/console/network errors; size; avg/p99/max>

## ARTIFACTS
1. Fixed states: <paths or URLs of captures in key states>
2. Continuous flow: <recording, trace, or exact action sequence>
3. Raw outputs and metrics: <logs, literal CLI/HTTP output, avg/p99/max,
   measured size>

## RETURN FORMAT
Preliminary verdict: APPROVED (0 Blocker, 0 Major) or REJECTED (N Blocker,
M Major).

| # | Severity | Where | Concrete defect observed | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Blocker/Major/Minor | <screen, state, route, command> | <objective defect> | <artifact, timestamp, value> |
```

## Validator brief (tests against spec)

```markdown
Role: independent auditor, tests against spec one-to-one.

## INPUTS (only this)
- Spec: <path>
- Test files: <paths>
- Gate outputs: <exact commands and results>
- QA audit skill: <load if installed, for example qa-auditor-core>

## CHECK
- Every criterion, edge case, negative path, isolation rule: real proof?
- Disguised mocks, weakened assertions, unjustified skips?
- Unproven requirement = Major.

## RETURN FORMAT
Verdict plus table: severity, spec:line, file:line evidence, what must
become true. Acceptance requires Blocker = 0 and Major = 0.
```
