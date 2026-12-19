#!/usr/bin/env python3
"""Run check-strict (per skill) + check-descriptions (catalog). skill-creator excluded: known gap, no own evals."""
import subprocess, sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent
dirs = sorted(str(p.parent) for p in (root / "skills").glob("*/*/SKILL.md")
              if p.parent.name != "skill-creator")
rc = subprocess.run([sys.executable, str(root / "tools/check-strict.py"), *dirs]).returncode
rc |= subprocess.run([sys.executable, str(root / "tools/check-descriptions.py"),
                      str(root / "skills")]).returncode
sys.exit(rc)
