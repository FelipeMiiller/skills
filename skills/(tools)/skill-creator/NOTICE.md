# Notice

Based on Anthropic's skill-creator from the skills repository
(https://github.com/anthropics/skills), licensed under the Apache
License 2.0 — see `LICENSE.txt` in this folder.

Improvements by Felipe Miiller (2026-12-19) in this catalog version: SKILL.md slimmed with detail moved
to references (eval loop, description optimization, environments),
host-neutral wording, repository ritual added (English, category,
NOTICE credit, validation, deterministic lint, evals with expectations,
fresh-agent benchmark, A/B old-vs-new tradeoff scoring, merge rule
(merge only when it makes sense and improves the result, proven by
merged-vs-separate benchmark; detail in references/merge-rule.md),
lean-core/references standard (coordinator passes minimum necessary,
agent loads only the reference piece its task needs), show-before
approval), and own evals
added. Bundled scripts/agents/viewer are
Anthropic's, unchanged; `scripts/run_loop.py` and `scripts/run_eval.py`
require the `claude` CLI.

Version 1.4.0 (2026-12-30) adds 3-arm benchmarking (`without_skill` vs
`old_skill` vs `new_skill`) for updates to existing skills and the
post-benchmark improvement inspection checklist in `SKILL.md` and
`references/eval-loop.md` — Felipe Miiller.
