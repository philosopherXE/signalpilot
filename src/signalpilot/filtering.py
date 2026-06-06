"""Filtering and source governance helpers for SignalPilot."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import Any

from .models import NormalizedItem


FILTER_REASON_KEYS = {
    "source_type": "filtered_by_source_type",
    "category": "filtered_by_category",
    "credibility": "filtered_by_credibility",
    "exclude_keywords": "filtered_by_exclude_keywords",
    "missing_include_keywords": "filtered_by_missing_include_keywords",
    "max_items": "truncated_by_max_items",
}


@dataclass
class FilterResult:
    kept_items: list[NormalizedItem]
    filtered_items: list[NormalizedItem]
    filter_stats: dict[str, Any]


def apply_filters(items: list[NormalizedItem], filtering_config: dict[str, Any] | None = None) -> FilterResult:
    config = _normalize_filter_config(filtering_config or {})
    filtered_items: list[NormalizedItem] = []
    candidates: list[NormalizedItem] = []
    reason_counts = {value: 0 for value in FILTER_REASON_KEYS.values()}

    source_counts_before = _count_by_source_type(items)
    source_name_counts_before = _count_by_source_name(items)

    for item in items:
        matched_keywords = _match_keywords(item, config["include_keywords"])
        exclude_matches = _match_keywords(item, config["exclude_keywords"])
        item.matched_keywords = matched_keywords
        item.filter_reason = ""
        item.source_weight = _source_weight(item, config["source_weighting"])
        item.relevance_score = _relevance_score(item, matched_keywords, item.source_weight)

        reason = _filter_reason(item, config, matched_keywords, exclude_matches)
        if reason:
            item.filter_reason = reason
            filtered_items.append(item)
            reason_counts[FILTER_REASON_KEYS[reason]] += 1
            continue

        candidates.append(item)

    ordered_candidates = sorted(
        candidates,
        key=lambda item: (
            item.relevance_score,
            len(item.matched_keywords),
            _safe_float(item.source.get("credibility"), 0.7),
            item.published_at or "",
        ),
        reverse=True,
    )

    max_items = config["max_items_before_ai"]
    kept_items = ordered_candidates[:max_items] if max_items > 0 else ordered_candidates
    truncated_items = ordered_candidates[max_items:] if max_items > 0 else []
    for item in truncated_items:
        item.filter_reason = "max_items"
        filtered_items.append(item)
    reason_counts["truncated_by_max_items"] += len(truncated_items)

    source_counts_after = _count_by_source_type(kept_items)
    source_name_counts_after = _count_by_source_name(kept_items)
    stats = {
        "items_before_filter": len(items),
        "items_after_filter": len(kept_items),
        "filtered_out": len(filtered_items),
        **reason_counts,
        "include_keywords": config["include_keywords"],
        "exclude_keywords": config["exclude_keywords"],
        "require_keyword_match": config["require_keyword_match"],
        "enabled_source_types": config["enabled_source_types"],
        "enabled_categories": config["enabled_categories"],
        "min_source_credibility": config["min_source_credibility"],
        "max_items_before_ai": config["max_items_before_ai"],
        "source_weighting": config["source_weighting"],
        "source_counts_before_filter": source_counts_before,
        "source_counts_after_filter": source_counts_after,
        "source_name_counts_before_filter": source_name_counts_before,
        "source_name_counts_after_filter": source_name_counts_after,
    }
    return FilterResult(kept_items=kept_items, filtered_items=filtered_items, filter_stats=stats)


def build_source_governance(
    items_before_filter: list[NormalizedItem],
    items_after_filter: list[NormalizedItem],
    source_run_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    source_run_summary = source_run_summary or {}
    before_counts = _count_by_source_type(items_before_filter)
    after_counts = _count_by_source_type(items_after_filter)
    source_types = sorted(set(before_counts) | set(after_counts) | set(source_run_summary.get("source_counts", {})))
    effectiveness: dict[str, dict[str, Any]] = {}
    for source_type in source_types:
        fetched = int(before_counts.get(source_type, 0))
        kept = int(after_counts.get(source_type, 0))
        filtered = max(fetched - kept, 0)
        effectiveness[source_type] = {
            "fetched": fetched,
            "kept": kept,
            "filtered": filtered,
            "retention_rate": round(kept / fetched, 3) if fetched else 0.0,
        }

    return {
        "source_counts_before_filter": before_counts,
        "source_counts_after_filter": after_counts,
        "source_name_counts_before_filter": _count_by_source_name(items_before_filter),
        "source_name_counts_after_filter": _count_by_source_name(items_after_filter),
        "source_effectiveness": effectiveness,
        "failed_sources": source_run_summary.get("failed_sources", []),
        "successful_sources": source_run_summary.get("successful_sources", []),
    }


def _normalize_filter_config(config: dict[str, Any]) -> dict[str, Any]:
    return {
        "include_keywords": _string_list(config.get("include_keywords")),
        "exclude_keywords": _string_list(config.get("exclude_keywords")),
        "require_keyword_match": bool(config.get("require_keyword_match", False)),
        "enabled_source_types": _lower_string_list(config.get("enabled_source_types")),
        "enabled_categories": _lower_string_list(config.get("enabled_categories")),
        "min_source_credibility": _safe_float(config.get("min_source_credibility"), 0.0),
        "max_items_before_ai": max(0, int(config.get("max_items_before_ai", 0) or 0)),
        "source_weighting": _source_weighting(config.get("source_weighting")),
    }


def _filter_reason(
    item: NormalizedItem,
    config: dict[str, Any],
    matched_keywords: list[str],
    exclude_matches: list[str],
) -> str:
    source_type = str(item.source.get("type", "")).lower()
    if config["enabled_source_types"] and source_type not in config["enabled_source_types"]:
        return "source_type"

    categories = _item_categories(item)
    if config["enabled_categories"] and not categories.intersection(config["enabled_categories"]):
        return "category"

    if _safe_float(item.source.get("credibility"), 0.7) < config["min_source_credibility"]:
        return "credibility"

    if exclude_matches:
        item.matched_keywords = matched_keywords
        return "exclude_keywords"

    if config["require_keyword_match"] and config["include_keywords"] and not matched_keywords:
        return "missing_include_keywords"

    return ""


def _match_keywords(item: NormalizedItem, keywords: list[str]) -> list[str]:
    if not keywords:
        return []
    haystack = _normalize_text(
        " ".join(
            [
                item.title,
                item.content_preview,
                item.content[:1200],
                " ".join(item.topic_tags),
                " ".join(item.keywords),
            ]
        )
    )
    matches = [keyword for keyword in keywords if _keyword_matches_text(keyword, haystack)]
    return list(dict.fromkeys(matches))


def _relevance_score(item: NormalizedItem, matched_keywords: list[str], source_weight: float) -> float:
    credibility = _safe_float(item.source.get("credibility"), 0.7)
    keyword_bonus = min(len(matched_keywords) * 0.18, 0.54)
    existing_keyword_bonus = min(len(item.keywords) * 0.03, 0.18)
    score = 1.0 + keyword_bonus + existing_keyword_bonus + (credibility - 0.7) * 0.25
    return round(score * source_weight, 3)


def _source_weight(item: NormalizedItem, weights: dict[str, float]) -> float:
    source_type = str(item.source.get("type", "")).lower()
    return max(0.1, min(2.0, _safe_float(weights.get(source_type), 1.0)))


def _item_categories(item: NormalizedItem) -> set[str]:
    values = set()
    for value in item.topic_tags:
        values.add(str(value).strip().lower())
    source_category = item.source.get("category")
    if source_category:
        values.add(str(source_category).strip().lower())
    return {value for value in values if value}


def _count_by_source_type(items: list[NormalizedItem]) -> dict[str, int]:
    return dict(Counter(str(item.source.get("type", "unknown")) for item in items))


def _count_by_source_name(items: list[NormalizedItem]) -> dict[str, int]:
    return dict(Counter(str(item.source.get("name", "Unknown")) for item in items))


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


def _string_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def _lower_string_list(value: Any) -> list[str]:
    return [item.lower() for item in _string_list(value)]


def _source_weighting(value: Any) -> dict[str, float]:
    if not isinstance(value, dict):
        return {}
    return {str(key).lower(): _safe_float(raw_value, 1.0) for key, raw_value in value.items()}


def _safe_float(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default
