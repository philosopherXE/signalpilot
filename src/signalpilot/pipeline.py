"""Local pipeline for SignalPilot."""

from __future__ import annotations

import hashlib
import re
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any

from .ai_client import AIClientError, process_item_with_api
from .config import (
    get_ai_config,
    get_devto_config,
    get_hacker_news_config,
    get_mock_model,
    get_monitoring_topic,
    get_rss_sources,
    load_config,
    load_json,
    write_json,
)
from .devto_fetcher import fetch_devto
from .diversity import build_source_diversity_diagnosis, write_source_diversity_diagnosis
from .evaluation import generate_evaluation_template
from .filtering import apply_filters, build_source_governance
from .hn_fetcher import fetch_hacker_news
from .mock_ai import process_item
from .models import NormalizedItem, RawItem, TrendReport
from .presets import apply_filter_preset, get_filter_preset
from .report import render_markdown_report
from .rss_fetcher import fetch_rss_sources

API_FALLBACK_SCORE_CAP = 27


def run_mock_pipeline(
    project_root: Path,
    ai_mode: str | None = None,
    preset_id: str | None = None,
    max_api_items: int | None = None,
) -> dict[str, Path]:
    config = load_config(project_root)
    config = apply_filter_preset(config, get_filter_preset(project_root, preset_id) if preset_id else None)
    raw_path = project_root / "data" / "mock" / "raw_items.json"
    raw_items = [RawItem.from_dict(item) for item in load_json(raw_path)]
    return run_pipeline_from_raw_items(
        project_root,
        config,
        raw_items,
        mode="mock",
        requested_mode="mock",
        warnings=[],
        fallback_used=False,
        ai_mode=ai_mode,
        max_api_items=max_api_items,
    )


def run_pipeline(
    project_root: Path,
    mode: str = "mock",
    ai_mode: str | None = None,
    preset_id: str | None = None,
    max_api_items: int | None = None,
) -> dict[str, Path]:
    config = load_config(project_root)
    config = apply_filter_preset(config, get_filter_preset(project_root, preset_id) if preset_id else None)
    if mode in {"rss", "live"}:
        fetch_summary = fetch_live_sources(config, include_only_rss=mode == "rss")
        fetch_summary["time_window"] = apply_time_window_to_raw_items(
            fetch_summary,
            config.get("filtering", {}),
        )
        raw_items = fetch_summary["items"]
        warnings = list(fetch_summary["warnings"])
        fallback_used = False
        actual_mode = mode
        if not raw_items:
            mode_label = "RSS" if mode == "rss" else "live"
            fallback_warning = f"{mode_label} mode produced no items. Falling back to mock data."
            print(f"Warning: {fallback_warning}")
            warnings.insert(0, fallback_warning)
            raw_items = [RawItem.from_dict(item) for item in load_json(project_root / "data" / "mock" / "raw_items.json")]
            actual_mode = "mock_fallback"
            fallback_used = True
        for warning in warnings:
            print(f"Warning: {warning}")
        return run_pipeline_from_raw_items(
            project_root,
            config,
            raw_items,
            mode=actual_mode,
            requested_mode=mode,
            warnings=warnings,
            fallback_used=fallback_used,
            ai_mode=ai_mode,
            source_run_summary=fetch_summary,
            max_api_items=max_api_items,
        )

    if mode != "mock":
        raise ValueError(f"Unsupported mode: {mode}. Expected 'mock', 'rss', or 'live'.")

    raw_path = project_root / "data" / "mock" / "raw_items.json"
    raw_items = [RawItem.from_dict(item) for item in load_json(raw_path)]
    return run_pipeline_from_raw_items(
        project_root,
        config,
        raw_items,
        mode="mock",
        requested_mode="mock",
        warnings=[],
        fallback_used=False,
        ai_mode=ai_mode,
        max_api_items=max_api_items,
    )


def run_pipeline_from_raw_items(
    project_root: Path,
    config: dict[str, Any],
    raw_items: list[RawItem],
    mode: str,
    requested_mode: str | None = None,
    warnings: list[str] | None = None,
    fallback_used: bool = False,
    ai_mode: str | None = None,
    source_run_summary: dict[str, Any] | None = None,
    max_api_items: int | None = None,
) -> dict[str, Path]:

    warnings = warnings or []
    raw_items_before_dedup = len(raw_items)
    normalized_items = [normalize_raw_item(item, index) for index, item in enumerate(raw_items, start=1)]
    normalized_items, dedup_summary = deduplicate_normalized_items(normalized_items, warnings)
    raw_items_after_dedup = len(normalized_items)
    filtering_result = apply_filters(normalized_items, config.get("filtering", {}))
    filtering_result.filter_stats["preset"] = config.get("active_preset", {})
    filtered_items = filtering_result.kept_items
    source_governance = build_source_governance(normalized_items, filtered_items, source_run_summary)
    ai_config = get_ai_config(config, override_mode=ai_mode)
    processed_signals, ai_run_summary = process_items_with_selected_ai(
        filtered_items,
        config,
        ai_config,
        warnings,
        data_mode=mode,
        max_api_items=max_api_items,
    )
    trend_report = build_trend_report(
        monitoring_topic=get_monitoring_topic(config),
        raw_items=raw_items,
        processed_signals=processed_signals,
        mode=mode,
        requested_mode=requested_mode or mode,
        warnings=warnings,
        fallback_used=fallback_used,
        ai_run_summary=ai_run_summary,
        dedup_summary={
            **dedup_summary,
            "raw_items_before_dedup": raw_items_before_dedup,
            "raw_items_after_dedup": raw_items_after_dedup,
            "duplicate_items_removed": raw_items_before_dedup - raw_items_after_dedup,
        },
        source_run_summary=source_run_summary,
        filtering_summary=filtering_result.filter_stats,
        source_governance=source_governance,
    )

    generated_dir = project_root / "data" / "generated"
    normalized_path = generated_dir / "normalized_items.json"
    processed_path = generated_dir / "processed_signals.json"
    trend_path = generated_dir / "trend_report.json"
    report_path = project_root / "reports" / "generated_report.md"
    web_data_path = project_root / "web" / "trend_report.json"

    write_json(normalized_path, [item.to_dict() for item in normalized_items])
    write_json(processed_path, [signal.to_dict() for signal in processed_signals])
    trend_report_data = trend_report.to_dict()
    trend_report_data["processed_signal_summaries"] = [_evaluation_signal_summary(signal) for signal in processed_signals]
    trend_report_data["community_supplement"] = trend_report.metadata.get("community_supplement", [])
    diversity_diagnosis = build_source_diversity_diagnosis(trend_report_data)
    trend_report_data["source_diversity_diagnosis"] = diversity_diagnosis
    trend_report.metadata["source_diversity_diagnosis"] = diversity_diagnosis
    markdown_report = render_markdown_report(trend_report, processed_signals, diversity_diagnosis)
    archive_info = archive_report(project_root, trend_report_data, markdown_report)
    trend_report_data["archive_info"] = archive_info
    write_json(trend_path, trend_report_data)
    write_json(web_data_path, trend_report_data)
    diversity_paths = write_source_diversity_diagnosis(project_root, diversity_diagnosis)
    evaluation_paths = generate_evaluation_template(project_root, trend_report_data)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(render_markdown_report(trend_report, processed_signals, diversity_diagnosis), encoding="utf-8")

    return {
        "normalized": normalized_path,
        "processed": processed_path,
        "trend_report": trend_path,
        "web_trend_report": web_data_path,
        "markdown_report": report_path,
        "json_archive": project_root / archive_info["json_archive_path"],
        "markdown_archive": project_root / archive_info["markdown_archive_path"],
        "history_index": project_root / "data" / "history" / "index.json",
        "evaluation_csv": evaluation_paths["csv"],
        "evaluation_json": evaluation_paths["json"],
        "source_stratified_evaluation_csv": evaluation_paths["source_stratified_csv"],
        "source_stratified_evaluation_json": evaluation_paths["source_stratified_json"],
        "source_diversity_json": diversity_paths["json"],
        "source_diversity_web": diversity_paths["web"],
        "source_diversity_markdown": diversity_paths["markdown"],
    }


