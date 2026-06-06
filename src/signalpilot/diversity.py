"""Source diversity diagnostics for SignalPilot reports."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from .config import write_json


def build_source_diversity_diagnosis(trend_report: dict[str, Any], top_limit: int = 5) -> dict[str, Any]:
    top_signals = [item for item in trend_report.get("top_signals", []) if isinstance(item, dict)][:top_limit]
    processed_signals = _processed_pool(trend_report)
    run_summary = trend_report.get("run_summary", {})
    source_governance = run_summary.get("source_governance", {})
    processed_type_counts = _processed_type_counts(processed_signals, source_governance)
    processed_name_counts = _processed_name_counts(processed_signals, source_governance)
    top_type_counts = Counter(_source_type(signal) for signal in top_signals if _source_type(signal))
    top_name_counts = Counter(_source_name(signal) for signal in top_signals if _source_name(signal))
    dominant_type, dominant_type_count = _most_common(top_type_counts)
    dominant_name, dominant_name_count = _most_common(top_name_counts)
    top_count = len(top_signals)
    dominant_ratio = round(dominant_name_count / top_count, 3) if top_count else 0.0
    processed_types = set(processed_type_counts)
    top_types = set(top_type_counts)
    missing_source_types = sorted(source_type for source_type in processed_types if source_type not in top_types)
    warnings = _build_warnings(top_count, dominant_name, dominant_ratio, missing_source_types)
    suggested_actions = _build_suggested_actions(warnings, missing_source_types)

    return {
        "report_id": trend_report.get("report_id", ""),
        "generated_at": trend_report.get("generated_at", ""),
        "top_limit": top_limit,
        "processed_signal_count": int(run_summary.get("processed_signal_count", trend_report.get("processed_signal_count", len(processed_signals))) or 0),
        "top_signal_count": top_count,
        "processed_source_type_distribution": dict(processed_type_counts),
        "processed_source_name_distribution": dict(processed_name_counts),
        "top_source_type_distribution": dict(top_type_counts),
        "top_source_name_distribution": dict(top_name_counts),
        "dominant_source_type": dominant_type,
        "dominant_source_name": dominant_name,
        "top_source_concentration": dominant_ratio,
        "missing_source_types_in_top_signals": missing_source_types,
        "diversity_warning": " ".join(warnings),
        "warnings": warnings,
        "suggested_actions": suggested_actions,
        "diagnosis_note": "This diagnostic observes source concentration only; it does not change ranking or enforce source quotas.",
    }


def write_source_diversity_diagnosis(project_root: Path, diagnosis: dict[str, Any]) -> dict[str, Path]:
    json_path = project_root / "data" / "generated" / "source_diversity_diagnosis.json"
    web_path = project_root / "web" / "source_diversity_diagnosis.json"
    markdown_path = project_root / "reports" / "source_diversity_diagnosis.md"
    write_json(json_path, diagnosis)
    write_json(web_path, diagnosis)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(render_source_diversity_markdown(diagnosis), encoding="utf-8")
    return {"json": json_path, "web": web_path, "markdown": markdown_path}


def generate_source_diversity_diagnosis(project_root: Path, trend_report: dict[str, Any]) -> dict[str, Path]:
    return write_source_diversity_diagnosis(project_root, build_source_diversity_diagnosis(trend_report))


def render_source_diversity_markdown(diagnosis: dict[str, Any]) -> str:
    lines = [
        "# SignalPilot 来源多样性诊断",
        "",
        f"- Report ID: `{diagnosis.get('report_id') or '-'}`",
        f"- Top signal count: {diagnosis.get('top_signal_count', 0)}",
        f"- Dominant source type: {diagnosis.get('dominant_source_type') or '-'}",
        f"- Dominant source name: {diagnosis.get('dominant_source_name') or '-'}",
        f"- Top source concentration: {diagnosis.get('top_source_concentration', 0)}",
        f"- Missing source types in top signals: {_format_list(diagnosis.get('missing_source_types_in_top_signals', []))}",
        "",
        "## Distributions",
        "",
        f"- Processed source types: {_format_counts(diagnosis.get('processed_source_type_distribution', {}))}",
        f"- Top source types: {_format_counts(diagnosis.get('top_source_type_distribution', {}))}",
        f"- Processed source names: {_format_counts(diagnosis.get('processed_source_name_distribution', {}))}",
        f"- Top source names: {_format_counts(diagnosis.get('top_source_name_distribution', {}))}",
        "",
        "## Warnings",
        "",
    ]
    warnings = diagnosis.get("warnings", [])
    if warnings:
        lines.extend(f"- {warning}" for warning in warnings)
    else:
        lines.append("- No obvious source concentration risk in top signals.")
    lines.extend(["", "## Suggested Actions", ""])
    for action in diagnosis.get("suggested_actions", []):
        lines.append(f"- {action}")
    lines.append("")
    lines.append(diagnosis.get("diagnosis_note", ""))
    lines.append("")
    return "\n".join(lines)


def _processed_pool(trend_report: dict[str, Any]) -> list[dict[str, Any]]:
    for key in ["processed_signal_summaries", "processed_signals", "signals"]:
        value = trend_report.get(key)
        if isinstance(value, list) and value:
            return [item for item in value if isinstance(item, dict)]
    return [item for item in trend_report.get("top_signals", []) if isinstance(item, dict)]


def _processed_type_counts(processed_signals: list[dict[str, Any]], source_governance: dict[str, Any]) -> Counter[str]:
    counts = Counter(_source_type(signal) for signal in processed_signals if _source_type(signal))
    governance_counts = source_governance.get("source_counts_after_filter", {})
    if isinstance(governance_counts, dict):
        for key, value in governance_counts.items():
            counts[str(key)] = max(counts.get(str(key), 0), _int(value))
    return counts


def _processed_name_counts(processed_signals: list[dict[str, Any]], source_governance: dict[str, Any]) -> Counter[str]:
    counts = Counter(_source_name(signal) for signal in processed_signals if _source_name(signal))
    governance_counts = source_governance.get("source_name_counts_after_filter", {})
    if isinstance(governance_counts, dict):
        for key, value in governance_counts.items():
            counts[str(key)] = max(counts.get(str(key), 0), _int(value))
    return counts


def _source_type(signal: dict[str, Any]) -> str:
    source = signal.get("source", {}) if isinstance(signal.get("source"), dict) else {}
    return str(signal.get("source_type") or source.get("type") or "")


def _source_name(signal: dict[str, Any]) -> str:
    source = signal.get("source", {}) if isinstance(signal.get("source"), dict) else {}
    return str(signal.get("source_name") or source.get("name") or "")


def _most_common(counts: Counter[str]) -> tuple[str, int]:
    if not counts:
        return "", 0
    return counts.most_common(1)[0]


def _build_warnings(top_count: int, dominant_name: str, dominant_ratio: float, missing_source_types: list[str]) -> list[str]:
    warnings: list[str] = []
    if top_count and dominant_name and dominant_ratio > 0.8:
        warnings.append(f"Top signals 来源集中度较高：{dominant_name} 占比 {dominant_ratio}。")
    if missing_source_types:
        warnings.append(f"存在已保留但未进入 top signals 的来源类型：{', '.join(missing_source_types)}。")
    return warnings


def _build_suggested_actions(warnings: list[str], missing_source_types: list[str]) -> list[str]:
    if not warnings:
        return ["继续观察当前 preset，不需要立即调整排序。"]
    actions = [
        "先补充分层来源人工评估，确认非 top 来源的摘要质量和行动建议质量。",
        "暂不强制改变排序；如果多轮真实报告持续集中，再考虑微调 source_weight 或 preset。",
    ]
    if missing_source_types:
        actions.append(f"重点抽样核验 {', '.join(missing_source_types)}，判断缺席是质量不足还是排序权重偏低。")
    return actions


def _format_counts(value: Any) -> str:
    if isinstance(value, dict) and value:
        return ", ".join(f"{key}: {count}" for key, count in value.items())
    return "-"


def _format_list(value: Any) -> str:
    if isinstance(value, list) and value:
        return ", ".join(str(item) for item in value)
    return "-"


def _int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0
