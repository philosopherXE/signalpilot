"""Filtering preset helpers for SignalPilot."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

from .config import get_mock_model, load_config, load_json, write_json
from .filtering import apply_filters, build_source_governance
from .mock_ai import process_item
from .models import RawItem


class PresetError(ValueError):
    """Raised when a filtering preset cannot be found or used."""


def load_filter_presets(project_root: Path) -> list[dict[str, Any]]:
    path = project_root / "data" / "filter_presets.json"
    data = load_json(path)
    if not isinstance(data, list):
        raise PresetError("data/filter_presets.json must contain a list of presets.")
    return data


def get_filter_preset(project_root: Path, preset_id: str) -> dict[str, Any]:
    for preset in load_filter_presets(project_root):
        if preset.get("id") == preset_id:
            return preset
    available = ", ".join(preset.get("id", "") for preset in load_filter_presets(project_root))
    raise PresetError(f"Unknown filtering preset: {preset_id}. Available presets: {available}")


def apply_filter_preset(config: dict[str, Any], preset: dict[str, Any] | None) -> dict[str, Any]:
    updated = deepcopy(config)
    if not preset:
        updated["active_preset"] = default_preset_summary()
        return updated
    filtering = preset.get("filtering")
    if not isinstance(filtering, dict):
        raise PresetError(f"Filtering preset {preset.get('id')} is missing a filtering object.")
    updated["filtering"] = deepcopy(filtering)
    updated["active_preset"] = preset_summary(preset)
    return updated


def preset_summary(preset: dict[str, Any]) -> dict[str, str]:
    return {
        "preset_id": str(preset.get("id", "")),
        "preset_name": str(preset.get("name", "")),
        "preset_description": str(preset.get("description", "")),
        "recommended_use_case": str(preset.get("recommended_use_case", "")),
    }


def default_preset_summary() -> dict[str, str]:
    return {
        "preset_id": "default",
        "preset_name": "默认筛选策略",
        "preset_description": "使用 data/config.example.json 中的默认 filtering 配置。",
        "recommended_use_case": "适合日常轻量监测和本地验证。",
    }


def compare_filter_presets(project_root: Path) -> dict[str, Any]:
    config = load_config(project_root)
    raw_items = [
        RawItem.from_dict(item)
        for item in load_json(project_root / "data" / "mock" / "raw_items.json")
    ]

    from .pipeline import deduplicate_normalized_items, normalize_raw_item

    normalized = [normalize_raw_item(item, index) for index, item in enumerate(raw_items, start=1)]
    normalized, _ = deduplicate_normalized_items(normalized, warnings=[])
    presets = load_filter_presets(project_root)
    results = []
    for preset in presets:
        preset_config = apply_filter_preset(config, preset)
        filter_result = apply_filters(normalized, preset_config.get("filtering", {}))
        source_governance = build_source_governance(normalized, filter_result.kept_items)
        signals = [
            process_item(item, index, get_mock_model(preset_config))
            for index, item in enumerate(filter_result.kept_items, start=1)
        ]
        sorted_signals = sorted(signals, key=lambda signal: signal.scores["total"], reverse=True)
        results.append(
            {
                **preset_summary(preset),
                "filtering": filter_result.filter_stats,
                "source_governance": source_governance,
                "high_priority_signal_count": sum(1 for signal in signals if signal.priority == "high"),
                "top_signal_titles": [signal.title for signal in sorted_signals[:3]],
                "matched_keywords": _matched_keywords(filter_result.kept_items),
                "product_interpretation": _preset_interpretation(preset, filter_result.filter_stats, sorted_signals),
            }
        )

    comparison = {
        "title": "SignalPilot 主题策略预设对比",
        "mode": "mock",
        "input_item_count": len(raw_items),
        "presets_compared": len(results),
        "results": results,
        "summary": _comparison_summary(results),
    }
    outputs = write_preset_comparison(project_root, comparison)
    comparison["outputs"] = {key: str(value) for key, value in outputs.items()}
    return comparison


def write_preset_comparison(project_root: Path, comparison: dict[str, Any]) -> dict[str, Path]:
    json_path = project_root / "data" / "generated" / "preset_comparison.json"
    web_path = project_root / "web" / "preset_comparison.json"
    markdown_path = project_root / "reports" / "preset_comparison.md"
    write_json(json_path, comparison)
    write_json(web_path, comparison)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(render_preset_comparison_markdown(comparison), encoding="utf-8")
    return {
        "json": json_path,
        "web": web_path,
        "markdown": markdown_path,
    }


def render_preset_comparison_markdown(comparison: dict[str, Any]) -> str:
    lines = [
        f"# {comparison.get('title', 'SignalPilot 主题策略预设对比')}",
        "",
        f"- 对比模式：{comparison.get('mode', 'mock')}",
        f"- 输入条目：{comparison.get('input_item_count', 0)}",
        f"- 对比预设数：{comparison.get('presets_compared', 0)}",
        "",
        "## 对比结论",
        "",
        comparison.get("summary", "暂无对比结论。"),
        "",
        "## 各预设结果",
        "",
    ]
    for result in comparison.get("results", []):
        filtering = result.get("filtering", {})
        source_counts = filtering.get("source_counts_after_filter", {})
        lines.extend(
            [
                f"### {result.get('preset_name')}（{result.get('preset_id')}）",
                "",
                f"- 说明：{result.get('preset_description')}",
                f"- 推荐场景：{result.get('recommended_use_case')}",
                f"- 筛选前数量：{filtering.get('items_before_filter', 0)}",
                f"- 筛选后数量：{filtering.get('items_after_filter', 0)}",
                f"- 过滤数量：{filtering.get('filtered_out', 0)}",
                f"- 高优先级信号数：{result.get('high_priority_signal_count', 0)}",
                f"- 保留来源分布：{_format_counts(source_counts)}",
                f"- 命中关键词：{', '.join(result.get('matched_keywords', [])) or '-'}",
                f"- Top signal：{'; '.join(result.get('top_signal_titles', [])) or '-'}",
                f"- 产品解读：{result.get('product_interpretation', '')}",
                "",
            ]
        )
    return "\n".join(lines)


def _matched_keywords(items: list[Any]) -> list[str]:
    keywords: list[str] = []
    for item in items:
        keywords.extend(getattr(item, "matched_keywords", []))
    return sorted(set(keywords))


def _preset_interpretation(preset: dict[str, Any], stats: dict[str, Any], sorted_signals: list[Any]) -> str:
    kept = stats.get("items_after_filter", 0)
    filtered = stats.get("filtered_out", 0)
    if kept == 0:
        return "这套策略过窄，当前样本没有保留信号，适合继续放宽关键词或类别。"
    if preset.get("id") == "broad_watch":
        return f"该策略保留 {kept} 条、过滤 {filtered} 条，适合探索新趋势，但需要人工复核避免主题过散。"
    if preset.get("id") == "ai_coding_tools":
        return f"该策略保留 {kept} 条 AI 编程工具相关信号，适合竞品和开发者工作流跟踪。"
    if preset.get("id") == "product_ops":
        return f"该策略保留 {kept} 条偏产品/运营的信号，更适合增长、用户反馈和定价讨论。"
    top = sorted_signals[0].title if sorted_signals else "暂无 top signal"
    return f"该策略保留 {kept} 条，当前最靠前信号是：{top}。"


def _comparison_summary(results: list[dict[str, Any]]) -> str:
    if not results:
        return "没有可对比的 preset。"
    widest = max(results, key=lambda item: item.get("filtering", {}).get("items_after_filter", 0))
    narrowest = min(results, key=lambda item: item.get("filtering", {}).get("items_after_filter", 0))
    return (
        f"{widest.get('preset_name')}保留条目最多，适合宽松观察；"
        f"{narrowest.get('preset_name')}保留条目最少，适合更聚焦的监测任务。"
        "不同 preset 的差异主要来自关键词强制命中、类别范围、可信度阈值和来源权重。"
    )


def _format_counts(counts: Any) -> str:
    if not isinstance(counts, dict) or not counts:
        return "-"
    return ", ".join(f"{key}: {value}" for key, value in counts.items())


def _preset_interpretation(preset: dict[str, Any], stats: dict[str, Any], sorted_signals: list[Any]) -> str:
    kept = stats.get("items_after_filter", 0)
    filtered = stats.get("filtered_out", 0)
    preset_id = preset.get("id")
    if kept == 0:
        return "This preset kept no signals in the current sample; review keywords, categories, or source coverage."
    if preset_id == "broad_watch":
        return f"broad_watch kept {kept} signals and filtered {filtered}; useful for loose trend observation with manual review."
    if preset_id == "ai_coding_tools":
        return f"ai_coding_tools kept {kept} high-relevance AI coding/tooling signals; best for the formal product intelligence daily report."
    if preset_id == "product_ops":
        return f"product_ops kept {kept} product/operations oriented signals; best for growth, pricing, user feedback, and product strategy."
    if preset_id == "community_exploration":
        return (
            f"community_exploration kept {kept} community exploration signals; useful for HN/Dev.to weak signals, "
            "developer feedback, and early discussion. It should supplement, not replace, ai_coding_tools."
        )
    top = sorted_signals[0].title if sorted_signals else "No top signal"
    return f"{preset_id or 'custom'} kept {kept} signals; current leading signal: {top}."


def _comparison_summary(results: list[dict[str, Any]]) -> str:
    if not results:
        return "No presets were available for comparison."
    widest = max(results, key=lambda item: item.get("filtering", {}).get("items_after_filter", 0))
    narrowest = min(results, key=lambda item: item.get("filtering", {}).get("items_after_filter", 0))
    summary = (
        f"{widest.get('preset_id')} kept the most items and is better for broad observation; "
        f"{narrowest.get('preset_id')} kept the fewest items and is better for focused monitoring. "
        "Preset differences come from keyword matching, enabled categories, credibility thresholds, and source weighting."
    )
    if any(result.get("preset_id") == "community_exploration" for result in results):
        summary += (
            " ai_coding_tools remains the formal high-relevance daily-report preset; "
            "community_exploration is a supplemental community weak-signal view, not a default replacement."
        )
    return summary
