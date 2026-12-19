#!/usr/bin/env python3
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from lint_design import lint_text, contrast

def rules(name, text):
    return [f["rule"] for f in lint_text(Path(name), text)]

class LintDesignTest(unittest.TestCase):
    def test_focus_removed(self):
        self.assertIn("focus-removed", rules("a.css", "button{outline:none}"))
        self.assertNotIn("focus-removed", rules("a.css", "button{outline:none} button:focus-visible{outline:2px solid blue}"))
    def test_hex_raw_component(self):
        self.assertIn("hex-raw-component", rules("Card.tsx", 'const s={color:"#ff0000"}'))
        self.assertNotIn("hex-raw-component", rules("tokens.ts", 'export const red="#ff0000"'))
        self.assertNotIn("hex-raw-component", rules("globals.css", ":root{--red:#ff0000}"))
    def test_touch_target(self):
        self.assertIn("touch-target-small", rules("B.tsx", '<button className="h-8 w-8" onClick={x}>x</button>'))
        self.assertIn("touch-target-small", rules("B.tsx", '<button className="h-[32px]">x</button>'))
        self.assertNotIn("touch-target-small", rules("B.tsx", '<button className="h-11">x</button>'))
    def test_contrast(self):
        self.assertLess(contrast("#999999", "#ffffff"), 4.5)
        self.assertGreaterEqual(contrast("#111111", "#ffffff"), 4.5)
        self.assertIn("contrast-low", rules("a.css", ".x{color:#999999;background:#ffffff}"))
        self.assertNotIn("contrast-low", rules("a.css", ".x{color:#111111;background:#ffffff}"))
    def test_reduced_motion(self):
        self.assertIn("reduced-motion-missing", rules("a.css", ".x{animation:spin 1s}"))
        self.assertNotIn("reduced-motion-missing", rules("a.css", ".x{animation:spin 1s} @media (prefers-reduced-motion: reduce){.x{animation:none}}"))
    def test_uuid_and_img(self):
        self.assertIn("uuid-in-ui", rules("A.tsx", "<span>550e8400-e29b-41d4-a716-446655440000</span>"))
        self.assertIn("img-no-alt", rules("A.tsx", '<img src="x.png" />'))
        self.assertNotIn("img-no-alt", rules("A.tsx", '<img src="x.png" alt="Chart" />'))
    def test_clean_component(self):
        self.assertEqual([], rules("A.tsx", '<button className="h-11 text-primary focus-visible:ring-2">Save</button>'))

if __name__ == "__main__":
    unittest.main()
