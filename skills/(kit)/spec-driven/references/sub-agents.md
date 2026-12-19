# Sub-Agent Delegation

Full mechanics for phase-batch workers and the Verifier sub-agent used during Execute.

## Coordinator-Workflow Principles

1. **Define ≠ Execute ≠ Approve**: The orchestrator defines scope, priorities, and acceptance criteria; batch workers execute; independent Verifier/screens sub-agents judge outputs. Never let the executor approve its own delivery.
2. **Delegation Contract (`PRIORITIES`, `CONSTRAINTS`, `DONE WHEN`)**: Every worker brief states ordered `PRIORITIES`, hard `CONSTRAINTS` (forbidden shortcuts, untouched boundaries), and objective `DONE WHEN` proofs.
3. **Output-Only Black-Box Critic**: For observable surfaces (UI captures, API responses, CLI/logs), the Verifier and screens sub-agent evaluate **final artifacts and runtime outputs** without relying on the executor's reasoning.
4. **Severity Gate (`Blocker = 0`, `Major = 0`)**: Classify findings as `Blocker`, `Major`, or `Minor`. Any `Blocker` or `Major` blocks completion and triggers a fix + re-verification pass.

## Phase-Batch Workers

**Two layers - keep them distinct:**

- **Phase** = the semantic / dependency unit (Foundation → Core → Integration), authored during Tasks.
- **Batch** = the execution / logistics unit - a contiguous run of tasks assigned to one worker, cut where the **work** budget ends.

Conflating the two breaks execution in both directions: one worker per phase fragments a small feature, and "never split a phase" overloads a worker whenever a single phase carries more work than one worker can hold. That overload is not hypothetical - a six-task phase handed to one worker returned an empty response, twice.

**Size batches by work, not by task count - run the planner:**

```sh
python3 <skill-dir>/scripts/plan_batches.py <feature> [--budget N]
```

A task count is a poor proxy for a worker's context load: one task can be a one-line type change, the next seven compressors plus their tests. The planner counts **work units** - the `- [ ]` criteria in each task's `**Done when**` list, one behaviour and one test each - packs them contiguously in file order, and prints the batches plus the warnings that need action. The default budget is 12 work units.

**Trigger:** run the planner. If it prints **more than one batch**, offer batch sub-agents before starting Execute. If it prints one batch, execute inline in the main window - no sub-agents spawned.

**What the plan tells you to act on:**

- `Phase N alone is X work units, over the budget - it will be split across workers` - expected, and the point: the phase boundary yields to the budget. Never "fix" it by handing the whole phase to one worker; that is the overload the planner exists to prevent.
- `Tn is X work units, over the budget on its own` - a Tasks-authoring smell: split that task during Tasks, at a genuine seam, never at dispatch time.
- `Tn is in no phase in the Execution Plan` - the diagram does not place that task; fix the Execution Plan.
- `batch N spans K phases` - the cut landed where the work ran out, not on a phase boundary. Fine.
- exit 1 - the task order is not topological (a dependency points forward in the file); fix tasks.md, because no contiguous slice of it is a valid batch.

**Empirical sizing - treat the budget as a ceiling, not a target.** One task per worker is the reliable setting. Six tasks in one worker failed twice with an empty response; a two-task worker hit a rate limit once. When a multi-task batch fails, re-cut at one task before debugging anything else.

**Offer-then-confirm (never auto-spawn):**

> "This feature is [W] work units across [T] tasks in [N] phases. The planner packs them into [K] sub-agents ([budget] work units each) - every worker runs its tasks in order, reports a compact summary, and the orchestrator advances to the next batch. This keeps the main window lean without overloading a worker. Want to proceed that way?"

The user must explicitly accept. If they decline (or if the plan is one batch), execute inline.

**Execution model - one worker per work-budgeted batch, sequential:**

```
Batch 1 (T1, T2)  ------→ Batch Worker 1 ------→ compact summary ------→ orchestrator updates tasks.md
Batch 2 (T3, T4)  ------→ Batch Worker 2 ------→ compact summary ------→ orchestrator updates tasks.md
Batch 3 (T5)      ------→ Batch Worker 3 ------→ compact summary ------→ orchestrator updates tasks.md
...
```

Batches run strictly sequentially: a batch never starts until the previous batch's summary shows all its tasks complete.

**What a batch worker receives:**

- The task definitions for **every** task in its batch (from `tasks.md`)
- The Test Coverage Matrix and Gate Check Commands (from `tasks.md`)
- `references/coding-principles.md`
- Relevant `spec.md` and `design.md` context for the feature (not all specs)

**What a batch worker does:**

