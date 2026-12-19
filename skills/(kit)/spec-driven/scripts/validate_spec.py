#!/usr/bin/env python3
"""
validate_spec.py - deterministic closure-gate checks for a feature spec.md.

Turns the Requirement Closure Gate (Specify phase) into a checkable pass/fail
run BEFORE a spec is presented for confirmation, instead of trusting the model
to remember the checks. Pure standard library, zero dependencies. Operates only
on the spec.md markdown artifact - never on the target codebase - so it stays
stack-agnostic and tool-agnostic.

What it checks (heuristic markdown inspection, not a full parser):
  ERROR  - a required section is missing
  ERROR  - an acceptance criterion has no SHALL (not testable / not EARS-shaped)
  ERROR  - an Assumptions row has an empty "Chosen default" or "Rationale" cell
  ERROR  - a Requirement Traceability row has a malformed ID
  ERROR  - a capture under captures/ with no Sources line, non-binding with no quote of the user,
           not cited by a criterion, or not shown as an image (`![..](captures/..)`)
  ERROR  - a binding source and no `## Differences from the source`, or a row not confirmed under an
           active AD-NNN in .specs/STATE.md
  WARN   - an AC has SHALL but no recognizable EARS lead keyword
  WARN   - template placeholder rows are still present (spec not filled in)
  WARN   - open questions are not explicitly resolved: no `Open questions:` line, a line that
           claims `none` while an assumption row is still unconfirmed, or a line that names a
           question the Assumptions table does not carry

Usage:
  python3 <skill-dir>/scripts/validate_spec.py [target] [--root DIR] [--strict]

  Invoke from the skill directory that ships this script (not the project root).
  target    Path to a spec.md, a feature directory, or a project root.
            Omitted -> auto-detect the single feature under <root>/.specs/features/.
  --root    Project root that contains .specs/ (default: current dir).
  --strict  Treat warnings as errors.

Exit codes: 0 pass, 1 errors found (or warnings under --strict), 2 usage error.
"""

import argparse
import os
import re
import sys

from lean_config import BINDING_RE, NOT_BINDING_RE

IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif")
USER_QUOTE_RE = re.compile(r"\buser\b[^\"“]*[\"“][^\"”]{3,}[\"”]", re.IGNORECASE)
AD_ID_RE = re.compile(r"\bAD-\d{3,}\b")

REQUIRED_SECTIONS = [
    "Problem Statement",
    "Out of Scope",
    "Assumptions & Open Questions",
    "User Stories",
    "Requirement Traceability",
]

# A spec that repeats the same number across many criteria drifts: two criteria
# state the same constant differently and neither is wrong on its own. Every
# shared constant belongs in one Definitions row, and the criteria name it.
DEFINITIONS_SECTION = "Definitions"
# A criterion that names a shared constant must reference a definition row.
# A constant name carries an underscore; a bare uppercase word (`FATAL`, `ERROR`)
# is an enum value or a keyword, not a shared constant.
DEFINITION_REF_RE = re.compile(r"`([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)`")
# The same pattern, applied to a definition table's first cell.
DEFINITION_NAME_RE = re.compile(r"^`?([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)`?$")
# The approval line the skill writes when the user approves in their own words.
APPROVAL_RE = re.compile(r"\*\*Approved\*\*:\s*\d{4}-\d{2}-\d{2}\s*-\s*user:\s*\"(.+)\"")

ID_RE = re.compile(r"^[A-Z][A-Z0-9]*-\d+$")
PLACEHOLDER_RE = re.compile(r"^\s*\[.+\]\s*$")
STATUS_VALUES = {"pending", "in design", "in tasks", "implementing", "verified"}
# A `Confirmed?` cell that means the decision is settled: the user said yes, or the
# user delegated it / declined to discuss it. Anything else is still the user's call,
# and a row that is still the user's call is an open question - whatever the
# `Open questions:` line claims about itself.
SETTLED_RE = re.compile(r"^\W*(?:y(?:es)?\b|user\s+(?:delegated|declined))", re.IGNORECASE)


def unconfirmed_rows(data):
    """Assumption rows whose `Confirmed?` cell still waits on the user.

    Only a 4-column table carries a `Confirmed?` cell; a table without one says
    nothing about what is pending, so it is not read as pending.
    """
    pending = []
    for r in data:
        cells = split_row(r)
        if len(cells) < 4:
            continue
        if PLACEHOLDER_RE.match(cells[0]) and PLACEHOLDER_RE.match(cells[1]):
            continue  # untouched template row
        if not SETTLED_RE.match(cells[3]):
            pending.append(cells[0])
    return pending


