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
 def test_axe_disable_rules_fails(self): self.assertEqual(self.run_case("const r = await new AxeBuilder({ page }).disableRules(['color-contrast']).analyze()\n"),1)
 def test_axe_disabled_rules_prop_fails(self): self.assertEqual(self.run_case("const cfg = { disabledRules: ['color-contrast'] }\n"),1)
 def test_axe_color_contrast_enabled_false_fails(self): self.assertEqual(self.run_case("const cfg = { id: 'color-contrast', enabled: false }\n"),1)
 def test_axe_color_contrast_multiline_fails(self): self.assertEqual(self.run_case("rules: [{\n  id: 'color-contrast',\n  enabled: false,\n}]\n"),1)
 def test_axe_get_animations_passes(self): self.assertEqual(self.run_case("await page.evaluate(() => Promise.all(document.getAnimations().map((a) => a.finished.catch(() => undefined))))\nconst r = await new AxeBuilder({ page }).analyze()\n"),0)
 def test_axe_comment_mention_passes(self): self.assertEqual(self.run_case("// Never call disableRules(['color-contrast'])\n"),0)
 def test_dev_env_read_file_sync_fails(self): self.assertEqual(self.run_case("readFileSync('.env', 'utf8')\n","global-setup.mts"),1)
 def test_dev_env_path_join_fails(self): self.assertEqual(self.run_case('const envPath = path.join(root, ".env")\n',"global-setup.mts"),1)
 def test_dev_env_path_resolve_fails(self): self.assertEqual(self.run_case("const envPath = path.resolve(dir, '../.env')\n","global-setup.mts"),1)
 def test_dev_env_dotenv_config_fails(self): self.assertEqual(self.run_case("dotenv.config({ path: '.env' })\n","global-setup.mts"),1)
 def test_dev_env_config_call_fails(self): self.assertEqual(self.run_case('config({ path: ".env" })\n',"global-setup.mts"),1)
 def test_env_test_passes(self):
  code = (
   'const envPath = path.join(root, ".env.test")\n'
   "readFileSync('.env.test', 'utf8')\n"
   "dotenv.config({ path: '.env.test' })\n"
   "const p = path.resolve(dir, '.env.test')\n"
   "// Never fall back to backend/.env\n"
  )
  self.assertEqual(self.run_case(code,"global-setup.mts"),0)
if __name__=="__main__": unittest.main()
