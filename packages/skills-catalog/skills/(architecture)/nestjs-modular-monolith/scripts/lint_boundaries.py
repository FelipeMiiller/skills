#!/usr/bin/env python3
"""Boundary linter for a NestJS modular monolith (stdlib only).

Model
-----
* A *module* is a bounded context: an immediate subdirectory of
  ``modules/`` (or ``src/modules/``).  Example: ``modules/iam/``,
  ``modules/billing/``, ``modules/orders/``.
* *Submodules* live inside a context and are internal to it, e.g.
  ``modules/iam/authentication/`` and ``modules/iam/authorization/``.
  Imports between submodules of the *same* context are always allowed.
* The only public contract of a context is its root barrel
  ``modules/<context>/index.ts`` (importing ``modules/<context>`` or
  ``.../<context>/index`` counts) and anything under
  ``modules/<context>/public/``.  Cross-module imports must use that
  contract; reaching into another context's submodule or internal
  files (``domain/``, ``application/``, ``*.service.ts``, ...) is an
  error.
* ``shared/`` (also ``common/``, ``kernel/``, ``shared-kernel/``,
  either beside ``modules/`` or as ``modules/shared/``) is a leaf:
  modules may import it, it must never import a module -- not even
  through that module's public contract.
* The module dependency graph (context -> context, via any
  cross-module import, public or not) must be acyclic.

Scope
-----
TypeScript sources (``.ts``/``.tsx``/``.mts``/``.cts``) under the
modules root and under the shared directories are scanned.  Files
elsewhere (e.g. the composition root ``src/app.module.ts``) are not
scanned.  Import specifiers understood: relative paths, any alias
containing a ``modules/`` segment (``@/modules/billing/...``,
``src/modules/billing/...``), and bare specifiers whose first (or,
for ``@scope/...``, second) segment names an existing context
(``billing/...``, ``@project/billing/...``).  Static imports,
``export ... from``, side-effect imports, dynamic ``import()`` and
``require()`` are all checked.  This is a lexical scan, not a type
checker: commented-out imports are ignored, but import-looking text
inside a string literal can still be reported.

Usage
-----
    python3 lint_boundaries.py [ROOT] [--json]

ROOT defaults to the current directory and may be the project root,
a ``src/`` directory, or the ``modules/`` directory itself.

Exit codes: 0 = clean, 1 = boundary violations found,
2 = usage / I/O error (bad root, no modules directory, ...).

Files are read as UTF-8 (BOM tolerated) with a cp1252 fallback, and
all output is plain ASCII, so the tool is safe in UTF-8 and cp1252
terminals alike.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

SHARED_NAMES = {"shared", "common", "kernel", "shared-kernel"}
# First path segment inside a context that denotes a layer/folder of
# implementation detail rather than a named submodule.  Only used to
# pick the more precise error code/message; both are errors.
LAYER_NAMES = {
    "domain", "application", "infrastructure", "presentation",
    "interface", "interfaces", "api", "adapters", "ports",
    "use-cases", "usecases", "services", "controllers", "repositories",
    "entities", "dto", "dtos", "events", "commands", "queries",
    "handlers", "guards", "filters", "interceptors", "pipes",
    "middleware", "config", "utils", "helpers", "types", "models",
    "schemas", "tests", "__tests__", "internal", "private",
}
TS_SUFFIXES = {".ts", ".tsx", ".mts", ".cts"}
SKIP_DIRS = {"node_modules", "dist", "coverage", ".next", ".git", "out"}
SPECIFIER_PATTERNS = [
    re.compile(r"""\bfrom\s*['"]([^'"]+)['"]"""),
    re.compile(r"""\bimport\s*['"]([^'"]+)['"]"""),
    re.compile(r"""\bimport\s*\(\s*['"]([^'"]+)['"]"""),
    re.compile(r"""\brequire\s*\(\s*['"]([^'"]+)['"]"""),
]


def read_text(path: Path) -> str:
    """Decode as UTF-8 (BOM ok), falling back to cp1252, never raising
    on stray bytes."""
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def strip_comments(text: str) -> str:
    """Blank out // and /* */ comments, preserving offsets/newlines
    and leaving string/template literals untouched."""
    out = list(text)
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch in "'\"`":
            quote = ch
            i += 1
            while i < n and text[i] != quote:
                if text[i] == "\\":
                    i += 1
                i += 1
            i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                out[i] = " "
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            out[i] = out[i + 1] = " "
            i += 2
            while i < n and not (text[i] == "*" and i + 1 < n and text[i + 1] == "/"):
                if text[i] != "\n":
                    out[i] = " "
                i += 1
            if i < n:
                out[i] = out[i + 1] = " "
                i += 2
        else:
            i += 1
    return "".join(out)


def find_imports(text: str) -> list[tuple[int, str]]:
    """Return (1-based line, specifier) for every import-like form."""
    cleaned = strip_comments(text)
    found: dict[int, str] = {}
    for pattern in SPECIFIER_PATTERNS:
        for match in pattern.finditer(cleaned):
            found.setdefault(match.start(1), match.group(1))
    return [
        (cleaned.count("\n", 0, pos) + 1, spec)
        for pos, spec in sorted(found.items())
    ]


def discover(root: Path) -> tuple[list[Path], list[Path]]:
    """Return (modules_roots, shared_dirs) under root."""
    modules_roots: list[Path] = []
    if root.name == "modules":
        modules_roots.append(root)
    for candidate in (root / "modules", root / "src" / "modules"):
        if candidate.is_dir() and candidate not in modules_roots:
            modules_roots.append(candidate)

    shared_dirs: list[Path] = []
    candidates = [root / name for name in sorted(SHARED_NAMES)]
    candidates += [root / "src" / name for name in sorted(SHARED_NAMES)]
    for modules_root in modules_roots:
        candidates += [modules_root.parent / name for name in sorted(SHARED_NAMES)]
        candidates += [modules_root / name for name in sorted(SHARED_NAMES)]
    seen: set[Path] = set()
    for candidate in candidates:
        if candidate.is_dir():
            resolved = candidate.resolve()
            if resolved not in seen:
                seen.add(resolved)
                shared_dirs.append(candidate)
    return modules_roots, shared_dirs


def contexts_of(modules_roots: list[Path]) -> set[str]:
    contexts: set[str] = set()
    for modules_root in modules_roots:
        for child in modules_root.iterdir():
            if (
                child.is_dir()
                and child.name not in SHARED_NAMES
                and child.name not in SKIP_DIRS
                and not child.name.startswith(".")
            ):
                contexts.add(child.name)
    return contexts


def iter_ts_files(dirs: list[Path]) -> list[Path]:
    files: dict[Path, Path] = {}
    for base in dirs:
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(
                d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")
            )
            for name in sorted(filenames):
                path = Path(dirpath) / name
                if path.suffix in TS_SUFFIXES:
                    files.setdefault(path.resolve(), path)
    return [files[key] for key in sorted(files, key=str)]


def classify_source(
    path: Path, modules_roots: list[Path], shared_dirs: list[Path]
) -> tuple[str, str | None]:
    """Return (kind, context): kind is 'module', 'shared' or 'root'
    (a file directly under modules/, belonging to no context)."""
    resolved = path.resolve()
    for shared in shared_dirs:
        try:
            resolved.relative_to(shared.resolve())
            return "shared", None
        except ValueError:
            pass
    for modules_root in modules_roots:
        try:
            rel = resolved.relative_to(modules_root.resolve())
        except ValueError:
            continue
        if len(rel.parts) >= 2 and rel.parts[0] not in SHARED_NAMES:
            return "module", rel.parts[0]
        if rel.parts and rel.parts[0] in SHARED_NAMES:
            return "shared", None
        return "root", None
    return "shared", None


def classify_target(
    specifier: str,
    source_file: Path,
    modules_roots: list[Path],
    contexts: set[str],
) -> tuple[str, list[str]] | None:
    """Resolve a specifier to (target_context, rest_segments), or None
    when it does not point into a module (external package, shared,
    or a path outside modules/).  Purely path-based: the target file
    does not need to exist."""
    spec = specifier.replace("\\", "/")
    if spec.startswith(("./", "../")) or spec in (".", ".."):
        resolved = Path(os.path.normpath(source_file.parent / spec))
        for modules_root in modules_roots:
            try:
                rel = resolved.resolve().relative_to(modules_root.resolve())
            except ValueError:
                continue
            if not rel.parts or rel.parts[0] in SHARED_NAMES:
                return None
            return rel.parts[0], list(rel.parts[1:])
        return None

    segments = [s for s in spec.split("/") if s not in ("", ".")]
    if "modules" in segments:
        idx = segments.index("modules")
        rest = segments[idx + 1:]
        if not rest or rest[0] in SHARED_NAMES:
            return None
        return rest[0], rest[1:]
    if segments and segments[0] in contexts:
        return segments[0], segments[1:]
    if (
        len(segments) >= 2
        and segments[0].startswith("@")
        and segments[1] in contexts
    ):
        return segments[1], segments[2:]
    return None


def is_public_contract(rest: list[str]) -> bool:
    """True for <context>, <context>/index(.ts), <context>/public[/...]."""
    if not rest:
        return True
    if rest[0] == "public":
        return True
    if len(rest) == 1:
        stem = rest[0]
        for suffix in (".ts", ".tsx", ".mts", ".cts", ".js", ".mjs", ".cjs"):
            if stem.endswith(suffix):
                stem = stem[: -len(suffix)]
                break
        return stem == "index"
    return False


def find_cycles(graph: dict[str, set[str]]) -> list[list[str]]:
    """One concrete cycle path per strongly connected component with
    a cycle, e.g. ['billing', 'orders', 'billing'].  Deterministic."""
    sys.setrecursionlimit(max(1000, len(graph) * 4 + 100))
    index_of: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    on_stack: set[str] = set()
    stack: list[str] = []
    components: list[list[str]] = []
    counter = [0]

    def strongconnect(node: str) -> None:
        index_of[node] = lowlink[node] = counter[0]
        counter[0] += 1
        stack.append(node)
        on_stack.add(node)
        for nxt in sorted(graph.get(node, ())):
            if nxt not in index_of:
                strongconnect(nxt)
                lowlink[node] = min(lowlink[node], lowlink[nxt])
            elif nxt in on_stack:
                lowlink[node] = min(lowlink[node], index_of[nxt])
        if lowlink[node] == index_of[node]:
            component = []
            while True:
                member = stack.pop()
                on_stack.discard(member)
                component.append(member)
                if member == node:
                    break
            if len(component) > 1:
                components.append(sorted(component))

    for node in sorted(graph):
        if node not in index_of:
            strongconnect(node)

    cycles: list[list[str]] = []
    for component in sorted(components):
        members = set(component)
        start = component[0]
        # DFS inside the component until we can step back to start.
        path = [start]
        visited = {start}

        def walk(node: str) -> bool:
            for nxt in sorted(graph.get(node, ()) & members):
                if nxt == start and len(path) > 1:
                    path.append(start)
                    return True
                if nxt not in visited:
                    visited.add(nxt)
                    path.append(nxt)
                    if walk(nxt):
                        return True
                    path.pop()
            return False

        if walk(start):
            cycles.append(path)
    return cycles


def lint(root: Path) -> dict:
    modules_roots, shared_dirs = discover(root)
    if not modules_roots:
        raise FileNotFoundError(
            f"no modules directory found under {root} "
            "(looked for modules/ and src/modules/)"
        )
    contexts = contexts_of(modules_roots)
    files = iter_ts_files(modules_roots + shared_dirs)

    violations: list[dict] = []
    graph: dict[str, set[str]] = {name: set() for name in contexts}
    imports_scanned = 0

    def rel_display(path: Path) -> str:
        try:
            return str(path.resolve().relative_to(root.resolve()))
        except ValueError:
            return str(path)

    for path in files:
        kind, source_context = classify_source(path, modules_roots, shared_dirs)
        for line, specifier in find_imports(read_text(path)):
            imports_scanned += 1
            target = classify_target(specifier, path, modules_roots, contexts)
            if target is None:
                continue
            target_context, rest = target
            if kind == "shared":
                violations.append({
                    "code": "shared-imports-module",
                    "file": rel_display(path),
                    "line": line,
                    "import": specifier,
                    "source_module": None,
                    "target_module": target_context,
                    "message": (
                        f"shared code imports module '{target_context}'; "
                        "shared must stay a leaf -- move the dependency "
                        "into the module or invert it behind an interface "
                        "defined in shared"
                    ),
                })
                continue
            if source_context == target_context:
                continue  # same bounded context: submodules are internal
            if source_context in graph and target_context in contexts:
                graph[source_context].add(target_context)
            if is_public_contract(rest):
                continue
            source_label = source_context or "(modules root)"
            contract = (
                f"import only from the '{target_context}' public contract "
                f"(modules/{target_context}/index.ts or "
                f"modules/{target_context}/public/)"
            )
            if rest and rest[0] not in LAYER_NAMES and "." not in rest[0]:
                violations.append({
                    "code": "cross-module-submodule-import",
                    "file": rel_display(path),
                    "line": line,
                    "import": specifier,
                    "source_module": source_context,
                    "target_module": target_context,
                    "message": (
                        f"'{source_label}' imports submodule "
                        f"'{rest[0]}' of '{target_context}' directly; "
                        f"submodules are internal -- {contract}"
                    ),
                })
            else:
                violations.append({
                    "code": "cross-module-internal-import",
                    "file": rel_display(path),
                    "line": line,
                    "import": specifier,
                    "source_module": source_context,
                    "target_module": target_context,
                    "message": (
                        f"'{source_label}' imports internals of "
                        f"'{target_context}' ({'/'.join(rest)}); {contract}"
                    ),
                })

    for cycle in find_cycles(graph):
        violations.append({
            "code": "circular-module-dependency",
            "file": None,
            "line": None,
            "import": None,
            "source_module": cycle[0],
            "target_module": cycle[1],
            "message": (
                "circular module dependency: " + " -> ".join(cycle)
                + "; break it with an event, a port/interface owned by "
                "one side, or by extracting the shared concept"
            ),
        })

    violations.sort(
        key=lambda v: (v["file"] or "", v["line"] or 0, v["code"], v["message"])
    )
    return {
        "root": str(root),
        "modules_roots": [rel_display(p) for p in modules_roots],
        "modules": sorted(contexts),
        "files_scanned": len(files),
        "imports_scanned": imports_scanned,
        "ok": not violations,
        "summary": {"errors": len(violations)},
        "violations": violations,
    }


def main(argv: list[str] | None = None) -> int:
    # ASCII-safe output regardless of terminal encoding (utf8/cp1252).
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    parser = argparse.ArgumentParser(
        description="Check modular-monolith boundaries: cross-module "
        "imports only via the public contract (index.ts / public/), "
        "shared never imports modules, no circular module graph."
    )
    parser.add_argument(
        "root", nargs="?", default=".",
        help="project root (default: .); modules/ or src/modules/ "
        "is located under it",
    )
    parser.add_argument(
        "--json", action="store_true",
        help="emit the report as JSON instead of text",
    )
    args = parser.parse_args(argv)

    root = Path(args.root)
    if not root.is_dir():
        print(f"error: root is not a directory: {args.root}", file=sys.stderr)
        return 2
    try:
        report = lint(root)
    except (FileNotFoundError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        # ensure_ascii keeps the JSON valid in cp1252 terminals too.
        print(json.dumps(report, indent=2, ensure_ascii=True, sort_keys=True))
    else:
        for v in report["violations"]:
            location = (
                f"{v['file']}:{v['line']}" if v["file"] else "(module graph)"
            )
            print(f"{location}: {v['code']}: {v['message']}")
            if v["import"]:
                print(f"    import: {v['import']}")
        print(
            f"{'OK' if report['ok'] else 'FAILED'}: "
            f"{report['summary']['errors']} boundary error(s), "
            f"{report['files_scanned']} file(s), "
            f"{report['imports_scanned']} import(s), "
            f"modules: {', '.join(report['modules']) or '(none)'}"
        )
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
