import importlib.util, json, tempfile, unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("m",Path(__file__).parent/"check-strict.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
SKILL="""---
name: demo-skill
description: "Does demo things. Use when user says \"demo this\" or \"run demo\". Do NOT use for other work (use other-skill)."
metadata:
  version: 1.0.0
  author: Felipe Miiller
---
# Demo
## Examples
x
## Error handling
y
"""
def evals(exp=3):
 return {"skill_name":"demo-skill","evals":[
  {"id":1,"prompt":"demo this","expected_output":"does demo","expectations":["a"]*exp,"files":[]},
  {"id":2,"prompt":"other","expected_output":"Do NOT demo; redirect instead use other-skill","expectations":["a"]*exp,"files":[],"type":"negative"}]}
class T(unittest.TestCase):
 def run_case(self,skill=SKILL,ev=None):
  with tempfile.TemporaryDirectory() as d:
   s=Path(d,"demo-skill"); (s/"evals").mkdir(parents=True)
   (s/"SKILL.md").write_text(skill,encoding="utf-8")
   (s/"evals"/"evals.json").write_text(json.dumps(ev if ev is not None else evals()),encoding="utf-8")
   return m.main([str(s)])
 def test_good(self): self.assertEqual(self.run_case(),0)
 def test_no_expectations(self): self.assertEqual(self.run_case(ev=evals(exp=0)),1)
 def test_unknown_key(self): self.assertEqual(self.run_case(skill=SKILL.replace("metadata:","bogus: 1\nmetadata:")),1)
 def test_no_negative(self):
  e=evals(); e["evals"][1]={"id":2,"prompt":"x","expected_output":"does demo too","expectations":["a"]*3,"files":[]}
  self.assertEqual(self.run_case(ev=e),1)
 def test_missing_headings(self): self.assertEqual(self.run_case(skill=SKILL.replace("## Examples","## Stuff")),1)
if __name__=="__main__": unittest.main()
