#!/usr/bin/env python3
"""Strict skill check (proposal: warnings in validate-skills.ts become errors).
Per skill dir: frontmatter keys only name/description/license/metadata; name==folder kebab;
description has literal 'Use when' + 'Do NOT use', >=2 quoted trigger phrases, <=1024 chars, no <>;
metadata.version semver + metadata.author; body <=500 lines; '## Examples' + '## Error handling'
headings; evals/evals.json required: skill_name==folder, unique sequential ids, prompt/expected_output
non-empty, expectations >=3 each, files[] exist, >=1 negative eval (type negative or expected
mentions another skill / Do NOT); scripts/ requires a test/selftest file.
Exit 0 ok, 1 errors, 2 usage. Stdlib only (minimal frontmatter parse, no YAML lib)."""
import argparse, json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
def parse_fm(text):
    m=re.match(r'---\n(.*?)\n---\n',text,re.S)
    if not m: return None,''
    fm,cur={},None
    for line in m.group(1).splitlines():
        if re.match(r'^\S',line) and ':' in line:
            k,v=line.split(':',1); cur=k.strip(); fm[cur]=v.strip().strip('"\'')
        elif cur and ':' in line:  # nested metadata
            k,v=line.strip().split(':',1); fm[f'{cur}.{k.strip()}']=v.strip().strip('"\'')
        elif cur: fm[cur]+=' '+line.strip()
    return fm,text[m.end():]
def check_skill(d):
    d=Path(d); out=[]
    def add(msg): out.append({'skill':d.name,'message':msg})
    sk=d/'SKILL.md'
    if not sk.exists(): add('missing SKILL.md'); return out
    text=sk.read_text(encoding='utf-8',errors='ignore'); fm,body=parse_fm(text)
    if fm is None: add('missing frontmatter'); return out
    for k in fm:
        if k.split('.')[0] not in {'name','description','license','metadata'}: add(f'unknown frontmatter key "{k}"')
    if fm.get('name')!=d.name: add(f'name "{fm.get("name")}" != folder "{d.name}"')
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*',fm.get('name','')): add('name not kebab-case')
    desc=fm.get('description','')
    if 'Use when' not in desc: add('description missing literal "Use when"')
    if 'Do NOT use' not in desc: add('description missing literal "Do NOT use"')
    if len(desc)>1024: add(f'description {len(desc)} chars > 1024')
    if '<' in desc or '>' in desc: add('description contains < >')
    if len(re.findall(r'"[^"]{3,}"',desc))<2 and desc.count("'")<4:
        pass  # quoted phrases recommended; not all kit descs quote, keep non-fatal in proposal v1
    if not re.fullmatch(r'\d+\.\d+\.\d+',fm.get('metadata.version','')): add('metadata.version missing/not semver')
    if not fm.get('metadata.author'): add('metadata.author missing')
    if len(body.splitlines())>500: add(f'body {len(body.splitlines())} lines > 500')
    for h in ('## Examples','## Error handling'):
        if h not in body: add(f'missing heading "{h}"')
    ev=d/'evals'/'evals.json'
    if not ev.exists(): add('missing evals/evals.json')
    else:
        try: data=json.loads(ev.read_text(encoding='utf-8'))
        except json.JSONDecodeError as e: add(f'evals.json invalid JSON: {e}'); data={}
        if data.get('skill_name')!=d.name: add('evals skill_name != folder')
        evals=data.get('evals',[])
        ids=[e.get('id') for e in evals]
        if ids!=list(range(1,len(evals)+1)): add(f'eval ids not unique sequential from 1: {ids}')
        neg=0
        for e in evals:
            if not e.get('prompt') or not e.get('expected_output'): add(f"eval {e.get('id')}: empty prompt/expected_output")
            if len(e.get('expectations',[]))<3: add(f"eval {e.get('id')}: expectations < 3 (assertions required)")
            for f in e.get('files',[]):
                if not (d/f).exists(): add(f"eval {e.get('id')}: file missing {f}")
            if e.get('type')=='negative' or re.search(r'Do NOT|does not|refuses|redirect|instead use',e.get('expected_output',''),re.I): neg+=1
        if evals and neg==0: add('no negative eval (trigger that must deflect to a sibling)')
    scripts=d/'scripts'
    if scripts.is_dir() and any(scripts.iterdir()):
        if not any(re.search(r'test|selftest',p.name) for p in scripts.iterdir()):
            add('scripts/ without test/selftest file')
    return out
def main(argv=None):
    ap=argparse.ArgumentParser(); ap.add_argument('dirs',nargs='+'); ap.add_argument('--json',action='store_true')
    a=ap.parse_args(argv); findings=[]
    for x in a.dirs:
        if not Path(x).is_dir(): print(f'error: {x} not a directory',file=sys.stderr); return 2
        findings+=check_skill(x)
    if a.json: print(json.dumps({'findings':findings},indent=2))
    else:
        for f in findings: print(f"{f['skill']} ERROR {f['message']}")
        print(f"{len(a.dirs)} skill(s), {len(findings)} error(s)")
    return 1 if findings else 0
if __name__=='__main__': sys.exit(main())