def resolve_spec(target, root):
    """Return the path to a spec.md from a file, dir, or auto-detect."""
    if target:
        if os.path.isfile(target):
            return target
        if os.path.isdir(target):
            cand = os.path.join(target, "spec.md")
            if os.path.isfile(cand):
                return cand
            # maybe it's a project root
            return _autodetect(target)
        # Not a path: treat as a feature name under <root>/.specs/features/<name>/
        cand = os.path.join(root, ".specs", "features", target, "spec.md")
        if os.path.isfile(cand):
            return cand
        return None
    return _autodetect(root)


def _autodetect(root):
    base = os.path.join(root, ".specs", "features")
    if not os.path.isdir(base):
        return None
    features = [
        d for d in sorted(os.listdir(base))
        if os.path.isfile(os.path.join(base, d, "spec.md"))
    ]
    if len(features) == 1:
        return os.path.join(base, features[0], "spec.md")
    if len(features) == 0:
        return None
    # Ambiguous: signal the caller with the list.
    raise SystemExit(
        "validate_spec: multiple features found; pass one explicitly:\n  "
        + "\n  ".join(os.path.join(base, f, "spec.md") for f in features)
    )


def split_row(line):
    cells = line.strip().strip("|").split("|")
    return [c.strip() for c in cells]


def is_separator(line):
    return bool(re.match(r"^\s*\|?[\s:|-]+\|?\s*$", line)) and "-" in line


def section_bounds(lines, name):
    """Return (start, end) line indices for a `## name` section body."""
    start = None
    for i, ln in enumerate(lines):
        if re.match(r"^#{1,3}\s+" + re.escape(name) + r"\s*$", ln.strip()):
            start = i + 1
            break
    if start is None:
        return None
    end = len(lines)
    for j in range(start, len(lines)):
        if re.match(r"^#{1,3}\s+\S", lines[j]):
            end = j
            break
    return (start, end)


def classify_ears(text):
    """Return (ok, note). ok requires a SHALL; note records the EARS pattern."""
    t = text.strip()
    low = t.lower()
    has_shall = bool(re.search(r"\bshall\b", low))
    if not has_shall:
        return (False, "no SHALL")
    kws = []
    if re.search(r"\bwhile\b", low):
        kws.append("WHILE")
    if re.search(r"\bwhen\b", low):
        kws.append("WHEN")
    if re.match(r"^\s*if\b", low) or re.search(r"\bif\b.*\bthen\b", low):
        kws.append("IF/THEN")
    if re.search(r"\bwhere\b", low):
        kws.append("WHERE")
    if len(kws) >= 2:
        return (True, "complex (" + "+".join(kws) + ")")
    if kws:
        pattern = {
            "WHILE": "state-driven",
            "WHEN": "event-driven",
            "IF/THEN": "unwanted-behavior",
            "WHERE": "optional-feature",
        }[kws[0]]
        return (True, pattern)
    if re.match(r"^\s*the\b", low):
        return (True, "ubiquitous")
    return (True, "warn: SHALL present but no EARS lead keyword")