def archive_report(project_root: Path, trend_report_data: dict[str, Any], markdown_report: str) -> dict[str, str]:
    run_id = _run_id(trend_report_data.get("generated_at"))
    json_archive_rel = Path("data") / "history" / f"trend_report_{run_id}.json"
    markdown_archive_rel = Path("reports") / "history" / f"report_{run_id}.md"
    json_archive_path = project_root / json_archive_rel
    markdown_archive_path = project_root / markdown_archive_rel

    archive_info = {
        "run_id": run_id,
        "generated_at": trend_report_data.get("generated_at", ""),
        "json_archive_path": _posix(json_archive_rel),
        "markdown_archive_path": _posix(markdown_archive_rel),
    }
    archived_report_data = dict(trend_report_data)
    archived_report_data["archive_info"] = archive_info

    write_json(json_archive_path, archived_report_data)
    markdown_archive_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_archive_path.write_text(markdown_report, encoding="utf-8")
    update_history_index(project_root, archived_report_data)

    return archive_info


def update_history_index(project_root: Path, trend_report_data: dict[str, Any]) -> None:
    index_path = project_root / "data" / "history" / "index.json"
    existing: list[dict[str, Any]] = []
    if index_path.exists():
        loaded = load_json(index_path)
        if isinstance(loaded, list):
            existing = loaded

    run_summary = trend_report_data.get("run_summary", {})
    archive_info = trend_report_data.get("archive_info", {})
    entry = {
        "run_id": archive_info.get("run_id", ""),
        "generated_at": trend_report_data.get("generated_at", ""),
        "mode": run_summary.get("actual_mode", trend_report_data.get("metadata", {}).get("mode", "")),
        "input_items": run_summary.get("input_item_count", trend_report_data.get("raw_item_count", 0)),
        "processed_signals": run_summary.get("processed_signal_count", trend_report_data.get("processed_signal_count", 0)),
        "high_priority_signals": run_summary.get("high_priority_signal_count", 0),
        "fallback_used": run_summary.get("fallback_used", False),
        "json_archive_path": archive_info.get("json_archive_path", ""),
        "markdown_archive_path": archive_info.get("markdown_archive_path", ""),
    }

    deduped = [item for item in existing if item.get("run_id") != entry["run_id"]]
    deduped.insert(0, entry)
    write_json(index_path, deduped[:50])


def _evaluation_signal_summary(signal: Any) -> dict[str, Any]:
    return {
        "signal_id": signal.signal_id,
        "title": signal.title,
        "original_title": signal.original_title or signal.title,
        "original_excerpt": signal.original_excerpt,
        "url": signal.url,
        "source_type": signal.source.get("type", ""),
        "source_name": signal.source.get("name", ""),
        "source_credibility": signal.source.get("credibility", ""),
        "source_trust_level": signal.source.get("trust_level", ""),
        "category": signal.category,
        "priority": signal.priority,
        "total_score": signal.scores.get("total", 0),
        "matched_keywords": getattr(signal, "matched_keywords", []),
        "relevance_score": getattr(signal, "relevance_score", 1.0),
        "source_weight": getattr(signal, "source_weight", 1.0),
        "processor_mode": signal.processor.get("mode", ""),
        "processor_provider": signal.processor.get("provider", ""),
        "fallback_reason": signal.processor.get("fallback_reason", ""),
        "evidence_status": _signal_evidence_status(signal),
        "summary": signal.summary,
        "zh_summary": signal.zh_summary or signal.summary,
        "suggested_follow_up": signal.zh_suggested_follow_up or signal.suggested_follow_up,
    }


def load_history(project_root: Path, limit: int = 5) -> list[dict[str, Any]]:
    index_path = project_root / "data" / "history" / "index.json"
    if not index_path.exists():
        return []
    data = load_json(index_path)
    if not isinstance(data, list):
        return []
    return data[:limit]


def fetch_live_sources(config: dict[str, Any], include_only_rss: bool = False) -> dict[str, Any]:
    enabled_sources: list[str] = []
    successful_sources: list[str] = []
    failed_sources: list[str] = []
    source_counts: dict[str, int] = {}
    warnings: list[str] = []
    items: list[RawItem] = []

    rss_sources = get_rss_sources(config)
    enabled_rss_count = sum(1 for source in rss_sources if source.get("enabled", False))
    if enabled_rss_count:
        enabled_sources.append("rss")
        rss_result = fetch_rss_sources(rss_sources)
        items.extend(rss_result.items)
        source_counts["rss"] = len(rss_result.items)
        warnings.extend(rss_result.warnings)
        if rss_result.items:
            successful_sources.append("rss")
        if rss_result.warnings or not rss_result.items:
            failed_sources.append("rss")

    if not include_only_rss:
        hn_config = get_hacker_news_config(config)
        if hn_config.get("enabled", False):
            enabled_sources.append("hacker_news")
            hn_result = fetch_hacker_news(hn_config)
            items.extend(hn_result.items)
            source_counts["hacker_news"] = len(hn_result.items)
            warnings.extend(hn_result.warnings)
            if hn_result.items:
                successful_sources.append("hacker_news")
            if hn_result.warnings or not hn_result.items:
                failed_sources.append("hacker_news")

        devto_config = get_devto_config(config)
        if devto_config.get("enabled", False):
            enabled_sources.append("devto")
            devto_result = fetch_devto(devto_config)
            items.extend(devto_result.items)
            source_counts["devto"] = len(devto_result.items)
            warnings.extend(devto_result.warnings)
            if devto_result.items:
                successful_sources.append("devto")
            if devto_result.warnings or not devto_result.items:
                failed_sources.append("devto")

    return {
        "items": items,
        "warnings": warnings,
        "enabled_sources": enabled_sources,
        "successful_sources": list(dict.fromkeys(successful_sources)),
        "failed_sources": list(dict.fromkeys(failed_sources)),
        "source_counts": source_counts,
    }


