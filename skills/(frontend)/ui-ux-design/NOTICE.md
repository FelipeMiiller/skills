# Notice

Merged skill: impeccable + UI/UX Pro Max, one skill instead of two
(the ui-ux-design source already contained the impeccable playbooks;
shipping both would duplicate triggers and context).

Sources and licenses (verified 2026-12-19):

- **Impeccable** by Paul Bakaus (pbakaus) — https://github.com/pbakaus/impeccable
  — Apache License 2.0. Playbooks under `reference/`, the
  `scripts/impeccable` launcher/engine assets, and `LICENSE.txt`.
  Impeccable itself started from Anthropic's frontend-design skill.
- **UI/UX Pro Max** by Next Level Builder —
  https://github.com/nextlevelbuilder/ui-ux-pro-max-skill — MIT License.
  The searchable design database (`data/`), `scripts/search.py`,
  `scripts/core.py`, `scripts/design_system.py`, and their tests.
- **Sanzo Wada Color Combinations Dataset** — *A Dictionary of Color Combinations*
  (*Haishoku Soukan*, 1933–1934) by Sanzo Wada; digital archive & JSON dataset by
  Dain M. Blodorn Kim — https://sanzo-wada.dmbk.io/ (MIT License). Bundled as
  `data/colors.json`, indexed into `data/sanzo-wada.csv` via `scripts/build_sanzo_csv.py`,
  and exposed as `--domain sanzo`.
- **Improvements by Felipe Miiller (2026-12-19, updated 2026-12-26):** merge into a single
  `(frontend)/ui-ux-design` skill, newer impeccable launcher (engine
  0.1.42) over the expanded playbooks, `.agents/skills/ui-ux-design`
  path convention, boundary handoffs to sibling skills, launcher
  security review (no auto-approved tools), deterministic
  `scripts/lint_design.py` gate, Sanzo Wada `--domain sanzo` palette
  search + `references/sanzo-wada-palettes.md`, evals, and Portuguese triggers.

Apache-2.0 and MIT notices must be preserved when redistributing.
