# Audit report template

Read this before emitting the final report, in either mode. Default
location: `.specs/features/[feature]/final-audit.md` for closeout of
feature work; chat for standalone or repo-wide audits. Adapt headings to
the project's existing format; keep the content contract.

```markdown
# [Module, feature or repo] audit report

**Verdict**: PASS WITH NOTES        (closeout mode; omit in audit mode)
**Audited at**: [HEAD sha] on [date]
**Auditor**: independent sub-agent (author != auditor)
**Load assumed**: [one person / many users and processes, and why]

## What was delivered / scope audited

[Two or three sentences: what shipped or was audited, against which
source of truth.]

## Execution summary

- **Coupled skills**: `qa-auditor-core` + [specialist(s)]
- **Source of truth consulted**: `AGENTS.md`, [README], [ADR/spec]
- **Tests run**: X integration | Y E2E | Z unit (A passed, B failed
  exposing defects)

## Flow inventory status    (audit mode)

- **Inventory file**: `.specs/qa/flow-inventory.md` (or `.specs/features/[feature]/flow-inventory.md`)
- **Summary**: X covered | Y open gaps | Z deferred
- **Next priority gaps**: [FLOW-ID (P0/P1, layer) — short title]

## Gates re-run            (closeout mode)

| Gate | Command | Result |
| --- | --- | --- |
| Proofs | check_proofs.py [feature] | green at [sha] |
| Verification | validate_verification.py [feature] | exit 0 |
| Build and tests | [project command] | [pass count] |

## Requirement proofs      (closeout mode)

| Requirement | Check | Proof test | Holds |
| --- | --- | --- | --- |
| R1 | C1 | [test file and name] | yes |
| R2 | C2 | [test file and name] | no - asserts existence, not the value |

## Findings

### Must fix

1. **Orders land on the wrong day** (`billing/close_day.py:L40-52`)
   - **What this is:** At midnight this job closes the day and bills
     all orders of that day.
   - **Problem:** It takes "today" from the server clock, which runs
     in UTC. An order placed at 00:30 local time is billed on the day
     before. Spec R4 fixes the shop time zone; no check covers it.
     Current behavior vs expected, citing the source of truth.
   - **Fix:** Compute the day once in the shop's time zone. One line.
   - **If we skip it:** Late orders show the wrong date and accounting
     fixes them by hand.
   - **Evidence:** [command, HTTP/SQL status or trace, and the test file
     created — failing intentionally until fixed]

### Should fix

[Same format, numbering continues across groups. Severity mapping for
audit mode: Must fix = critical/high, Should fix = medium,
Nice to have = low. Tag the type when useful: business-rule violation,
security hole, race condition, [HYPOTHESIS - NEEDS CONFIRMATION].]

### Nice to have

[Same format. Skip the group when empty.]

## Shortcut debt ledger    (closeout mode)

- `src/cache.py:88`, in-memory cache per process. ceiling: one
  instance. upgrade: move to the shared cache when scaling out.
- `src/report.py:12`, loads all rows to sum in Python. ceiling: small
  tables. upgrade: none named. `no-trigger`

[N] markers, [M] with no trigger.

## Skipped and risk

- [What implementation skipped or did not check, and the risk.]

## Documentation drift

- [DOC-DRIFT] README says X; ADR-0007 (Accepted) says Y. Recommendation:
  update the README, or archive/mark the ADR/spec as superseded.

## Verdict                 (closeout mode)

Verdict: PASS WITH NOTES
Lean: -[N] lines, -[M] dependencies possible.
Not checked: [anything that mattered and could not be checked]
```

Nothing found: keep `What was delivered`, `Gates re-run` and
`Requirement proofs`, write `None - [one line on what was probed]` under
Findings, and end `Verdict: PASS`.
