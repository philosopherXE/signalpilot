"""Filtering diagnostics for source and preset quality review."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from statistics import mean
from typing import Any

from .config import load_config, load_json, write_json
from .filtering import apply_filters
from .models import NormalizedItem, RawItem
from .pipeline import (
    deduplicate_normalized_items,
    fetch_live_sources,
    normalize_raw_item,
)
from .presets import apply_filter_preset, get_filter_preset


def run_filter_diagnostics(
    project_root: Path,
    mode: str = "live",
    preset_id: str | None = None,
) -> dict[str, Path]:
    config = load_config(project_root)
    config = apply_filter_preset(config, get_filter_preset(project_root, preset_id) if preset_id else None)
    raw_items, source_run_summary, warnings, actual_mode = _load_diagnostic_raw_items(project_root, config, mode)
    diagnosis = build_filter_diagnostics(raw_items, config, mode, actual_mode, source_run_summary, warnings)
    return write_filter_diagnostics(project_root, diagnosis)


def build_filter_diagnostics(
    raw_items: list[RawItem],
    config: dict[str, Any],
    requested_mode: str,
    actual_mode: str,
    source_run_summary: dict[str, Any] | None = None,
    warnings: list[str] | None = None,
) -> dict[str, Any]:
    source_run_summary = source_run_summary or {}
    warnings = warnings or []
    normalized_items = [normalize_raw_item(item, index) for index, item in enumerate(raw_items, start=1)]
    dedup_warnings: list[str] = []
    deduped_items, dedup_summary = deduplicate_normalized_items(normalized_items, dedup_warnings)
    filter_result = apply_filters(deduped_items, config.get("filtering", {}))
    filtering = filter_result.filter_stats
    filtering["preset"] = config.get("active_preset", {})

    source_types = sorted(
        set(_count_raw_by_source_type(raw_items))
        | set(_count_normalized_by_source_type(normalized_items))
        | set(_count_normalized_by_source_type(deduped_items))
        | set(_count_normalized_by_source_type(filter_result.kept_items))
        | set(source_run_summary.get("source_counts", {}))
    )
    source_diagnostics = {
        source_type: _build_source_type_diagnostic(
            source_type,
            raw_items,
            normalized_items,
            deduped_items,
            filter_result.kept_items,
            filter_result.filtered_items,
            config.get("filtering", {}),
        )
        for source_type in source_types
    }

    diagnosis = {
        "requested_mode": requested_mode,
        "actual_mode": actual_mode,
        "generated_from_fallback": actual_mode.endswith("fallback") or not raw_items,
        "formal_diagnosis_success": bool(raw_items)
        and actual_mode in {"mock", "rss", "live"}
        and not actual_mode.endswith("fallback"),
        "preset_id": config.get("active_preset", {}).get("preset_id", "default"),
        "preset_name": config.get("active_preset", {}).get("preset_name", "default"),
        "filtering_rules": _filtering_rules_summary(config.get("filtering", {})),
        "source_run_summary": _serializable_source_run_summary(source_run_summary),
        "warnings": warnings + dedup_warnings,
        "pipeline_counts": {
            "raw_items": len(raw_items),
            "normalized_items": len(normalized_items),
            "deduped_items": len(deduped_items),
            "filtering_before": len(deduped_items),
            "filtering_after": len(filter_result.kept_items),
            "filtered_out": len(filter_result.filtered_items),
        },
        "dedup_summary": {
            **dedup_summary,
            "raw_items_before_dedup": len(raw_items),
            "raw_items_after_dedup": len(deduped_items),
            "duplicate_items_removed": len(raw_items) - len(deduped_items),
        },
        "filtering_summary": filtering,
        "source_type_diagnostics": source_diagnostics,
        "devto_diagnosis": _devto_diagnosis(source_diagnostics.get("devto", {}), config.get("sources", {}).get("devto", {})),
        "hacker_news_diagnosis": _hn_diagnosis(source_diagnostics.get("hacker_news", {}), config.get("sources", {}).get("hacker_news", {})),
        "suggested_actions": [],
    }
    diagnosis["suggested_actions"] = build_filter_diagnostic_actions(diagnosis)
    return diagnosis


def write_filter_diagnostics(project_root: Path, diagnosis: dict[str, Any]) -> dict[str, Path]:
    json_path = project_root / "data" / "generated" / "filter_diagnostics.json"
    web_path = project_root / "web" / "filter_diagnostics.json"
    markdown_path = project_root / "reports" / "filter_diagnostics.md"
    preset_slug = _safe_filename(str(diagnosis.get("preset_id") or "default"))
    preset_json_path = project_root / "data" / "generated" / f"filter_diagnostics_{preset_slug}.json"
    preset_web_path = project_root / "web" / f"filter_diagnostics_{preset_slug}.json"
    preset_markdown_path = project_root / "reports" / f"filter_diagnostics_{preset_slug}.md"
    write_json(json_path, diagnosis)
    write_json(web_path, diagnosis)
    write_json(preset_json_path, diagnosis)
    write_json(preset_web_path, diagnosis)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    rendered = render_filter_diagnostics_markdown(diagnosis)
    markdown_path.write_text(rendered, encoding="utf-8")
    preset_markdown_path.write_text(rendered, encoding="utf-8")
    return {
        "json": json_path,
        "web": web_path,
        "markdown": markdown_path,
        "preset_json": preset_json_path,
        "preset_web": preset_web_path,
        "preset_markdown": preset_markdown_path,
    }


def render_filter_diagnostics_markdown(diagnosis: dict[str, Any]) -> str:
    lines = [
        "# SignalPilot Filtering Diagnostics",
        "",
        f"- Requested / actual mode: `{diagnosis.get('requested_mode')}` / `{diagnosis.get('actual_mode')}`",
        f"- Preset: `{diagnosis.get('preset_id')}`",
        f"- Formal diagnosis success: `{diagnosis.get('formal_diagnosis_success')}`",
        f"- Generated from fallback: `{diagnosis.get('generated_from_fallback')}`",
        "",
        "## Pipeline Counts",
        "",
    ]
    for key, value in diagnosis.get("pipeline_counts", {}).items():
        lines.append(f"- {key}: {value}")

    rules = diagnosis.get("filtering_rules", {})
    lines.extend(
        [
            "",
            "## Preset / Filtering Rules",
            "",
            f"- require_keyword_match: `{rules.get('require_keyword_match')}`",
            f"- enabled_source_types: {_format_list(rules.get('enabled_source_types'))}",
            f"- enabled_categories: {_format_list(rules.get('enabled_categories'))}",
            f"- min_source_credibility: {rules.get('min_source_credibility')}",
            f"- max_items_before_ai: {rules.get('max_items_before_ai')}",
            f"- include_keywords: {_format_list(rules.get('include_keywords'))}",
            f"- source_weighting: {_format_counts(rules.get('source_weighting'))}",
            "",
            "## Source Flow",
            "",
            "| Source | Raw | Normalized | Deduped | Kept | Filtered | Retention | Main filter reason | Content hit rate | Config/tag only hit rate | Avg relevance |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |",
        ]
    )
    for source_type, stats in diagnosis.get("source_type_diagnostics", {}).items():
        lines.append(
            "| "
            f"{source_type} | "
            f"{stats.get('raw_count', 0)} | "
            f"{stats.get('normalized_count', 0)} | "
            f"{stats.get('deduped_count', 0)} | "
            f"{stats.get('kept_count', 0)} | "
            f"{stats.get('filtered_count', 0)} | "
            f"{stats.get('retention_rate', 0)} | "
            f"{stats.get('main_filter_reason') or '-'} | "
            f"{stats.get('content_keyword_hit_rate', 0)} | "
            f"{stats.get('config_tag_only_keyword_hit_rate', 0)} | "
            f"{stats.get('average_relevance_score', 0)} |"
        )

    lines.extend(["", "## Dev.to Diagnosis", ""])
    lines.extend(f"- {item}" for item in diagnosis.get("devto_diagnosis", {}).get("findings", []))
    lines.extend(["", "## Hacker News Diagnosis", ""])
    lines.extend(f"- {item}" for item in diagnosis.get("hacker_news_diagnosis", {}).get("findings", []))
    lines.extend(["", "## Suggested Actions", ""])
    lines.extend(f"- {item}" for item in diagnosis.get("suggested_actions", []))
    lines.append("")
    return "\n".join(lines)


def build_filter_diagnostic_actions(diagnosis: dict[str, Any]) -> list[str]:
    preset_id = diagnosis.get("preset_id")
    actions = ["keep_current: Do not adjust source_weighting from this diagnostic alone."]
    if preset_id == "community_exploration":
        actions.append(
            "community_supplement: Treat this as a community weak-signal view, not a replacement for the formal ai_coding_tools daily report."
        )
    devto = diagnosis.get("source_type_diagnostics", {}).get("devto", {})
    hn = diagnosis.get("source_type_diagnostics", {}).get("hacker_news", {})
    if devto and devto.get("raw_count", 0) > 0 and devto.get("kept_count", 0) == 0:
        main_reason = devto.get("main_filter_reason")
        if main_reason == "truncated_by_max_items":
            actions.append("loosen_devto: Dev.to is being crowded out before AI analysis; inspect content hit rate before raising max_items_before_ai.")
        elif main_reason == "filtered_by_missing_include_keywords":
            actions.append("loosen_devto: Dev.to content does not hit required keywords; review tags and article relevance before changing ai_coding_tools.")
        elif main_reason == "filtered_by_category":
            actions.append("check_devto_mapping: Dev.to category/tags may not align with enabled_categories.")
    if hn and hn.get("raw_count", 0) > 0:
        if hn.get("content_keyword_hit_rate", 0) < 0.5 and hn.get("config_tag_only_keyword_hit_rate", 0) >= 0.5:
            actions.append("hn_exploration: HN is often kept by configured topics rather than article text; consider an HN exploration preset instead of ranking changes.")
        elif hn.get("average_relevance_score", 0) < 1.6:
            actions.append("hn_exploration: HN relevance is low under ai_coding_tools; consider a broader HN exploration run before changing preset weights.")
    actions.append("product_ops_check: Dev.to may be more useful under product_ops or broad_watch than under ai_coding_tools.")
    return list(dict.fromkeys(actions))


def _load_diagnostic_raw_items(
    project_root: Path,
    config: dict[str, Any],
    mode: str,
) -> tuple[list[RawItem], dict[str, Any], list[str], str]:
    if mode == "mock":
        raw_path = project_root / "data" / "mock" / "raw_items.json"
        raw_items = [RawItem.from_dict(item) for item in load_json(raw_path)]
        return raw_items, _source_summary_from_raw_items(raw_items), [], "mock"
    if mode not in {"rss", "live"}:
        raise ValueError(f"Unsupported diagnostics mode: {mode}")
    fetch_summary = fetch_live_sources(config, include_only_rss=mode == "rss")
    raw_items = fetch_summary.get("items", [])
    actual_mode = mode if raw_items else f"{mode}_fetch_failed"
    return raw_items, fetch_summary, list(fetch_summary.get("warnings", [])), actual_mode


def _build_source_type_diagnostic(
    source_type: str,
    raw_items: list[RawItem],
    normalized_items: list[NormalizedItem],
    deduped_items: list[NormalizedItem],
    kept_items: list[NormalizedItem],
    filtered_items: list[NormalizedItem],
    filtering_config: dict[str, Any],
) -> dict[str, Any]:
    source_raw = [item for item in raw_items if item.source_type == source_type]
    source_normalized = [item for item in normalized_items if _source_type(item) == source_type]
    source_deduped = [item for item in deduped_items if _source_type(item) == source_type]
    source_kept = [item for item in kept_items if _source_type(item) == source_type]
    source_filtered = [item for item in filtered_items if _source_type(item) == source_type]
    reason_counts = dict(Counter(_filter_reason_label(item.filter_reason) for item in source_filtered))
    content_hit_count = sum(1 for item in source_deduped if _content_keyword_matches(item, filtering_config.get("include_keywords", [])))
    any_hit_count = sum(1 for item in source_deduped if item.matched_keywords)
    config_only_count = max(0, any_hit_count - content_hit_count)
    deduped_count = len(source_deduped)
    relevance_values = [float(item.relevance_score or 0) for item in source_deduped]
    return {
        "source_type": source_type,
        "raw_count": len(source_raw),
        "normalized_count": len(source_normalized),
        "deduped_count": deduped_count,
        "filtering_before_count": deduped_count,
        "kept_count": len(source_kept),
        "filtered_count": len(source_filtered),
        "retention_rate": round(len(source_kept) / deduped_count, 3) if deduped_count else 0.0,
        "filter_reason_counts": reason_counts,
        "main_filter_reason": _main_reason(reason_counts),
        "include_keyword_hit_count": any_hit_count,
        "content_keyword_hit_count": content_hit_count,
        "config_tag_only_keyword_hit_count": config_only_count,
        "include_keyword_hit_rate": round(any_hit_count / deduped_count, 3) if deduped_count else 0.0,
        "content_keyword_hit_rate": round(content_hit_count / deduped_count, 3) if deduped_count else 0.0,
        "config_tag_only_keyword_hit_rate": round(config_only_count / deduped_count, 3) if deduped_count else 0.0,
        "exclude_keyword_hit_count": sum(1 for item in source_deduped if _content_keyword_matches(item, filtering_config.get("exclude_keywords", []))),
        "category_distribution": dict(Counter(category for item in source_deduped for category in _item_categories(item))),
        "credibility_distribution": _credibility_distribution(source_deduped),
        "matched_keywords_top": dict(Counter(keyword for item in source_deduped for keyword in item.matched_keywords).most_common(10)),
        "content_matched_keywords_top": dict(
            Counter(keyword for item in source_deduped for keyword in _content_keyword_matches(item, filtering_config.get("include_keywords", []))).most_common(10)
        ),
        "relevance_score_distribution": _number_distribution(relevance_values),
        "average_relevance_score": round(mean(relevance_values), 3) if relevance_values else 0.0,
        "sample_filtered_titles": [item.title for item in source_filtered[:5]],
        "sample_kept_titles": [item.title for item in source_kept[:5]],
    }


def _devto_diagnosis(stats: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    findings: list[str] = []
    if not stats:
        findings.append("Dev.to was not present in this diagnostic run.")
        return {"findings": findings}
    findings.append(f"Dev.to fetched {stats.get('raw_count', 0)} items and kept {stats.get('kept_count', 0)} before AI analysis.")
    if stats.get("raw_count", 0) and stats.get("kept_count", 0) == 0:
        findings.append(f"Primary loss reason appears to be {stats.get('main_filter_reason') or 'unknown'}.")
    if stats.get("config_tag_only_keyword_hit_rate", 0) > stats.get("content_keyword_hit_rate", 0):
        findings.append("Many Dev.to keyword hits come from configured tags/topics rather than article title or excerpt.")
    findings.append(f"Configured Dev.to tags: {_format_list(config.get('tags'))}; category: {config.get('category', '-')}; credibility: {config.get('credibility', '-')}.")
    return {"findings": findings}


def _hn_diagnosis(stats: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    findings: list[str] = []
    if not stats:
        findings.append("Hacker News was not present in this diagnostic run.")
        return {"findings": findings}
    findings.append(f"Hacker News fetched {stats.get('raw_count', 0)} items and kept {stats.get('kept_count', 0)} before AI analysis.")
    findings.append(f"Average relevance score is {stats.get('average_relevance_score', 0)}; content keyword hit rate is {stats.get('content_keyword_hit_rate', 0)}.")
    if stats.get("config_tag_only_keyword_hit_rate", 0) >= 0.5:
        findings.append("HN appears to be kept largely by configured source topics rather than actual story text, which explains low manual relevance.")
    findings.append(f"Configured HN story_type: {config.get('story_type', '-')}; min_score: {config.get('min_score', '-')}; limit: {config.get('limit', '-')}.")
    return {"findings": findings}


def _filtering_rules_summary(config: dict[str, Any]) -> dict[str, Any]:
    return {
        "include_keywords": config.get("include_keywords", []),
        "exclude_keywords": config.get("exclude_keywords", []),
        "require_keyword_match": config.get("require_keyword_match", False),
        "enabled_source_types": config.get("enabled_source_types", []),
        "enabled_categories": config.get("enabled_categories", []),
        "min_source_credibility": config.get("min_source_credibility", 0),
        "max_items_before_ai": config.get("max_items_before_ai", 0),
        "source_weighting": config.get("source_weighting", {}),
    }


def _source_summary_from_raw_items(raw_items: list[RawItem]) -> dict[str, Any]:
    counts = _count_raw_by_source_type(raw_items)
    return {
        "enabled_sources": sorted(counts),
        "successful_sources": sorted(counts),
        "failed_sources": [],
        "source_counts": counts,
    }


def _serializable_source_run_summary(summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "enabled_sources": summary.get("enabled_sources", []),
        "successful_sources": summary.get("successful_sources", []),
        "failed_sources": summary.get("failed_sources", []),
        "source_counts": summary.get("source_counts", {}),
        "warnings": summary.get("warnings", []),
    }


def _count_raw_by_source_type(items: list[RawItem]) -> dict[str, int]:
    return dict(Counter(item.source_type for item in items))


def _count_normalized_by_source_type(items: list[NormalizedItem]) -> dict[str, int]:
    return dict(Counter(_source_type(item) for item in items))


def _source_type(item: NormalizedItem) -> str:
    return str(item.source.get("type", "unknown"))


def _content_keyword_matches(item: NormalizedItem, keywords: Any) -> list[str]:
    if not isinstance(keywords, list):
        return []
    haystack = _normalize_text(" ".join([item.title, item.content_preview, item.content[:1200]]))
    matches = [str(keyword) for keyword in keywords if _keyword_matches_text(str(keyword), haystack)]
    return list(dict.fromkeys(matches))


def _item_categories(item: NormalizedItem) -> list[str]:
    values: list[str] = []
    values.extend(str(tag).strip().lower() for tag in item.topic_tags if str(tag).strip())
    source_category = item.source.get("category")
    if source_category:
        values.append(str(source_category).strip().lower())
    return list(dict.fromkeys(values))


def _credibility_distribution(items: list[NormalizedItem]) -> dict[str, int]:
    buckets: Counter[str] = Counter()
    for item in items:
        credibility = _safe_float(item.source.get("credibility"), 0.0)
        if credibility >= 0.9:
            buckets["0.90-1.00"] += 1
        elif credibility >= 0.75:
            buckets["0.75-0.89"] += 1
        elif credibility >= 0.6:
            buckets["0.60-0.74"] += 1
        else:
            buckets["<0.60"] += 1
    return dict(buckets)


def _number_distribution(values: list[float]) -> dict[str, int]:
    buckets: Counter[str] = Counter()
    for value in values:
        if value >= 2.0:
            buckets[">=2.0"] += 1
        elif value >= 1.6:
            buckets["1.6-1.99"] += 1
        elif value >= 1.3:
            buckets["1.3-1.59"] += 1
        else:
            buckets["<1.3"] += 1
    return dict(buckets)


def _filter_reason_label(reason: str) -> str:
    mapping = {
        "source_type": "filtered_by_source_type",
        "category": "filtered_by_category",
        "credibility": "filtered_by_credibility",
        "exclude_keywords": "filtered_by_exclude_keywords",
        "missing_include_keywords": "filtered_by_missing_include_keywords",
        "max_items": "truncated_by_max_items",
    }
    return mapping.get(reason, reason or "unknown")


def _main_reason(reason_counts: dict[str, int]) -> str:
    if not reason_counts:
        return ""
    return max(reason_counts.items(), key=lambda item: item[1])[0]


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.lower()).strip()


def _keyword_matches_text(keyword: str, normalized_haystack: str) -> bool:
    normalized_keyword = _normalize_text(keyword)
    if not normalized_keyword:
        return False
    if re.search(r"[a-z0-9]", normalized_keyword):
        pattern = rf"(?<![a-z0-9]){re.escape(normalized_keyword)}(?![a-z0-9])"
        return re.search(pattern, normalized_haystack) is not None
    return normalized_keyword in normalized_haystack


def _safe_float(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _format_list(value: Any) -> str:
    if isinstance(value, list):
        return ", ".join(str(item) for item in value) if value else "-"
    return str(value) if value else "-"


def _format_counts(value: Any) -> str:
    if isinstance(value, dict) and value:
        return ", ".join(f"{key}: {count}" for key, count in value.items())
    return "-"


def _safe_filename(value: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9_-]+", "_", value).strip("_")
    return normalized or "default"
