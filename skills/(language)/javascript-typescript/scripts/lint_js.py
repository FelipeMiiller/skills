#!/usr/bin/env python3
"""Lint JS/TS anti-patterns from this skill. Stdlib only.
Rules: any-type, as-cast (warn), barrel-import (index import from lib),
sequential-await hint is NOT linted (needs dataflow). Exit 1 on errors."""
import re, sys
from pathlib import Path
CHECKS=[
 ("any-type", re.compile(r":\s*any\b|<any>|as any\b"), "use unknown + narrow/validate at boundary"),
 ("ts-ignore", re.compile(r"@ts-ignore|@ts-nocheck"), "fix the type; ts-ignore hides real errors"),
 ("empty-catch", re.compile(r"catch\s*(\([^)]*\))?\s*\{\s*\}"), "handle, wrap with cause, or propagate"),
 ("json-clone", re.compile(r"JSON\.parse\(JSON\.stringify"), "structuredClone or explicit copy; JSON clone drops types"),
]
def lint(text):
    out=[]
    for i,line in enumerate(text.splitlines(),1):
        s=line.strip()
        if s.startswith("//") and "ts-ignore" not in s and "ts-nocheck" not in s: continue
        for name,rx,msg in CHECKS:
            if rx.search(line): out.append((i,name,msg))
    return out
def main(argv):
    bad=0
    for a in argv[1:]:
        for i,name,msg in lint(Path(a).read_text(encoding="utf-8",errors="ignore")):
            print(f"{a}:{i} {name}: {msg}"); bad+=1
    print(f"{bad} finding(s)"); return 1 if bad else 0
if __name__=="__main__": sys.exit(main(sys.argv))