def check(spec_path):
    with open(spec_path, "r", encoding="utf-8") as f:
        text = f.read()
    lines = text.splitlines()
    errors, warnings = [], []

    # 1. Required sections.
    for name in REQUIRED_SECTIONS:
        if section_bounds(lines, name) is None:
            errors.append(f"missing required section: ## {name}")

    # 2. Acceptance criteria are EARS-shaped (have a SHALL).
    in_ac = False
    for i, ln in enumerate(lines, start=1):
        stripped = ln.strip()
        if re.match(r"^\*{0,2}Acceptance Criteria\*{0,2}\s*:?\s*$", stripped):
            in_ac = True
            continue
        if in_ac:
            m = re.match(r"^\s*\d+\.\s+(.*)$", ln)
            if m:
                item = m.group(1).strip()
                if PLACEHOLDER_RE.match(item):
                    continue  # untouched template row
                ok, note = classify_ears(item)
                if not ok:
                    errors.append(f"L{i}: acceptance criterion has no SHALL (not testable): {item[:70]}")
                elif note.startswith("warn"):
                    warnings.append(f"L{i}: AC has SHALL but no EARS keyword (WHEN/WHILE/WHERE/IF or ubiquitous 'The … shall'): {item[:60]}")
            elif stripped == "" or re.match(r"^#{1,3}\s", ln) or stripped.startswith("**"):
                in_ac = False

    # 3. Assumptions table cells filled.
    b = section_bounds(lines, "Assumptions & Open Questions")
    if b:
        rows = [lines[i] for i in range(*b) if lines[i].strip().startswith("|")]
        data = [r for r in rows if not is_separator(r)]
        # drop the header row (first table row)
        if data:
            data = data[1:]
        template_seen = False
        for r in data:
            cells = split_row(r)
            if len(cells) < 3:
                continue
            assumption, chosen, rationale = cells[0], cells[1], cells[2]
            if PLACEHOLDER_RE.match(assumption) and PLACEHOLDER_RE.match(chosen):
                template_seen = True
                continue
            if not chosen or PLACEHOLDER_RE.match(chosen):
                errors.append(f"assumption '{assumption[:40]}' has empty 'Chosen default'")
            if not rationale or PLACEHOLDER_RE.match(rationale):
                errors.append(f"assumption '{assumption[:40]}' has empty 'Rationale'")
        if template_seen:
            warnings.append("Assumptions table still contains template placeholder rows")
        # open questions line, read against the table: a line that says `none` while a
        # row still waits on the user is the lie a gate should catch, not a pass. Saying
        # `none` is impossible when questions are pending, so demanding it pushes the
        # author to word around the gate instead of recording the questions.
        oq = [lines[i] for i in range(*b) if "open questions" in lines[i].lower()]
        oq_clean = re.sub(r"[*_]", "", " ".join(oq)).lower()
        claims_none = bool(re.search(r"open questions.*:\s*none", oq_clean))
        pending = unconfirmed_rows(data)
        if not oq:
            warnings.append("no 'Open questions:' line in Assumptions section")
        elif claims_none and pending:
            warnings.append(
                f"the 'Open questions:' line says none, but {len(pending)} assumption row(s) are still "
                f"unconfirmed ('{pending[0][:40]}') - a spec with questions pending the user is a draft: "
                "write `Open questions: <n> pending - logged above, awaiting the user`, or answer them"
            )
        elif not claims_none and not pending:
            warnings.append(
                "open questions do not read as resolved: the line names a question the Assumptions "
                "table does not carry - log it as a row (default + rationale + Confirmed?) or say "
                "'Open questions: none'"
            )

    # 4. Requirement traceability IDs.
    b = section_bounds(lines, "Requirement Traceability")
    if b:
        rows = [lines[i] for i in range(*b) if lines[i].strip().startswith("|")]
        data = [r for r in rows if not is_separator(r)]
        if data:
            data = data[1:]
        template_seen = False
        real_ids = 0
        for r in data:
            cells = split_row(r)
            if not cells:
                continue
            rid = cells[0]
            if PLACEHOLDER_RE.match(rid) or "[" in rid:
                template_seen = True
                continue
            if not rid:
                continue
            if not ID_RE.match(rid):
                errors.append(f"malformed requirement ID: '{rid}' (expected e.g. AUTH-01)")
            else:
                real_ids += 1
        if template_seen and real_ids == 0:
            warnings.append("Requirement Traceability has only template rows (no real IDs yet)")

    errors += check_sources(lines, spec_path)
    errors += check_definitions(lines)
    errors += check_state_handoff(spec_path)
    return errors, warnings


