#!/usr/bin/env python3
"""Unit tests for scripts/aggregate_benchmark.py (stdlib unittest)."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import aggregate_benchmark  # noqa: E402
import extract_timing  # noqa: E402


def _write_json(path: Path, payload: dict | list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _write_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")


def _make_grading(
    passed: int,
    total: int,
    *,
    duration: float = 0.0,
    total_tokens: int | None = None,
    total_context_tokens: int | None = None,
    output_chars: int = 0,
    tool_calls: int = 0,
    errors: int = 0,
) -> dict:
    timing: dict[str, int | float] = {"total_duration_seconds": duration}
    if total_tokens is not None:
        timing["total_tokens"] = total_tokens
    if total_context_tokens is not None:
        timing["total_context_tokens"] = total_context_tokens
    return {
        "expectations": [
            {"text": f"check-{i}", "passed": i < passed, "evidence": "ok" if i < passed else "missing"}
            for i in range(total)
        ],
        "summary": {
            "passed": passed,
            "failed": total - passed,
            "total": total,
            "pass_rate": round(passed / total, 4) if total else 0.0,
        },
        "execution_metrics": {
            "total_tool_calls": tool_calls,
            "output_chars": output_chars,
            "errors_encountered": errors,
        },
        "timing": timing,
    }


class AggregateBenchmarkTests(unittest.TestCase):
    def test_reads_timing_json_even_when_grading_duration_nonzero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_dir = root / "eval-1" / "new_skill" / "run-1"
            _write_json(root / "eval-1" / "eval_metadata.json", {"eval_id": 1})
            _write_json(
                run_dir / "grading.json",
                _make_grading(
                    4,
                    4,
                    duration=12.5,
                    total_tokens=999,
                    total_context_tokens=1999,
                    output_chars=447,
                    tool_calls=1,
                    errors=0,
                ),
            )
            _write_json(
                run_dir / "timing.json",
                {
                    "telemetry_available": True,
                    "total_duration_seconds": 99.0,
                    "total_tokens": 14219,
                    "total_context_tokens": 124107,
                    "tool_calls": 3,
                    "model": "test-model-x",
                },
            )

            benchmark = aggregate_benchmark.generate_benchmark(root, skill_name="demo")

        self.assertEqual(benchmark["metadata"]["executor_model"], "test-model-x")
        self.assertEqual(benchmark["metadata"]["runs_per_configuration"], 1)
        self.assertNotIn("deltas", benchmark["run_summary"])

        run_result = benchmark["runs"][0]["result"]
        self.assertEqual(run_result["time_seconds"], 12.5)
        self.assertEqual(run_result["tokens"], 14219)
        self.assertEqual(run_result["context_tokens"], 124107)
        self.assertEqual(run_result["tool_calls"], 3)
        self.assertNotEqual(run_result["tokens"], 447)

    def test_unavailable_timing_never_falls_back_to_output_chars_or_grading_tokens(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_dir = root / "eval-1" / "without_skill" / "run-1"
            _write_json(root / "eval-1" / "eval_metadata.json", {"eval_id": 1})
            _write_json(
                run_dir / "grading.json",
                _make_grading(
                    1,
                    4,
                    duration=0.0,
                    total_tokens=555,
                    total_context_tokens=777,
                    output_chars=9999,
                    tool_calls=2,
                    errors=1,
                ),
            )
            _write_json(
                run_dir / "timing.json",
                {
                    "telemetry_available": False,
                    "total_duration_seconds": 15.0,
                    "total_tokens": 888,
                    "total_context_tokens": 999,
                    "tool_calls": 9,
                    "model": "ignored-model",
                },
            )

            benchmark = aggregate_benchmark.generate_benchmark(root, skill_name="demo")

        self.assertEqual(benchmark["metadata"]["executor_model"], "<model-name>")
        run_result = benchmark["runs"][0]["result"]
        self.assertEqual(run_result["time_seconds"], 0.0)
        self.assertEqual(run_result["tokens"], 0)
        self.assertEqual(run_result["context_tokens"], 0)
        self.assertEqual(run_result["tool_calls"], 2)
        self.assertEqual(run_result["errors"], 1)

    def test_two_arm_legacy_layout_backward_compatibility(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / "runs" / "eval-1"
            _write_json(base / "eval_metadata.json", {"eval_id": 1})
            for run_num, ws_passed, ws_tokens, wo_passed, wo_tokens in (
                (1, 3, 1200, 1, 900),
                (2, 4, 1400, 2, 1100),
            ):
                ws_dir = base / "with_skill" / f"run-{run_num}"
                wo_dir = base / "without_skill" / f"run-{run_num}"
                _write_json(ws_dir / "grading.json", _make_grading(ws_passed, 4, duration=10.0, tool_calls=3))
                _write_json(
                    ws_dir / "timing.json",
                    {
                        "telemetry_available": True,
                        "total_duration_seconds": 10.0,
                        "total_tokens": ws_tokens,
                        "total_context_tokens": ws_tokens * 3,
                        "tool_calls": 3,
                        "model": "model-b",
                    },
                )
                _write_json(wo_dir / "grading.json", _make_grading(wo_passed, 4, duration=6.0, tool_calls=1))
                _write_json(
                    wo_dir / "timing.json",
                    {
                        "telemetry_available": True,
                        "total_duration_seconds": 6.0,
                        "total_tokens": wo_tokens,
                        "total_context_tokens": wo_tokens * 2,
                        "tool_calls": 1,
                        "model": "model-b",
                    },
                )

            benchmark = aggregate_benchmark.generate_benchmark(root, skill_name="legacy-demo")
            markdown = aggregate_benchmark.generate_markdown(benchmark)

        self.assertEqual(benchmark["metadata"]["runs_per_configuration"], 2)
        self.assertEqual(benchmark["metadata"]["executor_model"], "model-b")
        summary = benchmark["run_summary"]
        self.assertEqual(list(summary.keys()), ["with_skill", "without_skill", "delta", "deltas"])
        self.assertEqual(summary["delta"]["pass_rate"], "+0.50")
        self.assertEqual(summary["deltas"], {"with_skill_vs_without_skill": summary["delta"]})
        self.assertIn("| Metric | With Skill | Without Skill | Delta |", markdown)
        self.assertIn("| Context Tokens |", markdown)
        self.assertIn("| Tool Calls |", markdown)

    def test_three_arm_semantic_ordering_pairwise_deltas_and_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            eval_dir = root / "eval-2"
            _write_json(eval_dir / "eval_metadata.json", {"eval_id": 2})

            # Create dirs intentionally out of semantic order to verify ordering
            arms = [
                ("without_skill", 1, 800, 1600, 4.0, 1, "model-z"),
                ("old_skill", 2, 1500, 4500, 8.0, 3, "model-a"),
                ("new_skill", 4, 1200, 3600, 7.0, 2, "model-a"),
            ]
            for arm, passed, tokens, ctx, dur, tc, model in arms:
                run_dir = eval_dir / arm / "run-1"
                _write_json(run_dir / "grading.json", _make_grading(passed, 4, duration=dur, tool_calls=tc))
                _write_json(
                    run_dir / "timing.json",
                    {
                        "telemetry_available": True,
                        "total_duration_seconds": dur,
                        "total_tokens": tokens,
                        "total_context_tokens": ctx,
                        "tool_calls": tc,
                        "model": model,
                    },
                )

            benchmark = aggregate_benchmark.generate_benchmark(root, skill_name="three-arm")
            markdown = aggregate_benchmark.generate_markdown(benchmark)

        summary = benchmark["run_summary"]
        self.assertEqual(
            list(summary.keys()),
            ["new_skill", "old_skill", "without_skill", "delta", "deltas"],
        )
        self.assertEqual(
            list(summary["deltas"].keys()),
            [
                "new_skill_vs_old_skill",
                "new_skill_vs_without_skill",
                "old_skill_vs_without_skill",
            ],
        )
        self.assertEqual(summary["delta"], summary["deltas"]["new_skill_vs_old_skill"])
        self.assertEqual(summary["delta"]["pass_rate"], "+0.50")
        self.assertEqual(summary["deltas"]["new_skill_vs_without_skill"]["pass_rate"], "+0.75")
        self.assertEqual(summary["deltas"]["old_skill_vs_without_skill"]["pass_rate"], "+0.25")
        self.assertEqual(benchmark["metadata"]["executor_model"], "model-a, model-z")
        self.assertEqual(benchmark["metadata"]["runs_per_configuration"], 1)
        self.assertIn(
            "| Metric | New Skill | Old Skill | Without Skill | Δ vs Old Skill | Δ vs Without Skill |",
            markdown,
        )
        self.assertIn("| Context Tokens |", markdown)
        self.assertIn("| Tool Calls |", markdown)

    def test_end_to_end_extract_timing_to_aggregate_benchmark(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            eval_dir = root / "eval-1"
            _write_json(eval_dir / "eval_metadata.json", {"eval_id": 1})

            t_new = root / "new.jsonl"
            t_old = root / "old.jsonl"
            t_missing = root / "missing.jsonl"
            _write_jsonl(
                t_new,
                [
                    {
                        "created_at": "2026-06-01T10:00:00Z",
                        "model": "e2e-model",
                        "input_tokens": 1000,
                        "output_tokens": 250,
                        "cache_read_tokens": 4000,
                        "tool_calls": [{"name": "read"}, {"name": "edit"}],
                    },
                    {
                        "created_at": "2026-06-01T10:00:09Z",
                        "input_tokens": 500,
                        "output_tokens": 150,
                        "cache_read_tokens": 2000,
                        "tool_calls": [{"name": "write"}],
                    },
                ],
            )
            _write_jsonl(
                t_old,
                [
                    {
                        "created_at": "2026-06-01T10:00:00Z",
                        "model": "e2e-model",
                        "input_tokens": 1200,
                        "output_tokens": 300,
                        "cache_read_tokens": 3000,
                        "tool_calls": [{"name": "read"}],
                    },
                    {
                        "created_at": "2026-06-01T10:00:12Z",
                        "input_tokens": 800,
                        "output_tokens": 200,
                        "cache_read_tokens": 1500,
                        "tool_calls": [],
                    },
                ],
            )

            runs_manifest = root / "runs.json"
            _write_json(
                runs_manifest,
                [
                    {
                        "eval_id": 1,
                        "arm": "new_skill",
                        "transcript": str(t_new),
                        "timing_out": str(eval_dir / "new_skill" / "run-1" / "timing.json"),
                    },
                    {
                        "eval_id": 1,
                        "arm": "old_skill",
                        "transcript": str(t_old),
                        "timing_out": str(eval_dir / "old_skill" / "run-1" / "timing.json"),
                    },
                    {
                        "eval_id": 1,
                        "arm": "without_skill",
                        "transcript": str(t_missing),
                        "timing_out": str(eval_dir / "without_skill" / "run-1" / "timing.json"),
                    },
                ],
            )

            # Silence expected warning for missing transcript
            with redirect_stderr(io.StringIO()):
                timing_summary = extract_timing.run_batch(runs_manifest)

            self.assertEqual(timing_summary["total_runs"], 3)
            self.assertEqual(timing_summary["telemetry_runs"], 2)

            _write_json(
                eval_dir / "new_skill" / "run-1" / "grading.json",
                _make_grading(4, 4, duration=9.0, output_chars=300, tool_calls=0),
            )
            _write_json(
                eval_dir / "old_skill" / "run-1" / "grading.json",
                _make_grading(2, 4, duration=12.0, output_chars=600, tool_calls=0),
            )
            _write_json(
                eval_dir / "without_skill" / "run-1" / "grading.json",
                _make_grading(1, 4, duration=5.0, output_chars=900, tool_calls=2),
            )

            benchmark = aggregate_benchmark.generate_benchmark(root, skill_name="e2e-skill")
            markdown = aggregate_benchmark.generate_markdown(benchmark)

        self.assertEqual(benchmark["metadata"]["executor_model"], "e2e-model")
        summary = benchmark["run_summary"]
        self.assertEqual(summary["new_skill"]["tokens"]["mean"], 1900.0)
        self.assertEqual(summary["new_skill"]["context_tokens"]["mean"], 7500.0)
        self.assertEqual(summary["new_skill"]["tool_calls"]["mean"], 3.0)
        self.assertEqual(summary["old_skill"]["tokens"]["mean"], 2500.0)
        self.assertEqual(summary["old_skill"]["context_tokens"]["mean"], 6500.0)
        self.assertEqual(summary["without_skill"]["tokens"]["mean"], 0.0)
        self.assertEqual(summary["without_skill"]["context_tokens"]["mean"], 0.0)
        self.assertEqual(summary["without_skill"]["tool_calls"]["mean"], 2.0)
        self.assertIn("new_skill_vs_without_skill", summary["deltas"])
        self.assertIn("**Model**: e2e-model", markdown)

    def test_cli_main_writes_json_and_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            eval_dir = root / "eval-1"
            _write_json(eval_dir / "eval_metadata.json", {"eval_id": 1})
            for arm, passed, tokens in (("new_skill", 3, 1000), ("old_skill", 2, 1200), ("without_skill", 1, 800)):
                run_dir = eval_dir / arm / "run-1"
                _write_json(run_dir / "grading.json", _make_grading(passed, 4, duration=5.0, tool_calls=1))
                _write_json(
                    run_dir / "timing.json",
                    {
                        "telemetry_available": True,
                        "total_duration_seconds": 5.0,
                        "total_tokens": tokens,
                        "total_context_tokens": tokens * 2,
                        "tool_calls": 1,
                        "model": "cli-model",
                    },
                )

            out_json = root / "out_benchmark.json"
            out_md = root / "out_benchmark.md"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "aggregate_benchmark.py"),
                    str(root),
                    "--skill-name",
                    "cli-demo",
                    "--output",
                    str(out_json),
                ],
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertTrue(out_json.is_file())
            self.assertTrue(out_md.is_file())
            data = json.loads(out_json.read_text(encoding="utf-8"))
            md = out_md.read_text(encoding="utf-8")

        self.assertEqual(data["metadata"]["skill_name"], "cli-demo")
        self.assertEqual(data["metadata"]["executor_model"], "cli-model")
        self.assertEqual(
            list(data["run_summary"]["deltas"].keys()),
            [
                "new_skill_vs_old_skill",
                "new_skill_vs_without_skill",
                "old_skill_vs_without_skill",
            ],
        )
        self.assertIn("new_skill_vs_old_skill", proc.stdout)
        self.assertIn("new_skill_vs_without_skill", proc.stdout)
        self.assertIn("old_skill_vs_without_skill", proc.stdout)
        self.assertIn("# Skill Benchmark: cli-demo", md)


if __name__ == "__main__":
    unittest.main()
