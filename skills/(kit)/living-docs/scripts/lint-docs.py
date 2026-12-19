#!/usr/bin/env python3
"""Deterministic living-docs linter.

Checks, with zero tolerance:
- ADR/spec references in living docs, including loose forms ("ADR 42",
  "adr/0007-...", "specs/cart-recovery", ".specs/", "the spec says").
- Broken relative links and broken #anchors (same file and cross-file).
- Orphan docs: markdown files in a scanned tree with no inbound link
  (README.md maps and GLOSSARY.md are exempt).
- Parent over-summarizing: a README line linking a child README with more
  than 2 sentences or over 360 characters.
- Mermaid sanity: known diagram type, at least 2 lines, balanced brackets.
- Frontmatter, when present: owner + last_verified (YYYY-MM-DD) required.

Usage: lint-docs.py <markdown-file-or-dir> [...]
Exit 0 = clean, 1 = findings, 2 = usage error.
"""

from __future__ import annotations

import datetime
import pathlib
import re
import sys
import unicodedata

FORBIDDEN_PATTERNS = [
    (re.compile(r"\bADR[-\s]?\d+\b", re.IGNORECASE), "ADR identifier"),
    (re.compile(r"\bSpec[-\s]\d+\b", re.IGNORECASE), "Spec identifier"),
    (re.compile(r"(?:^|[\s(\[`'\"])(?:docs/)?adr/", re.IGNORECASE), "adr/ path"),
    (re.compile(r"(?:^|[\s(\[`'\"])\.specs/", re.IGNORECASE), ".specs/ path"),
    (re.compile(r"(?:^|[\s(\[`'\"])specs?/[A-Za-z0-9_.\-]+", re.IGNORECASE), "spec path"),
    (re.compile(r"\b(?:per|see|from|in)\s+(?:the\s+)?(?:ADR|spec)\b", re.IGNORECASE), "ADR/spec citation"),
    (re.compile(r"\b(?:the\s+)?(?:ADR|spec)\s+(?:says|said|defined|requires|required)\b", re.IGNORECASE), "ADR/spec citation"),
]
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
HEADING_RE = re.compile(r"^#{1,6}\s+(.*\S)\s*#*\s*$")
MERMAID_TYPES = (
    "flowchart", "graph", "sequenceDiagram", "stateDiagram-v2", "stateDiagram",
    "erDiagram", "classDiagram", "journey", "gantt", "pie", "mindmap",
    "timeline", "gitGraph", "C4Context", "C4Container", "C4Component",
)
EXEMPT_ORPHAN_NAMES = {"readme.md", "glossary.md", "glossary-map.md", "changelog.md"}
SKIP_DIRS = {"node_modules", ".git", "dist"}


def collect_markdown_files(targets: list[str]) -> tuple[list[pathlib.Path], bool]:
    """Return (files, scanned_a_directory)."""
    files: list[pathlib.Path] = []
    scanned_dir = False
    for raw in targets:
        p = pathlib.Path(raw)
        if p.is_file() and p.suffix.lower() == ".md":
            files.append(p)
        elif p.is_dir():
            scanned_dir = True
            for md in sorted(p.rglob("*.md")):
                if any(part in SKIP_DIRS for part in md.parts):
                    continue
                files.append(md)
    # De-duplicate, keep order.
    seen: set[pathlib.Path] = set()
    unique = []
    for f in files:
        key = f.resolve()
        if key not in seen:
            seen.add(key)
            unique.append(f)
    return unique, scanned_dir


