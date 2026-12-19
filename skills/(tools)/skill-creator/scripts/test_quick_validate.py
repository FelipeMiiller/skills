import subprocess, sys, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
r = subprocess.run([sys.executable, str(root/"scripts/quick_validate.py"), str(root)], capture_output=True, text=True)
assert r.returncode == 0, r.stdout + r.stderr
print("quick_validate PASS")
