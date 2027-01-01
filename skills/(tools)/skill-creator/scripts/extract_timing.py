#!/usr/bin/env python3
"""Extract token, context, duration, and tool-call telemetry from agent JSONL transcripts.

Supports two modes (Python standard library only, host-neutral):
  Single run:
    python3 scripts/extract_timing.py --transcript <path.jsonl> [--out <timing.json>]

  Batch benchmark:
    python3 scripts/extract_timing.py --runs <runs.json> [--out-summary <timing_summary.json>]

Where runs.json is a JSON array of objects:
  [
    {
      "eval_id": 1,
      "arm": "new_skill",
      "transcript": "path/to/transcript.jsonl",
      "timing_out": "optional/path/to/timing.json"
    }
  ]

Emits timing JSON compatible with scripts/aggregate_benchmark.py
(`total_tokens` and `total_duration_seconds`). Never invents metrics: when a
transcript file is missing or contains no token fields, emits
`telemetry_available: false` and `source: "unavailable"`, and warns on stderr.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from statistics import mean
from typing import Any


def parse_timestamp(value: Any) -> datetime | None:
    """Parse an ISO-8601 timestamp string, returning None if invalid."""
    if not isinstance(value, str) or not value.strip():
        return None
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        return None


def _to_int(value: Any) -> int | None:
    """Convert numeric values (excluding bool) to int, else return None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    return None


def _unavailable_result() -> dict[str, Any]:
    return {
        "telemetry_available": False,
        "input_tokens": 0,
        "output_tokens": 0,
        "cache_read_tokens": 0,
        "total_tokens": 0,
        "total_context_tokens": 0,
        "duration_ms": 0,
        "total_duration_seconds": 0.0,
        "tool_calls": 0,
        "turns": 0,
        "model": None,
        "source": "unavailable",
    }


def _extract_token_fields(record: dict[str, Any]) -> tuple[int | None, int | None, int | None, bool]:
    """Read input/output/cache_read token counts from top-level or nested usage dict."""
    usage = record.get("usage")
    usage_dict = usage if isinstance(usage, dict) else {}

    def pick(*candidates: Any) -> int | None:
        for val in candidates:
            parsed = _to_int(val)
            if parsed is not None:
                return parsed
        return None

    inp = pick(record.get("input_tokens"), usage_dict.get("input_tokens"))
    out = pick(record.get("output_tokens"), usage_dict.get("output_tokens"))
    cache = pick(
        record.get("cache_read_tokens"),
        record.get("cache_read_input_tokens"),
        usage_dict.get("cache_read_tokens"),
        usage_dict.get("cache_read_input_tokens"),
    )
    found = any(v is not None for v in (inp, out, cache))
    return inp, out, cache, found