def apply_time_window_to_raw_items(fetch_summary: dict[str, Any], filtering_config: dict[str, Any]) -> dict[str, Any]:
    items = list(fetch_summary.get("items", []))
    hours = _time_window_hours(filtering_config)
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(hours=hours)
    kept: list[RawItem] = []
    kept_without_valid = 0

    for item in items:
        published_at = _parse_published_at(item.published_at)
        if published_at is None:
            kept.append(item)
            kept_without_valid += 1
            continue
        if published_at >= window_start:
            kept.append(item)

    fetch_summary["items"] = kept
    return {
        "time_window_hours": hours,
        "time_window_start": window_start.isoformat(),
        "time_window_applied": True,
        "items_before_time_window": len(items),
        "items_after_time_window": len(kept),
        "items_kept_without_valid_published_at": kept_without_valid,
        "missing_or_invalid_published_at_count": kept_without_valid,
    }


def _default_time_window_summary(filtering_config: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "time_window_hours": _time_window_hours(filtering_config or {}),
        "time_window_start": "",
        "time_window_applied": False,
        "items_before_time_window": 0,
        "items_after_time_window": 0,
        "items_kept_without_valid_published_at": 0,
        "missing_or_invalid_published_at_count": 0,
    }


def _time_window_hours(filtering_config: dict[str, Any]) -> int:
    try:
        hours = int(filtering_config.get("time_window_hours", 24))
    except (TypeError, ValueError):
        hours = 24
    return max(1, hours)


def _parse_published_at(value: Any) -> datetime | None:
    if not value:
        return None
    text = str(value).strip()
    if not text:
        return None
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        try:
            parsed = parsedate_to_datetime(text)
        except (TypeError, ValueError, IndexError, OverflowError):
            return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def normalize_raw_item(raw_item: RawItem, index: int) -> NormalizedItem:
    title = _clean_text(raw_item.title.removeprefix("Mock: ").strip())
    content = _clean_text(raw_item.raw_content)
    preview = raw_item.raw_excerpt or content[:160]
    keywords = _extract_keywords(f"{title} {content} {' '.join(raw_item.tags)}")

    return NormalizedItem(
        item_id=f"item_{index:03d}",
        raw_id=raw_item.raw_id,
        title=title,
        url=raw_item.url,
        source={
            "source_id": raw_item.source_id,
            "name": raw_item.source_name,
            "type": raw_item.source_type,
            "url": raw_item.source_url,
            "category": raw_item.metadata.get("category", _first_tag(raw_item.tags)),
            "credibility": _source_credibility(raw_item),
            "trust_level": _source_trust_level(raw_item),
        },
        published_at=raw_item.published_at,
        fetched_at=raw_item.fetched_at,
        content=content,
        content_preview=_clean_text(preview),
        topic_tags=_normalize_tags(raw_item.tags),
        keywords=keywords,
        detected_language=raw_item.language,
        content_hash=_hash_content(raw_item.url, content),
        status="ready",
        normalization_notes=["Normalized from local mock RawItem."],
    )


