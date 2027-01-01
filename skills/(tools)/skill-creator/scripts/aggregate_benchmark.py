#!/usr/bin/env python3
"""
Aggregate individual run results into benchmark summary statistics.

Reads grading.json files from run directories and produces:
- run_summary with mean, stddev, min, max for each metric
- delta between with_skill and without_skill configurations

Usage:
    python aggregate_benchmark.py <benchmark_dir>

Example:
    python aggregate_benchmark.py benchmarks/2026-01-15T10-30-00/

The script supports two directory layouts:

    Workspace layout (from skill-creator iterations):
    <benchmark_dir>/
    └── eval-N/
        ├── with_skill/
        │   ├── run-1/grading.json
        │   └── run-2/grading.json
        └── without_skill/
            ├── run-1/grading.json
            └── run-2/grading.json

    Legacy layout (with runs/ subdirectory):
    <benchmark_dir>/
    └── runs/
        └── eval-N/
            ├── with_skill/
            │   └── run-1/grading.json
            └── without_skill/
                └── run-1/grading.json
"""

import argparse
import json
import math
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CONFIG_PRIORITY = {
    "new_skill": 0,
    "with_skill": 1,
    "old_skill": 2,
    "without_skill": 3,
}
SUMMARY_META_KEYS = {"delta", "deltas"}


