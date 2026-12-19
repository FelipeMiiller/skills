#!/usr/bin/env python3
"""Lint shortcut:/ponytail: debt markers. Canonical: shortcut: <ceiling>; upgrade: <trigger>
Trigger must be observable (when/if/at/above/before or number/date). --strict: no-trigger = error.
Exit 0 ok, 1 findings(strict/errors), 2 usage/io. Stdlib only, cross-platform."""
import argparse, json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
MARK = re.compile(r'(?:#|//|/\*|--|<!--|;)\s*(shortcut|ponytail):\s*(.*)')
OBS = re.compile(r'\b(when|if|at|above|below|before|after|once|exceeds?|reaches?)\b|\d', re.I)
SKIP = {'.git','node_modules','dist','build','__pycache__','.next','coverage'}
def scan(root):
    out=[]
    for p in sorted(Path(root).rglob('*')):
        if any(s in p.parts for s in SKIP) or not p.is_file(): continue
        try: lines=p.read_text(encoding='utf-8',errors='ignore').splitlines()
        except OSError: continue
        for i,line in enumerate(lines,1):
            m=MARK.search(line)
            if not m: continue
            kind,rest=m.group(1),m.group(2).strip().rstrip('*/').strip()
            f={'file':str(p),'line':i,'kind':kind,'text':rest,'errors':[],'warnings':[]}
            if kind=='ponytail': f['warnings'].append('legacy ponytail: migrate to shortcut:')
            parts=[x.strip() for x in rest.split(';')]
            ceiling=parts[0] if parts else ''
            up=[x for x in parts[1:] if x.lower().startswith('upgrade:')]
            if not ceiling: f['errors'].append('empty ceiling')
            if not up:
                f['tag']='no-trigger'; f['errors'].append('no-trigger: missing "; upgrade: <trigger>"')
            else:
                trig=up[0].split(':',1)[1].strip()
                if not trig: f['errors'].append('empty upgrade trigger')
                elif not OBS.search(trig): f['errors'].append(f'trigger not observable: "{trig}" (use when/if/at/above/before or a number/date)')
            out.append(f)
    return out
def main(argv=None):
    ap=argparse.ArgumentParser(); ap.add_argument('root',nargs='?',default='.')
    ap.add_argument('--strict',action='store_true'); ap.add_argument('--json',action='store_true')
    a=ap.parse_args(argv)
    if not Path(a.root).exists(): print(f'error: {a.root} not found',file=sys.stderr); return 2
    findings=scan(a.root)
    errors=[f for f in findings if f['errors']]
    if a.json: print(json.dumps({'findings':findings,'errors':len(errors)},indent=2))
    else:
        for f in findings:
            print(f"{f['file']}:{f['line']} {f['kind']}: {f['text']}")
            for e in f['errors']: print(f"  ERROR {e}")
            for w in f['warnings']: print(f"  WARN {w}")
        print(f"{len(findings)} marker(s), {len(errors)} with errors")
    # malformed (empty ceiling/trigger, unobservable) always fail; no-trigger fails only strict
    hard=[f for f in errors if not (len(f['errors'])==1 and f['errors'][0].startswith('no-trigger'))]
    return 1 if hard or (a.strict and errors) else 0
if __name__=='__main__': sys.exit(main())