def build_trend_report(
    monitoring_topic: str,
    raw_items: list[RawItem],
    processed_signals: list[Any],
    mode: str = "mock",
    requested_mode: str | None = None,
    warnings: list[str] | None = None,
    fallback_used: bool = False,
    ai_run_summary: dict[str, Any] | None = None,
    dedup_summary: dict[str, Any] | None = None,
    source_run_summary: dict[str, Any] | None = None,
    filtering_summary: dict[str, Any] | None = None,
    source_governance: dict[str, Any] | None = None,
) -> TrendReport:
    now = datetime.now(timezone.utc).isoformat()
    sorted_signals = sorted(
        processed_signals,
        key=lambda signal: signal.scores["total"],
        reverse=True,
    )

    top_signals = [
        {
            "signal_id": signal.signal_id,
            "title": signal.title,
            "original_title": signal.original_title or signal.title,
            "original_excerpt": signal.original_excerpt,
            "source_name": signal.source.get("name", ""),
            "source_credibility": signal.source.get("credibility", 0.7),
            "source_trust_level": signal.source.get("trust_level", "medium"),
            "source_type": signal.source.get("type", ""),
            "matched_keywords": getattr(signal, "matched_keywords", []),
            "relevance_score": getattr(signal, "relevance_score", 1.0),
            "source_weight": getattr(signal, "source_weight", 1.0),
            "processor_mode": signal.processor.get("mode", ""),
            "processor_provider": signal.processor.get("provider", ""),
            "fallback_reason": signal.processor.get("fallback_reason", ""),
            "evidence_status": _signal_evidence_status(signal),
            "url": signal.url,
            "category": signal.category,
            "priority": signal.priority,
            "total_score": signal.scores["total"],
            "reason": _top_signal_reason(signal),
            "summary": signal.summary,
            "zh_summary": signal.zh_summary or signal.summary,
            "impact": signal.zh_impact or signal.user_impact,
            "confidence": _confidence(signal),
            "suggested_follow_up": signal.zh_suggested_follow_up or signal.suggested_follow_up,
        }
        for signal in sorted_signals[:5]
    ]

    trend_groups: dict[str, list[Any]] = defaultdict(list)
    for signal in processed_signals:
        for tag in signal.trend_tags:
            trend_groups[tag].append(signal)

    high_priority_trends = _build_trends(trend_groups)
    competitor_or_industry_updates = _build_competitor_updates(sorted_signals)
    user_impact_assessment = _build_user_impact(sorted_signals)
    recommended_actions = _build_actions(high_priority_trends, sorted_signals)

    fetched_times = [item.fetched_at for item in raw_items]
    warnings = warnings or []
    ai_run_summary = ai_run_summary or {
        "requested_ai_mode": "mock",
        "actual_ai_mode": "mock",
        "provider": "mock",
        "model": "mock-signalpilot-v1",
        "endpoint_url": "",
        "max_api_items": None,
        "api_items_requested": 0,
        "api_items_analyzed": 0,
        "api_items_skipped": 0,
        "api_call_success_count": 0,
        "api_success_count": 0,
        "api_fallback_count": 0,
        "api_total_elapsed_seconds": 0.0,
        "api_avg_elapsed_ms": 0,
        "api_timeout_count": 0,
        "api_retry_count": 0,
        "analysis_concurrency": 2,
        "throttle_sec": 0.0,
        "request_timeout_seconds": 30,
        "debug_partial_run": False,
        "api_validation_mode": "full",
    }
    dedup_summary = dedup_summary or {
        "raw_items_before_dedup": len(raw_items),
        "raw_items_after_dedup": len(processed_signals),
        "duplicate_items_removed": 0,
        "duplicate_url_removed": 0,
        "duplicate_title_removed": 0,
    }
    source_run_summary = source_run_summary or _source_summary_from_raw_items(raw_items)
    filtering_summary = filtering_summary or _default_filtering_summary(len(processed_signals))
    time_window_summary = source_run_summary.get("time_window") if isinstance(source_run_summary, dict) else None
    if not isinstance(time_window_summary, dict):
        time_window_summary = _default_time_window_summary(filtering_summary)
    source_governance = source_governance or {
        "source_counts_before_filter": source_run_summary.get("source_counts", {}),
        "source_counts_after_filter": source_run_summary.get("source_counts", {}),
        "source_effectiveness": {},
        "failed_sources": source_run_summary.get("failed_sources", []),
        "successful_sources": source_run_summary.get("successful_sources", []),
    }
    high_priority_signal_count = sum(1 for signal in processed_signals if signal.priority == "high")
    run_summary = {
        "requested_mode": requested_mode or mode,
        "actual_mode": mode,
        **_preset_run_summary(filtering_summary),
        "input_item_count": len(raw_items),
        "processed_signal_count": len(processed_signals),
        "high_priority_signal_count": high_priority_signal_count,
        "source_count": len({item.source_id for item in raw_items}),
        "fallback_used": fallback_used,
        "data_fallback_used": fallback_used,
        "data_fallback_reason": _data_fallback_reason(mode, warnings),
        "ai_fallback_used": bool(ai_run_summary.get("api_fallback_count", 0)),
        "fallback_reason": _combined_fallback_reason(fallback_used, warnings, ai_run_summary),
        "warnings_count": len(warnings),
        "ai": ai_run_summary,
        "dedup": dedup_summary,
        "filtering": filtering_summary,
        "source_governance": source_governance,
        "enabled_sources": source_run_summary.get("enabled_sources", []),
        "successful_sources": source_run_summary.get("successful_sources", []),
        "failed_sources": source_run_summary.get("failed_sources", []),
        "source_counts": source_run_summary.get("source_counts", {}),
        "time_window_hours": time_window_summary.get("time_window_hours", 24),
        "time_window_start": time_window_summary.get("time_window_start", ""),
        "time_window_applied": time_window_summary.get("time_window_applied", False),
        "items_before_time_window": time_window_summary.get("items_before_time_window", 0),
        "items_after_time_window": time_window_summary.get("items_after_time_window", 0),
        "items_kept_without_valid_published_at": time_window_summary.get("items_kept_without_valid_published_at", 0),
        "missing_or_invalid_published_at_count": time_window_summary.get("missing_or_invalid_published_at_count", 0),
        "ai_provider": ai_run_summary.get("provider", "mock"),
        "ai_model": ai_run_summary.get("model", "mock-signalpilot-v1"),
        "ai_endpoint_url": ai_run_summary.get("endpoint_url", ""),
        "max_api_items": ai_run_summary.get("max_api_items"),
        "api_items_requested": ai_run_summary.get("api_items_requested", 0),
        "api_items_analyzed": ai_run_summary.get("api_items_analyzed", 0),
        "api_items_skipped": ai_run_summary.get("api_items_skipped", 0),
        "api_call_success_count": ai_run_summary.get("api_call_success_count", 0),
        "api_success_count": ai_run_summary.get("api_success_count", ai_run_summary.get("api_call_success_count", 0)),
        "api_fallback_count": ai_run_summary.get("api_fallback_count", 0),
        "api_total_elapsed_seconds": ai_run_summary.get("api_total_elapsed_seconds", 0.0),
        "api_avg_elapsed_ms": ai_run_summary.get("api_avg_elapsed_ms", 0),
        "api_timeout_count": ai_run_summary.get("api_timeout_count", 0),
        "api_retry_count": ai_run_summary.get("api_retry_count", 0),
        "analysis_concurrency": ai_run_summary.get("analysis_concurrency", 2),
        "throttle_sec": ai_run_summary.get("throttle_sec", 0.0),
        "request_timeout_seconds": ai_run_summary.get("request_timeout_seconds", ai_run_summary.get("timeout_seconds", 30)),
        "debug_partial_run": ai_run_summary.get("debug_partial_run", False),
        "api_validation_mode": ai_run_summary.get("api_validation_mode", "full"),
        "raw_items_before_dedup": dedup_summary.get("raw_items_before_dedup", len(raw_items)),
        "raw_items_after_dedup": dedup_summary.get("raw_items_after_dedup", len(processed_signals)),
        "duplicate_items_removed": dedup_summary.get("duplicate_items_removed", 0),
    }
    community_supplement = build_community_supplement(processed_signals, top_signals, run_summary)
    return TrendReport(
        report_id=f"report_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{mode}",
        title=f"SignalPilot 产品情报日报：{_format_topic_title(monitoring_topic)}",
        monitoring_topic=monitoring_topic,
        period={
            "start": min(fetched_times) if fetched_times else now,
            "end": max(fetched_times) if fetched_times else now,
        },
        generated_at=now,
        source_count=len({item.source_id for item in raw_items}),
        raw_item_count=len(raw_items),
        processed_signal_count=len(processed_signals),
        run_summary=run_summary,
        top_signals=top_signals,
        high_priority_trends=high_priority_trends,
        competitor_or_industry_updates=competitor_or_industry_updates,
        user_impact_assessment=user_impact_assessment,
        recommended_actions=recommended_actions,
        warnings=warnings,
        metadata={
            "mode": mode,
            "ai_mode": ai_run_summary.get("actual_ai_mode", "mock"),
            "provider": ai_run_summary.get("provider", "mock"),
            "model": ai_run_summary.get("model") or (processed_signals[0].processor["model"] if processed_signals else "mock-signalpilot-v1"),
            "endpoint_url": ai_run_summary.get("endpoint_url", ""),
            "generated_from": "data/mock/raw_items.json" if mode.startswith("mock") else "configured live sources",
            "notes": "Generated by the local standard-library pipeline.",
            "community_supplement": community_supplement,
            "community_supplement_enabled": bool(community_supplement),
        },
    )


def build_community_supplement(
    processed_signals: list[Any],
    top_signals: list[dict[str, Any]],
    run_summary: dict[str, Any],
    max_per_source_type: int = 3,
) -> list[dict[str, Any]]:
    if run_summary.get("preset_id") != "community_exploration":
        return []

    top_ids = {str(signal.get("signal_id", "")) for signal in top_signals}
    candidates = [
        signal
        for signal in processed_signals
        if signal.source.get("type") in {"hacker_news", "devto"} and signal.signal_id not in top_ids
    ]
    candidates.sort(key=_community_supplement_sort_key, reverse=True)

    selected: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()
    for signal in candidates:
        source_type = str(signal.source.get("type", ""))
        if counts[source_type] >= max_per_source_type:
            continue
        selected.append(_community_supplement_signal(signal))
        counts[source_type] += 1
    return selected


def _community_supplement_sort_key(signal: Any) -> tuple[float, float, int, int]:
    return (
        float(getattr(signal, "relevance_score", 1.0) or 0),
        float(signal.source.get("credibility", 0.0) or 0),
        int(signal.scores.get("actionability", 0) or 0),
        int(signal.scores.get("total", 0) or 0),
    )


def _community_supplement_signal(signal: Any) -> dict[str, Any]:
    source_type = str(signal.source.get("type", ""))
    evidence_status = _signal_evidence_status(signal)
    return {
        "signal_id": signal.signal_id,
        "source_type": source_type,
        "source_name": signal.source.get("name", ""),
        "original_title": signal.original_title or signal.title,
        "url": signal.url,
        "category": signal.category,
        "zh_summary": signal.zh_summary or signal.summary,
        "suggested_follow_up": signal.zh_suggested_follow_up or signal.suggested_follow_up,
        "relevance_score": getattr(signal, "relevance_score", 1.0),
        "source_credibility": signal.source.get("credibility", 0.7),
        "source_trust_level": signal.source.get("trust_level", "medium"),
        "confidence": _confidence(signal),
        "evidence_status": evidence_status,
        "total_score": signal.scores.get("total", 0),
        "actionability_score": signal.scores.get("actionability", 0),
        "matched_keywords": getattr(signal, "matched_keywords", []),
        "reason_in_supplement": _community_reason_in_supplement(signal),
        "not_top_reason": _community_not_top_reason(signal),
    }


