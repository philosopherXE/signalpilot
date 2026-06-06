"""Historical trend comparison for SignalPilot."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Any

from .config import load_json, write_json


STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "into",
    "tools",
    "tool",
    "signal",
    "signals",
    "mock",
    "coding",
    "developer",
    "developers",
    "introduces",
    "releases",
    "expands",
    "improves",
}


def load_history_index(project_root: Path) -> list[dict[str, Any]]:
    index_path = project_root / "data" / "history" / "index.json"
    if not index_path.exists():
        return []
    data = load_json(index_path)
    return data if isinstance(data, list) else []


def load_recent_reports(project_root: Path, limit: int = 5) -> list[dict[str, Any]]:
    records = load_history_index(project_root)[:limit]
    reports = []
    for record in records:
        archive_path = project_root / record.get("json_archive_path", "")
        if archive_path.exists():
            reports.append(load_json(archive_path))
    return reports


def compare_history(project_root: Path, limit: int = 5) -> dict[str, Any]:
    records = load_history_index(project_root)[:limit]
    reports = load_recent_reports(project_root, limit)

    if not records or not reports:
        return _empty_comparison(limit)

    chronological_records = list(reversed(records))
    latest_report = reports[0]
    previous_report = reports[1] if len(reports) > 1 else None

    categories = Counter()
    keywords = Counter()
    for report in reports:
        for signal in report.get("top_signals", []):
            categories[signal.get("category", "unknown")] += 1
            keywords.update(_keywords(signal.get("title", "")))
        for trend in report.get("high_priority_trends", []):
            keywords.update(_keywords(trend.get("trend", "")))

    latest_high_titles = _high_priority_titles(latest_report)
    previous_high_titles = set(_high_priority_titles(previous_report)) if previous_report else set()
    new_high_priority_titles = [title for title in latest_high_titles if title not in previous_high_titles]

    high_priority_series = [
        {
            "run_id": record.get("run_id", ""),
            "generated_at": record.get("generated_at", ""),
            "value": record.get("high_priority_signals", 0),
        }
        for record in chronological_records
    ]

    comparison = {
        "comparison_range": {
            "requested_limit": limit,
            "runs_compared": len(records),
            "oldest_run_id": chronological_records[0].get("run_id", ""),
            "latest_run_id": records[0].get("run_id", ""),
        },
        "run_metrics": [
            {
                "run_id": record.get("run_id", ""),
                "generated_at": record.get("generated_at", ""),
                "mode": record.get("mode", ""),
                "input_items": record.get("input_items", 0),
                "processed_signals": record.get("processed_signals", 0),
                "high_priority_signals": record.get("high_priority_signals", 0),
                "fallback_used": record.get("fallback_used", False),
            }
            for record in chronological_records
        ],
        "changes": {
            "input_items": _series_delta(chronological_records, "input_items"),
            "processed_signals": _series_delta(chronological_records, "processed_signals"),
            "high_priority_signals": _series_delta(chronological_records, "high_priority_signals"),
            "fallback_count": sum(1 for record in records if record.get("fallback_used")),
            "high_priority_direction": _direction(chronological_records, "high_priority_signals"),
        },
        "frequent_categories": [
            {"category": category, "count": count}
            for category, count in categories.most_common(5)
        ],
        "repeated_keywords": [
            {"keyword": keyword, "count": count}
            for keyword, count in keywords.most_common(8)
        ],
        "new_high_priority_signals": new_high_priority_titles,
        "high_priority_series": high_priority_series,
        "pm_interpretation": _pm_interpretation(chronological_records, categories, keywords),
        "recommended_actions": _recommended_actions(categories, keywords, new_high_priority_titles),
    }
    return comparison


def generate_history_comparison(project_root: Path, limit: int = 5) -> dict[str, Path]:
    comparison = compare_history(project_root, limit)
    markdown = render_history_comparison_markdown(comparison)

    report_path = project_root / "reports" / "history_comparison.md"
    web_path = project_root / "web" / "history_comparison.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(markdown, encoding="utf-8")
    write_json(web_path, comparison)
    return {
        "markdown_report": report_path,
        "web_comparison": web_path,
    }


def render_history_comparison_markdown(comparison: dict[str, Any]) -> str:
    range_info = comparison["comparison_range"]
    lines = [
        "# SignalPilot History Comparison",
        "",
        "## Comparison Scope",
        "",
        f"- Runs compared: {range_info['runs_compared']} / requested {range_info['requested_limit']}",
        f"- Oldest run: `{range_info['oldest_run_id'] or '-'}`",
        f"- Latest run: `{range_info['latest_run_id'] or '-'}`",
        "",
        "## Run Metric Changes",
        "",
    ]

    for metric in comparison["run_metrics"]:
        lines.append(
            f"- `{metric['run_id']}`: input={metric['input_items']}, "
            f"signals={metric['processed_signals']}, high={metric['high_priority_signals']}, "
            f"fallback={metric['fallback_used']}"
        )

    changes = comparison["changes"]
    lines.extend(
        [
            "",
            "## Change Summary",
            "",
            f"- Input items delta: {changes['input_items']}",
            f"- Processed signals delta: {changes['processed_signals']}",
            f"- High-priority signals delta: {changes['high_priority_signals']}",
            f"- High-priority direction: {changes['high_priority_direction']}",
            f"- Fallback count: {changes['fallback_count']}",
            "",
            "## Frequent Categories",
            "",
        ]
    )
    lines.extend(_bullet_count(item["category"], item["count"]) for item in comparison["frequent_categories"])

    lines.extend(["", "## Repeated Trend Keywords", ""])
    lines.extend(_bullet_count(item["keyword"], item["count"]) for item in comparison["repeated_keywords"])

    lines.extend(["", "## New High-Priority Signals", ""])
    if comparison["new_high_priority_signals"]:
        lines.extend(f"- {title}" for title in comparison["new_high_priority_signals"])
    else:
        lines.append("- No new high-priority signal detected in the latest run.")

    lines.extend(
        [
            "",
            "## Product Manager Interpretation",
            "",
            comparison["pm_interpretation"],
            "",
            "## Recommended Follow-Up Actions",
            "",
        ]
    )
    lines.extend(f"{index}. {action}" for index, action in enumerate(comparison["recommended_actions"], start=1))
    lines.append("")
    return "\n".join(lines)


def format_comparison_for_terminal(comparison: dict[str, Any]) -> str:
    changes = comparison["changes"]
    categories = ", ".join(
        f"{item['category']}({item['count']})" for item in comparison["frequent_categories"][:3]
    ) or "none"
    keywords = ", ".join(
        f"{item['keyword']}({item['count']})" for item in comparison["repeated_keywords"][:5]
    ) or "none"
    new_titles = comparison["new_high_priority_signals"][:3]

    lines = [
        "SignalPilot history comparison",
        f"Runs compared: {comparison['comparison_range']['runs_compared']}",
        f"High-priority direction: {changes['high_priority_direction']} ({changes['high_priority_signals']:+d})",
        f"Input item delta: {changes['input_items']:+d}",
        f"Processed signal delta: {changes['processed_signals']:+d}",
        f"Fallback count: {changes['fallback_count']}",
        f"Most frequent categories: {categories}",
        f"Repeated keywords: {keywords}",
        "New high-priority signals:",
    ]
    if new_titles:
        lines.extend(f" - {title}" for title in new_titles)
    else:
        lines.append(" - No new high-priority signal detected in the latest run.")
    lines.extend(["PM interpretation:", f" - {comparison['pm_interpretation']}"])
    return "\n".join(lines)


def _empty_comparison(limit: int) -> dict[str, Any]:
    return {
        "comparison_range": {
            "requested_limit": limit,
            "runs_compared": 0,
            "oldest_run_id": "",
            "latest_run_id": "",
        },
        "run_metrics": [],
        "changes": {
            "input_items": 0,
            "processed_signals": 0,
            "high_priority_signals": 0,
            "fallback_count": 0,
            "high_priority_direction": "insufficient_history",
        },
        "frequent_categories": [],
        "repeated_keywords": [],
        "new_high_priority_signals": [],
        "high_priority_series": [],
        "pm_interpretation": "Not enough history yet. Run SignalPilot at least twice to compare trend movement.",
        "recommended_actions": ["Run the pipeline regularly to build a usable monitoring history."],
    }


def _series_delta(records: list[dict[str, Any]], key: str) -> int:
    if len(records) < 2:
        return 0
    return int(records[-1].get(key, 0)) - int(records[0].get(key, 0))


def _direction(records: list[dict[str, Any]], key: str) -> str:
    delta = _series_delta(records, key)
    if len(records) < 2:
        return "insufficient_history"
    if delta > 0:
        return "rising"
    if delta < 0:
        return "falling"
    return "stable"


def _high_priority_titles(report: dict[str, Any] | None) -> list[str]:
    if not report:
        return []
    return [
        signal.get("title", "")
        for signal in report.get("top_signals", [])
        if signal.get("priority") == "high" and signal.get("title")
    ]


def _keywords(text: str) -> list[str]:
    words = re.findall(r"[A-Za-z][A-Za-z0-9-]{2,}", text.lower())
    return [word for word in words if word not in STOPWORDS]


def _pm_interpretation(records: list[dict[str, Any]], categories: Counter, keywords: Counter) -> str:
    direction = _direction(records, "high_priority_signals")
    category = categories.most_common(1)[0][0] if categories else "unknown"
    keyword = keywords.most_common(1)[0][0] if keywords else "none"
    if direction == "rising":
        return f"High-priority signals are rising. PMs should review {category} items and monitor repeated '{keyword}' themes."
    if direction == "falling":
        return f"High-priority signals are falling. PMs can check whether source coverage changed or whether the topic is cooling."
    if direction == "stable":
        return f"High-priority signal volume is stable. PMs should focus on repeated {category} themes and validate whether '{keyword}' remains strategically important."
    return "Not enough history yet. Build more runs before making trend decisions."


def _recommended_actions(categories: Counter, keywords: Counter, new_titles: list[str]) -> list[str]:
    actions = [
        "Review repeated categories and decide whether the monitoring topic should be narrowed.",
        "Compare repeated keywords with current product roadmap assumptions.",
    ]
    if new_titles:
        actions.append("Investigate the newest high-priority signals and add them to the next PM review.")
    if categories:
        actions.append(f"Create a focused watchlist for `{categories.most_common(1)[0][0]}` signals.")
    if keywords:
        actions.append(f"Track whether `{keywords.most_common(1)[0][0]}` continues to appear in future runs.")
    return actions


def _bullet_count(label: str, count: int) -> str:
    return f"- {label}: {count}"