def _to_number(value: Any) -> int | float | None:
    """Return numeric value (excluding bool), or None otherwise."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value
    return None


def order_configs(configs: list[str]) -> list[str]:
    """Order config names by semantic priority, tie-breaking alphabetically."""
    return sorted(configs, key=lambda name: (CONFIG_PRIORITY.get(name, len(CONFIG_PRIORITY)), name))


def _format_label(config: str) -> str:
    """Convert a config key like 'new_skill' to 'New Skill'."""
    return config.replace("_", " ").title()


def _compute_delta(primary: dict, baseline: dict) -> dict[str, str]:
    """Compute formatted metric deltas comparing primary minus baseline."""
    delta_pass_rate = primary.get("pass_rate", {}).get("mean", 0) - baseline.get("pass_rate", {}).get("mean", 0)
    delta_time = primary.get("time_seconds", {}).get("mean", 0) - baseline.get("time_seconds", {}).get("mean", 0)
    delta_tokens = primary.get("tokens", {}).get("mean", 0) - baseline.get("tokens", {}).get("mean", 0)
    delta_context_tokens = (
        primary.get("context_tokens", {}).get("mean", 0)
        - baseline.get("context_tokens", {}).get("mean", 0)
    )
    delta_tool_calls = primary.get("tool_calls", {}).get("mean", 0) - baseline.get("tool_calls", {}).get("mean", 0)

    return {
        "pass_rate": f"{delta_pass_rate:+.2f}",
        "time_seconds": f"{delta_time:+.1f}",
        "tokens": f"{delta_tokens:+.0f}",
        "context_tokens": f"{delta_context_tokens:+.0f}",
        "tool_calls": f"{delta_tool_calls:+.1f}",
    }


def calculate_stats(values: list[float]) -> dict:
    """Calculate mean, stddev, min, max for a list of values."""
    if not values:
        return {"mean": 0.0, "stddev": 0.0, "min": 0.0, "max": 0.0}

    n = len(values)
    mean = sum(values) / n

    if n > 1:
        variance = sum((x - mean) ** 2 for x in values) / (n - 1)
        stddev = math.sqrt(variance)
    else:
        stddev = 0.0

    return {
        "mean": round(mean, 4),
        "stddev": round(stddev, 4),
        "min": round(min(values), 4),
        "max": round(max(values), 4)
    }


def load_run_results(benchmark_dir: Path) -> dict:
    """
    Load all run results from a benchmark directory.

    Returns dict keyed by config name (e.g. "with_skill"/"without_skill",
    or "new_skill"/"old_skill"), each containing a list of run results.
    """
    # Support both layouts: eval dirs directly under benchmark_dir, or under runs/
    runs_dir = benchmark_dir / "runs"
    if runs_dir.exists():
        search_dir = runs_dir
    elif list(benchmark_dir.glob("eval-*")):
        search_dir = benchmark_dir
    else:
        print(f"No eval directories found in {benchmark_dir} or {benchmark_dir / 'runs'}")
        return {}

    results: dict[str, list] = {}

    for eval_idx, eval_dir in enumerate(sorted(search_dir.glob("eval-*"))):
        metadata_path = eval_dir / "eval_metadata.json"
        if metadata_path.exists():
            try:
                with open(metadata_path) as mf:
                    eval_id = json.load(mf).get("eval_id", eval_idx)
            except (json.JSONDecodeError, OSError):
                eval_id = eval_idx
        else:
            try:
                eval_id = int(eval_dir.name.split("-")[1])
            except ValueError:
                eval_id = eval_idx

        # Discover config directories dynamically rather than hardcoding names
        for config_dir in sorted(eval_dir.iterdir()):
            if not config_dir.is_dir():
                continue
            # Skip non-config directories (inputs, outputs, etc.)
            if not list(config_dir.glob("run-*")):
                continue
            config = config_dir.name
            if config not in results:
                results[config] = []

            for run_dir in sorted(config_dir.glob("run-*")):
                run_number = int(run_dir.name.split("-")[1])
                grading_file = run_dir / "grading.json"

                if not grading_file.exists():
                    print(f"Warning: grading.json not found in {run_dir}")
                    continue

                try:
                    with open(grading_file) as f:
                        grading = json.load(f)
                except json.JSONDecodeError as e:
                    print(f"Warning: Invalid JSON in {grading_file}: {e}")
                    continue

                # Extract metrics
                result = {
                    "eval_id": eval_id,
                    "run_number": run_number,
                    "pass_rate": grading.get("summary", {}).get("pass_rate", 0.0),
                    "passed": grading.get("summary", {}).get("passed", 0),
                    "failed": grading.get("summary", {}).get("failed", 0),
                    "total": grading.get("summary", {}).get("total", 0),
                }

                # Extract timing — always inspect sibling timing.json when present
                grading_timing = grading.get("timing")
                if not isinstance(grading_timing, dict):
                    grading_timing = {}
                metrics = grading.get("execution_metrics")
                if not isinstance(metrics, dict):
                    metrics = {}

                timing_data = None
                timing_file = run_dir / "timing.json"
                if timing_file.exists():
                    try:
                        with open(timing_file) as tf:
                            parsed = json.load(tf)
                        if isinstance(parsed, dict):
                            timing_data = parsed
                    except (json.JSONDecodeError, OSError):
                        timing_data = None

                timing_usable = (
                    isinstance(timing_data, dict)
                    and timing_data.get("telemetry_available") is not False
                )
                timing_explicitly_unavailable = (
                    isinstance(timing_data, dict)
                    and timing_data.get("telemetry_available") is False
                )

                grading_time = _to_number(grading_timing.get("total_duration_seconds"))
                timing_time = (
                    _to_number(timing_data.get("total_duration_seconds"))
                    if timing_usable
                    else None
                )
                if grading_time is not None and grading_time > 0:
                    result["time_seconds"] = grading_time
                elif timing_time is not None:
                    result["time_seconds"] = timing_time
                else:
                    result["time_seconds"] = 0.0

                timing_tokens = _to_number(timing_data.get("total_tokens")) if timing_usable else None
                grading_tokens = (
                    _to_number(grading_timing.get("total_tokens"))
                    if not timing_explicitly_unavailable
                    else None
                )
                if timing_tokens is not None:
                    result["tokens"] = timing_tokens
                elif grading_tokens is not None:
                    result["tokens"] = grading_tokens
                else:
                    result["tokens"] = 0

                timing_context_tokens = (
                    _to_number(timing_data.get("total_context_tokens"))
                    if timing_usable
                    else None
                )
                grading_context_tokens = (
                    _to_number(grading_timing.get("total_context_tokens"))
                    if not timing_explicitly_unavailable
                    else None
                )
                if timing_context_tokens is not None:
                    result["context_tokens"] = timing_context_tokens
                elif grading_context_tokens is not None:
                    result["context_tokens"] = grading_context_tokens
                else:
                    result["context_tokens"] = 0

                timing_tool_calls = (
                    _to_number(timing_data.get("tool_calls")) if timing_usable else None
                )
                if timing_tool_calls is not None:
                    result["tool_calls"] = timing_tool_calls
                else:
                    result["tool_calls"] = metrics.get("total_tool_calls", 0)

                raw_model = timing_data.get("model") if timing_usable else None
                result["model"] = (
                    raw_model.strip()
                    if isinstance(raw_model, str) and raw_model.strip()
                    else None
                )
                result["errors"] = metrics.get("errors_encountered", 0)

                # Extract expectations — viewer requires fields: text, passed, evidence
                raw_expectations = grading.get("expectations", [])
                for exp in raw_expectations:
                    if "text" not in exp or "passed" not in exp:
                        print(f"Warning: expectation in {grading_file} missing required fields (text, passed, evidence): {exp}")
                result["expectations"] = raw_expectations

                # Extract notes from user_notes_summary
                notes_summary = grading.get("user_notes_summary", {})
                notes = []
                notes.extend(notes_summary.get("uncertainties", []))
                notes.extend(notes_summary.get("needs_review", []))
                notes.extend(notes_summary.get("workarounds", []))
                result["notes"] = notes

                results[config].append(result)

    return results


def aggregate_results(results: dict) -> dict:
    """
    Aggregate run results into summary statistics.

    Returns run_summary with stats for each configuration, backward-compatible
    delta between the first two ordered configs, and pairwise deltas when two
    or more configs are present.
    """
    run_summary = {}
    configs = order_configs(list(results.keys()))

    for config in configs:
        runs = results.get(config, [])

        if not runs:
            run_summary[config] = {
                "pass_rate": calculate_stats([]),
                "time_seconds": calculate_stats([]),
                "tokens": calculate_stats([]),
                "context_tokens": calculate_stats([]),
                "tool_calls": calculate_stats([]),
            }
            continue

        pass_rates = [r["pass_rate"] for r in runs]
        times = [r["time_seconds"] for r in runs]
        tokens = [r.get("tokens", 0) for r in runs]
        context_tokens = [r.get("context_tokens", 0) for r in runs]
        tool_calls = [r.get("tool_calls", 0) for r in runs]

        run_summary[config] = {
            "pass_rate": calculate_stats(pass_rates),
            "time_seconds": calculate_stats(times),
            "tokens": calculate_stats(tokens),
            "context_tokens": calculate_stats(context_tokens),
            "tool_calls": calculate_stats(tool_calls),
        }

    # Calculate backward-compatible delta between the first two ordered configs
    if len(configs) >= 2:
        primary = run_summary.get(configs[0], {})
        baseline = run_summary.get(configs[1], {})
    else:
        primary = run_summary.get(configs[0], {}) if configs else {}
        baseline = {}

    run_summary["delta"] = _compute_delta(primary, baseline)

    # Emit pairwise deltas only when >= 2 configs exist so single-config
    # viewers do not mistake "deltas" for a second configuration key.
    if len(configs) >= 2:
        deltas = {}
        for i in range(len(configs)):
            for j in range(i + 1, len(configs)):
                pair_key = f"{configs[i]}_vs_{configs[j]}"
                deltas[pair_key] = _compute_delta(
                    run_summary[configs[i]],
                    run_summary[configs[j]],
                )
        run_summary["deltas"] = deltas

    return run_summary


def generate_benchmark(benchmark_dir: Path, skill_name: str = "", skill_path: str = "") -> dict:
    """
    Generate complete benchmark.json from run results.
    """
    results = load_run_results(benchmark_dir)
    run_summary = aggregate_results(results)
    ordered_configs = order_configs(list(results.keys()))

    # Build runs array for benchmark.json
    runs = []
    run_counts: Counter[tuple[str, int]] = Counter()
    models: set[str] = set()
    for config in ordered_configs:
        for result in results[config]:
            run_counts[(config, result["eval_id"])] += 1
            model = result.get("model")
            if isinstance(model, str) and model.strip():
                models.add(model.strip())
            runs.append({
                "eval_id": result["eval_id"],
                "configuration": config,
                "run_number": result["run_number"],
                "result": {
                    "pass_rate": result["pass_rate"],
                    "passed": result["passed"],
                    "failed": result["failed"],
                    "total": result["total"],
                    "time_seconds": result["time_seconds"],
                    "tokens": result.get("tokens", 0),
                    "context_tokens": result.get("context_tokens", 0),
                    "tool_calls": result.get("tool_calls", 0),
                    "errors": result.get("errors", 0)
                },
                "expectations": result["expectations"],
                "notes": result["notes"]
            })

    # Determine eval IDs from results
    eval_ids = sorted(set(
        r["eval_id"]
        for config in ordered_configs
        for r in results[config]
    ))
    runs_per_configuration = max(run_counts.values(), default=0)
    executor_model = ", ".join(sorted(models)) if models else "<model-name>"

    benchmark = {
        "metadata": {
            "skill_name": skill_name or "<skill-name>",
            "skill_path": skill_path or "<path/to/skill>",
            "executor_model": executor_model,
            "analyzer_model": "<model-name>",
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "evals_run": eval_ids,
            "runs_per_configuration": runs_per_configuration
        },
        "runs": runs,
        "run_summary": run_summary,
        "notes": []  # To be filled by analyzer
    }

    return benchmark


def generate_markdown(benchmark: dict) -> str:
    """Generate human-readable benchmark.md from benchmark data."""
    metadata = benchmark["metadata"]
    run_summary = benchmark["run_summary"]

    # Determine config names in semantic order (excluding summary metadata keys)
    configs = order_configs([k for k in run_summary if k not in SUMMARY_META_KEYS])
    deltas = run_summary.get("deltas") if isinstance(run_summary.get("deltas"), dict) else {}
    legacy_delta = run_summary.get("delta") if isinstance(run_summary.get("delta"), dict) else {}

    if len(configs) >= 3:
        primary = configs[0]
        delta_entries = [
            (
                f"Δ vs {_format_label(other)}",
                deltas.get(f"{primary}_vs_{other}")
                or (legacy_delta if idx == 0 else {}),
            )
            for idx, other in enumerate(configs[1:])
        ]
    else:
        delta_entries = [("Delta", legacy_delta)]

    headers = ["Metric", *(_format_label(c) for c in configs), *(label for label, _ in delta_entries)]
    separators = ["--------", *("------------" for _ in configs), *("-------" for _ in delta_entries)]

    lines = [
        f"# Skill Benchmark: {metadata['skill_name']}",
        "",
        f"**Model**: {metadata['executor_model']}",
        f"**Date**: {metadata['timestamp']}",
        f"**Evals**: {', '.join(map(str, metadata['evals_run']))} ({metadata['runs_per_configuration']} runs each per configuration)",
        "",
        "## Summary",
        "",
        f"| {' | '.join(headers)} |",
        f"|{'|'.join(separators)}|",
    ]

    def _row(metric_label: str, value_fn, delta_key: str, delta_suffix: str = "") -> str:
        cells = [metric_label]
        for config in configs:
            stats = run_summary.get(config, {})
            cells.append(value_fn(stats))
        for _, delta_map in delta_entries:
            val = delta_map.get(delta_key, "—")
            cells.append(f"{val}{delta_suffix}" if val != "—" else "—")
        return f"| {' | '.join(cells)} |"

    lines.append(_row(
        "Pass Rate",
        lambda s: f"{s.get('pass_rate', {}).get('mean', 0)*100:.0f}% ± {s.get('pass_rate', {}).get('stddev', 0)*100:.0f}%",
        "pass_rate",
    ))
    lines.append(_row(
        "Time",
        lambda s: f"{s.get('time_seconds', {}).get('mean', 0):.1f}s ± {s.get('time_seconds', {}).get('stddev', 0):.1f}s",
        "time_seconds",
        "s",
    ))
    lines.append(_row(
        "Tokens",
        lambda s: f"{s.get('tokens', {}).get('mean', 0):.0f} ± {s.get('tokens', {}).get('stddev', 0):.0f}",
        "tokens",
    ))
    lines.append(_row(
        "Context Tokens",
        lambda s: f"{s.get('context_tokens', {}).get('mean', 0):.0f} ± {s.get('context_tokens', {}).get('stddev', 0):.0f}",
        "context_tokens",
    ))
    lines.append(_row(
        "Tool Calls",
        lambda s: f"{s.get('tool_calls', {}).get('mean', 0):.1f} ± {s.get('tool_calls', {}).get('stddev', 0):.1f}",
        "tool_calls",
    ))

    # Notes section
    if benchmark.get("notes"):
        lines.extend([
            "",
            "## Notes",
            ""
        ])
        for note in benchmark["notes"]:
            lines.append(f"- {note}")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Aggregate benchmark run results into summary statistics"
    )
    parser.add_argument(
        "benchmark_dir",
        type=Path,
        help="Path to the benchmark directory"
    )
    parser.add_argument(
        "--skill-name",
        default="",
        help="Name of the skill being benchmarked"
    )
    parser.add_argument(
        "--skill-path",
        default="",
        help="Path to the skill being benchmarked"
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        help="Output path for benchmark.json (default: <benchmark_dir>/benchmark.json)"
    )

    args = parser.parse_args()

    if not args.benchmark_dir.exists():
        print(f"Directory not found: {args.benchmark_dir}")
        sys.exit(1)

    # Generate benchmark
    benchmark = generate_benchmark(args.benchmark_dir, args.skill_name, args.skill_path)

    # Determine output paths
    output_json = args.output or (args.benchmark_dir / "benchmark.json")
    output_md = output_json.with_suffix(".md")

    # Write benchmark.json
    with open(output_json, "w") as f:
        json.dump(benchmark, f, indent=2)
    print(f"Generated: {output_json}")

    # Write benchmark.md
    markdown = generate_markdown(benchmark)
    with open(output_md, "w") as f:
        f.write(markdown)
    print(f"Generated: {output_md}")

    # Print summary
    run_summary = benchmark["run_summary"]
    configs = order_configs([k for k in run_summary if k not in SUMMARY_META_KEYS])
    deltas = run_summary.get("deltas")

    print(f"\nSummary:")
    for config in configs:
        pr = run_summary[config]["pass_rate"]["mean"]
        print(f"  {_format_label(config)}: {pr*100:.1f}% pass rate")
    if isinstance(deltas, dict) and deltas:
        for pair_key, pair_delta in deltas.items():
            print(f"  Delta ({pair_key}): {pair_delta.get('pass_rate', '—')}")
    else:
        delta = run_summary.get("delta", {})
        print(f"  Delta:         {delta.get('pass_rate', '—')}")


if __name__ == "__main__":
    main()
