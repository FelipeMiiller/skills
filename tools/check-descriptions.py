#!/usr/bin/env python3
"""Description collision check across a skills catalog (proposal P version).
Errors: quoted trigger phrase duplicated in 2 skills; generic verb alone as trigger
(denylist: design/validate/document/implement/record decision/...); 'Do NOT use ... use X'
naming a sibling that does not exist in catalog.
Warnings: description >800 chars; pairwise token Jaccard > 0.45.
Usage: check-descriptions.py <catalog-root>  (finds */*/SKILL.md and */SKILL.md)
Exit 0 ok, 1 errors, 2 usage. Stdlib only."""
import argparse, json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
DENY={'design','validate','document','implement','record decision','review','test','plan','build','fix'}
STOP=set('the a an and or for to of in on with use when do not user asks says skill this that from into'.split())
def load(root):
    skills={}
    for p in sorted(Path(root).rglob('SKILL.md')):
        t=p.read_text(encoding='utf-8',errors='ignore')
        m=re.search(r'^description:\s*"?(.+?)"?\s*$',t,re.M)
        if m: skills[p.parent.name]=m.group(1)
    return skills
def check(skills):
    out=[]
    def add(sev,msg): out.append({'severity':sev,'message':msg})
    phrases={}
    for name,desc in skills.items():
        if len(desc)>800: add('warning',f'{name}: description {len(desc)} chars > 800')
        for ph in re.findall(r'"([^"]{3,})"',desc):
            key=ph.strip().lower()
            if key in DENY: add('error',f'{name}: generic trigger "{ph}" (denylist) — use a specific phrase/object')
            if key in phrases and phrases[key]!=name:
                add('error',f'duplicate trigger "{ph}" in {phrases[key]} and {name}')
            phrases.setdefault(key,name)
        for sib in re.findall(r'\(use ([a-z0-9-]+)',desc)+re.findall(r'use ([a-z0-9]+-[a-z0-9-]+) instead',desc):
            if sib not in skills: add('error',f'{name}: Do NOT use names missing sibling "{sib}"')
    names=sorted(skills)
    for i,a in enumerate(names):
        for b in names[i+1:]:
            ta={w for w in re.findall(r'[a-z]+',skills[a].lower()) if w not in STOP}
            tb={w for w in re.findall(r'[a-z]+',skills[b].lower()) if w not in STOP}
            if ta and tb:
                j=len(ta&tb)/len(ta|tb)
                if j>0.45: add('warning',f'{a} x {b}: description overlap Jaccard {j:.2f} > 0.45')
    return out
def main(argv=None):
    ap=argparse.ArgumentParser(); ap.add_argument('root'); ap.add_argument('--json',action='store_true')
    a=ap.parse_args(argv)
    if not Path(a.root).is_dir(): print(f'error: {a.root} not a directory',file=sys.stderr); return 2
    skills=load(a.root); f=check(skills)
    if a.json: print(json.dumps({'skills':sorted(skills),'findings':f},indent=2))
    else:
        for x in f: print(f"{x['severity'].upper()} {x['message']}")
        print(f"{len(skills)} skill(s), {sum(x['severity']=='error' for x in f)} error(s), {sum(x['severity']=='warning' for x in f)} warning(s)")
    return 1 if any(x['severity']=='error' for x in f) else 0
if __name__=='__main__': sys.exit(main())