def _community_reason_in_supplement(signal: Any) -> str:
    source_type = str(signal.source.get("type", ""))
    if source_type == "devto":
        return "Dev.to community signal retained by the exploration preset; useful for early developer feedback or technical weak-signal tracking."
    if source_type == "hacker_news":
        return "Hacker News community signal retained by the exploration preset; useful for watching early discussion and developer attention."
    return "Community source signal retained as a supplemental weak signal."


def _community_not_top_reason(signal: Any) -> str:
    if signal.priority != "high":
        return "Not included in formal top signals because its AI priority and total score are below the strongest report items."
    if _confidence(signal) == "low":
        return "Not included in formal top signals because confidence is low and original-source review is recommended."
    return "Not included in formal top signals because official or higher-scoring items ranked ahead of it."


def process_items_with_selected_ai(
    normalized_items: list[NormalizedItem],
    config: dict[str, Any],
    ai_config: dict[str, Any],
    warnings: list[str],
    data_mode: str = "mock",
    max_api_items: int | None = None,
) -> tuple[list[Any], dict[str, Any]]:
    requested_ai_mode = str(ai_config.get("mode", "mock")).lower()
    provider = str(ai_config.get("provider", "wanfeng")).lower()
    model = str(ai_config.get("model", "gpt-5.5"))
    endpoint_url = _configured_ai_endpoint(provider, model, ai_config)
    fallback_to_mock = bool(ai_config.get("fallback_to_mock", True))
    mock_model = get_mock_model(config)
    normalized_max_api_items = _normalize_max_api_items(max_api_items or ai_config.get("debug_max_api_items"))
    debug_partial_run = requested_ai_mode == "api" and normalized_max_api_items is not None
    analysis_concurrency = _positive_int(ai_config.get("analysis_concurrency", 2), default=2)
    throttle_sec = _non_negative_float(ai_config.get("throttle_sec", 0.0))
    request_timeout_seconds = _positive_int(
        ai_config.get("request_timeout_seconds", ai_config.get("timeout_seconds", 30)),
        default=30,
    )
    max_retries = _non_negative_int(ai_config.get("max_retries", 1), default=1)
    retry_backoff_seconds = _non_negative_float(ai_config.get("retry_backoff_seconds", 2.0))
    fail_fast_on_api_error = bool(ai_config.get("fail_fast_on_api_error", False))
    ai_config = {
        **ai_config,
        "request_timeout_seconds": request_timeout_seconds,
        "timeout_seconds": request_timeout_seconds,
    }

    base_summary = {
        "analysis_concurrency": analysis_concurrency,
        "throttle_sec": throttle_sec,
        "request_timeout_seconds": request_timeout_seconds,
        "max_retries": max_retries,
        "retry_backoff_seconds": retry_backoff_seconds,
        "fail_fast_on_api_error": fail_fast_on_api_error,
        "api_total_elapsed_seconds": 0.0,
        "api_avg_elapsed_ms": 0,
        "api_timeout_count": 0,
        "api_retry_count": 0,
        "api_success_count": 0,
        "debug_partial_run": debug_partial_run,
    }

    if requested_ai_mode == "mock":
        analysis_mode = "data_fallback_mock" if data_mode == "mock_fallback" else "mock"
        return (
            [process_item(item, index, mock_model, analysis_mode=analysis_mode) for index, item in enumerate(normalized_items, start=1)],
            {
                "requested_ai_mode": "mock",
                "actual_ai_mode": "mock",
                "signal_analysis_mode": analysis_mode,
                "provider": "mock",
                "model": mock_model,
                "endpoint_url": "",
                "api_fallback_count": 0,
                "max_api_items": normalized_max_api_items,
                "api_items_requested": 0,
                "api_items_analyzed": 0,
                "api_items_skipped": 0,
                "api_call_success_count": 0,
                "api_validation_mode": "full",
                **base_summary,
            },
        )

    if requested_ai_mode != "api":
        raise ValueError(f"Unsupported ai mode: {requested_ai_mode}. Expected 'mock' or 'api'.")

    api_items_requested = len(normalized_items)
    api_items_skipped = 0
    if normalized_max_api_items is not None:
        api_items_requested = min(len(normalized_items), normalized_max_api_items)
        api_items_skipped = max(0, len(normalized_items) - api_items_requested)

    started = time.perf_counter()
    results: dict[int, Any] = {}
    fallback_count = 0
    api_success_count = 0
    api_timeout_count = 0
    api_retry_count = 0
    elapsed_values: list[int] = []
    retry_counts: dict[int, int] = {}

    api_candidates = list(enumerate(normalized_items[:api_items_requested], start=1))

    def analyze_candidate(index_item: tuple[int, NormalizedItem]) -> tuple[int, Any, dict[str, Any]]:
        index, item = index_item
        attempts = max_retries + 1
        last_error: Exception | None = None
        for attempt in range(1, attempts + 1):
            item_started = time.perf_counter()
            try:
                signal = process_item_with_api(item, index, ai_config, warnings=warnings)
                elapsed_ms = round((time.perf_counter() - item_started) * 1000)
                signal.processor["api_success"] = True
                signal.processor["api_error_short"] = ""
                signal.processor["elapsed_ms"] = elapsed_ms
                signal.processor["retry_count"] = attempt - 1
                return index, signal, {
                    "success": True,
                    "elapsed_ms": elapsed_ms,
                    "retry_count": attempt - 1,
                    "timeout": False,
                    "error": "",
                }
            except AIClientError as error:
                last_error = error
                if _is_timeout_error(error):
                    pass
                if attempt < attempts:
                    if retry_backoff_seconds > 0:
                        time.sleep(retry_backoff_seconds * attempt)
                    continue
                if fail_fast_on_api_error or not fallback_to_mock:
                    raise
                elapsed_ms = round((time.perf_counter() - item_started) * 1000)
                signal = _build_api_fallback_signal(
                    item,
                    index,
                    mock_model,
                    provider,
                    model,
                    endpoint_url,
                    str(error),
                    data_mode=data_mode,
                    elapsed_ms=elapsed_ms,
                    retry_count=attempt - 1,
                )
                return index, signal, {
                    "success": False,
                    "elapsed_ms": elapsed_ms,
                    "retry_count": attempt - 1,
                    "timeout": _is_timeout_error(error),
                    "error": _compact_warning(str(error)),
                }
        raise last_error or AIClientError("Unknown AI analysis error")

    if api_candidates:
        with ThreadPoolExecutor(max_workers=max(1, analysis_concurrency)) as executor:
            future_map = {}
            for offset, candidate in enumerate(api_candidates):
                if throttle_sec > 0 and offset > 0:
                    time.sleep(throttle_sec)
                future = executor.submit(analyze_candidate, candidate)
                future_map[future] = candidate
            for future in as_completed(future_map):
                index, item = future_map[future]
                try:
                    result_index, signal, meta = future.result()
                except AIClientError as error:
                    if fail_fast_on_api_error or not fallback_to_mock:
                        raise
                    meta = {
                        "success": False,
                        "elapsed_ms": 0,
                        "retry_count": max_retries,
                        "timeout": _is_timeout_error(error),
                        "error": _compact_warning(str(error)),
                    }
                    signal = _build_api_fallback_signal(
                        item,
                        index,
                        mock_model,
                        provider,
                        model,
                        endpoint_url,
                        str(error),
                        data_mode=data_mode,
                        retry_count=max_retries,
                    )
                    result_index = index
                results[result_index] = signal
                elapsed_values.append(int(meta.get("elapsed_ms", 0) or 0))
                retry_counts[result_index] = int(meta.get("retry_count", 0) or 0)
                api_retry_count += int(meta.get("retry_count", 0) or 0)
                if meta.get("success"):
                    api_success_count += 1
                else:
                    fallback_count += 1
                    if meta.get("timeout"):
                        api_timeout_count += 1
                    warning = (
                        f"AI API fallback for {item.item_id} "
                        f"(provider={provider}, model={model}, endpoint_url={endpoint_url}): "
                        f"{meta.get('error') or 'AI API failed; used mock fallback for this item.'}"
                    )
                    warnings.append(warning)

    for index, item in enumerate(normalized_items[api_items_requested:], start=api_items_requested + 1):
        results[index] = _build_api_skipped_signal(
            item,
            index,
            mock_model,
            provider,
            model,
            endpoint_url,
            normalized_max_api_items,
        )

    processed_signals = [results[index] for index in sorted(results)]
    if api_success_count and (fallback_count or api_items_skipped):
        actual_ai_mode = "api_partial"
    elif api_success_count:
        actual_ai_mode = "api"
    else:
        actual_ai_mode = "api_with_mock_fallback"
    if fallback_count and not api_items_skipped and api_success_count:
        actual_ai_mode = "api_with_mock_fallback"
    signal_analysis_mode = actual_ai_mode
    api_validation_mode = "debug_partial" if normalized_max_api_items is not None else "full"
    api_total_elapsed_seconds = round(time.perf_counter() - started, 3)
    api_avg_elapsed_ms = round(sum(elapsed_values) / len(elapsed_values)) if elapsed_values else 0
    return (
        processed_signals,
        {
            "requested_ai_mode": "api",
            "actual_ai_mode": actual_ai_mode,
            "signal_analysis_mode": signal_analysis_mode,
            "provider": provider,
            "model": model,
            "endpoint_url": endpoint_url,
            "fallback_to_mock": fallback_to_mock,
            "max_api_items": normalized_max_api_items,
            "api_items_requested": api_items_requested,
            "api_items_analyzed": api_success_count,
            "api_items_skipped": api_items_skipped,
            "api_call_success_count": api_success_count,
            "api_success_count": api_success_count,
            "api_fallback_count": fallback_count,
            "api_validation_mode": api_validation_mode,
            "debug_partial_run": normalized_max_api_items is not None,
            "api_total_elapsed_seconds": api_total_elapsed_seconds,
            "api_avg_elapsed_ms": api_avg_elapsed_ms,
            "api_timeout_count": api_timeout_count,
            "api_retry_count": api_retry_count,
            "analysis_concurrency": analysis_concurrency,
            "throttle_sec": throttle_sec,
            "request_timeout_seconds": request_timeout_seconds,
            "max_retries": max_retries,
            "retry_backoff_seconds": retry_backoff_seconds,
            "fail_fast_on_api_error": fail_fast_on_api_error,
        },
    )