def check_definitions(lines):
    """Shared constants live in one Definitions table; criteria name them.

    Without this, the same byte limit is restated in a dozen criteria and the
    spec drifts into self-contradiction (one criterion says 4096, another says
    1000000, a third invents a cap nobody agreed to). A criterion that uses a
    named constant must cite a row in the table.

    The table is required only when the evidence shows repetition: a spec with
    few criteria and no restated constant does not need one.
    """
    errors = []
    b = section_bounds(lines, DEFINITIONS_SECTION)

    # Evidence of a shared constant: the same numeric literal in 3+ criteria.
    counts = {}
    for ln in lines:
        if not re.match(r"^\s*\d+\.\s+", ln):
            continue
        for num in re.findall(r"\b(\d{3,})\b", ln):
            counts[num] = counts.get(num, 0) + 1
    repeated = {n for n, c in counts.items() if c >= 3}

    if b is None:
        if repeated:
            return [
                f"missing required section: ## {DEFINITIONS_SECTION} - the constant(s) "
                f"{', '.join(sorted(repeated))} are restated across criteria; shared constants "
                "(byte limits, caps, error codes, formats) belong in one table, not repeated"
            ]
        return []

    rows = [lines[i] for i in range(*b) if lines[i].strip().startswith("|")]
    data = [r for r in rows if not is_separator(r)]
    if data:
        data = data[1:]  # drop the header row
    defined = set()
    for r in data:
        cells = split_row(r)
        if not cells:
            continue
        name = cells[0].strip()
        if not name or PLACEHOLDER_RE.match(cells[0]):
            continue
        if len(cells) < 2 or not cells[1].strip():
            errors.append(f"definition '{name}' has no value")
            continue
        m = DEFINITION_NAME_RE.match(name)
        if not m:
            errors.append(f"definition '{name}' is not a CONSTANT_NAME (UPPER_SNAKE_CASE)")
            continue
        defined.add(m.group(1))

    # Every named constant used in a criterion must be defined.
    used = set()
    for i, ln in enumerate(lines, start=1):
        if not re.match(r"^\s*\d+\.\s+", ln):
            continue
        for name in DEFINITION_REF_RE.findall(ln):
            if name not in defined:
                errors.append(
                    f"L{i}: criterion uses `{name}` but ## {DEFINITIONS_SECTION} does not define it"
                )
            used.add(name)

    if defined and not used:
        errors.append(
            f"## {DEFINITIONS_SECTION} defines constants no criterion references - a definition "
            "nobody cites is a definition nobody checks"
        )
    return errors


def _body(lines, name):
    """A `## name` section with its `###` subsections, up to the next `#` or `##` heading."""
    out, inside = [], False
    for ln in lines:
        s = ln.strip()
        if re.match(r"^#{1,2}\s+\S", s):
            inside = re.match(r"^#{1,2}\s+" + re.escape(name) + r"\s*$", s) is not None
            continue
        if inside:
            out.append(s)
    return out


def _active_decisions(spec_path):
    """AD ids marked active in .specs/STATE.md (the project root is the folder holding .specs/)."""
    cur = os.path.dirname(os.path.abspath(spec_path))
    while True:
        state = os.path.join(cur, ".specs", "STATE.md")
        if os.path.isfile(state):
            with open(state, encoding="utf-8") as f:
                return {m.group(0) for ln in f if "active" in ln.lower() for m in AD_ID_RE.finditer(ln)}
        parent = os.path.dirname(cur)
        if parent == cur:
            return set()
        cur = parent


def _state_file(spec_path):
    """The .specs/STATE.md above this spec, or None."""
    cur = os.path.dirname(os.path.abspath(spec_path))
    while True:
        state = os.path.join(cur, ".specs", "STATE.md")
        if os.path.isfile(state):
            return state
        parent = os.path.dirname(cur)
        if parent == cur:
            return None
        cur = parent


# The fields the `## Handoff` snapshot must carry, so a new session resumes
# from the snapshot instead of from the conversation that is gone.
HANDOFF_FIELDS = (
    "Feature",
    "Phase / Task",
    "Completed",
    "In-progress",
    "Next step",
    "Blockers",
    "Uncommitted files",
    "Branch",
)