Executes ALL tasks in its assigned batch **in order** - following the `implement.md` cycle for each task (implement → gate → atomic commit). It does NOT spawn further sub-agents. After completing all tasks in the batch, the worker reports a **compact summary** to the orchestrator:

```
Batch [N] complete:
- Tasks done: [list with commit hashes]
- Tests: [N passed, 0 failed]
- Deviations/blockers: [none | description]
```

No raw logs, no full test output - only the above fields keep the main context clean.

**No nesting:** Batch workers execute their tasks themselves. They never spawn sub-sub-agents. Execution is strictly sequential within and across batches - there is no intra-phase or intra-batch parallelism.

**The orchestrating agent's role during Execute:**

1. Run `plan_batches.py <feature>` - if it prints more than one batch, offer batch sub-agents and wait for the user to accept
2. Dispatch the next batch to a worker (or execute inline if not using sub-agents), written on tasks.md's `**Dispatched:**` line first
3. Receive the compact summary
4. Update `tasks.md` with results
5. If all tasks in the summary show complete: dispatch the next batch
6. If a task failed: the worker has already stopped; decide fix/escalate before dispatching the next batch

**Failure handling:** If a task in a batch fails (gate does not pass, blocker hit), the worker stops and includes the failure in its summary. The next batch does not start until the current batch's summary shows all tasks complete. The orchestrator decides: fix and re-run, or escalate to the user. If the worker itself dies (empty response, no choices, rate limit) rather than reporting a failure, re-cut the batch smaller - one task per worker - before treating it as a task problem.

**Do not estimate tokens to size a batch.** The planner counts work units; a token estimate nobody measured is a guess dressed as a signal. If a worker ran out of room, lower `--budget` and re-run the planner.

---

## Verifier and screens sub-agent

**Always-on, never prompted - once per feature.** After the last task is committed, the orchestrator
runs `check_proofs.py`, then dispatches two fresh sub-agents in parallel over the same `HEAD`: the
Verifier ([validate.md](validate.md)) and, when a criterion cites a capture, the screens sub-agent
([verify-screens.md](verify-screens.md)). Neither is a batch worker, neither is the author, and
neither fixes anything. A batch worker never dispatches either. Each dispatch goes on tasks.md's
`**Dispatched:**` line before it is sent; an orchestrator that finds one there with no report on disk
waits for it rather than sending another.

**What they receive:** the Verifier gets `spec.md`, tasks.md, `proofs.md`, the diff range and
`validate.md`; the screens sub-agent gets `spec.md`, the captures, the `**Walked:**` line and
`verify-screens.md`. Neither gets the author's reasoning.

**What comes back:** the Verifier writes `verification.md` (verdict, a `## Checks` row judging each
check's test, a findings table with a `Closed` column); the screens sub-agent writes
`screens.md` (a verdict per picture and one inventory each). Both return their findings in chat.

**Failure handling:** every finding is fixed in one pass, then `check_proofs.py` runs again and the
screens sub-agent re-opens only the rows that differed, writing `**Round**: 2`. There is no second
Verifier and no third round: what still fails goes to the user. The gate is
`python3 <skill-dir>/scripts/validate_verification.py <feature>`.

**Standalone fallback:** without sub-agents, run each file in a new session and write
`self-verified (degraded - no sub-agent)` in its report; the gate warns.

---

## Model Tier per Role

**Applies only if the harness can assign a model per sub-agent.** If it cannot, ignore this section and run everything on the default model - the workflow is correct either way. The point is to spend high-reasoning capacity where ambiguity and consequence are high, and a faster tier where the work is mechanical, instead of paying top-tier cost uniformly.

Judge the tier by the work in front of the role, not by the role's title:

| Role / work | Characteristic | Suggested tier |
| ----------- | -------------- | -------------- |
| Design phase | High ambiguity, hard-to-reverse structural decisions | High-reasoning |
| Batch worker - core-domain or high-ambiguity phase | Non-obvious logic, tricky edge cases, novel integration | High-reasoning |
| Batch worker - mechanical phase | Entities, DTOs, config, wiring, straightforward CRUD against a settled pattern | Faster / cheaper |
| Verifier | Adversarial reasoning: judges each check's test against its criterion, designs own examples | Mid-to-high |
| Specify / Tasks authoring | Structured but judgment-heavy | Mid-to-high |

**Rules of thumb:**

- When unsure, size up, not down. An under-powered worker on ambiguous logic produces gaps the Verifier then has to catch - more expensive than paying for reasoning once.
- The Verifier is never the cheapest tier; a weak Verifier defeats the author ≠ verifier gate.
- Set the tier per batch, from that batch's phases. A feature can mix tiers across batches.
- This is advisory metadata only. No gate, commit, or verification step depends on it.
