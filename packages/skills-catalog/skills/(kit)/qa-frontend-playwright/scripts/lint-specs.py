#!/usr/bin/env python3
"""Lint Playwright specs: rules qa-frontend-playwright states in text, as barriers.
Errors: waitForTimeout, xpath/nth-child, test.only, skip/fixme w/o issue+owner+date.
Warnings: getByPlaceholder, page.route w/o justification comment, workers:1 w/o named constraint,
retries outside CI guard, manual login fill in spec, screenshot w/o mask/threshold.
Exit 0 ok (warnings allowed unless --strict), 1 errors, 2 usage. Stdlib only."""
import argparse, json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RULES=[
 ('error',r'waitForTimeout\s*\(','waitForTimeout: wait on a condition (expect(locator).toBeVisible / waitForResponse), never a fixed sleep'),
 ('error',r'xpath=|//[a-zA-Z]+\[|:nth-child\(|nth-of-type\(','fragile selector: use getByRole/getByLabel/getByTestId, not xpath/nth-child'),
 ('error',r'\b(test|it|describe)\.only\s*\(','test.only committed: remove before merge'),
 ('warning',r'getByPlaceholder\s*\(','getByPlaceholder is brittle: prefer getByLabel/getByRole'),
 ('warning',r'toHaveScreenshot\s*\(\s*\)','screenshot without mask/threshold: mask dynamic regions, set maxDiffPixelRatio'),
]
def lint_file(p):
    text=p.read_text(encoding='utf-8',errors='ignore'); lines=text.splitlines(); out=[]
    for i,line in enumerate(lines,1):
        for sev,pat,msg in RULES:
            if re.search(pat,line): out.append({'file':str(p),'line':i,'severity':sev,'message':msg})
        if re.search(r'\b(test|it)\.(skip|fixme)\s*\(',line):
            ctx='\n'.join(lines[max(0,i-3):i])
            if not (re.search(r'#\d+|issue',ctx,re.I) and re.search(r'owner|@\w+',ctx,re.I) and re.search(r'\d{4}-\d{2}-\d{2}',ctx)):
                out.append({'file':str(p),'line':i,'severity':'error','message':'skip/fixme quarantine needs issue + owner + deadline date in comment above'})
        if 'page.route(' in line:
            ctx='\n'.join(lines[max(0,i-3):i])
            if not re.search(r'hard failure|paid|third.party|justif',ctx,re.I):
                out.append({'file':str(p),'line':i,'severity':'warning','message':'page.route mocking integrated API: real backend by default; justify hard-failure/paid third-party in comment'})
        if re.search(r'workers\s*:\s*1\b',line) and 'constraint' not in '\n'.join(lines[max(0,i-3):i]).lower():
            out.append({'file':str(p),'line':i,'severity':'warning','message':'workers:1 without named constraint comment: parallelize with isolated data instead'})
        if re.search(r'retries\s*:\s*[1-9]',line) and 'process.env.CI' not in line:
            out.append({'file':str(p),'line':i,'severity':'warning','message':'retries outside CI guard: retries: process.env.CI ? 2 : 0'})
        if re.search(r"fill\(.*(password|senha)",line,re.I):
            out.append({'file':str(p),'line':i,'severity':'warning','message':'manual login in spec: use storageState fixture'})
    return out
def main(argv=None):
    ap=argparse.ArgumentParser(); ap.add_argument('paths',nargs='+')
    ap.add_argument('--strict',action='store_true'); ap.add_argument('--json',action='store_true')
    a=ap.parse_args(argv); files=[]
    for x in a.paths:
        p=Path(x)
        if not p.exists(): print(f'error: {x} not found',file=sys.stderr); return 2
        files += sorted(p.rglob('*.spec.*'))+sorted(p.rglob('*.test.*')) if p.is_dir() else [p]
    findings=[f for p in files for f in lint_file(p)]
    if a.json: print(json.dumps({'findings':findings},indent=2))
    else:
        for f in findings: print(f"{f['file']}:{f['line']} {f['severity'].upper()} {f['message']}")
        print(f"{len(files)} file(s), {sum(f['severity']=='error' for f in findings)} error(s), {sum(f['severity']=='warning' for f in findings)} warning(s)")
    return 1 if any(f['severity']=='error' for f in findings) or (a.strict and findings) else 0
if __name__=='__main__': sys.exit(main())