def deduplicate_normalized_items(
    items: list[NormalizedItem],
    warnings: list[str] | None = None,
    title_similarity_threshold: float = 0.86,
) -> tuple[list[NormalizedItem], dict[str, Any]]:
    warnings = warnings if warnings is not None else []
    kept: list[NormalizedItem] = []
    seen_urls: set[str] = set()
    seen_titles: list[tuple[str, str]] = []
    duplicate_url_removed = 0
    duplicate_title_removed = 0

    for item in items:
        normalized_url = _normalize_url(item.url)
        normalized_title = _normalize_title(item.title)
        if normalized_url and normalized_url in seen_urls:
            duplicate_url_removed += 1
            warnings.append(f"Duplicate removed by URL: {item.title} ({item.url})")
            continue

        matched_title = None
        for existing_title, existing_item_id in seen_titles:
            if _title_similarity(normalized_title, existing_title) >= title_similarity_threshold:
                matched_title = existing_item_id
                break
        if matched_title:
            duplicate_title_removed += 1
            warnings.append(f"Duplicate removed by similar title: {item.title} (similar to {matched_title})")
            continue

        kept.append(item)
        if normalized_url:
            seen_urls.add(normalized_url)
        if normalized_title:
            seen_titles.append((normalized_title, item.item_id))

    return kept, {
        "duplicate_url_removed": duplicate_url_removed,
        "duplicate_title_removed": duplicate_title_removed,
    }


def _clean_text(text: str) -> str:
    cleaned = " ".join(text.replace("\n", " ").split())
    return _fix_common_mojibake(cleaned)


def _fix_common_mojibake(text: str) -> str:
    replacements = {
        "庐": "®",
        "鈩?": "™",
        "鈥渃orrect鈥?": "“correct”",
        "鈥檛": "’t",
        "鈥淎gent-first鈥?": "“Agent-first”",
        "鈥?": "”",
    }
    for bad, good in replacements.items():
        text = text.replace(bad, good)
    return text


def _source_credibility(raw_item: RawItem) -> float:
    value = raw_item.metadata.get("source_credibility")
    if value is None:
        official_sources = {"openai blog", "google ai blog", "github blog", "github blog ai", "cursor changelog"}
        value = 0.9 if raw_item.source_name.lower() in official_sources else 0.7
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = 0.7
    return max(0.0, min(1.0, number))


def _source_trust_level(raw_item: RawItem) -> str:
    level = str(raw_item.metadata.get("source_trust_level", "")).lower()
    if level in {"high", "medium", "low"}:
        return level
    credibility = _source_credibility(raw_item)
    if credibility >= 0.85:
        return "high"
    if credibility >= 0.6:
        return "medium"
    return "low"


def _normalize_url(url: str) -> str:
    lowered = url.strip().lower()
    if not lowered:
        return ""
    lowered = re.sub(r"^https?://", "", lowered)
    lowered = lowered.rstrip("/")
    return lowered.split("?")[0].split("#")[0]


def _normalize_title(title: str) -> str:
    lowered = title.lower()
    lowered = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", " ", lowered)
    stopwords = {"the", "a", "an", "to", "and", "of", "for", "in", "on"}
    return " ".join(word for word in lowered.split() if word not in stopwords)


