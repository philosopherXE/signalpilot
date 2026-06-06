"""Command entry point for the local SignalPilot pipeline."""

from __future__ import annotations

import sys
import argparse
from pathlib import Path

if __package__ in {None, ""}:
    project_root_for_import = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(project_root_for_import))
    from src.signalpilot.history import (
        compare_history,
        format_comparison_for_terminal,
        generate_history_comparison,
    )
    from src.signalpilot.evaluation import summarize_evaluation
    from src.signalpilot.filter_diagnostics import run_filter_diagnostics
    from src.signalpilot.pipeline import load_history, run_pipeline
    from src.signalpilot.presets import PresetError, compare_filter_presets
    from src.signalpilot.regression import run_acceptance_batch, run_regression_check
else:
    from .evaluation import summarize_evaluation
    from .filter_diagnostics import run_filter_diagnostics
    from .history import compare_history, format_comparison_for_terminal, generate_history_comparison
    from .pipeline import load_history, run_pipeline
    from .presets import PresetError, compare_filter_presets
    from .regression import run_acceptance_batch, run_regression_check


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the SignalPilot local pipeline.")
    parser.add_argument(
        "--mode",
        choices=["mock", "rss", "live"],
        default="mock",
        help="mock reads local seed data; rss fetches configured RSS sources; live fetches all enabled live sources.",
    )
    parser.add_argument(
        "--ai-mode",
        choices=["mock", "api"],
        default=None,
        help="Override config ai.mode. mock uses local rules; api calls configured OpenAI, Gemini, or DeepSeek with fallback if enabled.",
    )
    parser.add_argument(
        "--list-history",
        action="store_true",
        help="List the latest 5 archived runs without generating a new report.",
    )
    parser.add_argument(
        "--compare-history",
        action="store_true",
        help="Compare recent archived runs and generate reports/history_comparison.md.",
    )
    parser.add_argument(
        "--history-limit",
        type=int,
        default=5,
        help="Number of recent historical runs to inspect for --compare-history.",
    )
    parser.add_argument(
        "--preset",
        default=None,
        help="Filtering preset id, for example broad_watch, ai_coding_tools, product_ops, or community_exploration.",
    )
    parser.add_argument(
        "--compare-presets",
        action="store_true",
        help="Compare filtering presets on local mock data and generate preset comparison reports.",
    )
    parser.add_argument(
        "--summarize-evaluation",
        action="store_true",
        help="Summarize a filled manual evaluation CSV and generate evaluation summary reports.",
    )
    parser.add_argument(
        "--regression-check",
        action="store_true",
        help="Run a pipeline pass and generate real-data regression check reports.",
    )
    parser.add_argument(
        "--diagnose-filtering",
        action="store_true",
        help="Run source fetching, normalization, dedup, and filtering diagnostics without calling AI.",
    )
    parser.add_argument(
        "--regression-runs",
        type=int,
        default=1,
        help="Run regression check repeatedly and generate a batch summary. Capped at 5 runs.",
    )
    parser.add_argument(
        "--acceptance-runs",
        type=int,
        default=0,
        help="Run repeated formal live/API acceptance checks and generate acceptance_batch reports. Does not allow --max-api-items.",
    )
    parser.add_argument(
        "--max-api-items",
        type=int,
        default=None,
        help="Limit real API analysis to the first N filtered items. Other items stay in the report with local-rule analysis.",
    )
    parser.add_argument(
        "--evaluation-file",
        default=None,
        help="CSV file for --summarize-evaluation. Defaults to data/evaluation/latest_evaluation_template.csv.",
    )
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[2]
    if args.list_history:
        print_history(project_root)
        return
    if args.compare_history:
        comparison = compare_history(project_root, limit=args.history_limit)
        outputs = generate_history_comparison(project_root, limit=args.history_limit)
        print(format_comparison_for_terminal(comparison))
        print(f"History comparison report: {outputs['markdown_report']}")
        print(f"Web comparison data: {outputs['web_comparison']}")
        return
    if args.compare_presets:
        comparison = compare_filter_presets(project_root)
        print(format_preset_comparison_for_terminal(comparison))
        print(f"Preset comparison report: {project_root / 'reports' / 'preset_comparison.md'}")
        print(f"Preset comparison data: {project_root / 'data' / 'generated' / 'preset_comparison.json'}")
        return
    if args.summarize_evaluation:
        evaluation_file = Path(args.evaluation_file) if args.evaluation_file else None
        outputs = summarize_evaluation(project_root, evaluation_file=evaluation_file)
        print(f"Evaluation summary report: {outputs['markdown']}")
        print(f"Evaluation summary data: {outputs['json']}")
        print(f"Web evaluation data: {outputs['web']}")
        return
    if args.regression_check:
        try:
            outputs = run_regression_check(
                project_root,
                mode=args.mode,
                ai_mode=args.ai_mode,
                preset_id=args.preset,
                runs=args.regression_runs,
                max_api_items=args.max_api_items,
            )
        except PresetError as error:
            raise SystemExit(f"Preset error: {error}") from error
        print(f"Regression check report: {outputs['markdown']}")
        print(f"Regression check data: {outputs['json']}")
        print(f"Web regression data: {outputs['web']}")
        if "batch_markdown" in outputs:
            print(f"Regression batch report: {outputs['batch_markdown']}")
            print(f"Regression batch data: {outputs['batch_json']}")
            print(f"Web regression batch data: {outputs['batch_web']}")
        return
    if args.diagnose_filtering:
        try:
            outputs = run_filter_diagnostics(
                project_root,
                mode=args.mode,
                preset_id=args.preset,
            )
        except PresetError as error:
            raise SystemExit(f"Preset error: {error}") from error
        print(f"Filtering diagnostics report: {outputs['markdown']}")
        print(f"Filtering diagnostics data: {outputs['json']}")
        print(f"Web filtering diagnostics data: {outputs['web']}")
        return
    if args.acceptance_runs:
        try:
            outputs = run_acceptance_batch(
                project_root,
                mode=args.mode,
                ai_mode=args.ai_mode or "api",
                preset_id=args.preset,
                runs=args.acceptance_runs,
                max_api_items=args.max_api_items,
            )
        except PresetError as error:
            raise SystemExit(f"Preset error: {error}") from error
        except ValueError as error:
            raise SystemExit(f"Acceptance batch error: {error}") from error
        print(f"Acceptance batch report: {outputs['markdown']}")
        print(f"Acceptance batch data: {outputs['json']}")
        print(f"Web acceptance batch data: {outputs['web']}")
        return

    try:
        outputs = run_pipeline(
            project_root,
            mode=args.mode,
            ai_mode=args.ai_mode,
            preset_id=args.preset,
            max_api_items=args.max_api_items,
        )
    except PresetError as error:
        raise SystemExit(f"Preset error: {error}") from error
    print(f"SignalPilot pipeline completed in {args.mode} mode.")
    print(f"Generated report: {outputs['markdown_report']}")
    print(f"Archived report: {outputs['markdown_archive']}")
    print(f"Evaluation template: {outputs['evaluation_csv']}")


def print_history(project_root: Path) -> None:
    history = load_history(project_root, limit=5)
    if not history:
        print("No archived SignalPilot runs yet.")
        return

    print("Recent SignalPilot runs:")
    for item in history:
        print(
            " - "
            f"{item.get('run_id')} | "
            f"mode={item.get('mode')} | "
            f"signals={item.get('processed_signals')} | "
            f"high={item.get('high_priority_signals')} | "
            f"fallback={item.get('fallback_used')} | "
            f"{item.get('markdown_archive_path')}"
        )


def format_preset_comparison_for_terminal(comparison: dict) -> str:
    lines = ["SignalPilot preset comparison:"]
    for result in comparison.get("results", []):
        filtering = result.get("filtering", {})
        lines.append(
            " - "
            f"{result.get('preset_id')} | "
            f"kept={filtering.get('items_after_filter')} | "
            f"filtered={filtering.get('filtered_out')} | "
            f"high={result.get('high_priority_signal_count')} | "
            f"top={'; '.join(result.get('top_signal_titles', [])[:1]) or '-'}"
        )
    lines.append(comparison.get("summary", ""))
    return "\n".join(lines)


if __name__ == "__main__":
    main()
