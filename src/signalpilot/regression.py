"""Real data regression check helpers for SignalPilot."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from statistics import mean
from typing import Any

from .config import load_json, write_json
from .diversity import build_source_diversity_diagnosis
from .pipeline import run_pipeline


def run_regression_check(
    project_root: Path,
    mode: str = "live",
    ai_mode: str | None = "mock",
    preset_id: str | None = None,
    runs: int = 1,
    max_api_items: int | None = None,
) -> dict[str, Path]:
    if runs <= 1:
        pipeline_outputs = run_pipeline(project_root, mode=mode, ai_mode=ai_mode, preset_id=preset_id, max_api_items=max_api_items)
        trend_report = load_json(pipeline_outputs["trend_report"])
        check = build_regression_check(trend_report)
        return write_regression_check(project_root, check)
    return run_regression_batch(project_root, mode=mode, ai_mode=ai_mode, preset_id=preset_id, runs=runs, max_api_items=max_api_items)


def run_regression_batch(
    project_root: Path,
    mode: str = "live",
    ai_mode: str | None = "mock",
    preset_id: str | None = None,
    runs: int = 3,
    max_api_items: int | None = None,
) -> dict[str, Path]:
    capped_runs = max(1, min(int(runs), 5))
    checks: list[dict[str, Any]] = []
    last_outputs: dict[str, Path] = {}

    for _ in range(capped_runs):
        pipeline_outputs = run_pipeline(project_root, mode=mode, ai_mode=ai_mode, preset_id=preset_id, max_api_items=max_api_items)
        trend_report = load_json(pipeline_outputs["trend_report"])
        check = build_regression_check(trend_report)
        checks.append(check)
        last_outputs = write_regression_check(project_root, check)

    batch = build_regression_batch(checks)
    batch_outputs = write_regression_batch(project_root, batch)
    return {
        **last_outputs,
        "batch_json": batch_outputs["json"],
        "batch_web": batch_outputs["web"],
        "batch_markdown": batch_outputs["markdown"],
    }


def run_acceptance_batch(
    project_root: Path,
    mode: str = "live",
    ai_mode: str | None = "api",
    preset_id: str | None = None,
    runs: int = 3,
    max_api_items: int | None = None,
) -> dict[str, Path]:
    if max_api_items is not None:
        raise ValueError("--acceptance-runs is for formal full live/API acceptance and cannot be used with --max-api-items.")
    capped_runs = max(1, min(int(runs), 5))
    records: list[dict[str, Any]] = []

    for _ in range(capped_runs):
        pipeline_outputs = run_pipeline(project_root, mode=mode, ai_mode=ai_mode, preset_id=preset_id, max_api_items=None)
        trend_report = load_json(pipeline_outputs["trend_report"])
        check = build_regression_check(trend_report)
        diversity = trend_report.get("source_diversity_diagnosis")
        if not isinstance(diversity, dict) or not diversity:
            diversity = build_source_diversity_diagnosis(trend_report)
        records.append(build_acceptance_run_record(trend_report, check, diversity))

    batch = build_acceptance_batch(records)
    return write_acceptance_batch(project_root, batch)


def build_acceptance_run_record(
    trend_report: dict[str, Any],
    check: dict[str, Any],
    diversity: dict[str, Any],
) -> dict[str, Any]:
    archive_info = trend_report.get("archive_info", {})
    return {
        "run_id": archive_info.get("run_id") or _run_id_from_report_id(str(trend_report.get("report_id", ""))),
        "report_id": trend_report.get("report_id", ""),
        "generated_at": trend_report.get("generated_at", ""),
        "acceptance_success": bool(check.get("acceptance_success", False)),
        "acceptance_failures": check.get("acceptance_failures", []),
        "actual_mode": check.get("actual_mode", ""),
        "actual_ai_mode": check.get("actual_ai_mode", ""),
        "input_items": check.get("input_items", 0),
        "processed_signals": check.get("processed_signals", 0),
        "source_counts": check.get("source_counts", {}),
        "processed_source_type_distribution": diversity.get("processed_source_type_distribution", {}),
        "processed_source_name_distribution": diversity.get("processed_source_name_distribution", {}),
        "top_source_type_counts": diversity.get("top_source_type_distribution", {}),
        "top_source_name_counts": diversity.get("top_source_name_distribution", {}),
        "dominant_source_name": diversity.get("dominant_source_name", ""),
        "dominant_source_type": diversity.get("dominant_source_type", ""),
        "top_source_concentration": diversity.get("top_source_concentration", 0),
        "api_success_rate": check.get("api_success_rate", 0),
        "api_total_elapsed_seconds": check.get("api_total_elapsed_seconds", 0),
        "warnings_count": check.get("warnings_count", 0),
        "hn_processed_count": _source_count(diversity.get("processed_source_type_distribution", {}), "hacker_news"),
        "hn_top_count": _source_count(diversity.get("top_source_type_distribution", {}), "hacker_news"),
        "devto_processed_count": _source_count(diversity.get("processed_source_type_distribution", {}), "devto"),
        "devto_top_count": _source_count(diversity.get("top_source_type_distribution", {}), "devto"),
        "run_type": check.get("run_type", ""),
        "debug_partial_run": check.get("debug_partial_run", False),
    }


def build_acceptance_batch(records: list[dict[str, Any]]) -> dict[str, Any]:
    total_runs = len(records)
    success_count = sum(1 for record in records if record.get("acceptance_success"))
    concentration_runs = [
        record
        for record in records
        if float(record.get("top_source_concentration", 0) or 0) >= 0.8
    ]
    hn_processed_no_top_runs = [
        record
        for record in records
        if int(record.get("hn_processed_count", 0) or 0) > 0 and int(record.get("hn_top_count", 0) or 0) == 0
    ]
    devto_zero_runs = [
        record
        for record in records
        if int(record.get("devto_processed_count", 0) or 0) == 0
    ]
    warnings = build_acceptance_batch_warnings(records, concentration_runs, hn_processed_no_top_runs, devto_zero_runs)
    stable_concentration = len(concentration_runs) >= 2
    should_adjust_source_weighting = False
    if stable_concentration and len(hn_processed_no_top_runs) >= 2:
        recommendation = (
            "Continue source-stratified manual evaluation before changing source_weighting. "
            "If HN/Dev.to samples prove strong across multiple accepted runs, consider a small source diversity weight."
        )
    elif stable_concentration:
        recommendation = (
            "Source concentration is persistent, but current evidence is not enough to adjust source_weighting. "
            "Run source-stratified reviews before changing ranking."
        )
    else:
        recommendation = "No stable source concentration pattern yet; keep observing before changing source_weighting."

    return {
        "total_runs": total_runs,
        "success_count": success_count,
        "failure_count": total_runs - success_count,
        "acceptance_batch_success": bool(records) and success_count == total_runs,
        "stable_source_concentration": stable_concentration,
        "concentration_run_count": len(concentration_runs),
        "dominant_sources": [record.get("dominant_source_name", "") for record in records],
        "top_source_concentrations": [record.get("top_source_concentration", 0) for record in records],
        "hn_processed_no_top_run_count": len(hn_processed_no_top_runs),
        "devto_zero_processed_run_count": len(devto_zero_runs),
        "hn_entered_top_any_run": any(int(record.get("hn_top_count", 0) or 0) > 0 for record in records),
        "devto_had_processed_any_run": any(int(record.get("devto_processed_count", 0) or 0) > 0 for record in records),
        "should_adjust_source_weighting": should_adjust_source_weighting,
        "recommendation": recommendation,
        "warnings": warnings,
        "runs": records,
    }


def build_acceptance_batch_warnings(
    records: list[dict[str, Any]],
    concentration_runs: list[dict[str, Any]],
    hn_processed_no_top_runs: list[dict[str, Any]],
    devto_zero_runs: list[dict[str, Any]],
) -> list[str]:
    warnings: list[str] = []
    if any(record.get("debug_partial_run") for record in records):
        warnings.append("This batch contains debug partial runs; it must not be treated as formal acceptance.")
    if any(not record.get("acceptance_success") for record in records):
        warnings.append("Some runs failed formal acceptance; inspect acceptance_failures before judging content quality.")
    if len(concentration_runs) >= 2:
        warnings.append("Top signals show stable source concentration across at least two runs.")
    if len(hn_processed_no_top_runs) >= 2:
        warnings.append("Hacker News had processed signals in multiple runs but did not enter top signals.")
    if records and len(devto_zero_runs) == len(records):
        warnings.append("Dev.to had zero processed signals in every run; the preset may filter Dev.to strongly or current Dev.to quality is low.")
    if not warnings:
        warnings.append("No stable source concentration warning yet; continue observing.")
    return warnings


def build_regression_check(trend_report: dict[str, Any]) -> dict[str, Any]:
    run_summary = trend_report.get("run_summary", {})
    ai_summary = run_summary.get("ai", {})
    signals = trend_report.get("top_signals", [])
    evidence_distribution = Counter(_evidence_status(signal) for signal in signals)
    priority_counts = Counter(str(signal.get("priority", "")).lower() for signal in signals)
    low_confidence_count = sum(1 for signal in signals if str(signal.get("confidence", "")).lower() == "low")
    signals_without_keywords = sum(1 for signal in signals if not signal.get("matched_keywords"))
    api_fallback_mock_count = int(ai_summary.get("api_fallback_count", 0) or 0)
    api_items_requested = int(ai_summary.get("api_items_requested", 0) or 0)
    api_call_success_count = int(ai_summary.get("api_call_success_count", ai_summary.get("api_items_analyzed", 0)) or 0)
    debug_partial_run = bool(
        ai_summary.get("debug_partial_run", False)
        or ai_summary.get("api_validation_mode") == "debug_partial"
        or run_summary.get("debug_partial_run", False)
    )
    processed = int(run_summary.get("processed_signal_count", trend_report.get("processed_signal_count", 0)) or 0)
    high_priority = int(run_summary.get("high_priority_signal_count", 0) or priority_counts.get("high", 0) or 0)
    high_priority_ratio = round(high_priority / processed, 3) if processed else 0.0

    check = {
        "report_id": trend_report.get("report_id", ""),
        "generated_at": trend_report.get("generated_at", ""),
        "input_items": int(run_summary.get("input_item_count", trend_report.get("raw_item_count", 0)) or 0),
        "processed_signals": processed,
        "visible_signal_count": len(signals),
        "high_priority_signals": high_priority,
        "medium_priority_count": int(priority_counts.get("medium", 0) or 0),
        "low_priority_count": int(priority_counts.get("low", 0) or 0),
        "high_priority_ratio": high_priority_ratio,
        "fallback_used": bool(run_summary.get("fallback_used", False)),
        "data_fallback_used": bool(run_summary.get("data_fallback_used", run_summary.get("fallback_used", False))),
        "ai_fallback_used": bool(run_summary.get("ai_fallback_used", api_fallback_mock_count > 0)),
        "fallback_reason": run_summary.get("fallback_reason") or run_summary.get("data_fallback_reason", ""),
        "actual_mode": run_summary.get("actual_mode", trend_report.get("metadata", {}).get("mode", "")),
        "requested_mode": run_summary.get("requested_mode", ""),
        "actual_ai_mode": ai_summary.get("actual_ai_mode", trend_report.get("metadata", {}).get("ai_mode", "")),
        "requested_ai_mode": ai_summary.get("requested_ai_mode", ""),
        "provider": ai_summary.get("provider", "mock"),
        "model": ai_summary.get("model", "mock-signalpilot-v1"),
        "endpoint_url": ai_summary.get("endpoint_url", run_summary.get("ai_endpoint_url", "")),
        "signal_analysis_mode": ai_summary.get("signal_analysis_mode", ""),
        "max_api_items": ai_summary.get("max_api_items", run_summary.get("max_api_items")),
        "api_items_requested": api_items_requested,
        "api_items_analyzed": int(ai_summary.get("api_items_analyzed", 0) or 0),
        "api_items_skipped": int(ai_summary.get("api_items_skipped", 0) or 0),
        "api_call_success_count": api_call_success_count,
        "api_fallback_count": api_fallback_mock_count,
        "api_validation_mode": ai_summary.get("api_validation_mode", run_summary.get("api_validation_mode", "full")),
        "debug_partial_run": debug_partial_run,
        "api_total_elapsed_seconds": float(ai_summary.get("api_total_elapsed_seconds", run_summary.get("api_total_elapsed_seconds", 0.0)) or 0.0),
        "api_avg_elapsed_ms": int(ai_summary.get("api_avg_elapsed_ms", run_summary.get("api_avg_elapsed_ms", 0)) or 0),
        "api_timeout_count": int(ai_summary.get("api_timeout_count", run_summary.get("api_timeout_count", 0)) or 0),
        "api_retry_count": int(ai_summary.get("api_retry_count", run_summary.get("api_retry_count", 0)) or 0),
        "api_success_count": int(ai_summary.get("api_success_count", api_call_success_count) or 0),
        "analysis_concurrency": int(ai_summary.get("analysis_concurrency", run_summary.get("analysis_concurrency", 1)) or 1),
        "throttle_sec": float(ai_summary.get("throttle_sec", run_summary.get("throttle_sec", 0.0)) or 0.0),
        "request_timeout_seconds": int(ai_summary.get("request_timeout_seconds", run_summary.get("request_timeout_seconds", 0)) or 0),
        "api_success_rate": round(api_call_success_count / api_items_requested, 3) if api_items_requested else 0.0,
        "preset_id": run_summary.get("preset_id", "default"),
        "preset_name": run_summary.get("preset_name", "默认筛选策略"),
        "low_confidence_count": low_confidence_count,
        "api_fallback_mock_count": api_fallback_mock_count,
        "signals_without_matched_keywords": signals_without_keywords,
        "average_relevance_score": _average(signal.get("relevance_score") for signal in signals),
        "average_source_credibility": _average(signal.get("source_credibility") for signal in signals),
        "evidence_status_distribution": dict(evidence_distribution),
        "warnings_count": int(run_summary.get("warnings_count", 0) or 0),
        "failed_sources": run_summary.get("failed_sources", []),
        "successful_sources": run_summary.get("successful_sources", []),
        "source_counts": run_summary.get("source_counts", {}),
        "quality_judgements": [],
    }
    acceptance = evaluate_acceptance(check, trend_report.get("warnings", []))
    check.update(acceptance)
    check["quality_judgements"] = build_quality_judgements(check)
    return check


def evaluate_acceptance(check: dict[str, Any], warnings: list[str] | None = None) -> dict[str, Any]:
    warnings = warnings or []
    failures: list[str] = []
    actual_mode = str(check.get("actual_mode", ""))
    actual_ai_mode = str(check.get("actual_ai_mode", ""))
    successful_sources = check.get("successful_sources", [])

    if check.get("debug_partial_run"):
        failures.append("debug partial run: --max-api-items/debug_max_api_items was used")
    if actual_mode not in {"rss", "live"}:
        failures.append(f"actual_mode is {actual_mode or '-'}, expected rss or live")
    if check.get("data_fallback_used"):
        failures.append("data_fallback_used=true")
    if not successful_sources:
        failures.append("no successful real source")
    if actual_ai_mode != "api":
        failures.append(f"actual_ai_mode is {actual_ai_mode or '-'}, expected api")
    if check.get("ai_fallback_used"):
        failures.append("ai_fallback_used=true")
    if int(check.get("api_fallback_count", 0) or 0) != 0:
        failures.append("api_fallback_count is not 0")
    network_or_api_warnings = [
        warning
        for warning in warnings
        if any(token in str(warning).lower() for token in ["fallback", "timeout", "timed out", "api", "network", "failed"])
    ]
    if network_or_api_warnings:
        failures.append("warnings contain network/API/fallback failures")

    fallback_validation = bool(
        check.get("data_fallback_used")
        or check.get("ai_fallback_used")
        or actual_mode == "mock_fallback"
        or actual_ai_mode == "api_with_mock_fallback"
    )
    if check.get("debug_partial_run"):
        run_type = "debug_partial_run"
    elif fallback_validation:
        run_type = "fallback_validation_run"
    else:
        run_type = "full_acceptance_run"

    return {
        "run_type": run_type,
        "acceptance_success": not failures,
        "acceptance_failures": failures,
    }


def build_quality_judgements(check: dict[str, Any]) -> list[str]:
    judgements: list[str] = []
    visible = int(check.get("visible_signal_count", 0) or 0)
    no_keyword = int(check.get("signals_without_matched_keywords", 0) or 0)
    low_confidence = int(check.get("low_confidence_count", 0) or 0)
    api_fallback = int(check.get("api_fallback_mock_count", 0) or 0)
    average_relevance = float(check.get("average_relevance_score", 0) or 0)
    high_priority_ratio = float(check.get("high_priority_ratio", 0) or 0)

    if check.get("debug_partial_run"):
        judgements.append("Debug partial run: --max-api-items/debug_max_api_items limited real API analysis; this is not formal acceptance.")
    if check.get("run_type") == "fallback_validation_run":
        judgements.append("Fallback validation only: resilience was exercised, but real live/API success was not proven.")
    if check.get("acceptance_success"):
        judgements.append("Formal acceptance passed: real data and API AI succeeded without data or AI fallback.")
    elif check.get("run_type") == "full_acceptance_run":
        failures = "; ".join(str(item) for item in check.get("acceptance_failures", []))
        judgements.append(f"Formal acceptance failed: {failures or 'unclassified failure'}.")
    if check.get("fallback_used"):
        judgements.append("Data fallback occurred; use this run to validate resilience, not real AI quality.")
    if check.get("fallback_used") and high_priority_ratio > 0.6:
        judgements.append("High-priority ratio is too high for fallback mode; tighten fallback scoring or preset rules.")
    elif not check.get("fallback_used") and high_priority_ratio > 0.7:
        judgements.append("High-priority ratio is high; scoring thresholds may be too aggressive.")
    if visible and no_keyword > max(2, int(visible * 0.5)):
        judgements.append("Many visible signals have no matched keywords; the preset may be too broad.")
    if visible and average_relevance < 1.2:
        judgements.append("Average relevance is low; adjust include_keywords, enabled_categories, or source weighting.")
    if visible and low_confidence > max(2, int(visible * 0.5)):
        judgements.append("Many signals are low confidence; prioritize manual review before acting on them.")
    if api_fallback > 0:
        judgements.append("Some signals fell back from API to mock; check API key, quota, network, timeout, or response format.")
    if check.get("api_validation_mode") == "debug_partial":
        judgements.append("Debug partial run is useful for API probing and cost control, but not full acceptance.")
    if int(check.get("api_timeout_count", 0) or 0) > 0:
        judgements.append("API timeouts occurred; tune request_timeout_seconds, concurrency, retries, or provider endpoint.")
    if not judgements:
        judgements.append("Regression metrics look stable; no obvious anomaly was detected.")
    return judgements

def build_regression_batch(checks: list[dict[str, Any]]) -> dict[str, Any]:
    runs = [
        {
            "run_id": _run_id_from_generated_at(check.get("generated_at", "")) or _run_id_from_report_id(check.get("report_id", "")),
            "report_id": check.get("report_id", ""),
            "generated_at": check.get("generated_at", ""),
            "actual_mode": check.get("actual_mode", ""),
            "fallback_used": check.get("fallback_used", False),
            "run_type": check.get("run_type", ""),
            "acceptance_success": check.get("acceptance_success", False),
            "processed_signals": check.get("processed_signals", 0),
            "high_priority_ratio": check.get("high_priority_ratio", 0),
            "api_validation_mode": check.get("api_validation_mode", "full"),
            "api_success_rate": check.get("api_success_rate", 0),
            "api_total_elapsed_seconds": check.get("api_total_elapsed_seconds", 0),
            "api_avg_elapsed_ms": check.get("api_avg_elapsed_ms", 0),
            "api_timeout_count": check.get("api_timeout_count", 0),
            "api_retry_count": check.get("api_retry_count", 0),
            "average_relevance_score": check.get("average_relevance_score", 0),
            "average_source_credibility": check.get("average_source_credibility", 0),
            "warnings_count": check.get("warnings_count", 0),
        }
        for check in checks
    ]
    fallback_count = sum(1 for check in checks if check.get("fallback_used"))
    acceptance_success_count = sum(1 for check in checks if check.get("acceptance_success"))
    avg_high_ratio = _average(check.get("high_priority_ratio", 0) for check in checks)
    conclusion = "批量回归整体稳定。"
    if checks and fallback_count == len(checks):
        conclusion = "多次回归均进入 fallback，当前主要验证降级链路稳定性。"
    if avg_high_ratio > 0.6:
        conclusion += " 高优先级占比仍偏高，建议继续收紧 fallback 评分。"
    return {
        "runs_requested": len(checks),
        "runs": runs,
        "fallback_count": fallback_count,
        "acceptance_success_count": acceptance_success_count,
        "average_high_priority_ratio": avg_high_ratio,
        "average_api_elapsed_seconds": _average(check.get("api_total_elapsed_seconds", 0) for check in checks),
        "total_api_timeout_count": sum(int(check.get("api_timeout_count", 0) or 0) for check in checks),
        "total_api_retry_count": sum(int(check.get("api_retry_count", 0) or 0) for check in checks),
        "average_relevance_score": _average(check.get("average_relevance_score", 0) for check in checks),
        "average_source_credibility": _average(check.get("average_source_credibility", 0) for check in checks),
        "conclusion": conclusion,
    }


def write_regression_check(project_root: Path, check: dict[str, Any]) -> dict[str, Path]:
    json_path = project_root / "data" / "generated" / "regression_check.json"
    web_path = project_root / "web" / "regression_check.json"
    markdown_path = project_root / "reports" / "regression_check.md"
    write_json(json_path, check)
    write_json(web_path, check)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(render_regression_markdown(check), encoding="utf-8")
    return {"json": json_path, "web": web_path, "markdown": markdown_path}


def write_regression_batch(project_root: Path, batch: dict[str, Any]) -> dict[str, Path]:
    json_path = project_root / "data" / "generated" / "regression_batch.json"
    web_path = project_root / "web" / "regression_batch.json"
    markdown_path = project_root / "reports" / "regression_batch.md"
    write_json(json_path, batch)
    write_json(web_path, batch)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(render_regression_batch_markdown(batch), encoding="utf-8")
    return {"json": json_path, "web": web_path, "markdown": markdown_path}


def write_acceptance_batch(project_root: Path, batch: dict[str, Any]) -> dict[str, Path]:
    json_path = project_root / "data" / "generated" / "acceptance_batch.json"
    web_path = project_root / "web" / "acceptance_batch.json"
    markdown_path = project_root / "reports" / "acceptance_batch.md"
    write_json(json_path, batch)
    write_json(web_path, batch)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(render_acceptance_batch_markdown(batch), encoding="utf-8")
    return {"json": json_path, "web": web_path, "markdown": markdown_path}


def render_regression_markdown(check: dict[str, Any]) -> str:
    lines = [
        "# SignalPilot Real Data Regression Check",
        "",
        f"- Report ID: `{check.get('report_id') or '-'}`",
        f"- Generated at: {check.get('generated_at') or '-'}",
        f"- Requested/actual data mode: `{check.get('requested_mode') or '-'}` / `{check.get('actual_mode') or '-'}`",
        f"- Requested/actual AI mode: `{check.get('requested_ai_mode') or '-'}` / `{check.get('actual_ai_mode') or '-'}`",
        f"- Signal analysis mode: `{check.get('signal_analysis_mode') or '-'}`",
        f"- Run type: `{check.get('run_type') or '-'}`",
        f"- Acceptance success: `{check.get('acceptance_success', False)}`",
        f"- Acceptance failures: {_format_list(check.get('acceptance_failures', []))}",
        f"- Provider / Model: `{check.get('provider')}` / `{check.get('model')}`",
        f"- Endpoint URL: `{check.get('endpoint_url') or '-'}`",
        f"- Preset: {check.get('preset_name')} (`{check.get('preset_id')}`)",
        "",
        "## Core Metrics",
        "",
        f"- Input items: {check.get('input_items', 0)}",
        f"- Processed signals: {check.get('processed_signals', 0)}",
        f"- Visible signals: {check.get('visible_signal_count', 0)}",
        f"- High priority signals: {check.get('high_priority_signals', 0)}",
        f"- Medium priority signals: {check.get('medium_priority_count', 0)}",
        f"- Low priority signals: {check.get('low_priority_count', 0)}",
        f"- High priority ratio: {check.get('high_priority_ratio', 0)}",
        f"- Data fallback: {check.get('data_fallback_used')}",
        f"- AI fallback: {check.get('ai_fallback_used')}",
        f"- Fallback reason: {check.get('fallback_reason') or '-'}",
        f"- API fallback mock count: {check.get('api_fallback_mock_count', 0)}",
        f"- Low confidence count: {check.get('low_confidence_count', 0)}",
        f"- Signals without matched keywords: {check.get('signals_without_matched_keywords', 0)}",
        f"- Average relevance score: {check.get('average_relevance_score', 0)}",
        f"- Average source credibility: {check.get('average_source_credibility', 0)}",
        "",
        "## API Analysis Scope",
        "",
        f"- API validation mode: `{check.get('api_validation_mode', 'full')}`",
        f"- Debug partial run: {check.get('debug_partial_run', False)}",
        f"- max_api_items: {check.get('max_api_items') or '-'}",
        f"- API items requested: {check.get('api_items_requested', 0)}",
        f"- API items analyzed: {check.get('api_call_success_count', 0)}",
        f"- API items skipped: {check.get('api_items_skipped', 0)}",
        f"- API fallback count: {check.get('api_fallback_count', check.get('api_fallback_mock_count', 0))}",
        f"- API success rate: {check.get('api_success_rate', 0)}",
        f"- API total elapsed seconds: {check.get('api_total_elapsed_seconds', 0)}",
        f"- API average elapsed ms: {check.get('api_avg_elapsed_ms', 0)}",
        f"- API timeout count: {check.get('api_timeout_count', 0)}",
        f"- API retry count: {check.get('api_retry_count', 0)}",
        f"- Analysis concurrency: {check.get('analysis_concurrency', '-')}",
        f"- Throttle seconds: {check.get('throttle_sec', '-')}",
        f"- Request timeout seconds: {check.get('request_timeout_seconds', '-')}",
    ]
    if check.get("debug_partial_run"):
        lines.extend(
            [
                "",
                "> This is a debug partial API run. It is useful for API probing and cost control, but it is not formal acceptance.",
            ]
        )

    lines.extend(["", "## Evidence Status Distribution", ""])
    evidence = check.get("evidence_status_distribution", {})
    if evidence:
        for status, count in evidence.items():
            lines.append(f"- {status}: {count}")
    else:
        lines.append("- No signals.")

    lines.extend(
        [
            "",
            "## Source Status",
            "",
            f"- Successful sources: {_format_list(check.get('successful_sources', []))}",
            f"- Failed sources: {_format_list(check.get('failed_sources', []))}",
            f"- Source counts: {_format_counts(check.get('source_counts', {}))}",
            "",
            "## Regression Judgements",
            "",
        ]
    )
    for item in check.get("quality_judgements", []):
        lines.append(f"- {item}")
    lines.extend(
        [
            "",
            "## Manual Review Focus",
            "",
            "- Review low-confidence, keyword-missing, and fallback mock signals before treating them as product conclusions.",
            "- Compare original titles, Chinese interpretations, and follow-up actions for over-inference.",
            "- If API AI is used, check whether API fallback mock signals were incorrectly prioritized.",
            "",
        ]
    )
    return "\n".join(lines)


def render_regression_batch_markdown(batch: dict[str, Any]) -> str:
    lines = [
        "# SignalPilot Regression Batch",
        "",
        f"- Runs: {batch.get('runs_requested', 0)}",
        f"- Fallback count: {batch.get('fallback_count', 0)}",
        f"- Acceptance success count: {batch.get('acceptance_success_count', 0)}",
        f"- Average high priority ratio: {batch.get('average_high_priority_ratio', 0)}",
        f"- Average API elapsed seconds: {batch.get('average_api_elapsed_seconds', 0)}",
        f"- Total API timeout count: {batch.get('total_api_timeout_count', 0)}",
        f"- Total API retry count: {batch.get('total_api_retry_count', 0)}",
        f"- Average relevance score: {batch.get('average_relevance_score', 0)}",
        f"- Average source credibility: {batch.get('average_source_credibility', 0)}",
        f"- Conclusion: {batch.get('conclusion', '')}",
        "",
        "## Runs",
        "",
    ]
    for run in batch.get("runs", []):
        lines.append(
            f"- {run.get('run_id') or run.get('report_id')}: "
            f"mode={run.get('actual_mode')}, "
            f"type={run.get('run_type')}, "
            f"acceptance={run.get('acceptance_success')}, "
            f"fallback={run.get('fallback_used')}, "
            f"signals={run.get('processed_signals')}, "
            f"high_ratio={run.get('high_priority_ratio')}, "
            f"api_mode={run.get('api_validation_mode', 'full')}, "
            f"api_success_rate={run.get('api_success_rate', 0)}, "
            f"api_elapsed={run.get('api_total_elapsed_seconds', 0)}s, "
            f"api_timeout={run.get('api_timeout_count', 0)}, "
            f"api_retry={run.get('api_retry_count', 0)}, "
            f"relevance={run.get('average_relevance_score')}, "
            f"credibility={run.get('average_source_credibility')}, "
            f"warnings={run.get('warnings_count')}"
        )
    lines.append("")
    return "\n".join(lines)


def render_acceptance_batch_markdown(batch: dict[str, Any]) -> str:
    lines = [
        "# SignalPilot Formal Acceptance Batch",
        "",
        f"- Total runs: {batch.get('total_runs', 0)}",
        f"- Successful runs: {batch.get('success_count', 0)}",
        f"- Failed runs: {batch.get('failure_count', 0)}",
        f"- Acceptance batch success: `{batch.get('acceptance_batch_success', False)}`",
        f"- Stable source concentration: `{batch.get('stable_source_concentration', False)}`",
        f"- Concentration run count: {batch.get('concentration_run_count', 0)}",
        f"- HN processed but no top runs: {batch.get('hn_processed_no_top_run_count', 0)}",
        f"- Dev.to zero processed runs: {batch.get('devto_zero_processed_run_count', 0)}",
        f"- HN entered top signals in any run: `{batch.get('hn_entered_top_any_run', False)}`",
        f"- Dev.to had processed signals in any run: `{batch.get('devto_had_processed_any_run', False)}`",
        f"- Should adjust source_weighting now: `{batch.get('should_adjust_source_weighting', False)}`",
        f"- Recommendation: {batch.get('recommendation', '')}",
        "",
        "## Warnings and Evidence",
        "",
    ]
    for warning in batch.get("warnings", []):
        lines.append(f"- {warning}")

    lines.extend(
        [
            "",
            "## Runs",
            "",
            "| Run | Acceptance | Mode | AI | Processed | Dominant source | Top concentration | HN processed/top | Dev.to processed/top | API success | API elapsed | Warnings |",
            "| --- | --- | --- | --- | ---: | --- | ---: | --- | --- | ---: | ---: | ---: |",
        ]
    )
    for run in batch.get("runs", []):
        lines.append(
            "| "
            f"`{run.get('run_id') or '-'}` | "
            f"{run.get('acceptance_success')} | "
            f"{run.get('actual_mode') or '-'} | "
            f"{run.get('actual_ai_mode') or '-'} | "
            f"{run.get('processed_signals', 0)} | "
            f"{run.get('dominant_source_name') or '-'} | "
            f"{run.get('top_source_concentration', 0)} | "
            f"{run.get('hn_processed_count', 0)}/{run.get('hn_top_count', 0)} | "
            f"{run.get('devto_processed_count', 0)}/{run.get('devto_top_count', 0)} | "
            f"{run.get('api_success_rate', 0)} | "
            f"{run.get('api_total_elapsed_seconds', 0)} | "
            f"{run.get('warnings_count', 0)} |"
        )

    lines.extend(
        [
            "",
            "## Manual Evaluation Reminder",
            "",
            "- If source concentration persists, the next step is source-stratified manual evaluation, not automatic ranking changes.",
            "- Recent source-stratified results can be compared against this batch, but this file does not fabricate human scores.",
            "- Do not treat fallback or debug partial runs as formal acceptance evidence.",
            "",
        ]
    )
    return "\n".join(lines)


def _average(values: Any) -> float:
    numbers: list[float] = []
    for value in values:
        try:
            numbers.append(float(value))
        except (TypeError, ValueError):
            continue
    return round(mean(numbers), 3) if numbers else 0.0


def _evidence_status(signal: dict[str, Any]) -> str:
    status = str(signal.get("evidence_status", "")).strip()
    if status:
        return status
    if signal.get("fallback_reason") or signal.get("processor_mode") == "api_fallback_mock":
        return "api_fallback_mock_review_required"
    if str(signal.get("confidence", "")).lower() == "low":
        return "low_confidence_review_required"
    if not signal.get("matched_keywords"):
        return "no_keyword_match_review_required"
    return "topic_matched_follow_up_ready"


def _format_list(values: Any) -> str:
    if isinstance(values, list) and values:
        return ", ".join(str(value) for value in values)
    return "-"


def _format_counts(values: Any) -> str:
    if isinstance(values, dict) and values:
        return ", ".join(f"{key}: {value}" for key, value in values.items())
    return "-"


def _source_count(values: Any, source_type: str) -> int:
    if isinstance(values, dict):
        try:
            return int(values.get(source_type, 0) or 0)
        except (TypeError, ValueError):
            return 0
    return 0


def _run_id_from_report_id(report_id: str) -> str:
    return report_id.removeprefix("report_")


def _run_id_from_generated_at(generated_at: str) -> str:
    compact = (
        str(generated_at)
        .replace("-", "")
        .replace(":", "")
        .replace("T", "_")
        .replace("+0000", "")
        .replace("+00:00", "")
        .replace(".", "_")
    )
    return compact[:24]
