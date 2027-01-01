#!/usr/bin/env python3
"""Lint Playwright specs: rules qa-frontend-playwright states in text, as barriers.
Errors: waitForTimeout, xpath/nth-child, test.only, skip/fixme w/o issue+owner+date,
disabling Axe rules (e.g. disableRules/disabledRules/color-contrast disabled),
loading dev .env instead of .env.test in E2E specs/helpers/globalSetup.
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
DEV_ENV_LOAD_RE=re.compile(r'(?:readFileSync|path\.join|path\.resolve|dotenv|\bconfig)\s*\([^;\n]*(?:^|[/\'"`\s])\.env[\'"`]')
AXE_DISABLE_RE=re.compile(r'(?:\bdisableRules\s*\(|\bdisabledRules\b|[\'"`]color-contrast[\'"`][^\n]{0,40}enabled\s*:\s*false)')
def strip_line_comment(line):
    stripped=line.lstrip()
    if stripped.startswith(('//','*','/*')): return ''
    return re.sub(r'(?<!:)//.*$','',line)
def lint_file(p):
    text=p.read_text(encoding='utf-8',errors='ignore'); lines=text.splitlines(); out=[]
    code_lines=[strip_line_comment(l) for l in lines]
    for i,line in enumerate(lines,1):
        code=code_lines[i-1]
        for sev,pat,msg in RULES:
            if re.search(pat,line): out.append({'file':str(p),'line':i,'severity':sev,'message':msg})
        if code and (AXE_DISABLE_RE.search(code) or (
            re.search(r'\benabled\s*:\s*false\b',code) and
            re.search(r'[\'"`]color-contrast[\'"`]','\n'.join(code_lines[max(0,i-3):i-1]))
        )):
            out.append({'file':str(p),'line':i,'severity':'error','message':'Axe rule disabled: wait for document.getAnimations() before scanning instead of disabling WCAG/color-contrast rules'})
        if code and DEV_ENV_LOAD_RE.search(code):
            out.append({'file':str(p),'line':i,'severity':'error','message':'loading dev .env in E2E code: use .env.test (or E2E_DATABASE_URL) with a fail-closed test database guard'})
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
        if p.is_dir():
            files += sorted(set(p.rglob('*.spec.*'))|set(p.rglob('*.test.*'))|set(p.rglob('global-setup.*')))
        else:
            files.append(p)
    findings=[f for p in files for f in lint_file(p)]
    if a.json: print(json.dumps({'findings':findings},indent=2))
    else:
        for f in findings: print(f"{f['file']}:{f['line']} {f['severity'].upper()} {f['message']}")
        print(f"{len(files)} file(s), {sum(f['severity']=='error' for f in findings)} error(s), {sum(f['severity']=='warning' for f in findings)} warning(s)")
    return 1 if any(f['severity']=='error' for f in findings) or (a.strict and findings) else 0
if __name__=='__main__': sys.exit(main())
