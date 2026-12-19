#!/usr/bin/env python3
"""Generate registry.json from skills/(category)/<name>/SKILL.md frontmatter. Stdlib only."""
import json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
root = Path(__file__).resolve().parent.parent
skills_dir = root / "skills"
categories = {}
cat_file = skills_dir / "_category.json"
if cat_file.exists():
    for k, v in json.loads(cat_file.read_text(encoding="utf-8")).items():
        categories[k.strip("()")] = v
skills = []
for skill_md in sorted(skills_dir.glob("*/*/SKILL.md")):
    text = skill_md.read_text(encoding="utf-8", errors="ignore")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        print(f"skip (no frontmatter): {skill_md}"); continue
    fm, cur = {}, None
    for line in m.group(1).splitlines():
        if re.match(r"^\S", line) and ":" in line:
            k, v = line.split(":", 1); cur = k.strip(); fm[cur] = v.strip().strip("\"'")
        elif cur and not line.startswith((" ", "\t")):
            fm[cur] += " " + line.strip()
        elif cur:
            fm[cur] += " " + line.strip()
    category = skill_md.parent.parent.name.strip("()")
    skills.append({
        "name": fm.get("name", skill_md.parent.name),
        "category": category,
        "description": fm.get("description", ""),
        "path": skill_md.parent.relative_to(root).as_posix(),
    })
skills.sort(key=lambda s: (s["category"], s["name"]))
out = {"version": "1.0.0", "categories": categories, "skills": skills}
(root / "registry.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"registry.json: {len(skills)} skills, {len(categories)} categories")
