import importlib.util, tempfile, unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("m",Path(__file__).parent/"lint-adr.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
BODY=" ".join(["word"]*220)
def adr(n,title="Use PostgreSQL",status="Accepted",extra=""):
 return f"# ADR-{n:04d}: {title}\n\n- **Date**: 2026-12-19\n- **Status**: {status}\n\n## Context\n{BODY}\n## Decision\nWe will.\n## Consequences\n- ok\n{extra}"
class T(unittest.TestCase):
 def run_case(self,files):
  with tempfile.TemporaryDirectory() as d:
   for n,c in files.items(): Path(d,n).write_text(c,encoding="utf-8")
   return m.main([d])
 def test_good(self): self.assertEqual(self.run_case({"0001-use-postgresql.md":adr(1)}),0)
 def test_bad_name(self): self.assertEqual(self.run_case({"adr1.md":adr(1)}),1)
 def test_question_title(self): self.assertEqual(self.run_case({"0001-x.md":adr(1,title="Use Postgres?")}),1)
 def test_bad_status(self): self.assertEqual(self.run_case({"0001-x.md":adr(1,status="Maybe")}),1)
 def test_supersede_one_way(self):
  self.assertEqual(self.run_case({"0001-old.md":adr(1,status="Superseded",extra=""),"0002-new.md":adr(2)}),0)  # status alone ok
  old=adr(1).replace("Accepted","Superseded by [ADR-0002](0002-new.md)")
  self.assertEqual(self.run_case({"0001-old.md":old,"0002-new.md":adr(2)}),1)
 def test_supersede_both_ways(self):
  old=adr(1).replace("Accepted","Superseded by [ADR-0002](0002-new.md)")
  new=adr(2,extra="Supersedes: [ADR-0001](0001-old.md)\n")
  self.assertEqual(self.run_case({"0001-old.md":old,"0002-new.md":new}),0)
if __name__=="__main__": unittest.main()
