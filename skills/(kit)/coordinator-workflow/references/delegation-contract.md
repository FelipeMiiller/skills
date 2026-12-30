# Delegation Contract

A good brief removes ambiguity, blocks silent shortcuts, and forces
verifiable proof back, not an optimistic summary. Write it caveman-dense:
every line earns its tokens, exact values stay exact.

Prerequisite: definition gaps resolved first (see SKILL.md, "Before
delegating"). Never delegate underspecified requirements.

## The six blocks, in order

### 1. PRIORITIES

Numbered tie-break order. Lower number always wins on conflict.
Example: 1) security, data, architecture invariants. 2) correctness and
stability in the real environment. 3) performance and size budgets
(`p99`/`max`). 4) ergonomics and finish.

### 2. CONSTRAINTS

Explicit non-negotiables. Always cover, adapted to the task:

- Protected files or modules outside authorized scope: do not edit.
- No relaxed assertions, artificial skips, or real end-to-end checks replaced
  by stubs or mocks.
- Repository conventions: path portability, encoding, existing comments.
- No destructive or dirty version-control operations; no committing generated
  or temporary artifacts.
- No heavy or unauthorized dependencies when size or stack is constrained.
- Blast radius: local task approval authorizes local work and validation
  only. Push, deploy, external writes, irreversible deletion need explicit
  authorization.
- No scanning or reading outside the `CONTEXT PACK` and listed scope.

### 3. TARGET

Real environment and measurable limits: platform or runtime, size budget,
latency `avg`/`p99`/`max`, memory, zero runtime errors. Qualitative targets
("make it fast", "make it pretty") are not auditable; convert to numbers or
observable states before delegating.

### 4. SCOPE, with CONTEXT PACK

Start with the minimum context pack, only:

1. The agent's role.
2. Local boundary instructions for the module, if they exist.
3. Target module documentation and strictly necessary references.

Then: allowed files or directories, the exact tasks, objective acceptance
criteria. Apply **stage-level selective skill loading**: pass only the
reference(s) the active stage needs (omit even the full `SKILL.md` when
the brief plus exact reference suffice). Apply **general on-demand
context**: forbid speculative loading of neighboring files, docs, schemas,
or logs — load an extra artifact only on a concrete trigger and record it
in the return. The agent gets its task and what the task needs. Not the
conversation, not the repository, not other tasks. If a needed fact is
missing from the pack, that is a brief defect: fix the pack, do not widen
the scan.

### 5. VERIFICATION GATES

Exact commands, split static and dynamic (see validation.md): lint,
typecheck, build, unit and contract tests, size measurement; end-to-end in
the real runtime, benchmark with `avg`/`p99`/`max`, lifecycle and cleanup.
Verbose output goes to a temp log file; report only decisive lines.

### 6. DONE WHEN

Compact return only, containing:

- Exact pass/fail counts for every gate, after the last edit.
- Quantitative measurements required by TARGET (`avg`/`p99`/`max`, bytes).
- `path:line` traceability for each requirement implemented.
- Exact list of changed or created files; workspace clean of temporaries.

## Executor selection

The Coordinator always asks the user before delegating which executor runs
the task (`subagent`, `CLI agent`, or `coordinator`), never assumes from a
prior task, and never prescribes or hardcodes a specific CLI tool — let the
user pick or name the specific subagent or CLI when relevant. When the
environment supports model tiers: never the weakest tier for the black-box
critic; high-reasoning tier for complex or ambiguous execution; fast tier for
mechanical, well-closed tasks. Before heavy dispatch, probe quota and
health minimally when supported; on failure shrink, switch with user
agreement, or escalate.

## Token and quota guardrails

Prevent token burn without proportional progress:

| Red flag | Mandatory fix |
| --- | --- |
| Micro-turns per tiny file | Batch by cohesive phase/module; chain build + tests + commit |
| Repeated full global builds | Run filtered tests while iterating; full global build once at phase close |
| Re-reading whole files | Read only the needed line range once; keep compact notes |
| Verbose logs in chat history | Redirect: `cmd > /tmp/gate.log 2>&1 && echo OK \|\| tail -n 30 /tmp/gate.log` |
| Truncated output from `thinking` burn | Shrink batch, switch model/tier with user agreement, or use strict output cap; never resend blindly |
| Unprobed external CLI / heavy batch | Run minimal health/quota probe first (e.g. tiny minimal-token probe) before sending large payload |
| Polling / peeking at running tasks or subagents | Dispatch once and stop; wait passively for completion, blocker, or timeout. Never check status or read partial logs mid-run |
| Babysitting active executors with progress turns | Inspect outputs only after the executor returns; zero status narration while work is in flight |

## Anti-patterns

| Anti-pattern | Why it fails | Fix |
| --- | --- | --- |
| "Implement X and run the tests" | Agent picks shortcuts under friction | PRIORITIES and CONSTRAINTS at the top |
| Qualitative criteria | Not auditable | Numbers and observable states |
| Executor declares approval | Author bias | Raw artifacts plus independent Validator |
| Open scope ("do what is missing") | Context burn, collateral regression | Closed scope, traceable criteria |
| Whole repo in the brief | Context rot, cost, drift | CONTEXT PACK minimum, scan forbidden |
| Executor assumed from last task | User loses control of routing and cost | Ask every time, recommend briefly |
| Polling running subagents or background logs | Burns tokens and context with zero forward progress | Dispatch once, end turn, inspect only when done or blocked |
| Hardcoding or assuming a specific CLI / subagent | Couples workflow to one tool; removes user routing control | Ask before every task (subagent / CLI agent / coordinator) without prescribing a specific CLI |
