#!/usr/bin/env python3
"""Tests for audit_dtos.py (stdlib unittest, fixtures inline)."""
import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from audit_dtos import audit_text, is_partial_only, main

GOOD = """
export class CreateUserDto {
  @ApiProperty({ description: 'Full name', example: 'Ana Souza', maxLength: 120 })
  name: string;
  @ApiProperty({ description: 'Email', example: 'ana@x.com', format: 'email', maxLength: 255 })
  email: string;
  @ApiProperty({ description: 'Active flag', example: true })
  active: boolean;
}
"""
BAD = """
export class BadDto {
  @ApiProperty()
  name: string;
  @ApiProperty({ description: 'Token', example: 'string' })
  token: string;
}
"""

class AuditTest(unittest.TestCase):
    def test_good_dto_clean(self):
        r = audit_text(GOOD)
        self.assertEqual(r["total"], 3)
        self.assertEqual((r["desc"], r["ex"], r["generic"], r["fmt"], r["bound"]), (0, 0, 0, 0, 0))
    def test_bad_dto_findings(self):
        r = audit_text(BAD)
        self.assertEqual(r["total"], 2)
        self.assertEqual(r["desc"], 1); self.assertEqual(r["ex"], 1); self.assertEqual(r["generic"], 1)
    def test_jwt_exempt_format_bound(self):
        r = audit_text("@ApiProperty({ description: 'JWT access token', example: 'eyJhbGciOi' })\nt: string;")
        self.assertEqual((r["fmt"], r["bound"]), (0, 0))
    def test_partial_only_skipped(self):
        text = "export class UpdateUserDto extends PartialType(CreateUserDto) {}"
        self.assertTrue(is_partial_only(Path("update-user.dto.ts"), text))
        self.assertFalse(is_partial_only(Path("create-user.dto.ts"), text))
    def test_strict_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "bad.dto.ts").write_text(BAD, encoding="utf-8")
            self.assertEqual(main([d]), 0)
            self.assertEqual(main([d, "--strict"]), 1)
            self.assertEqual(main([d, "--json"]), 0)
        self.assertEqual(main(["/nonexistent-xyz"]), 2)
    def test_crlf_input(self):
        r = audit_text(GOOD.replace("\n", "\r\n"))
        self.assertEqual(r["total"], 3); self.assertEqual(r["desc"], 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