def slugify(heading: str) -> str:
    """GitHub-style heading anchor."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)  # links -> text
    text = re.sub(r"[`*_~]", "", text)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = text.strip().lower()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"[\s_]+", "-", text).strip("-")


def heading_anchors(lines: list[str]) -> set[str]:
    anchors: set[str] = set()
    counts: dict[str, int] = {}
    in_fence = False
    for line in lines:
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = HEADING_RE.match(line)
        if m:
            slug = slugify(m.group(1))
            if slug in counts:
                counts[slug] += 1
                anchors.add(f"{slug}-{counts[slug]}")
            else:
                counts[slug] = 0
                anchors.add(slug)
    return anchors


def check_frontmatter(md_path: pathlib.Path, lines: list[str]) -> list[str]:
    if not lines or lines[0].strip() != "---":
        return []
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return [f"{md_path}:1: frontmatter opened but never closed"]
    fields: dict[str, str] = {}
    for line in lines[1:end]:
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            fields[m.group(1).lower()] = m.group(2).strip().strip("'\"")
    violations = []
    # Only doc frontmatter is policed: owner/last_verified are the contract.
    if "owner" in fields or "last_verified" in fields or "last-verified" in fields:
        if not fields.get("owner"):
            violations.append(f"{md_path}:1: frontmatter missing 'owner'")
        verified = fields.get("last_verified") or fields.get("last-verified") or ""
        try:
            datetime.date.fromisoformat(verified)
        except ValueError:
            violations.append(
                f"{md_path}:1: frontmatter 'last_verified' must be YYYY-MM-DD, got {verified!r}"
            )
    return violations


def check_mermaid(md_path: pathlib.Path, start: int, block: list[str]) -> list[str]:
    body = [ln.strip() for ln in block if ln.strip() and not ln.strip().startswith("%%")]
    if len(body) < 2:
        return [f"{md_path}:{start}: mermaid block too short (needs type + content)"]
    first = body[0]
    if not any(first == t or first.startswith(t + " ") for t in MERMAID_TYPES):
        return [f"{md_path}:{start}: unknown mermaid diagram type: {first!r}"]
    text = "\n".join(block)
    violations = []
    for open_ch, close_ch in (("[", "]"), ("(", ")"), ("{", "}")):
        if text.count(open_ch) != text.count(close_ch):
            violations.append(
                f"{md_path}:{start}: mermaid unbalanced {open_ch}{close_ch} "
                f"({text.count(open_ch)} vs {text.count(close_ch)})"
            )
    return violations


def sentence_count(text: str) -> int:
    return len(re.findall(r"[.!?](?:\s|$)", text))


def lint_file(
    md_path: pathlib.Path,
    anchors_by_file: dict[pathlib.Path, set[str]],
    inbound: set[pathlib.Path],
) -> list[str]:
    violations: list[str] = []
    lines = md_path.read_text(encoding="utf-8").splitlines()
    violations.extend(check_frontmatter(md_path, lines))

    in_fence = False
    fence_lang = ""
    fence_start = 0
    fence_block: list[str] = []

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            if not in_fence:
                in_fence = True
                fence_lang = stripped[3:].strip().lower()
                fence_start = lineno
                fence_block = []
            else:
                if fence_lang == "mermaid":
                    violations.extend(check_mermaid(md_path, fence_start, fence_block))
                in_fence = False
                fence_lang = ""
            continue
        if in_fence:
            fence_block.append(line)
            continue

        for pattern, label in FORBIDDEN_PATTERNS:
            if pattern.search(line):
                violations.append(f"{md_path}:{lineno}: forbidden {label} reference")

        for target in LINK_RE.findall(line):
            clean = target.strip().split()[0].strip("<>") if target.strip() else ""
            if not clean or re.match(r"^(?:https?|mailto|file|conversation):", clean, re.IGNORECASE):
                continue
            rel_path, _, anchor = clean.partition("#")
            if rel_path:
                resolved = (md_path.parent / rel_path).resolve()
                if not resolved.exists():
                    violations.append(f"{md_path}:{lineno}: broken relative link -> {clean}")
                    continue
                if resolved.suffix.lower() == ".md":
                    inbound.add(resolved)
                target_file = resolved
            else:
                target_file = md_path.resolve()
            if anchor:
                anchors = anchors_by_file.get(target_file)
                if anchors is None and target_file.is_file():
                    anchors = heading_anchors(
                        target_file.read_text(encoding="utf-8").splitlines()
                    )
                    anchors_by_file[target_file] = anchors
                if anchors is not None and anchor.lower() not in anchors:
                    violations.append(f"{md_path}:{lineno}: broken anchor -> {clean}")

        # Parent over-summarizing: README line linking a child README.
        if md_path.name.lower() == "readme.md" and re.search(
            r"\]\([^)]*README\.md(?:#[^)]*)?\)", line, re.IGNORECASE
        ):
            plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line)
            if sentence_count(plain) > 2 or len(line) > 360:
                violations.append(
                    f"{md_path}:{lineno}: parent README over-summarizes child "
                    f"(>2 sentences or >360 chars); summarize in 1-2 sentences and link"
                )

    if in_fence:
        violations.append(f"{md_path}:{fence_start}: unclosed code fence")

    return violations


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) < 2:
        print("Usage: lint-docs.py <markdown-file-or-dir> [...]", file=sys.stderr)
        return 2

    files, scanned_dir = collect_markdown_files(sys.argv[1:])
    if not files:
        print("ERROR: No markdown files found in given target(s).", file=sys.stderr)
        return 1

    anchors_by_file: dict[pathlib.Path, set[str]] = {}
    for md in files:
        anchors_by_file[md.resolve()] = heading_anchors(
            md.read_text(encoding="utf-8").splitlines()
        )

    inbound: set[pathlib.Path] = set()
    all_violations: list[str] = []
    for md in files:
        all_violations.extend(lint_file(md, anchors_by_file, inbound))

    if scanned_dir and len(files) > 1:
        for md in files:
            if md.name.lower() in EXEMPT_ORPHAN_NAMES:
                continue
            if md.resolve() not in inbound:
                all_violations.append(
                    f"{md}: orphan doc (no inbound link from scanned tree); "
                    f"link it from its level's README.md"
                )

    if all_violations:
        print(f"LINT-DOCS FAILED ({len(all_violations)} issue(s)):")
        for v in all_violations:
            print(f"  - {v}")
        return 1

    print(
        f"LINT-DOCS OK: {len(files)} markdown file(s) checked, 0 forbidden refs, "
        f"0 broken links/anchors, 0 orphans."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
