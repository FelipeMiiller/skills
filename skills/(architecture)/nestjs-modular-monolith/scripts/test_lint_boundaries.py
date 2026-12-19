#!/usr/bin/env python3
"""Tests for lint_boundaries.py (stdlib unittest, temp-dir fixtures).

Run:  python3 -m unittest test_lint_boundaries -v
  or: python3 test_lint_boundaries.py
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "lint_boundaries.py"


class LintBoundariesTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel, content, encoding="utf-8"):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding=encoding)
        return path

    def run_lint(self, *args, root=None):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), str(root or self.root), *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        return proc

    def run_json(self, root=None):
        proc = self.run_lint("--json", root=root)
        return proc, json.loads(proc.stdout)

    @staticmethod
    def codes(report):
        return [v["code"] for v in report["violations"]]

    # -- good fixture -------------------------------------------------
    def test_good_public_contract(self):
        # iam = one bounded context with internal submodules;
        # orders may only use iam's index.ts / public/ contract.
        self.write("modules/iam/index.ts",
                   "export * from './public/iam.contract';\n")
        self.write("modules/iam/public/iam.contract.ts",
                   "export interface IamContract { userId(id: string): string }\n")
        self.write("modules/iam/authentication/auth.service.ts",
                   "import { Roles } from '../authorization/roles';\n"
                   "export class AuthService { roles = Roles; }\n")
        self.write("modules/iam/authorization/roles.ts",
                   "export const Roles = ['admin'] as const;\n")
        self.write("modules/orders/orders.service.ts",
                   "import { IamContract } from '../iam';\n"
                   "import { IamContract as C2 } from '../iam/index';\n"
                   "import { IamContract as C3 } from '../iam/public/iam.contract';\n"
                   "import { Money } from '../../shared/money';\n"
                   "import { Injectable } from '@nestjs/common';\n"
                   "export class OrdersService {}\n")
        self.write("shared/money.ts", "export class Money {}\n")
        proc, report = self.run_json()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue(report["ok"])
        self.assertEqual(report["violations"], [])
        self.assertEqual(report["modules"], ["iam", "orders"])

    def test_good_src_modules_layout_and_alias(self):
        self.write("src/modules/billing/index.ts", "export const Billing = 1;\n")
        self.write("src/modules/orders/orders.service.ts",
                   "import { Billing } from '@/modules/billing';\n"
                   "import { Billing as B2 } from '@project/billing/public/api';\n"
                   "export class OrdersService {}\n")
        self.write("src/modules/billing/public/api.ts", "export const api = 1;\n")
        proc, report = self.run_json()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(report["modules_roots"], ["src/modules"])

    # -- bad fixtures -------------------------------------------------
    def test_bad_internal_import(self):
        self.write("modules/billing/index.ts", "export const Billing = 1;\n")
        self.write("modules/billing/domain/invoice.entity.ts",
                   "export class Invoice {}\n")
        self.write("modules/orders/orders.service.ts",
                   "import { Invoice } from '../billing/domain/invoice.entity';\n")
        proc, report = self.run_json()
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(self.codes(report), ["cross-module-internal-import"])
        violation = report["violations"][0]
        self.assertEqual(violation["source_module"], "orders")
        self.assertEqual(violation["target_module"], "billing")
        self.assertEqual(violation["line"], 1)
        self.assertIn("public contract", violation["message"])

    def test_bad_submodule_cross_import(self):
        # authentication is a submodule of iam, internal to that context.
        self.write("modules/iam/index.ts", "export const Iam = 1;\n")
        self.write("modules/iam/authentication/auth.service.ts",
                   "export class AuthService {}\n")
        self.write("modules/orders/orders.service.ts",
                   "import { AuthService } from '../iam/authentication/auth.service';\n")
        proc, report = self.run_json()
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(self.codes(report), ["cross-module-submodule-import"])
        self.assertIn("authentication", report["violations"][0]["message"])

    def test_bad_alias_internal_and_dynamic_import(self):
        self.write("modules/billing/index.ts", "export const Billing = 1;\n")
        self.write("modules/orders/orders.service.ts",
                   "export async function load() {\n"
                   "  return import('@/modules/billing/infrastructure/prisma.repo');\n"
                   "}\n")
        proc, report = self.run_json()
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(self.codes(report), ["cross-module-internal-import"])
        self.assertEqual(report["violations"][0]["line"], 2)

    def test_shared_importing_module_is_error_even_via_public_contract(self):
        self.write("modules/billing/index.ts", "export const Billing = 1;\n")
        self.write("modules/billing/domain/invoice.entity.ts",
                   "export class Invoice {}\n")
        # shared/domain reaching into a module: forbidden outright.
        self.write("shared/domain/audit.ts",
                   "import { Billing } from '../../modules/billing';\n"
                   "export class Audit {}\n")
        proc, report = self.run_json()
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(self.codes(report), ["shared-imports-module"])
        self.assertEqual(report["violations"][0]["target_module"], "billing")

    def test_modules_shared_importing_module_is_error(self):
        self.write("modules/billing/index.ts", "export const Billing = 1;\n")
        self.write("modules/shared/money.ts",
                   "import { Billing } from '../billing';\n"
                   "export class Money {}\n")
        self.write("modules/orders/orders.service.ts",
                   "import { Money } from '../shared/money';\n")
        proc, report = self.run_json()
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(self.codes(report), ["shared-imports-module"])
        self.assertEqual(report["modules"], ["billing", "orders"])

    def test_circular_module_graph(self):
        # Both imports use the public contract, so the only error
        # is the cycle itself.
        self.write("modules/billing/index.ts",
                   "import { Orders } from '../orders';\n"
                   "export const Billing = Orders;\n")
        self.write("modules/orders/index.ts",
                   "import { Billing } from '../billing';\n"
                   "export const Orders = Billing;\n")
        proc, report = self.run_json()
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(self.codes(report), ["circular-module-dependency"])
        message = report["violations"][0]["message"]
        self.assertIn("billing", message)
        self.assertIn("orders", message)

    def test_acyclic_chain_is_clean(self):
        self.write("modules/iam/index.ts", "export const Iam = 1;\n")
        self.write("modules/billing/index.ts",
                   "import { Iam } from '../iam';\nexport const Billing = Iam;\n")
        self.write("modules/orders/index.ts",
                   "import { Billing } from '../billing';\n"
                   "export const Orders = Billing;\n")
        proc, report = self.run_json()
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertTrue(report["ok"])

    # -- CLI / encoding contract --------------------------------------
    def test_text_output_and_exit_code(self):
        self.write("modules/billing/index.ts", "export const Billing = 1;\n")
        self.write("modules/orders/orders.service.ts",
                   "import { X } from '../billing/billing.service';\n")
        proc = self.run_lint()
        self.assertEqual(proc.returncode, 1)
        self.assertIn("cross-module-internal-import", proc.stdout)
        self.assertIn("FAILED: 1 boundary error(s)", proc.stdout)

    def test_usage_errors_exit_2(self):
        missing = self.run_lint(root=self.root / "does-not-exist")
        self.assertEqual(missing.returncode, 2)
        empty = self.root / "empty"
        empty.mkdir()
        no_modules = self.run_lint(root=empty)
        self.assertEqual(no_modules.returncode, 2)
        self.assertIn("no modules directory", no_modules.stderr)

    def test_cp1252_and_utf8_bom_sources(self):
        self.write("modules/billing/index.ts", "export const Billing = 1;\n")
        # cp1252 bytes (e-acute etc.) in a comment must not crash,
        # and the commented-out bad import must be ignored.
        self.write(
            "modules/orders/orders.service.ts",
            "// cobrança e emissão: não importar internals\n"
            "// import { X } from '../billing/domain/invoice.entity';\n"
            "import { Billing } from '../billing';\n",
            encoding="cp1252",
        )
        self.write(
            "modules/orders/extra.ts",
            b"\xef\xbb\xbfimport { Billing } from '../billing/index.ts';\n",
        )
        proc, report = self.run_json()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue(report["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
