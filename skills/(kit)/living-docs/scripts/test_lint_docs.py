#!/usr/bin/env python3
"""Self-test for lint-docs.py: positive and negative fixtures in a temp tree.

Run: python3 test_lint_docs.py   (Windows: py -3 test_lint_docs.py)
Exit 0 = all cases pass, 1 = a case failed.
"""

from __future__ import annotations

import pathlib
import subprocess
import sys
import tempfile

LINTER = pathlib.Path(__file__).resolve().parent / "lint-docs.py"

GOOD_TREE = {
    "README.md": (
        "# Shop\n\nSells things.\n\n"
        "- [`orders`](modules/orders/README.md) — Order lifecycle and payment.\n\n"
        "[Glossary](GLOSSARY.md)\n"
    ),
    "GLOSSARY.md": "# Glossary\n\n## Order\n\nA purchase request.\n",
    "modules/orders/README.md": (
        "# Module `orders`\n\nOwns the [order](../../GLOSSARY.md#order) lifecycle.\n\n"
        "## Complementary Documentation\n- [Flows](docs/flows.md)\n"
    ),
    "modules/orders/docs/flows.md": (
        "---\nowner: orders-team\nlast_verified: 2026-12-19\n---\n\n"
        "# Flows — `orders`\n\n```mermaid\nstateDiagram-v2\n"
        "    [*] --> PENDING\n    PENDING --> PAID: pay()\n```\n"
    ),
}

# Each bad tree: files, substring the linter output must contain.
BAD_CASES = {
    "loose ADR ref": ({"README.md": "# X\n\nAs decided in ADR 42, we cache.\n"}, "forbidden ADR identifier"),
    "adr path": ({"README.md": "# X\n\nSee adr/0007-use-kafka.md for why.\n"}, "forbidden adr/ path"),
    "spec path": ({"README.md": "# X\n\nDetails in specs/cart-recovery.md.\n"}, "forbidden spec path"),
    "spec says": ({"README.md": "# X\n\nThe spec says cache externally.\n"}, "forbidden ADR/spec citation"),
    "broken link": ({"README.md": "# X\n\n[Missing](docs/nope.md)\n"}, "broken relative link"),
    "broken anchor": (
        {"README.md": "# X\n\n[Term](GLOSSARY.md#missing)\n", "GLOSSARY.md": "# Glossary\n\n## Order\n"},
        "broken anchor",
    ),
    "orphan doc": (
        {"README.md": "# X\n\nNo links here.\n", "docs/lonely.md": "# Lonely\n"},
        "orphan doc",
    ),
    "parent over-summarizes": (
        {
            "README.md": (
                "# X\n\n- [`orders`](modules/orders/README.md) — It validates carts. "
                "Then it reserves stock in Postgres. Then it emits events to Kafka. "
                "Then it retries webhooks three times.\n"
            ),
            "modules/orders/README.md": "# Orders\n",
        },
        "over-summarizes",
    ),
    "bad mermaid type": (
        {"README.md": "# X\n\n```mermaid\nbananaDiagram\n    A --> B\n```\n"},
        "unknown mermaid diagram type",
    ),
    "unbalanced mermaid": (
        {"README.md": "# X\n\n```mermaid\nflowchart TD\n    A[Start --> B\n```\n"},
        "mermaid unbalanced",
    ),
    "bad frontmatter": (
        {
            "README.md": "# X\n\n[Doc](docs/a.md)\n",
            "docs/a.md": "---\nowner: team\nlast_verified: yesterday\n---\n\n# A\n",
        },
        "last_verified",
    ),
}


def write_tree(root: pathlib.Path, files: dict[str, str]) -> None:
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def run_linter(root: pathlib.Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(LINTER), str(root)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    failures = 0

    with tempfile.TemporaryDirectory() as tmp:
        good = pathlib.Path(tmp) / "good"
        write_tree(good, GOOD_TREE)
        result = run_linter(good)
        if result.returncode != 0:
            failures += 1
            print(f"FAIL good tree should pass:\n{result.stdout}{result.stderr}")
        else:
            print("PASS good tree")

    for name, (files, needle) in BAD_CASES.items():
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "case"
            write_tree(root, files)
            result = run_linter(root)
            if result.returncode == 0 or needle not in result.stdout:
                failures += 1
                print(f"FAIL {name}: expected finding {needle!r}, got:\n{result.stdout}{result.stderr}")
            else:
                print(f"PASS {name}")

    total = 1 + len(BAD_CASES)
    print(f"{total - failures}/{total} cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