def check_state_handoff(spec_path):
    """`.specs/STATE.md` must carry a filled `## Handoff` snapshot.

    The section is written when the user pauses or a session ends, so it is the
    only thing that survives between sessions. A feature that was never paused
    has no section and owes none. But a section that exists and holds no state
    is worse than no section: it looks like a resume point and holds nothing.
    """
    state = _state_file(spec_path)
    if not state:
        return []
    with open(state, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    body = _body(lines, "Handoff")
    if not any(re.match(r"^#{1,2}\s+Handoff\s*$", ln.strip()) for ln in lines):
        # The section does not exist at all: the feature has not been paused, and
        # an unpaused feature owes no snapshot.
        return []
    content = [ln for ln in body if ln.strip()]
    if not content:
        return [
            f"{state}: `## Handoff` is empty - it is the only thing that survives between "
            "sessions, so fill it (" + ", ".join(HANDOFF_FIELDS) + ") or the next session "
            "starts blind"
        ]
    errors = []
    for field in HANDOFF_FIELDS:
        # The field may carry a parenthetical hint after the bold name, as the
        # skill's format does for `**In-progress** (file:line):`.
        pattern = re.compile(
            r"^\s*[-*]?\s*\*\*" + re.escape(field) + r"\*\*(?:\s*\([^)]*\))?\s*:",
            re.IGNORECASE,
        )
        if not any(pattern.match(ln) for ln in body):
            errors.append(
                f"{state}: `## Handoff` has no `**{field}:**` field - the snapshot names "
                "where the work stands so a new session can resume from it"
            )
    return errors


def check_sources(lines, spec_path):
    """A capture that comes with the request binds; it is non-binding only on the user's quoted word.
    With a binding source, every capture is cited by a criterion and shown in the spec, and every
    departure from it is in `## Differences from the source`, approved under an active AD-NNN."""
    errors = []
    cdir = os.path.join(os.path.dirname(os.path.abspath(spec_path)), "captures")
    images = sorted(f for f in os.listdir(cdir) if f.lower().endswith(IMAGE_EXT) and ".running." not in f) \
        if os.path.isdir(cdir) else []
    sources = _body(lines, "Sources")
    binding = any(BINDING_RE.search(x) and not NOT_BINDING_RE.search(x) for x in sources)
    if images and section_bounds(lines, "Sources") is None:
        errors.append("captures/ holds the design but there is no `## Sources` section - one line per capture, "
                      "`![<name>](captures/<file>) - binding - <what it draws>`")
    stories = "\n".join(_body(lines, "User Stories"))
    shown = "\n".join(x for x in lines if "![" in x)
    for f in images:
        cited = [x for x in sources if f in x]
        bound = any(BINDING_RE.search(x) and not NOT_BINDING_RE.search(x) for x in cited)
        if sources and not cited:
            errors.append(f"Sources: the capture `{f}` has no line - a capture that comes with the request binds")
        elif cited and not bound and not all(USER_QUOTE_RE.search(x) for x in cited):
            errors.append(f"Sources: `{f}` is not binding and no line quotes the user calling it inspiration - "
                          "write `non-binding - user: \"<their words>\"` only when they said so")
        if binding and f.split(".")[0] not in stories:
            errors.append(f"no acceptance criterion cites the capture `{f}` - each screen's criterion names its "
                          "capture file, or the builder never aims at the picture")
        if f not in shown:
            errors.append(f"the capture `{f}` is not shown in the spec - put `![<name>](captures/{f})` on its "
                          "Sources line so whoever approves sees the screen")
    if binding:
        b = section_bounds(lines, "Differences from the source")
        if b is None:
            errors.append("a source binds but there is no `## Differences from the source` section - list every way "
                          "the product departs from it, or `None - the product matches the source`")
        else:
            active = _active_decisions(spec_path)
            rows = [lines[i] for i in range(*b) if lines[i].strip().startswith("|") and not is_separator(lines[i])][1:]
            for r in rows:
                cells = split_row(r)
                if not cells or not cells[0] or PLACEHOLDER_RE.match(cells[0]):
                    continue
                confirmed = cells[-1]
                if not re.match(r"^\W*y(es)?\b", confirmed, re.IGNORECASE):
                    errors.append(f"Differences '{cells[0][:40]}': Confirmed is '{confirmed[:20]}' - departing from a "
                                  "binding source is the user's call; ask it")
                elif not any(m in active for m in AD_ID_RE.findall(confirmed)):
                    errors.append(f"Differences '{cells[0][:40]}': cites no active AD-NNN in .specs/STATE.md - the "
                                  "decision holds the question and the answer")
    return errors


def main(argv=None):
    p = argparse.ArgumentParser(prog="validate_spec.py", description="Closure-gate checks for a feature spec.md.")
    p.add_argument("target", nargs="?", default=None)
    p.add_argument("--root", default=".")
    p.add_argument("--strict", action="store_true")
    p.add_argument(
        "--require-approval",
        action="store_true",
        help="Also require the user's approval line. Use before a reviewer or critic "
        "judges the spec: an unapproved spec is a draft, and critiquing it burns a "
        "round on wording the user has not settled.",
    )
    args = p.parse_args(argv)

    spec = resolve_spec(args.target, args.root)
    if not spec:
        print("validate_spec: could not locate a spec.md. Pass a path or run from the project root.", file=sys.stderr)
        return 2

    errors, warnings = check(spec)
    if args.require_approval:
        with open(spec, "r", encoding="utf-8") as f:
            spec_text = f.read()
        if not APPROVAL_RE.search(spec_text):
            errors.append(
                "spec has no `**Approved**: <YYYY-MM-DD> - user: \"<their words>\"` line - "
                "present it and stop; never write the approval yourself"
            )
    for w in warnings:
        print(f"  WARN  {w}")
    for e in errors:
        print(f"  ERROR {e}")
    fail = errors or (warnings and args.strict)
    print(f"\nvalidate_spec: {len(errors)} error(s), {len(warnings)} warning(s) in {spec}")
    return 1 if fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
