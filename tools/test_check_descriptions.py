import importlib.util, tempfile, unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("m",Path(__file__).parent/"check-descriptions.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class T(unittest.TestCase):
 def run_case(self,skills):
  with tempfile.TemporaryDirectory() as d:
   for name,desc in skills.items():
    p=Path(d,name); p.mkdir(); (p/"SKILL.md").write_text(f'---\nname: {name}\ndescription: "{desc}"\n---\n',encoding="utf-8")
   return m.main([d])
 def test_good(self):
  self.assertEqual(self.run_case({"alpha":"Use when \"alpha thing\". Do NOT use for beta (use beta).","beta":"Use when \"beta thing\". Do NOT use for alpha (use alpha)."}),0)
 def test_duplicate_trigger(self):
  self.assertEqual(self.run_case({"alpha":'Use when "same phrase". Do NOT use for x.',"beta":'Use when "same phrase". Do NOT use for y.'}),1)
 def test_missing_sibling(self):
  self.assertEqual(self.run_case({"alpha":"Use when alpha. Do NOT use for z (use ghost-skill)."}),1)
 def test_generic_trigger(self):
  self.assertEqual(self.run_case({"alpha":'Use when "design". Do NOT use for z.'}),1)
if __name__=="__main__": unittest.main()
