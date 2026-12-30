# Notice

Author: Felipe Miiller.

The minimalist/caveman communication style embedded in this skill is
distilled from the `caveman` skill in Felipe Miiller's collection (origin
and license of that source skill were not declared). The coordinator
workflow itself — delegation brief, independent validation, and verdict
gates — is Felipe Miiller's design.

Version 2.1.0 adds skill context slicing (lean core + references on demand,
coordinator passes minimum necessary) — Felipe Miiller's design rule,
2026-12-19.

Version 2.3.0 refactors `SKILL.md` into a lean decision index with an
on-demand load table, adds stage-level selective skill loading, general
on-demand context, per-role validation criteria and boundaries, the
passive-wait (inspect-only-on-completion, zero-polling) guardrail, and
the tool-agnostic executor-choice gate — Felipe Miiller's design rule,
2026-12-30.

Version 2.3.1 adds the executor-gate hard stop (2-line question only),
negative load-table conditions, handoff-plan vs ready-to-send brief
separation, and parallel fan-out partial-arrival ack (`Waiting N/M.`) —
Felipe Miiller's design rule, 2026-12-30.
