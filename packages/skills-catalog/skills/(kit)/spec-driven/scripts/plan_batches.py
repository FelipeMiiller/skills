#!/usr/bin/env python3
"""
plan_batches.py - size a feature's worker batches by *work*, not by task count.

A task count is a poor proxy for a worker's context load. One task can be a
one-line type change; the next can be seven compressors plus their unit tests.
Sizing by task count put a whole six-task phase into one worker, and that
worker ran out of context before it finished the phase - twice.

The unit here is the **work unit**: one acceptance criterion in a task's
`**Done when**` list. Each criterion is one behaviour to implement and one test
to write, so it is the closest honest proxy for the code a task produces. A
task that touches a shared file also costs more than one that does not, because
the worker has to re-read that file; the plan reports both numbers so the
Coordinator can see where the weight is.

    python3 <skill-dir>/scripts/plan_batches.py [feature] [--root DIR]
                                                  [--budget N] [--json]

Exit codes: 0 plan printed, 1 the plan cannot be built as written, 2 usage.
"""

import argparse
import json
import os
import re
import sys

# One worker's budget, in work units. The old rule said "~7 tasks"; a task
# here can carry 5-14 criteria, so the same number meant wildly different
# loads. 12 criteria is roughly two three-criterion tasks or one large one.
DEFAULT_BUDGET_WORK_UNITS = 12

TASK_RE = re.compile(r"^###\s*(T\d+)\s*:\s*(.+)$")
CRITERION_RE = re.compile(r"^\s*-\s*\[\s*\]\s+(.+)$")
DEPENDS_RE = re.compile(r"^\*\*Depends on\*\*:\s*(.+)$", re.M)
FILE_RE = re.compile(r"`((?:server|packages|ui|cli|scripts)/[^`]+)`")
PHASE_HEAD_RE = re.compile(r"^#{2,4}\s*(Phase\s*\d+)\s*:?", re.IGNORECASE)
TASK_ID_RE = re.compile(r"\bT\d+\b")


def resolve_tasks(target, root):
    if target:
        cand = os.path.join(root, ".specs", "features", target, "tasks.md")
        if os.path.isfile(cand):
            return cand
    base = os.path.join(root, ".specs", "features")
    if not os.path.isdir(base):
        return None
    for d in sorted(os.listdir(base)):
        cand = os.path.join(base, d, "tasks.md")
        if os.path.isfile(cand):
            return cand
    return None


def section_body(lines, name):
    """The lines under a `## name` heading, up to the next `##`."""
    out, inside = [], False
    for ln in lines:
        s = ln.strip()
        if re.match(r"^#{1,2}\s+\S", s):
            inside = re.match(r"^#{1,2}\s+" + re.escape(name) + r"\s*$", s, re.IGNORECASE) is not None
            continue
        if inside:
            out.append(s)
    return out


def parse_tasks(lines):
    """Ordered tasks: id, title, criteria (work units), files, deps."""
    body = section_body(lines, "Task Breakdown")
    tasks = []
    for i, ln in enumerate(body):
        m = TASK_RE.match(ln)
        if not m:
            continue
        tid, title = m.group(1), m.group(2).strip()
        seg = []
        for nxt in body[i + 1:]:
            if TASK_RE.match(nxt):
                break
            seg.append(nxt)
        text = "\n".join(seg)
        # Count per line, not with one regex over the joined text: a trailing
        # `\s+` swallows the newline and the next line then fails to match.
        criteria = sum(1 for ln in seg if CRITERION_RE.match(ln))
        dep_match = DEPENDS_RE.search(text)
        deps = []
        if dep_match:
            raw = dep_match.group(1).strip()
            if raw.lower() != "none":
                deps = re.findall(r"T\d+", raw)
        files = sorted(set(FILE_RE.findall(text)))
        tasks.append({
            "id": tid,
            "title": title,
            "criteria": criteria,
            "files": files,
            "deps": deps,
        })
    return tasks


def phase_of_tasks(lines):
    """Map task id -> phase label, read from the Execution Plan's phase blocks.

    A phase block is drawn either as task headers or as an arrow diagram
    (`T1 -> T2`, `T1 ──→ T2`, or a lone `T13`). Matching only `T1 → T2` left a
    single-task phase unphased and a box-drawing arrow unmatched, so the plan
    reported phases it could not see. Earliest phase wins, so a cross-phase edge
    (`T6 -> T8` under Phase 2) never drags T6 out of Phase 1.
    """
    plan = section_body(lines, "Execution Plan")
    phase = None
    out = {}
    for ln in plan:
        head = PHASE_HEAD_RE.match(ln)
        if head:
            phase = head.group(1)
            continue
        if phase:
            for tid in TASK_ID_RE.findall(ln.upper()):
                out.setdefault(tid, phase)
    return out


def check_dependency_order(tasks):
    """Every dependency must point backward in the file order.

    A forward dependency means the file order is not topological, so a
    contiguous slice cannot be a valid batch - the planner has to say so
    instead of producing a plan that cannot run.
    """
    order = {t["id"]: i for i, t in enumerate(tasks)}
    problems = []
    for t in tasks:
        for d in t["deps"]:
            if d not in order:
                problems.append(f"{t['id']} depends on {d}, which is not a task in this file")
            elif order[d] > order[t["id"]]:
                problems.append(
                    f"{t['id']} depends on {d}, which comes later in the file - "
                    "the task order is not topological"
                )
    return problems


