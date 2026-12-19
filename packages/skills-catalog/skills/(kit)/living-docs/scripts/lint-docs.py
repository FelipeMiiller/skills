#!/usr/bin/env python3
"""Deterministic living-docs linter: zero ADR/Spec mentions and zero broken relative links."""

from __future__ import annotations

import pathlib
import re
import sys

FORBIDDEN_PATTERNS = [
    (re.compile(r"\bADR-\d+\b", re.IGNORECASE), "ADR identifier"),
    (re.compile(r"\bSpec-\d+\b", re.IGNORECASE), "Spec identifier"),
    (re.compile(r"docs/adr/", re.IGNORECASE), "docs/adr/ path"),
    (re.compile(r"(?:^|[/\s(])\.specs/", re.IGNORECASE), ".specs/ path"),
]
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


def collect_markdown_files(targets: list[str]) -> list[pathlib.Path]:
    files: list[pathlib.Path] = []
    for raw in targets:
        p = pathlib.Path(raw)
        if p.is_file() and p.suffix.lower() == ".md":
            files.append(p)
        elif p.is_dir():
            for md in sorted(p.rglob("*.md")):
                if any(part in {"node_modules", ".git", "dist"} for part in md.parts):
                    continue
                files.append(md)
    return files


def lint_file(md_path: pathlib.Path) -> list[str]:
    violations: list[str] = []
    in_fence = False
    lines = md_path.read_text(encoding="utf-8").splitlines()

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue

        for pattern, label in FORBIDDEN_PATTERNS:
            if pattern.search(line):
                violations.append(f"{md_path}:{lineno}: forbidden {label} reference")

        for target in LINK_RE.findall(line):
            clean = target.strip().split()[0]
            if (
                not clean
                or clean.startswith("#")
                or re.match(r"^(?:https?|mailto|file|conversation):", clean, re.IGNORECASE)
            ):
                continue
            rel_path = clean.split("#", 1)[0]
            if not rel_path:
                continue
            resolved = (md_path.parent / rel_path).resolve()
            if not resolved.exists():
                violations.append(f"{md_path}:{lineno}: broken relative link -> {clean}")

    return violations


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) < 2:
        print("Usage: lint-docs.py <markdown-file-or-dir> [...]", file=sys.stderr)
        return 2

    files = collect_markdown_files(sys.argv[1:])
    if not files:
        print("ERROR: No markdown files found in given target(s).", file=sys.stderr)
        return 1

    all_violations: list[str] = []
    for md in files:
        all_violations.extend(lint_file(md))

    if all_violations:
        print(f"LINT-DOCS FAILED ({len(all_violations)} issue(s)):")
        for v in all_violations:
            print(f"  - {v}")
        return 1

    print(f"LINT-DOCS OK: {len(files)} markdown file(s) checked, 0 forbidden refs, 0 broken links.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