def _title_similarity(left: str, right: str) -> float:
    if not left or not right:
        return 0.0
    left_tokens = set(left.split())
    right_tokens = set(right.split())
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / len(left_tokens | right_tokens)


def _run_id(generated_at: str | None) -> str:
    if generated_at:
        normalized = generated_at.replace("Z", "+00:00")
        try:
            dt = datetime.fromisoformat(normalized)
        except ValueError:
            dt = datetime.now(timezone.utc)
    else:
        dt = datetime.now(timezone.utc)
    return dt.strftime("%Y%m%d_%H%M%S_%f")


def _posix(path: Path) -> str:
    return path.as_posix()


def _format_topic_title(topic: str) -> str:
    words = topic.title().split()
    return " ".join("AI" if word.lower() == "ai" else word for word in words)


def _normalize_tags(tags: list[str]) -> list[str]:
    return list(dict.fromkeys(str(tag) for tag in tags if str(tag).strip()))


def _first_tag(tags: list[str]) -> str:
    return str(tags[0]) if tags else ""


def _extract_keywords(text: str) -> list[str]:
    candidates = [
        "agent",
        "workspace",
        "repository",
        "pull request",
        "review",
        "multi-file",
        "diff",
        "local",
        "lightweight",
        "pricing",
        "usage",
        "founder",
        "scaffolding",
        "deployment",
    ]
    lowered = text.lower()
    return [keyword for keyword in candidates if keyword in lowered]


def _hash_content(url: str, content: str) -> str:
    digest = hashlib.sha1(f"{url}|{content}".encode("utf-8")).hexdigest()
    return digest[:16]


def _top_signal_reason(signal: Any) -> str:
    if signal.processor.get("fallback_reason"):
        return "该信号来自真实数据，但 AI API 处理失败后改用本地规则，适合作为补充观察，不宜单独作为高优先级结论。"
    if signal.priority == "high":
        return "该信息同时具备主题相关性、产品影响和可跟进行动，值得优先进入产品情报复盘。"
    return "可作为趋势跟踪的辅助信号，建议结合后续重复证据再判断优先级。"


def _confidence(signal: Any) -> str:
    if signal.scores["total"] >= 34 and len(signal.trend_tags) >= 2:
        return "high"
    if signal.scores["total"] >= 28:
        return "medium"
    return "low"


def _signal_evidence_status(signal: Any) -> str:
    if signal.processor.get("mode") == "api_skipped_mock":
        return "api_debug_skipped_review_required"
    if signal.processor.get("fallback_reason") or signal.processor.get("mode") == "api_fallback_mock":
        return "api_fallback_mock_review_required"
    if _confidence(signal) == "low":
        return "low_confidence_review_required"
    if not getattr(signal, "matched_keywords", []):
        return "no_keyword_match_review_required"
    return "topic_matched_follow_up_ready"


def _build_trends(trend_groups: dict[str, list[Any]]) -> list[dict[str, Any]]:
    trend_names = {
        "agentic_coding": "AI 编程工具正在从辅助建议转向工作流级代理。",
        "developer_workflow": "开发者工作流覆盖深度正在成为核心竞争层。",
        "local_models": "延迟、隐私和模型路由正在变成产品差异点。",
        "pricing": "AI 编程工具定价正在向用量和能力分层靠拢。",
        "non_technical_users": "AI 编程工具正在扩展到非技术用户和轻量构建场景。",
    }
    product_meanings = {
        "agentic_coding": "需要观察任务完成率、变更采纳率和信任控制是否能支撑真实使用。",
        "developer_workflow": "覆盖编码、评审、测试和合并的工具更可能减少用户切换成本。",
        "local_models": "用户可能会把响应速度、成本和隐私选项纳入工具选择。",
        "pricing": "计费透明度会影响用户是否愿意把更大任务交给代理执行。",
        "non_technical_users": "新手用户更需要脚手架、解释、调试和部署上的连续引导。",
    }

    ranked_tags = Counter({tag: len(signals) for tag, signals in trend_groups.items()}).most_common()
    trends: list[dict[str, Any]] = []
    for tag, count in ranked_tags:
        signals = sorted(trend_groups[tag], key=lambda signal: signal.scores["total"], reverse=True)
        trends.append(
            {
                "trend": trend_names.get(tag, f"{tag.replace('_', ' ')} 相关信号反复出现。"),
                "evidence_signal_ids": [signal.signal_id for signal in signals[:4]],
                "product_meaning": product_meanings.get(tag, "建议继续观察该主题是否有更多市场证据。"),
                "priority": "high" if count >= 2 or tag == "agentic_coding" else "medium",
            }
        )
    return trends[:3]


def _build_competitor_updates(sorted_signals: list[Any]) -> list[dict[str, Any]]:
    updates = []
    for signal in sorted_signals:
        source_name = signal.source["name"]
        if source_name in {"OpenAI Blog", "GitHub Blog", "Cursor Changelog", "Google AI Blog"}:
            updates.append(
                {
                    "name": source_name.replace(" Blog", ""),
                    "update": signal.summary,
                    "related_signal_id": signal.signal_id,
                }
            )
    return updates[:5]


def _build_user_impact(sorted_signals: list[Any]) -> list[str]:
    impacts = []
    for signal in sorted_signals:
        if signal.user_impact not in impacts:
            impacts.append(signal.user_impact)
    return impacts[:5]


def _build_actions(trends: list[dict[str, Any]], sorted_signals: list[Any]) -> list[str]:
    actions = [
        "补充一张竞品对比表，重点记录工作流覆盖、信任控制、价格和目标用户。",
        "访谈 3-5 名开发者，确认他们接受多文件 AI 修改时最担心的风险。",
        "对比 agent 运行次数、上下文长度和高级模型权限的计费方式。",
    ]
    if any("non-technical" in trend["trend"] for trend in trends):
        actions.append("访谈轻量构建用户，确认脚手架、调试和部署环节的主要阻塞。")
    if sorted_signals:
        actions.append(f"把 {sorted_signals[0].signal_id} 加入下一次产品情报复盘，并补充原文链接和竞品证据。")
    return actions