def pack(tasks, budget):
    """Greedy contiguous packing in file order, then prefer a phase boundary.

    A cut lands at a phase boundary when moving it there still fits the
    budget. When a phase alone exceeds the budget the cut stays inside the
    phase - the phase was too coarse, and the plan says so instead of
    silently overloading the worker.
    """
    if not tasks:
        return []
    batches = []
    current = []
    current_work = 0
    for t in tasks:
        work = t["criteria"]
        if current and current_work + work > budget:
            batches.append(current)
            current, current_work = [], 0
        current.append(t)
        current_work += work
    if current:
        batches.append(current)

    # Prefer phase boundaries: if the batch ends mid-phase and the whole next
    # phase still fits the budget, move the cut to the end of that phase.
    refined = []
    for idx, batch in enumerate(batches):
        if idx == len(batches) - 1:
            refined.append(batch)
            continue
        next_batch = batches[idx + 1]
        same_phase_tail = []
        for t in next_batch:
            if t["phase"] == batch[-1]["phase"]:
                same_phase_tail.append(t)
            else:
                break
        if same_phase_tail:
            moved = batch + same_phase_tail
            if sum(t["criteria"] for t in moved) <= budget:
                refined.append(moved)
                batches[idx + 1] = next_batch[len(same_phase_tail):]
                continue
        refined.append(batch)
    return [b for b in refined if b]


def build_plan(tasks, budget):
    """The plan plus the warnings a Coordinator has to act on."""
    warnings = []
    phases = {}
    for t in tasks:
        phases.setdefault(t.get("phase", "?"), []).append(t)

    for phase, group in phases.items():
        work = sum(t["criteria"] for t in group)
        if work > budget:
            warnings.append(
                f"{phase} alone is {work} work units, over the {budget} budget - it "
                "will be split across workers"
            )
    for t in tasks:
        if t.get("phase", "unphased") == "unphased":
            warnings.append(
                f"{t['id']} is in no phase in the Execution Plan - draw it under a "
                "`### Phase N` header, or the planner cannot tell where its phase ends"
            )
        if t["criteria"] > budget:
            warnings.append(
                f"{t['id']} is {t['criteria']} work units, over the {budget} budget on "
                "its own - split it into smaller tasks during Tasks"
            )
        if t["criteria"] == 0:
            warnings.append(f"{t['id']} has no criteria in its `Done when` - the plan cannot size it")

    batches = pack(tasks, budget)
    total_work = sum(t["criteria"] for t in tasks)
    shaped = []
    for i, batch in enumerate(batches):
        phases_in = []
        for t in batch:
            if t["phase"] not in phases_in:
                phases_in.append(t["phase"])
        work = sum(t["criteria"] for t in batch)
        if len(phases_in) > 1:
            warnings.append(
                f"batch {i + 1} spans {len(phases_in)} phases ({', '.join(phases_in)}) - "
                "the phase boundary was crossed because the work did not fit"
            )
        shaped.append({
            "index": i + 1,
            "work": work,
            "phases": phases_in,
            "tasks": [{"id": t["id"], "title": t["title"], "criteria": t["criteria"]} for t in batch],
        })
    return {
        "budget": budget,
        "totalWork": total_work,
        "taskCount": len(tasks),
        "batches": shaped,
        "warnings": warnings,
    }


def print_plan(plan, tasks_path):
    print(f"plan_batches: {plan['taskCount']} tasks, {plan['totalWork']} work units, "
          f"budget {plan['budget']} -> {len(plan['batches'])} batch(es)")
    print(f"plan_batches: {tasks_path}\n")
    for b in plan["batches"]:
        print(f"Batch {b['index']}  [{b['work']} work units]  phases: {', '.join(b['phases'])}")
        for t in b["tasks"]:
            print(f"  {t['id']:4} {t['criteria']:3} criteria  {t['title']}")
        print()
    if plan["warnings"]:
        print("Warnings:")
        for w in plan["warnings"]:
            print(f"  - {w}")
        print()
    if len(plan["batches"]) <= 1:
        print("One batch: execute inline in the main window, no sub-agent.")
    else:
        print(f"Offer the user {len(plan['batches'])} phase-batch workers before dispatching any.")


def main(argv=None):
    p = argparse.ArgumentParser(prog="plan_batches.py", description="Size a feature's worker batches by work, not by task count.")
    p.add_argument("target", nargs="?", default=None)
    p.add_argument("--root", default=".")
    p.add_argument("--budget", type=int, default=DEFAULT_BUDGET_WORK_UNITS)
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)

    if args.budget < 1:
        print("plan_batches: --budget must be at least 1", file=sys.stderr)
        return 2

    path = resolve_tasks(args.target, args.root)
    if not path:
        print("plan_batches: could not locate a tasks.md. Pass a feature name or --root.", file=sys.stderr)
        return 2

    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()

    tasks = parse_tasks(lines)
    if not tasks:
        print(f"plan_batches: no tasks parsed from {path}", file=sys.stderr)
        return 1

    problems = check_dependency_order(tasks)
    if problems:
        for prob in problems:
            print(f"plan_batches: {prob}", file=sys.stderr)
        return 1

    phases = phase_of_tasks(lines)
    for t in tasks:
        t["phase"] = phases.get(t["id"], "unphased")

    plan = build_plan(tasks, args.budget)
    if args.json:
        print(json.dumps(plan, indent=2))
    else:
        print_plan(plan, path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
