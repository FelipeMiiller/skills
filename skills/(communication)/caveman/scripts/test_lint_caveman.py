#!/usr/bin/env python3
"""Tests for lint_caveman.py. Run: python3 test_lint_caveman.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from lint_caveman import lint

CASES = [
    # (text, expected rules)
    ("Seq scan em orders. Sem índice em customer_id. Criar índice.", []),
    ("Sure! I'd be happy to help with that.", ["pleasantry"] * 3),
    ("This is basically just a cache miss.", ["filler", "filler"]),
    ("Check the cfg and the req handler fn.", ["invented-abbreviation"] * 3),
    ("Inline prop → new ref → re-render.", ["causal-arrow"]),
    ("Inline prop -> new ref.", ["causal-arrow"]),
    ("It seems like kind of a race.", ["hedging", "hedging"]),
    ("Error exact: `connect ECONNREFUSED 127.0.0.1:5432`", []),
    ("```\njust a code sample -> cfg\n```\nClean prose here.", []),
    ("Not only slow, never cached. Only one query.", []),
    ("Of course, certainly. Let me know if it works.",
     ["pleasantry", "pleasantry", "pleasantry"]),
    ("Pool reuse open DB connections. No per-request handshake.", []),
]


def main():
    failed = 0
    for i, (text, expected) in enumerate(CASES, 1):
        got = sorted(r for _, r, _ in lint(text))
        if got != sorted(expected):
            failed += 1
            print(f"FAIL case {i}: expected {sorted(expected)}, got {got}")
    print(f"{len(CASES) - failed}/{len(CASES)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
