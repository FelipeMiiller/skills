#!/usr/bin/env python3
"""Lint ADRs in docs/adr/: NNNN-kebab.md, sequential unique numbers (gap=warning),
title not a question, Date + Status enum, required sections (structured template),
200-500 words (warning outside), supersede links bidirectional + target exists.
Minimal template (no sections) accepted if Date/Status + body present.
Exit 0 ok, 1 errors, 2 usage. Stdlib only."""
import argparse, json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
STATUS={'Proposed','Accepted','Deprecated','Superseded'}
def lint_dir(root):
    files=sorted(Path(root).glob('*.md')); out=[]; nums={}
    texts={}
    for p in files:
        t=p.read_text(encoding='utf-8',errors='ignore'); texts[p.name]=t
        def add(sev,msg): out.append({'file':str(p),'severity':sev,'message':msg})
        m=re.match(r'(\d{4})-([a-z0-9]+(?:-[a-z0-9]+)*)\.md$',p.name)
        if not m: add('error','filename must be NNNN-kebab-case.md'); continue
        n=int(m.group(1))
        if n in nums: add('error',f'duplicate ADR number {n:04d} (also {nums[n]})')
        nums[n]=p.name
        title=re.search(r'^#\s+(.+)$',t,re.M)
        if not title: add('error','missing # title')
        elif '?' in title.group(1): add('error','title is a question: title must name the decision')
        if not re.search(r'\*\*Date\*\*:\s*\d{4}-\d{2}-\d{2}',t): add('error','missing "- **Date**: YYYY-MM-DD"')
        sm=re.search(r'\*\*Status\*\*:\s*(\w+)',t)
        if not sm: add('error','missing "- **Status**: ..."')
        elif sm.group(1) not in STATUS: add('error',f'status "{sm.group(1)}" not in {sorted(STATUS)}')
        words=len(re.findall(r'\S+',t))
        if not 200<=words<=500: add('warning',f'{words} words, target 200-500')
        if '## Context' in t or '## Decision' in t:  # structured template: both + consequences
            for s in ('## Context','## Decision','## Consequences'):
                if s not in t: add('error',f'structured ADR missing section {s}')
        for target in re.findall(r'Superseded by \[ADR-(\d{4})\]\(([^)]+)\)',t):
            if not (Path(root)/target[1]).exists(): add('error',f'superseded-by link target missing: {target[1]}')
            elif f'Supersedes: [ADR-{n:04d}]' not in texts.get(Path(target[1]).name,''):
                # target may sort after; check on disk directly
                tt=(Path(root)/target[1]).read_text(encoding='utf-8',errors='ignore')
                if f'Supersedes: [ADR-{n:04d}]' not in tt: add('error',f'supersede not bidirectional: {target[1]} lacks "Supersedes: [ADR-{n:04d}]"')
        for target in re.findall(r'Supersedes: \[ADR-(\d{4})\]\(([^)]+)\)',t):
            if not (Path(root)/target[1]).exists(): add('error',f'supersedes link target missing: {target[1]}')
    if nums:
        for n in range(min(nums),max(nums)+1):
            if n not in nums: out.append({'file':str(root),'severity':'warning','message':f'gap in ADR numbering: {n:04d} missing'})
    return out
def main(argv=None):
    ap=argparse.ArgumentParser(); ap.add_argument('root',nargs='?',default='docs/adr')
    ap.add_argument('--json',action='store_true'); a=ap.parse_args(argv)
    if not Path(a.root).is_dir(): print(f'error: {a.root} not a directory',file=sys.stderr); return 2
    f=lint_dir(a.root)
    if a.json: print(json.dumps({'findings':f},indent=2))
    else:
        for x in f: print(f"{x['file']} {x['severity'].upper()} {x['message']}")
        print(f"{sum(x['severity']=='error' for x in f)} error(s), {sum(x['severity']=='warning' for x in f)} warning(s)")
    return 1 if any(x['severity']=='error' for x in f) else 0
if __name__=='__main__': sys.exit(main())
