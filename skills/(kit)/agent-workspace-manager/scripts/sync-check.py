#!/usr/bin/env python3
"""Deterministic agent-workspace consistency checker (stdlib only).

Validates the catalog triangle disk x agentes.yaml x AGENTS.md boundaries,
plus lockfile drift, roles, triggers, and a secret/injection scan (report
only: file, line, pattern name — never secret values).

YAML: minimal subset parser (block maps/lists, block scalars `|`/`>`,
quoted/unquoted scalars, comments). No anchors or flow collections; those are
parse errors, not guesses.

Exit: 0 clean, 1 findings, 2 usage/parse failure.
Usage: sync-check.py [repo-root] [--json]
"""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import sys

# ---------------------------------------------------------------- YAML subset

class YamlError(Exception):
    pass


def _scalar(raw: str, lineno: int):
    raw = raw.strip()
    if raw.startswith(("[", "{", "&", "*", "|", ">")):
        raise YamlError(f"line {lineno}: unsupported YAML construct: {raw[:20]!r}")
    if len(raw) >= 2 and raw[0] == '"' and raw[-1] == '"':
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw[1:-1]
    if len(raw) >= 2 and raw[0] == "'" and raw[-1] == "'":
        return raw[1:-1]
    if raw in ("true", "false"):
        return raw == "true"
    if raw in ("null", "~", ""):
        return None
    return raw


def parse_yaml(text: str):
    """Parse block-style YAML subset into dict/list/str/bool/None."""
    raw_lines = text.splitlines()
    lines = []
    idx = 0
    while idx < len(raw_lines):
        raw = raw_lines[idx]
        lineno = idx + 1
        if "\t" in raw[: len(raw) - len(raw.lstrip())]:
            raise YamlError(f"line {lineno}: tab indentation not supported")
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            idx += 1
            continue
        # strip trailing comment outside quotes (simple, documented limit)
        if " #" in raw and raw.count('"') % 2 == 0 and raw.count("'") % 2 == 0:
            raw = raw.split(" #", 1)[0].rstrip()
            stripped = raw.strip()
        indent = len(raw) - len(raw.lstrip(" "))
        # collapse YAML block scalars (|, >, |-, >-, |+, >+) into a single scalar value
        m_block = re.match(r"^([^:#]+):\s*([|>][+-]?)\s*$", stripped)
        if m_block:
            key, style = m_block.group(1).strip(), m_block.group(2)
            idx += 1
            block_lines = []
            block_indent = None
            while idx < len(raw_lines):
                braw = raw_lines[idx]
                if not braw.strip():
                    block_lines.append("")
                    idx += 1
                    continue
                bind = len(braw) - len(braw.lstrip(" "))
                if bind <= indent:
                    break
                if block_indent is None:
                    block_indent = bind
                block_lines.append(braw[min(block_indent, bind):])
                idx += 1
            while block_lines and block_lines[-1] == "":
                block_lines.pop()
            sep = "\n" if style.startswith("|") else " "
            val = sep.join(block_lines).strip()
            lines.append((indent, f"{key}: {json.dumps(val)}", lineno))
            continue
        lines.append((indent, stripped, lineno))
        idx += 1
    if not lines:
        return {}

    pos = 0

    def parse_block(indent: int):
        nonlocal pos
        if pos >= len(lines):
            return None
        if lines[pos][1].startswith("- ") or lines[pos][1] == "-":
            return parse_list(indent)
        return parse_map(indent)

    def parse_map(indent: int):
        nonlocal pos
        out = {}
        while pos < len(lines):
            ind, content, lineno = lines[pos]
            if ind < indent:
                break
            if ind > indent:
                raise YamlError(f"line {lineno}: unexpected indentation")
            if content.startswith("- "):
                break
            m = re.match(r"^([^:]+):\s*(.*)$", content)
            if not m:
                raise YamlError(f"line {lineno}: expected 'key: value'")
            key, rest = m.group(1).strip(), m.group(2).strip()
            pos += 1
            if rest:
                out[key] = _scalar(rest, lineno)
            elif pos < len(lines) and lines[pos][0] > indent:
                out[key] = parse_block(lines[pos][0])
            elif pos < len(lines) and lines[pos][0] == indent and lines[pos][1].startswith("- "):
                out[key] = parse_list(indent)
            else:
                out[key] = None
        return out

    def parse_list(indent: int):
        nonlocal pos
        out = []
        while pos < len(lines):
            ind, content, lineno = lines[pos]
            if ind != indent or not (content.startswith("- ") or content == "-"):
                break
            item_text = content[2:].strip() if content.startswith("- ") else ""
            pos += 1
            if not item_text:
                out.append(parse_block(lines[pos][0]) if pos < len(lines) else None)
            elif re.match(r"^[^:]+:\s*", item_text) and not item_text.startswith(('"', "'")):
                # inline first key of a map item; re-inject as virtual line
                lines.insert(pos, (indent + 2, item_text, lineno))
                out.append(parse_map(indent + 2))
            else:
                out.append(_scalar(item_text, lineno))
        return out

    result = parse_block(lines[0][0])
    if pos != len(lines):
        raise YamlError(f"line {lines[pos][2]}: trailing unparsed content")
    return result


