#!/usr/bin/env python3
"""Audit NestJS DTOs for Swagger/OpenAPI completeness.

Port of audit-dtos.sh (nestjs-swagger-complete). For each
@ApiProperty/@ApiPropertyOptional block in *.dto.ts files checks:
description, example (generic "string"/"number"/"uuid" flagged),
format/enum/type, bounds (maxLength/minLength/maximum/minimum).
Exemptions: boolean fields, JWT tokens, plain strings with maxLength,
plain numbers with min/max. PartialType-only update DTOs are skipped.
Exit 0 ok (or findings without --strict), 1 strict findings, 2 usage.
Stdlib only, cross-platform.
"""
import argparse, json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
GENERIC = {"string", "number", "uuid", "boolean", "any", "object"}

def audit_text(text):
    r = dict(total=0, desc=0, ex=0, generic=0, fmt=0, bound=0)
    for m in re.finditer(r"@ApiProperty(Optional)?\s*\((.*?)\)\s*(?:\n|$)", text, re.S):
        # block ends at the closing paren balanced from the decorator start
        start = text.index("(", m.start()); depth = 0; end = None
        for i in range(start, len(text)):
            if text[i] == "(": depth += 1
            elif text[i] == ")":
                depth -= 1
                if depth == 0: end = i; break
        if end is None: continue
        block = text[start:end]
        r["total"] += 1
        has_desc = "description:" in block
        exm = re.search(r"example:\s*([^,)}]+)", block)
        ex_val = exm.group(1).strip().strip("\"'`") if exm else ""
        has_fmt = bool(re.search(r"(format|enum|type):", block))
        has_len = bool(re.search(r"(maxLength|minLength):", block))
        has_minmax = bool(re.search(r"(maximum|minimum):", block))
        has_bound = has_len or has_minmax or "enum:" in block or \
            bool(re.search(r"format:\s*['\"](uuid|date-time)['\"]", block))
        is_jwt = "JWT" in block or "jwt" in block
        is_bool = bool(re.search(r"example:\s*(true|false)", block))
        plain_str = has_len and not has_fmt and not has_minmax
        plain_num = has_minmax and not has_fmt and not has_len
        if not has_desc: r["desc"] += 1
        if not exm: r["ex"] += 1
        elif ex_val in GENERIC: r["generic"] += 1
        if not has_fmt and not (is_jwt or is_bool or plain_str or plain_num): r["fmt"] += 1
        if not has_bound and not (is_jwt or is_bool or plain_str or plain_num): r["bound"] += 1
    return r

def is_partial_only(path, text):
    if not re.match(r"update-.*\.dto\.ts$", path.name): return False
    classes = len(re.findall(r"^export class", text, re.M))
    partial = len(re.findall(r"extends PartialType", text))
    return classes > 0 and partial >= classes

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path", nargs="?", default="packages")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.path)
    if not root.exists():
        print(f"path not found: {root}", file=sys.stderr); return 2
    files = [root] if root.is_file() else sorted(root.rglob("*.dto.ts"))
    tot = dict(total=0, desc=0, ex=0, generic=0, fmt=0, bound=0)
    per_file, skipped = [], []
    for f in files:
        text = f.read_text(encoding="utf-8", errors="ignore")
        if is_partial_only(f, text):
            skipped.append(str(f)); continue
        r = audit_text(text)
        for k in tot: tot[k] += r[k]
        per_file.append({"file": str(f), **r})
    score = 100 if tot["total"] == 0 else round(
        (tot["total"] * 4 - tot["desc"] - tot["ex"] - tot["fmt"] - tot["bound"])
        * 100 / (tot["total"] * 4))
    if a.json:
        print(json.dumps({"files": per_file, "skipped": skipped,
                          "totals": tot, "score": score}, indent=2))
    else:
        for r in per_file:
            print(f"{r['file']}  fields={r['total']} desc:{r['desc']} ex:{r['ex']} "
                  f"fmt:{r['fmt']} bound:{r['bound']} generic:{r['generic']}")
        for s in skipped: print(f"skipped (PartialType): {s}")
        print(f"files={len(per_file)} fields={tot['total']} missing desc={tot['desc']} "
              f"ex={tot['ex']} fmt={tot['fmt']} bound={tot['bound']} "
              f"generic={tot['generic']} score={score}%")
        if tot["generic"]: print("GENERIC EXAMPLES DETECTED (string/number/uuid)")
    if a.strict and (tot["desc"] + tot["ex"] + tot["generic"]) > 0:
        print("STRICT: findings present", file=sys.stderr); return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