def extract_from_transcript(transcript_path: Path) -> dict[str, Any]:
    """Extract aggregated telemetry from a single JSONL transcript file."""
    if not transcript_path.is_file():
        print(
            f"Warning: transcript not found: {transcript_path}",
            file=sys.stderr,
        )
        return _unavailable_result()

    input_tokens = 0
    output_tokens = 0
    cache_read_tokens = 0
    tool_calls = 0
    turns = 0
    model: str | None = None
    timestamps: list[datetime] = []
    saw_token_field = False

    try:
        raw_text = transcript_path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        print(
            f"Warning: failed to read transcript {transcript_path}: {exc}",
            file=sys.stderr,
        )
        return _unavailable_result()

    for line_no, raw_line in enumerate(raw_text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            print(
                f"Warning: skipping malformed JSON at {transcript_path}:{line_no}",
                file=sys.stderr,
            )
            continue
        if not isinstance(record, dict):
            continue

        ts = parse_timestamp(record.get("created_at") or record.get("timestamp"))
        if ts is not None:
            timestamps.append(ts)

        inp, out, cache, has_tokens = _extract_token_fields(record)
        if has_tokens:
            saw_token_field = True
            input_tokens += inp or 0
            output_tokens += out or 0
            cache_read_tokens += cache or 0

        rec_tool_calls = record.get("tool_calls")
        tc_count = len(rec_tool_calls) if isinstance(rec_tool_calls, list) else 0
        tool_calls += tc_count

        is_turn = (
            has_tokens
            or tc_count > 0
            or record.get("role") == "assistant"
            or str(record.get("type", "")).upper() == "PLANNER_RESPONSE"
        )
        if is_turn:
            turns += 1

        if model is None and isinstance(record.get("model"), str) and record["model"].strip():
            model = record["model"].strip()

    if not saw_token_field:
        print(
            f"Warning: no token telemetry fields found in transcript: {transcript_path}",
            file=sys.stderr,
        )
        return _unavailable_result()

    if len(timestamps) >= 2:
        elapsed_seconds = max(0.0, (max(timestamps) - min(timestamps)).total_seconds())
        duration_ms = int(round(elapsed_seconds * 1000))
        total_duration_seconds = round(elapsed_seconds, 2)
    else:
        duration_ms = 0
        total_duration_seconds = 0.0

    return {
        "telemetry_available": True,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cache_read_tokens": cache_read_tokens,
        "total_tokens": input_tokens + output_tokens,
        "total_context_tokens": input_tokens + cache_read_tokens,
        "duration_ms": duration_ms,
        "total_duration_seconds": total_duration_seconds,
        "tool_calls": tool_calls,
        "turns": turns,
        "model": model,
        "source": "transcript",
    }


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _aggregate_arm(entries: list[dict[str, Any]]) -> dict[str, Any]:
    available = [e for e in entries if e["telemetry_available"]]
    missing = [e["label"] for e in entries if not e["telemetry_available"]]
    if not available:
        return {
            "n": len(entries),
            "telemetry_runs": 0,
            "missing": missing,
            "mean_total_tokens": 0.0,
            "mean_input_tokens": 0.0,
            "mean_output_tokens": 0.0,
            "mean_cache_read_tokens": 0.0,
            "mean_total_context_tokens": 0.0,
            "mean_total_duration_seconds": 0.0,
            "mean_tool_calls": 0.0,
        }
    return {
        "n": len(entries),
        "telemetry_runs": len(available),
        "missing": missing,
        "mean_total_tokens": round(mean(e["total_tokens"] for e in available), 1),
        "mean_input_tokens": round(mean(e["input_tokens"] for e in available), 1),
        "mean_output_tokens": round(mean(e["output_tokens"] for e in available), 1),
        "mean_cache_read_tokens": round(mean(e["cache_read_tokens"] for e in available), 1),
        "mean_total_context_tokens": round(mean(e["total_context_tokens"] for e in available), 1),
        "mean_total_duration_seconds": round(mean(e["total_duration_seconds"] for e in available), 2),
        "mean_tool_calls": round(mean(e["tool_calls"] for e in available), 2),
    }


def run_batch(runs_path: Path) -> dict[str, Any]:
    """Process a runs.json manifest, write per-run timing files, and aggregate by arm."""
    raw = json.loads(runs_path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("runs.json must contain a JSON array of run objects")

    by_arm: dict[str, list[dict[str, Any]]] = {}
    per_run: list[dict[str, Any]] = []
    all_missing: list[str] = []

    for idx, item in enumerate(raw):
        if not isinstance(item, dict):
            raise ValueError(f"runs.json entry {idx} must be an object")
        eval_id = item.get("eval_id", idx)
        arm = str(item.get("arm", "unknown"))
        transcript_str = item.get("transcript", "")
        label = f"eval-{eval_id}/{arm}"

        metrics = extract_from_transcript(Path(transcript_str)) if transcript_str else _unavailable_result()
        if not transcript_str:
            print(f"Warning: missing transcript path for {label}", file=sys.stderr)

        timing_out = item.get("timing_out")
        if timing_out:
            _write_json(Path(timing_out), metrics)

        if not metrics["telemetry_available"]:
            all_missing.append(label)

        entry = {"eval_id": eval_id, "arm": arm, "label": label, **metrics}
        per_run.append({k: v for k, v in entry.items() if k != "label"})
        by_arm.setdefault(arm, []).append(entry)

    return {
        "total_runs": len(raw),
        "telemetry_runs": len(raw) - len(all_missing),
        "missing": all_missing,
        "by_arm": {arm: _aggregate_arm(entries) for arm, entries in by_arm.items()},
        "runs": per_run,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Extract token/duration/tool-call telemetry from agent JSONL transcripts."
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--transcript",
        type=Path,
        help="Path to a single subagent JSONL transcript file.",
    )
    mode.add_argument(
        "--runs",
        type=Path,
        help="Path to a runs.json array with eval_id, arm, transcript, and optional timing_out.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        help="Output path for single-run timing.json (defaults to stdout).",
    )
    parser.add_argument(
        "--out-summary",
        type=Path,
        help="Output path for batch timing_summary.json (defaults to stdout).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.transcript is not None:
        result = extract_from_transcript(args.transcript)
        if args.out is not None:
            _write_json(args.out, result)
        else:
            print(json.dumps(result, indent=2))
        return 0

    try:
        summary = run_batch(args.runs)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.out_summary is not None:
        _write_json(args.out_summary, summary)
    else:
        print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