# ------------------------------------------------------------------- scanning

SECRET_PATTERNS = [
    ("aws-access-key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("github-token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("api-key-sk", re.compile(r"\bsk-[A-Za-z0-9]{20,}")),
    ("password-assignment", re.compile(r"(?i)\b(?:password|passwd|secret|token)\s*[:=]\s*[\"']?[^\s\"']{8,}")),
]
INJECTION_PATTERNS = [
    ("ignore-instructions", re.compile(r"(?i)ignore (?:all )?(?:previous|prior|above) instructions")),
    ("fetch-and-run", re.compile(r"(?i)(?:curl|wget)[^\n]*\|\s*(?:sh|bash)")),
    ("hide-from-user", re.compile(r"(?i)(?:do not|don't|never) (?:tell|inform|mention to) the user")),
]
SKIP_DIRS = {"node_modules", ".git", "dist", ".next", "temp", ".nx", "coverage", "__pycache__"}
TRIGGER_RE = re.compile(
    r"(?i)\b(?:use\s+(?:when|for|para|sempre|ao|quando)|applies\s+when|triggers?\s+(?:on|for)|execute\s+ap[oó]s)\b"
)


def scan_text(rel: str, text: str, findings: list):
    for lineno, line in enumerate(text.splitlines(), 1):
        for name, pat in SECRET_PATTERNS:
            if pat.search(line):
                findings.append(f"secret-pattern {name} at {rel}:{lineno} (value redacted)")
        for name, pat in INJECTION_PATTERNS:
            if pat.search(line):
                findings.append(f"injection-pattern {name} at {rel}:{lineno}")


def frontmatter(text: str) -> dict:
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    try:
        data = parse_yaml(text[3:end])
        return data if isinstance(data, dict) else {}
    except YamlError:
        return {}


def section_ids(text: str, heading_re: str) -> set:
    ids, active = set(), False
    for line in text.splitlines():
        if re.match(r"^#{1,6}\s", line):
            active = bool(re.search(heading_re, line, re.I))
            continue
        if active:
            m = re.match(r"^\s*[-*]\s+`?([a-z0-9][a-z0-9-]*)`?", line)
            if m:
                ids.add(m.group(1))
    return ids


# ---------------------------------------------------------------------- main

def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--json"]
    as_json = "--json" in sys.argv
    root = pathlib.Path(args[0]).resolve() if args else pathlib.Path.cwd().resolve()
    findings: list[str] = []
    warnings: list[str] = []

    agent_dir = next((root / n for n in (".agents", ".agent", ".agentes") if (root / n).is_dir()), None)
    if agent_dir is None:
        print("ERROR: no .agents/, .agent/, or .agentes/ directory", file=sys.stderr)
        return 2
    manifest_path = agent_dir / "agentes.yaml"
    if not manifest_path.is_file():
        print(f"ERROR: missing manifest {manifest_path.relative_to(root)}", file=sys.stderr)
        return 2
    try:
        manifest = parse_yaml(manifest_path.read_text(encoding="utf-8"))
    except YamlError as exc:
        print(f"ERROR: manifest parse failure: {exc}", file=sys.stderr)
        return 2
    if not isinstance(manifest, dict):
        print("ERROR: manifest root must be a map", file=sys.stderr)
        return 2

    def rel(p: pathlib.Path) -> str:
        return str(p.relative_to(root))

    def check_path(value, where: str, base: pathlib.Path = root):
        if not isinstance(value, str) or not value:
            findings.append(f"{where}: path must be a non-empty string")
            return
        if "<" in value or ">" in value:
            findings.append(f"{where}: placeholder path not allowed: {value}")
            return
        if not (base / value).exists():
            findings.append(f"{where}: broken path: {value}")

    # schema
    if not manifest.get("schema_version"):
        findings.append("manifest: missing required schema_version")
    project = manifest.get("project") or {}
    if not isinstance(project, dict) or not project.get("name"):
        findings.append("manifest: missing required project.name")
    if isinstance(project, dict):
        check_path(project.get("docs_root"), "project.docs_root")
        for p in project.get("ephemeral_artifacts") or []:
            check_path(p, "project.ephemeral_artifacts")
    for p in manifest.get("rules_files") or []:
        check_path(p, "rules_files")

    def entries(key: str, required: tuple) -> list:
        raw = manifest.get(key) or []
        if not isinstance(raw, list):
            findings.append(f"manifest: {key} must be a list")
            return []
        seen = set()
        for i, entry in enumerate(raw):
            if not isinstance(entry, dict):
                findings.append(f"{key}[{i}]: must be a map")
                continue
            for field in required:
                if not entry.get(field):
                    findings.append(f"{key}[{i}]: missing required {field}")
            ident = entry.get("id") or entry.get("path")
            if ident in seen:
                findings.append(f"{key}: duplicate id/path: {ident}")
            seen.add(ident)
        return [e for e in raw if isinstance(e, dict)]

    skills = entries("core_skills", ("id", "path", "trigger"))
    roles = entries("roles", ("id", "path", "trigger"))
    boundaries = entries("local_agent_boundaries", ("path", "scope"))
    if not skills:
        findings.append("manifest: core_skills must not be empty")
    if not boundaries:
        findings.append("manifest: local_agent_boundaries must not be empty")
    for e in skills + roles + boundaries:
        if e.get("path"):
            check_path(e["path"], f"{e.get('id') or e.get('scope')}.path")
    forbidden = set(manifest.get("forbidden_skills") or [])

    # monorepo packages
    for pkg in manifest.get("packages") or []:
        if not isinstance(pkg, dict) or not pkg.get("path"):
            findings.append("packages[]: each entry needs path")
            continue
        check_path(pkg["path"], "packages.path")
        if pkg.get("boundary"):
            check_path(pkg["boundary"], "packages.boundary", base=root / pkg["path"])

    # disk side
    skills_dir = agent_dir / "skills"
    disk_ids = set()
    if skills_dir.is_dir():
        for entry in sorted(skills_dir.iterdir()):
            if not entry.is_dir():
                continue
            disk_ids.add(entry.name)
            if entry.is_symlink() and not entry.resolve().exists():
                findings.append(f"skill {entry.name}: broken symlink target")
            skill_md = entry / "SKILL.md"
            if not skill_md.is_file():
                findings.append(f"skill {entry.name}: missing SKILL.md")
                continue
            text = skill_md.read_text(encoding="utf-8")
            fm = frontmatter(text)
            if fm.get("name") != entry.name:
                findings.append(f"skill {entry.name}: frontmatter name != folder ({fm.get('name')!r})")
            if not TRIGGER_RE.search(str(fm.get("description", ""))):
                findings.append(f"skill {entry.name}: description missing trigger (Use when…)")
            scan_text(rel(skill_md), text, findings)
            for script in entry.rglob("*"):
                if script.is_file() and script.suffix in (".py", ".sh") and not os.access(script, os.X_OK):
                    warnings.append(f"{rel(script)}: script not executable")

    manifest_ids = {e["id"] for e in skills if e.get("id")}
    for orphan in sorted(disk_ids - manifest_ids):
        findings.append(f"orphan skill on disk, not in manifest: {orphan}")
    for ghost in sorted(manifest_ids - disk_ids):
        findings.append(f"manifest skill not on disk: {ghost}")
    for bad in sorted(forbidden & disk_ids):
        findings.append(f"forbidden skill installed: {bad}")

    # roles on disk vs manifest
    roles_dir = agent_dir / "roles"
    disk_roles = {p.stem for p in roles_dir.glob("*.md")} if roles_dir.is_dir() else set()
    manifest_roles = {e["id"] for e in roles if e.get("id")}
    for orphan in sorted(disk_roles - manifest_roles):
        findings.append(f"orphan role on disk, not in manifest: {orphan}")
    for ghost in sorted(manifest_roles - disk_roles):
        findings.append(f"manifest role not on disk: {ghost}")
    for role_file in sorted(roles_dir.glob("*.md")) if roles_dir.is_dir() else []:
        text = role_file.read_text(encoding="utf-8")
        if not re.search(r"(?i)fail|failure|blocker", text):
            warnings.append(f"{rel(role_file)}: role has no failure condition")
        scan_text(rel(role_file), text, findings)

    # boundaries side
    agents_files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        if "AGENTS.md" in filenames:
            agents_files.append(pathlib.Path(dirpath) / "AGENTS.md")
    boundary_paths = {e["path"] for e in boundaries if e.get("path")}
    for agents_file in agents_files:
        r = rel(agents_file)
        text = agents_file.read_text(encoding="utf-8")
        scan_text(r, text, findings)
        if r not in boundary_paths:
            warnings.append(f"{r}: AGENTS.md not declared in local_agent_boundaries")
        for ref in re.findall(r"\.(?:agents|agent)/skills/([a-z0-9-]+)", text):
            if ref not in disk_ids:
                findings.append(f"{r}: broken skill reference: {ref}")
        allowed = section_ids(text, r"allowed skills")
        banned = section_ids(text, r"forbidden skills")
        for sid in sorted(allowed - disk_ids):
            findings.append(f"{r}: allowed skill not installed: {sid}")
        for sid in sorted(banned & disk_ids):
            findings.append(f"{r}: forbidden skill installed for this scope: {sid}")
    root_agents = root / "AGENTS.md"
    if root_agents.is_file():
        root_text = root_agents.read_text(encoding="utf-8")
        for sid in sorted(disk_ids):
            if not re.search(rf"\b{re.escape(sid)}\b", root_text):
                findings.append(f"skill not registered in root AGENTS.md: {sid}")
    else:
        findings.append("missing root AGENTS.md")

    # rules scan
    rules_dir = agent_dir / "rules"
    if rules_dir.is_dir():
        for rule_file in sorted(rules_dir.glob("*.md")):
            scan_text(rel(rule_file), rule_file.read_text(encoding="utf-8"), findings)

    # lockfile drift
    lock_path = agent_dir / "skills.lock.json"
    if lock_path.is_file():
        try:
            lock = json.loads(lock_path.read_text(encoding="utf-8"))
            locked = {e["id"]: e for e in lock.get("skills", []) if isinstance(e, dict) and e.get("id")}
        except (json.JSONDecodeError, AttributeError) as exc:
            findings.append(f"skills.lock.json: invalid JSON: {exc}")
            locked = {}
        for sid in sorted(disk_ids - set(locked)):
            findings.append(f"lockfile drift: skill not locked: {sid}")
        for sid in sorted(set(locked) - disk_ids):
            findings.append(f"lockfile drift: locked skill not on disk: {sid}")
        for sid, entry in locked.items():
            skill_md = skills_dir / sid / "SKILL.md"
            if entry.get("sha256") and skill_md.is_file():
                digest = hashlib.sha256(skill_md.read_bytes()).hexdigest()
                if digest != entry["sha256"]:
                    findings.append(f"lockfile drift: {sid} SKILL.md hash changed, update lock")
    else:
        warnings.append("no skills.lock.json: versions unpinned")

    if as_json:
        print(json.dumps({"ok": not findings, "findings": findings, "warnings": warnings}, indent=2))
    elif findings:
        print(f"SYNC-CHECK FAILED ({len(findings)} finding(s)):")
        for f in findings:
            print(f"  - {f}")
        for w in warnings:
            print(f"  ! {w}")
    else:
        print(f"SYNC-CHECK OK: {len(disk_ids)} skills, triangle disk×manifest×boundaries closed, "
              f"{len(warnings)} warning(s).")
        for w in warnings:
            print(f"  ! {w}")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
