#!/usr/bin/env python3
"""Unit tests for scripts/extract_timing.py (stdlib unittest)."""

from __future__ import annotations

import io
import json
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


def _write_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")


class ExtractTimingTests(unittest.TestCase):
    def test_multiturn_top_level_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            transcript = Path(tmp) / "run.jsonl"
            _write_jsonl(
                transcript,
                [
                    {
                        "type": "PLANNER_RESPONSE",
                        "model": "test-model-a",
                        "created_at": "2026-06-01T10:00:00Z",
                        "input_tokens": 1000,
                        "output_tokens": 200,
                        "cache_read_tokens": 3000,
                        "tool_calls": [{"name": "read_file"}, {"name": "search"}],
                    },
                    {
                        "type": "GENERIC",
                        "created_at": "2026-06-01T10:00:05Z",
                        "content": "tool result payload",
                    },
                    {
                        "type": "PLANNER_RESPONSE",
                        "model": "test-model-a",
                        "created_at": "2026-06-01T10:00:12.500Z",
                        "input_tokens": 500,
                        "output_tokens": 350,
                        "cache_read_tokens": 4500,
                        "tool_calls": [{"name": "write_file"}],
                    },
                ],
            )
            result = extract_timing.extract_from_transcript(transcript)

        self.assertTrue(result["telemetry_available"])
        self.assertEqual(result["source"], "transcript")
        self.assertEqual(result["input_tokens"], 1500)
        self.assertEqual(result["output_tokens"], 550)
        self.assertEqual(result["cache_read_tokens"], 7500)
        self.assertEqual(result["total_tokens"], 2050)
        self.assertEqual(result["total_context_tokens"], 9000)
        self.assertEqual(result["duration_ms"], 12500)
        self.assertEqual(result["total_duration_seconds"], 12.5)
        self.assertEqual(result["tool_calls"], 3)
        self.assertEqual(result["turns"], 2)
        self.assertEqual(result["model"], "test-model-a")

    def test_nested_usage_dict_and_timestamp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            transcript = Path(tmp) / "nested.jsonl"
            _write_jsonl(
                transcript,
                [
                    {
                        "role": "assistant",
                        "model": "nested-model",
                        "timestamp": "2026-06-01T12:00:00+00:00",
                        "usage": {
                            "input_tokens": 800,
                            "output_tokens": 120,
                            "cache_read_tokens": 2200,
                        },
                        "tool_calls": [{"name": "read"}],
                    },
                    {
                        "role": "assistant",
                        "timestamp": "2026-06-01T12:00:04+00:00",
                        "usage": {
                            "input_tokens": 400,
                            "output_tokens": 80,
                            "cache_read_input_tokens": 1800,
                        },
                    },
                ],
            )
            result = extract_timing.extract_from_transcript(transcript)

        self.assertTrue(result["telemetry_available"])
        self.assertEqual(result["input_tokens"], 1200)
        self.assertEqual(result["output_tokens"], 200)
        self.assertEqual(result["cache_read_tokens"], 4000)
        self.assertEqual(result["total_tokens"], 1400)
        self.assertEqual(result["total_context_tokens"], 5200)
        self.assertEqual(result["duration_ms"], 4000)
        self.assertEqual(result["total_duration_seconds"], 4.0)
        self.assertEqual(result["tool_calls"], 1)
        self.assertEqual(result["turns"], 2)
        self.assertEqual(result["model"], "nested-model")

    def test_missing_transcript_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "does-not-exist.jsonl"
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code = extract_timing.main(["--transcript", str(missing), "--out", str(Path(tmp) / "timing.json")])
            self.assertEqual(code, 0)
            self.assertIn("not found", stderr.getvalue())
            data = json.loads((Path(tmp) / "timing.json").read_text(encoding="utf-8"))

        self.assertFalse(data["telemetry_available"])
        self.assertEqual(data["source"], "unavailable")
        self.assertEqual(data["total_tokens"], 0)
        self.assertEqual(data["total_context_tokens"], 0)
        self.assertEqual(data["duration_ms"], 0)
        self.assertEqual(data["total_duration_seconds"], 0.0)

    def test_transcript_without_token_fields_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            transcript = Path(tmp) / "no_tokens.jsonl"
            _write_jsonl(
                transcript,
                [
                    {"role": "user", "timestamp": "2026-06-01T10:00:00Z", "content": "hello"},
                    {"role": "assistant", "timestamp": "2026-06-01T10:00:03Z", "content": "hi"},
                ],
            )
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                data = extract_timing.extract_from_transcript(transcript)
            self.assertIn("no token telemetry", stderr.getvalue())

        self.assertFalse(data["telemetry_available"])
        self.assertEqual(data["source"], "unavailable")
        self.assertEqual(data["total_tokens"], 0)
        self.assertEqual(data["total_context_tokens"], 0)
        self.assertEqual(data["total_duration_seconds"], 0.0)

    def test_malformed_lines_are_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            transcript = Path(tmp) / "mixed.jsonl"
            transcript.write_text(
                "{bad json\n"
                + json.dumps({"input_tokens": 100, "output_tokens": 50, "created_at": "2026-06-01T10:00:00Z"})
                + "\n"
                + json.dumps({"input_tokens": 200, "output_tokens": 75, "created_at": "2026-06-01T10:00:02Z"})
                + "\n",
                encoding="utf-8",
            )
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                data = extract_timing.extract_from_transcript(transcript)
            self.assertIn("malformed JSON", stderr.getvalue())

        self.assertTrue(data["telemetry_available"])
        self.assertEqual(data["total_tokens"], 425)
        self.assertEqual(data["total_duration_seconds"], 2.0)

    def test_batch_runs_and_aggregate_benchmark_compatibility(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            t1 = root / "t1.jsonl"
            t2 = root / "t2.jsonl"
            t3 = root / "missing.jsonl"

            _write_jsonl(
                t1,
                [
                    {
                        "created_at": "2026-06-01T10:00:00Z",
                        "input_tokens": 1000,
                        "output_tokens": 300,
                        "cache_read_tokens": 2000,
                        "tool_calls": [{"name": "read"}],
                    },
                    {
                        "created_at": "2026-06-01T10:00:10Z",
                        "input_tokens": 500,
                        "output_tokens": 200,
                        "cache_read_tokens": 1000,
                        "tool_calls": [{"name": "write"}],
                    },
                ],
            )
            _write_jsonl(
                t2,
                [
                    {
                        "created_at": "2026-06-01T10:00:00Z",
                        "input_tokens": 600,
                        "output_tokens": 150,
                        "cache_read_tokens": 400,
                        "tool_calls": [],
                    },
                    {
                        "created_at": "2026-06-01T10:00:06Z",
                        "input_tokens": 400,
                        "output_tokens": 150,
                        "cache_read_tokens": 600,
                        "tool_calls": [{"name": "bash"}],
                    },
                ],
            )

            out_new = root / "eval-1" / "new_skill" / "run-1" / "timing.json"
            out_base = root / "eval-1" / "without_skill" / "run-1" / "timing.json"
            out_missing = root / "eval-2" / "new_skill" / "run-1" / "timing.json"
            runs_manifest = root / "runs.json"
            summary_path = root / "timing_summary.json"

            runs_manifest.write_text(
                json.dumps(
                    [
                        {"eval_id": 1, "arm": "new_skill", "transcript": str(t1), "timing_out": str(out_new)},
                        {"eval_id": 1, "arm": "without_skill", "transcript": str(t2), "timing_out": str(out_base)},
                        {"eval_id": 2, "arm": "new_skill", "transcript": str(t3), "timing_out": str(out_missing)},
                    ]
                ),
                encoding="utf-8",
            )

            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code = extract_timing.main(["--runs", str(runs_manifest), "--out-summary", str(summary_path)])
            self.assertEqual(code, 0)

            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            self.assertEqual(summary["total_runs"], 3)
            self.assertEqual(summary["telemetry_runs"], 2)
            self.assertEqual(summary["missing"], ["eval-2/new_skill"])

            new_arm = summary["by_arm"]["new_skill"]
            self.assertEqual(new_arm["n"], 2)
            self.assertEqual(new_arm["telemetry_runs"], 1)
            self.assertEqual(new_arm["missing"], ["eval-2/new_skill"])
            self.assertEqual(new_arm["mean_total_tokens"], 2000.0)
            self.assertEqual(new_arm["mean_total_context_tokens"], 4500.0)
            self.assertEqual(new_arm["mean_total_duration_seconds"], 10.0)
            self.assertEqual(new_arm["mean_tool_calls"], 2.0)

            # Verify aggregate_benchmark.py reads the emitted timing.json fields directly
            for grading_parent, passed in ((out_new.parent, 4), (out_base.parent, 2)):
                (grading_parent / "grading.json").write_text(
                    json.dumps(
                        {
                            "expectations": [],
                            "summary": {"passed": passed, "failed": 4 - passed, "total": 4, "pass_rate": passed / 4},
                            "execution_metrics": {"total_tool_calls": 1, "errors_encountered": 0},
                        }
                    ),
                    encoding="utf-8",
                )
            (root / "eval-1" / "eval_metadata.json").write_text(json.dumps({"eval_id": 1}), encoding="utf-8")

            loaded = aggregate_benchmark.load_run_results(root)
            self.assertEqual(loaded["new_skill"][0]["tokens"], 2000)
            self.assertEqual(loaded["new_skill"][0]["time_seconds"], 10.0)
            self.assertEqual(loaded["without_skill"][0]["tokens"], 1300)
            self.assertEqual(loaded["without_skill"][0]["time_seconds"], 6.0)


if __name__ == "__main__":
    unittest.main()
