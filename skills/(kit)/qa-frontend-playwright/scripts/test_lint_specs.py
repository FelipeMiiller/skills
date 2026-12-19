import importlib.util, tempfile, unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("m",Path(__file__).parent/"lint-specs.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class T(unittest.TestCase):
 def run_case(self,content,name="a.spec.ts"):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d,name); p.write_text(content,encoding="utf-8"); return m.main([str(p)])
 def test_good(self): self.assertEqual(self.run_case("await expect(page.getByRole('button')).toBeVisible()\n"),0)
 def test_wait(self): self.assertEqual(self.run_case("await page.waitForTimeout(500)\n"),1)
 def test_only(self): self.assertEqual(self.run_case("test.only('x',async()=>{})\n"),1)
 def test_skip_no_quarantine(self): self.assertEqual(self.run_case("test.skip('x',async()=>{})\n"),1)
 def test_skip_quarantine_ok(self): self.assertEqual(self.run_case("// issue #42 owner @felipe deadline 2027-01-31\ntest.skip('x',async()=>{})\n"),0)
 def test_xpath(self): self.assertEqual(self.run_case("page.locator('xpath=//div')\n"),1)
if __name__=="__main__": unittest.main()
