import hashlib, json, pathlib, shutil, subprocess, sys
import os; CHK=os.path.join(os.path.dirname(os.path.abspath(__file__)),"sync-check.py")
base=pathlib.Path("/tmp/awm-fixtures"); shutil.rmtree(base,ignore_errors=True)

def make(name, manifest_extra="", manifest_mut=None, extra=None):
    r=base/name; (r/".agents/skills/demo").mkdir(parents=True); (r/".agents/roles").mkdir(parents=True); (r/".agents/rules").mkdir()
    skill="---\nname: demo\ndescription: Demo. Use when testing. Do NOT use for prod.\n---\n# Demo\n"
    (r/".agents/skills/demo/SKILL.md").write_text(skill)
    (r/"README.md").write_text("# x\n"); (r/".agents/rules/core.md").write_text("# core\n")
    (r/".agents/roles/executor.md").write_text("# Executor\nFailure: blocker reported.\n")
    (r/"AGENTS.md").write_text("# Agents\n- demo\n\n## Allowed skills\n- demo\n")
    man=f'''schema_version: "1.0"
project:
  name: "fixture"
  docs_root: README.md
rules_files:
  - ".agents/rules/core.md"
roles:
  - id: "executor"
    path: ".agents/roles/executor.md"
    trigger: "Doing work."
local_agent_boundaries:
  - path: "AGENTS.md"
    scope: "root-coordinator"
core_skills:
  - id: "demo"
    path: ".agents/skills/demo/SKILL.md"
    trigger: "Testing."
{manifest_extra}'''
    if manifest_mut: man=manifest_mut(man)
    (r/".agents/agentes.yaml").write_text(man)
    lock={"skills":[{"id":"demo","source":"local","ref":"v1","sha256":hashlib.sha256(skill.encode()).hexdigest()}]}
    (r/".agents/skills.lock.json").write_text(json.dumps(lock))
    if extra: extra(r)
    p=subprocess.run([sys.executable,CHK,str(r)],capture_output=True,text=True)
    return p.returncode, p.stdout+p.stderr

cases=[]
def check(name, expect_code, needle, **kw):
    code,out=make(name,**kw); ok=code==expect_code and needle in out
    cases.append(ok); print(("PASS" if ok else "FAIL"),name,code); 
    if not ok: print(out)

check("good",0,"SYNC-CHECK OK")
check("orphan",1,"orphan skill",extra=lambda r:(r/".agents/skills/ghost").mkdir() or (r/".agents/skills/ghost/SKILL.md").write_text("---\nname: ghost\ndescription: G. Use when x.\n---\n"))
check("broken-ref",1,"broken skill reference",extra=lambda r:(r/"AGENTS.md").write_text("# A\n- demo\nSee .agents/skills/nope/SKILL.md\n"))
check("unquoted-missing",1,"broken path: MISSING.md",manifest_mut=lambda m:m.replace("docs_root: README.md","docs_root: MISSING.md"))
check("duplicate-id",1,"duplicate id",manifest_extra='  - id: "demo"\n    path: ".agents/skills/demo/SKILL.md"\n    trigger: "Again."\n')
check("secret",1,"secret-pattern",extra=lambda r:(r/".agents/rules/core.md").write_text("key AKIA"+"A"*16+"\n"))
check("placeholder",1,"placeholder path",manifest_mut=lambda m:m.replace('docs_root: README.md','docs_root: "<repo>/README.md"'))
check("forbidden",1,"forbidden skill installed",manifest_extra='forbidden_skills:\n  - "demo"\n')
check("lock-drift",1,"hash changed",extra=lambda r:(r/".agents/skills/demo/SKILL.md").write_text("---\nname: demo\ndescription: Changed. Use when testing.\n---\n"))
check("multiline-frontmatter",0,"SYNC-CHECK OK",extra=lambda r:(lambda s:((r/".agents/skills/demo/SKILL.md").write_text(s),(r/".agents/skills.lock.json").write_text(json.dumps({"skills":[{"id":"demo","source":"local","ref":"v1","sha256":hashlib.sha256(s.encode()).hexdigest()}]}))))("---\nname: demo\ndescription: >\n  Multiline description.\n  USE WHEN testing block scalars.\n---\n# Demo\n"))
check("ptbr-trigger",0,"SYNC-CHECK OK",extra=lambda r:(lambda s:((r/".agents/skills/demo/SKILL.md").write_text(s),(r/".agents/skills.lock.json").write_text(json.dumps({"skills":[{"id":"demo","source":"local","ref":"v1","sha256":hashlib.sha256(s.encode()).hexdigest()}]}))))("---\nname: demo\ndescription: Demo. Use quando precisar testar.\n---\n# Demo\n"))
check("missing-trigger",1,"description missing trigger",extra=lambda r:(lambda s:((r/".agents/skills/demo/SKILL.md").write_text(s),(r/".agents/skills.lock.json").write_text(json.dumps({"skills":[{"id":"demo","source":"local","ref":"v1","sha256":hashlib.sha256(s.encode()).hexdigest()}]}))))("---\nname: demo\ndescription: Demo without any trigger phrase.\n---\n# Demo\n"))
print(f"{sum(cases)}/{len(cases)} pass"); sys.exit(0 if all(cases) else 1)