def _build_api_fallback_signal(
    item: NormalizedItem,
    index: int,
    mock_model: str,
    provider: str,
    model: str,
    endpoint_url: str,
    reason: str,
    data_mode: str = "mock",
    elapsed_ms: int = 0,
    retry_count: int = 0,
) -> Any:
    signal = process_item(item, index, mock_model)
    capped_total = min(signal.scores.get("total", 0), API_FALLBACK_SCORE_CAP)
    if signal.scores.get("total", 0) != capped_total:
        overflow = signal.scores["total"] - capped_total
        signal.scores["total"] = capped_total
        for key in ["actionability", "novelty", "importance", "relevance"]:
            if overflow <= 0:
                break
            reduction = min(overflow, max(signal.scores.get(key, 0) - 1, 0))
            signal.scores[key] -= reduction
            overflow -= reduction
    signal.priority = "medium" if capped_total >= 26 else "low"
    base_summary = signal.summary
    signal.summary = f"真实 RSS 信号已抓取，但 {provider} API 未完成分析，本条使用本地规则生成摘要。{signal.summary}"
    signal.why_it_matters = "该条目来自真实信息源，但 AI API 处理失败后使用 mock 规则，适合保留观察，不建议单独作为最高优先级判断。"
    signal.suggested_follow_up = "先查看原文并等待 API 额度恢复后重新分析，再决定是否进入重点跟进列表。"
    if data_mode == "mock_fallback":
        signal.summary = f"live 数据源与 {provider} API 均未完成，本条为降级 mock 分析。{base_summary}"
        signal.why_it_matters = "本条同时发生数据 fallback 和 AI fallback，只适合作为链路验证与补充观察，不应单独作为真实情报结论。"
    else:
        signal.summary = f"真实数据已进入 pipeline，但 {provider} API 未完成分析，本条使用本地规则生成摘要。{base_summary}"
        signal.why_it_matters = "该条目来自当前输入源，但 AI API 处理失败后使用 mock 规则，适合保留观察，不建议单独作为最高优先级判断。"
    signal.zh_summary = signal.summary
    signal.zh_impact = signal.user_impact
    signal.zh_suggested_follow_up = signal.suggested_follow_up
    signal.processor = {
        "mode": "api_fallback_mock",
        "provider": provider,
        "model": model,
        "endpoint_url": endpoint_url,
        "fallback_model": mock_model,
        "fallback_reason": _compact_warning(reason),
        "api_success": False,
        "api_error_short": _compact_warning(reason),
        "elapsed_ms": elapsed_ms,
        "retry_count": retry_count,
    }
    return signal


def _build_api_skipped_signal(
    item: NormalizedItem,
    index: int,
    mock_model: str,
    provider: str,
    model: str,
    endpoint_url: str,
    max_api_items: int | None,
) -> Any:
    signal = process_item(item, index, mock_model, analysis_mode="api_fallback_mock")
    capped_total = min(signal.scores.get("total", 0), API_FALLBACK_SCORE_CAP)
    signal.scores["total"] = capped_total
    signal.priority = "medium" if capped_total >= 26 else "low"
    base_summary = signal.summary
    signal.summary = (
        f"Debug partial API run skipped this item after the first {max_api_items} API candidates; "
        f"local rules generated this conservative interpretation. {base_summary}"
    )
    signal.why_it_matters = (
        "This item stayed in the report for context, but it was not analyzed by the real API in this debug partial run."
    )
    signal.suggested_follow_up = (
        "If this item matters, rerun with a higher --max-api-items value or inspect the original source before prioritizing it."
    )
    signal.zh_summary = signal.summary
    signal.zh_impact = signal.user_impact
    signal.zh_suggested_follow_up = signal.suggested_follow_up
    signal.processor = {
        "mode": "api_skipped_mock",
        "provider": provider,
        "model": model,
        "endpoint_url": endpoint_url,
        "fallback_model": mock_model,
        "api_success": False,
        "api_error_short": "",
        "elapsed_ms": 0,
        "retry_count": 0,
        "skip_reason": f"Skipped by debug --max-api-items={max_api_items} limit.",
    }
    return signal


def _positive_int(value: Any, default: int = 1) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return max(1, number)


def _non_negative_int(value: Any, default: int = 0) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return max(0, number)


def _non_negative_float(value: Any, default: float = 0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return max(0.0, number)


def _is_timeout_error(error: Exception) -> bool:
    text = str(error).lower()
    return "timeout" in text or "timed out" in text


def _normalize_max_api_items(max_api_items: int | None) -> int | None:
    if max_api_items is None:
        return None
    try:
        value = int(max_api_items)
    except (TypeError, ValueError):
        return None
    if value <= 0:
        return None
    return value


def _source_summary_from_raw_items(raw_items: list[RawItem]) -> dict[str, Any]:
    source_counts = Counter(item.source_type for item in raw_items)
    sources = list(source_counts.keys())
    return {
        "enabled_sources": sources,
        "successful_sources": sources,
        "failed_sources": [],
        "source_counts": dict(source_counts),
    }


def _default_filtering_summary(item_count: int) -> dict[str, Any]:
    return {
        "items_before_filter": item_count,
        "items_after_filter": item_count,
        "filtered_out": 0,
        "filtered_by_source_type": 0,
        "filtered_by_category": 0,
        "filtered_by_credibility": 0,
        "filtered_by_exclude_keywords": 0,
        "filtered_by_missing_include_keywords": 0,
        "truncated_by_max_items": 0,
        "include_keywords": [],
        "exclude_keywords": [],
        "require_keyword_match": False,
        "max_items_before_ai": item_count,
    }


def _preset_run_summary(filtering_summary: dict[str, Any]) -> dict[str, str]:
    preset = filtering_summary.get("preset", {}) if isinstance(filtering_summary, dict) else {}
    return {
        "preset_id": str(preset.get("preset_id", "default")),
        "preset_name": str(preset.get("preset_name", "默认筛选策略")),
        "preset_description": str(preset.get("preset_description", "使用 data/config.example.json 中的默认 filtering 配置。")),
        "recommended_use_case": str(preset.get("recommended_use_case", "适合日常轻量监测和本地验证。")),
    }


def _data_fallback_reason(mode: str, warnings: list[str]) -> str:
    if mode != "mock_fallback":
        return ""
    for warning in warnings:
        if "mode produced no items" in warning:
            return warning
    return "Live/RSS sources produced no items; used local mock data."


def _combined_fallback_reason(fallback_used: bool, warnings: list[str], ai_run_summary: dict[str, Any]) -> str:
    reasons: list[str] = []
    if fallback_used:
        reasons.append(_data_fallback_reason("mock_fallback", warnings))
    if ai_run_summary.get("api_fallback_count", 0):
        reasons.append(f"AI API fallback used for {ai_run_summary.get('api_fallback_count')} signals.")
    return " ".join(reason for reason in reasons if reason)


def _configured_ai_endpoint(provider: str, model: str, ai_config: dict[str, Any]) -> str:
    endpoint_url = str(ai_config.get("endpoint_url", ""))
    api_style = str(ai_config.get("api_style", "")).lower()
    if endpoint_url:
        return endpoint_url.format(model=model)
    if provider == "openai" and (api_style or "responses") == "responses":
        return "https://api.openai.com/v1/responses"
    if provider == "openai":
        return "https://api.openai.com/v1/chat/completions"
    if provider == "wanfeng" and (api_style or "responses") == "responses":
        return "https://api.wanfeng.me/v1/responses"
    if provider == "wanfeng":
        return "https://api.wanfeng.me/v1/chat/completions"
    if provider == "deepseek":
        return "https://api.deepseek.com/chat/completions"
    if provider == "gemini":
        return f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    return ""


def _compact_warning(message: str) -> str:
    compact = " ".join(message.split())
    lowered = compact.lower()
    if "429" in compact or "quota" in lowered or "rate limit" in lowered:
        return "AI provider quota or rate limit exceeded; used mock fallback for this item."
    if "api key" in lowered or "missing" in lowered or "permission" in lowered:
        return "AI API key or permission issue; used mock fallback for this item."
    if "network" in lowered or "timed out" in lowered or "timeout" in lowered:
        return "AI provider network or timeout issue; used mock fallback for this item."
    return compact[:180]
