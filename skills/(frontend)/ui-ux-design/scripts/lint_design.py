#!/usr/bin/env python3
"""Deterministic UI design lint (stdlib only).

Flags mechanical craft-floor violations in CSS/JSX/TSX/Vue/Svelte/HTML:
focus-removed, hex-raw-component, touch-target-small, contrast-low,
reduced-motion-missing, uuid-in-ui, img-no-alt.
Exit 0 clean, 1 findings, 2 usage. --json for machine output.
"""
import argparse, json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
EXTS = {".css", ".scss", ".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte", ".html"}
TOKEN_HINT = re.compile(r"(token|theme|globals|variables|palette)", re.I)
UUID = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")

def luminance(hexcolor):
    h = hexcolor.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        return None
    rgb = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    rgb = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]

def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    if la is None or lb is None:
        return None
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)

def lint_text(path, text):
    out = []
    def add(rule, line, msg):
        out.append({"file": str(path), "line": line, "rule": rule, "message": msg})
    lines = text.splitlines()
    has_focus_visible = "focus-visible" in text or ":focus" in text
    for i, line in enumerate(lines, 1):
        if re.search(r"outline\s*:\s*(none|0)\b", line) or "outline-none" in line:
            if not has_focus_visible:
                add("focus-removed", i, "outline removed without a focus-visible replacement")
        if path.suffix in {".tsx", ".jsx", ".vue", ".svelte"} and not TOKEN_HINT.search(path.name):
            for m in HEX.finditer(line):
                add("hex-raw-component", i, f"raw hex {m.group(0)} in component; use a semantic token")
        if re.search(r"\b(button|onClick|role=[\"']button)", line):
            m = re.search(r"\bh-(8|9|10)\b", line) or re.search(r"height\s*:\s*(2\d|3\d|4[0-3])px", line)
            if m:
                add("touch-target-small", i, "interactive target under 44px")
            m2 = re.search(r"\bh-\[(\d+)px\]", line)
            if m2 and int(m2.group(1)) < 44:
                add("touch-target-small", i, f"interactive target {m2.group(1)}px under 44px")
        if path.suffix in {".tsx", ".jsx", ".vue", ".svelte", ".html"} and UUID.search(line):
            if "key=" not in line and "id=" not in line:
                add("uuid-in-ui", i, "raw UUID rendered in UI; resolve to a human label")
        for m in re.finditer(r"<img\b[^>]*>", line):
            if "alt=" not in m.group(0):
                add("img-no-alt", i, "<img> without alt attribute")
    # contrast: color + background hex in same CSS rule block
    for m in re.finditer(r"\{([^{}]*)\}", text):
        block = m.group(1)
        fg = re.search(r"(?<!background-)color\s*:\s*(#[0-9a-fA-F]{3,6})\b", block)
        bg = re.search(r"background(?:-color)?\s*:\s*(#[0-9a-fA-F]{3,6})\b", block)
        if fg and bg:
            ratio = contrast(fg.group(1), bg.group(1))
            if ratio is not None and ratio < 4.5:
                line = text[:m.start()].count("\n") + 1
                add("contrast-low", line, f"contrast {ratio:.2f}:1 under 4.5:1 ({fg.group(1)} on {bg.group(1)})")
    if re.search(r"@keyframes|animation\s*:|transition\s*:", text) and "prefers-reduced-motion" not in text:
        add("reduced-motion-missing", 1, "animation/transition without prefers-reduced-motion handling")
    return out

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    files = []
    for p in a.paths:
        p = Path(p)
        if p.is_dir():
            files += [f for f in sorted(p.rglob("*")) if f.suffix in EXTS and "node_modules" not in f.parts]
        elif p.is_file():
            files.append(p)
        else:
            print(f"error: {p} not found", file=sys.stderr)
            return 2
    findings = []
    for f in files:
        findings += lint_text(f, f.read_text(encoding="utf-8", errors="ignore"))
    if a.json:
        print(json.dumps({"findings": findings}, indent=2))
    else:
        for x in findings:
            print(f"{x['file']}:{x['line']} {x['rule']} {x['message']}")
        print(f"{len(files)} file(s), {len(findings)} finding(s)")
    return 1 if findings else 0

if __name__ == "__main__":
    sys.exit(main())
