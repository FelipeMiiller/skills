import importlib.util, tempfile, unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("m",Path(__file__).parent/"lint-shortcuts.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class T(unittest.TestCase):
 def run_case(self,content,*args):
  with tempfile.TemporaryDirectory() as d:
   Path(d,"a.py").write_text(content,encoding="utf-8"); return m.main([d,*args])
 def test_good(self): self.assertEqual(self.run_case("# shortcut: in-memory cache; upgrade: when users above 1000\n"),0)
 def test_no_trigger_report_ok_strict_fails(self):
  self.assertEqual(self.run_case("# shortcut: hardcoded tax\n"),0)
  self.assertEqual(self.run_case("# shortcut: hardcoded tax\n","--strict"),1)
 def test_unobservable(self): self.assertEqual(self.run_case("// shortcut: cache; upgrade: later\n"),1)
 def test_empty_ceiling(self): self.assertEqual(self.run_case("# shortcut: ; upgrade: when x > 5\n"),1)
 def test_prose_ignored(self): self.assertEqual(self.run_case("keyboard shortcut: ctrl+k\n"),0)
if __name__=="__main__": unittest.main()
