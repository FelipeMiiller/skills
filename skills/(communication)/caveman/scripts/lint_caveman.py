#!/usr/bin/env python3
"""Deterministic caveman self-check: flag filler, pleasantries, hedging,
invented abbreviations and causal arrows in chat prose.

Usage: lint_caveman.py [FILE] [--json]   (no FILE or '-' reads stdin)
Code fences and inline code are ignored: exact content is never flagged.
Exit 0 clean, 1 findings, 2 usage/IO error. Stdlib only.
"""
import argparse, json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

FILLER = ["just", "really", "basically", "actually", "simply"]
PLEASANTRIES = ["sure!", "certainly", "of course", "happy to help",
                "great question", "i'd be happy", "let me know if"]
HEDGING = ["i think maybe", "it seems like", "kind of", "sort of",
           "probably maybe"]
ABBREV = ["cfg", "impl", "req", "res", "fn"]


def strip_code(text):
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    return re.sub(r"`[^`]*`", "", text)


def lint(text):
    findings = []
    for lineno, line in enumerate(strip_code(text).splitlines(), 1):
        low = line.lower()
        for word in FILLER:
            if re.search(rf"\b{word}\b", low):
                findings.append((lineno, "filler", word))
        for phrase in PLEASANTRIES:
            if phrase in low:
                findings.append((lineno, "pleasantry", phrase))
        for phrase in HEDGING:
            if phrase in low:
                findings.append((lineno, "hedging", phrase))
        for word in ABBREV:
            if re.search(rf"\b{word}\b", low):
                findings.append((lineno, "invented-abbreviation", word))
        if "→" in line or "->" in line:
            findings.append((lineno, "causal-arrow", "arrow"))
    return findings


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?", default="-")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        text = sys.stdin.read() if args.file == "-" else \
            Path(args.file).read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    findings = lint(text)
    if args.json:
        print(json.dumps([{"line": n, "rule": r, "match": m}
                          for n, r, m in findings], indent=2))
    else:
        for n, r, m in findings:
            print(f"line {n}: {r}: {m}")
        print(f"{len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
