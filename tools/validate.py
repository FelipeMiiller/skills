#!/usr/bin/env python3
"""Run check-strict (all skills) + check-descriptions (catalog)."""
import subprocess, sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent
dirs = sorted(str(p.parent) for p in (root / "skills").glob("*/*/SKILL.md"))
rc = subprocess.run([sys.executable, str(root / "tools/check-strict.py"), *dirs]).returncode
rc |= subprocess.run([sys.executable, str(root / "tools/check-descriptions.py"),
                      str(root / "skills")]).returncode
sys.exit(rc)
