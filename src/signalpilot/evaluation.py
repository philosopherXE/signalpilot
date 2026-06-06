"""Manual quality evaluation helpers for SignalPilot."""

from __future__ import annotations

import csv
from pathlib import Path
from statistics import mean
from typing import Any

from .config import load_json, write_json


EVALUATION_FIELDS = [
    "review_type",
    "run_id",
    "signal_id",
    "source_type",
    "source_name",
    "original_title",
    "url",
    "category",
    "ai_score",
    "source_credibility",
    "relevance_score",
    "matched_keywords",
    "evidence_status",
    "actual_ai_mode",
    "signal_ai_mode",
    "sampling_reason",
    "source_rank_in_report",
    "is_top_signal",
    "zh_summary",
    "zh_impact",
    "suggested_follow_up",
    "ai_priority",
    "reason_not_top",
    "human_relevance_score",
    "human_summary_accuracy",
    "human_actionability",
    "human_priority",
    "human_comment",
    "should_have_entered_top",
    "reason_not_top_comment",
]


def generate_evaluation_template(project_root: Path, trend_report_data: dict[str, Any]) -> dict[str, Path]:
    evaluation_dir = project_root / "data" / "evaluation"
    csv_path = evaluation_dir / "latest_evaluation_template.csv"
    json_path = evaluation_dir / "latest_evaluation_template.json"
    stratified_csv_path = evaluation_dir / "source_stratified_evaluation_template.csv"
    stratified_json_path = evaluation_dir / "source_stratified_evaluation_template.json"

    rows = build_evaluation_rows(trend_report_data)
    stratified_rows = build_source_stratified_evaluation_rows(trend_report_data)

    _write_csv(csv_path, rows)
    write_json(json_path, rows)
    _write_csv(stratified_csv_path, stratified_rows)
    write_json(stratified_json_path, stratified_rows)
    return {
        "csv": csv_path,
        "json": json_path,
        "source_stratified_csv": stratified_csv_path,
        "source_stratified_json": stratified_json_path,
    }


def generate_hacker_news_cross_run_evaluation_template(
    project_root: Path,
    max_runs: int = 3,
    max_per_run: int = 3,
) -> dict[str, Path]:
    rows = build_hacker_news_cross_run_rows(project_root, max_runs=max_runs, max_per_run=max_per_run)
    evaluation_dir = project_root / "data" / "evaluation"
    csv_path = evaluation_dir / "hacker_news_cross_run_evaluation_template.csv"
    json_path = evaluation_dir / "hacker_news_cross_run_evaluation_template.json"
    _write_csv(csv_path, rows)
    write_json(json_path, rows)
    return {"csv": csv_path, "json": json_path}


def build_hacker_news_cross_run_rows(project_root: Path, max_runs: int = 3, max_per_run: int = 3) -> list[dict[str, Any]]:
    reports = load_recent_formal_acceptance_reports(project_root, limit=max_runs)
    rows: list[dict[str, Any]] = []
    for report in reports:
        run_id = _run_id(report)
        actual_ai_mode = _actual_ai_mode(report)
        top_ids = {str(signal.get("signal_id", "")) for signal in report.get("top_signals", []) if isinstance(signal, dict)}
        hn_signals = [
            signal
            for signal in _processed_signal_pool(report)
            if _signal_source_type(signal) == "hacker_news" and str(signal.get("signal_id", "")) not in top_ids
        ]
        selected = _select_hn_samples(hn_signals, max_per_run=max_per_run)
        top_threshold = _top_score_threshold(report)
        for signal in selected:
            row = _evaluation_row(
                signal,
                run_id,
                actual_ai_mode,
                review_type="hacker_news_cross_run_review",
                sampling_reason="hn_highest_processed_not_top",
                source_rank_in_report="",
                is_top_signal=False,
            )
            row["reason_not_top"] = _reason_not_top(signal, top_threshold)
            rows.append(row)
    return rows


def load_recent_formal_acceptance_reports(project_root: Path, limit: int = 3) -> list[dict[str, Any]]:
    batch_path = project_root / "data" / "generated" / "acceptance_batch.json"
    reports: list[dict[str, Any]] = []
    if batch_path.exists():
        batch = load_json(batch_path)
        runs = batch.get("runs", []) if isinstance(batch, dict) else []
        for run in runs:
            if not _is_acceptance_run_record(run):
                continue
            run_id = str(run.get("run_id") or "")
            report_path = project_root / "data" / "history" / f"trend_report_{run_id}.json"
            if report_path.exists():
                report = load_json(report_path)
                if _is_formal_live_api_report(report):
                    reports.append(report)
            if len(reports) >= limit:
                return reports

    index_path = project_root / "data" / "history" / "index.json"
    if not index_path.exists():
        return reports[:limit]
    history = load_json(index_path)
    if not isinstance(history, list):
        return reports[:limit]
    seen = {_run_id(report) for report in reports}
    for item in history:
        run_id = str(item.get("run_id") or "")
        if not run_id or run_id in seen:
            continue
        report_path = project_root / str(item.get("json_archive_path") or "")
        if not report_path.exists():
            continue
        report = load_json(report_path)
        if _is_formal_live_api_report(report):
            reports.append(report)
            seen.add(run_id)
        if len(reports) >= limit:
            break
    return reports[:limit]


def build_evaluation_rows(trend_report_data: dict[str, Any]) -> list[dict[str, Any]]:
    run_id = _run_id(trend_report_data)
    actual_ai_mode = _actual_ai_mode(trend_report_data)
    rows: list[dict[str, Any]] = []
    for index, signal in enumerate(trend_report_data.get("top_signals", []), start=1):
        rows.append(
            _evaluation_row(
                signal,
                run_id,
                actual_ai_mode,
                review_type="top_signal_review",
                sampling_reason="top_signal_rank",
                source_rank_in_report=index,
                is_top_signal=True,
            )
        )
    return rows


def build_source_stratified_evaluation_rows(
    trend_report_data: dict[str, Any],
    max_per_source_type: int = 2,
) -> list[dict[str, Any]]:
    run_id = _run_id(trend_report_data)
    actual_ai_mode = _actual_ai_mode(trend_report_data)
    top_signals = [item for item in trend_report_data.get("top_signals", []) if isinstance(item, dict)]
    top_ids = {str(signal.get("signal_id", "")) for signal in top_signals}
    top_rank = {str(signal.get("signal_id", "")): index for index, signal in enumerate(top_signals, start=1)}
    pool = _processed_signal_pool(trend_report_data)

    by_source_type: dict[str, list[dict[str, Any]]] = {}
    for signal in pool:
        source_type = _signal_source_type(signal)
        if source_type:
            by_source_type.setdefault(source_type, []).append(signal)

    rows: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for source_type in sorted(by_source_type):
        source_signals = sorted(by_source_type[source_type], key=_signal_sort_score, reverse=True)
        top_for_source = [signal for signal in source_signals if str(signal.get("signal_id", "")) in top_ids]
        supplement_for_source = [signal for signal in source_signals if str(signal.get("signal_id", "")) not in top_ids]
        selected: list[dict[str, Any]] = []
        for signal in top_for_source + supplement_for_source:
            signal_id = str(signal.get("signal_id", ""))
            if signal_id in seen_ids:
                continue
            selected.append(signal)
            seen_ids.add(signal_id)
            if len(selected) >= max_per_source_type:
                break
        for signal in selected:
            signal_id = str(signal.get("signal_id", ""))
            is_top = signal_id in top_ids
            rows.append(
                _evaluation_row(
                    signal,
                    run_id,
                    actual_ai_mode,
                    review_type="source_stratified_review",
                    sampling_reason="top_signal_by_source" if is_top else "source_coverage_supplement",
                    source_rank_in_report=top_rank.get(signal_id, ""),
                    is_top_signal=is_top,
                )
            )
    return rows


def summarize_evaluation(project_root: Path, evaluation_file: Path | None = None) -> dict[str, Path]:
    evaluation_path = evaluation_file or project_root / "data" / "evaluation" / "latest_evaluation_template.csv"
    if not evaluation_path.is_absolute():
        evaluation_path = project_root / evaluation_path
    rows = read_evaluation_csv(evaluation_path)
    summary = build_evaluation_summary(rows, evaluation_path)
    return write_evaluation_summary(project_root, summary)


def is_formal_acceptance_for_quality_review(
    trend_report: dict[str, Any],
    regression_check: dict[str, Any] | None = None,
) -> tuple[bool, list[str]]:
    run_summary = trend_report.get("run_summary", {})
    ai_summary = run_summary.get("ai", {})
    check = regression_check or {}
    blockers: list[str] = []

    if check and check.get("acceptance_success") is not True:
        blockers.append("regression_check.acceptance_success is not true")
    if run_summary.get("actual_mode") != "live":
        blockers.append(f"actual_mode is {run_summary.get('actual_mode') or '-'}, expected live")
    if ai_summary.get("actual_ai_mode") != "api":
        blockers.append(f"actual_ai_mode is {ai_summary.get('actual_ai_mode') or '-'}, expected api")
    if run_summary.get("data_fallback_used"):
        blockers.append("data_fallback_used=true")
    if run_summary.get("ai_fallback_used"):
        blockers.append("ai_fallback_used=true")
    if int(ai_summary.get("api_fallback_count", run_summary.get("api_fallback_count", 0)) or 0) != 0:
        blockers.append("api_fallback_count is not 0")
    if ai_summary.get("debug_partial_run") or run_summary.get("debug_partial_run"):
        blockers.append("debug_partial_run=true")

    return not blockers, blockers


def read_evaluation_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        return [dict(row) for row in reader]


def build_evaluation_summary(rows: list[dict[str, str]], source_file: Path | None = None) -> dict[str, Any]:
    evaluated = [row for row in rows if _is_evaluated(row)]
    total_review_type_counts = _review_type_counts(rows)
    evaluated_review_type_counts = _review_type_counts(evaluated)
    total_source_type_counts = _source_type_counts(rows)
    evaluated_source_type_counts = _source_type_counts(evaluated)
    if not evaluated:
        return {
            "source_file": str(source_file) if source_file else "",
            "total_signals": len(rows),
            "evaluated_signal_count": 0,
            "total_review_type_counts": total_review_type_counts,
            "evaluated_review_type_counts": evaluated_review_type_counts,
            "total_source_type_counts": total_source_type_counts,
            "evaluated_source_type_counts": evaluated_source_type_counts,
            "source_type_summary": {},
            "status": "尚未填写人工评价",
            "average_relevance": None,
            "average_summary_accuracy": None,
            "average_actionability": None,
            "human_high_priority_count": 0,
            "ai_high_priority_count": sum(1 for row in rows if row.get("ai_priority") == "high"),
            "ai_human_high_priority_agreement": None,
            "human_priority_distribution": {},
            "should_have_entered_top_count": 0,
            "worth_opening_original_yes_count": 0,
            "adds_new_perspective_average": None,
            "follow_up_useful_average": None,
            "community_supplement_keep_recommendation": False,
            "hacker_news_undervaluation_signal": False,
            "low_score_signals": [],
            "recommendations": ["请先在 data/evaluation/latest_evaluation_template.csv 中填写人工评价字段。"],
        }

    relevance_scores = [_score(row.get("human_relevance_score")) for row in evaluated]
    summary_scores = [_score(row.get("human_summary_accuracy")) for row in evaluated]
    actionability_scores = [_score(row.get("human_actionability")) for row in evaluated]
    ai_high_ids = {row.get("signal_id") for row in rows if row.get("ai_priority") == "high"}
    human_high_ids = {row.get("signal_id") for row in evaluated if row.get("human_priority") == "high"}
    low_score_signals = [
        _low_score_signal(row)
        for row in evaluated
        if _has_traditional_quality_scores(row)
        and min(_score(row.get("human_relevance_score")), _score(row.get("human_summary_accuracy")), _score(row.get("human_actionability"))) <= 2
    ]
    agreement = len(ai_high_ids & human_high_ids) / len(ai_high_ids | human_high_ids) if (ai_high_ids | human_high_ids) else None
    should_have_entered_top_count = _should_have_entered_top_count(evaluated)
    worth_opening_yes_count = _worth_opening_original_yes_count(evaluated)
    adds_new_perspective_average = _rounded_mean([_score(row.get("adds_new_perspective")) for row in evaluated])
    follow_up_useful_average = _rounded_mean([_score(row.get("follow_up_useful")) for row in evaluated])
    supplement_keep_recommendation = _community_supplement_keep_recommendation(
        evaluated,
        worth_opening_yes_count,
        adds_new_perspective_average,
        follow_up_useful_average,
    )
    average_relevance = _rounded_mean(relevance_scores)
    average_summary_accuracy = _rounded_mean(summary_scores)
    average_actionability = _rounded_mean(actionability_scores)
    return {
        "source_file": str(source_file) if source_file else "",
        "total_signals": len(rows),
        "evaluated_signal_count": len(evaluated),
        "total_review_type_counts": total_review_type_counts,
        "evaluated_review_type_counts": evaluated_review_type_counts,
        "total_source_type_counts": total_source_type_counts,
        "evaluated_source_type_counts": evaluated_source_type_counts,
        "source_type_summary": _source_type_summary(evaluated),
        "status": "已生成质量评估汇总",
        "average_relevance": average_relevance,
        "average_summary_accuracy": average_summary_accuracy,
        "average_actionability": average_actionability,
        "human_high_priority_count": len(human_high_ids),
        "ai_high_priority_count": len(ai_high_ids),
        "ai_human_high_priority_agreement": round(agreement, 3) if agreement is not None else None,
        "human_priority_distribution": _human_priority_distribution(evaluated),
        "should_have_entered_top_count": should_have_entered_top_count,
        "worth_opening_original_yes_count": worth_opening_yes_count,
        "adds_new_perspective_average": adds_new_perspective_average,
        "follow_up_useful_average": follow_up_useful_average,
        "community_supplement_keep_recommendation": supplement_keep_recommendation,
        "hacker_news_undervaluation_signal": _hacker_news_undervaluation_signal(
            evaluated,
            average_relevance,
            average_actionability,
        ),
        "low_score_signals": low_score_signals,
        "recommendations": build_quality_recommendations(
            relevance_scores,
            summary_scores,
            actionability_scores,
            low_score_signals,
            round(agreement, 3) if agreement is not None else None,
            evaluated_review_type_counts,
            should_have_entered_top_count,
            worth_opening_yes_count,
            adds_new_perspective_average,
            follow_up_useful_average,
            supplement_keep_recommendation,
        ),
    }


def write_evaluation_summary(project_root: Path, summary: dict[str, Any]) -> dict[str, Path]:
    json_path = project_root / "data" / "generated" / "evaluation_summary.json"
    web_path = project_root / "web" / "evaluation_summary.json"
    markdown_path = project_root / "reports" / "evaluation_summary.md"
    write_json(json_path, summary)
    write_json(web_path, summary)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(render_evaluation_summary_markdown(summary), encoding="utf-8")
    return {"json": json_path, "web": web_path, "markdown": markdown_path}


def render_evaluation_summary_markdown(summary: dict[str, Any]) -> str:
    lines = [
        "# SignalPilot 人工质量评估汇总",
        "",
        f"- 评估文件：{summary.get('source_file') or '-'}",
        f"- 状态：{summary.get('status')}",
        f"- 信号总数：{summary.get('total_signals', 0)}",
        f"- 已评价信号数：{summary.get('evaluated_signal_count', 0)}",
        f"- 评估口径：{_format_counts(summary.get('evaluated_review_type_counts', {}))}",
        f"- 平均相关性：{_format_optional(summary.get('average_relevance'))}",
        f"- 平均摘要准确性：{_format_optional(summary.get('average_summary_accuracy'))}",
        f"- 平均行动建议可执行性：{_format_optional(summary.get('average_actionability'))}",
        f"- 人工高优先级数量：{summary.get('human_high_priority_count', 0)}",
        f"- AI 高优先级数量：{summary.get('ai_high_priority_count', 0)}",
        f"- AI / 人工高优先级一致度：{_format_optional(summary.get('ai_human_high_priority_agreement'))}",
        f"- Human priority distribution: {_format_counts(summary.get('human_priority_distribution', {}))}",
        f"- should_have_entered_top=true: {summary.get('should_have_entered_top_count', 0)}",
        f"- worth_opening_original=yes: {summary.get('worth_opening_original_yes_count', 0)}",
        f"- adds_new_perspective 平均分：{_format_optional(summary.get('adds_new_perspective_average'))}",
        f"- follow_up_useful 平均分：{_format_optional(summary.get('follow_up_useful_average'))}",
        f"- Community supplement keep recommendation: {summary.get('community_supplement_keep_recommendation', False)}",
        f"- Hacker News undervaluation signal: {summary.get('hacker_news_undervaluation_signal', False)}",
        "",
        "## 低分信号",
        "",
    ]
    low_score_signals = summary.get("low_score_signals", [])
    if low_score_signals:
        for signal in low_score_signals:
            lines.append(
                f"- {signal.get('signal_id')}｜{signal.get('title')}｜相关 {signal.get('human_relevance_score')}，摘要 {signal.get('human_summary_accuracy')}，行动 {signal.get('human_actionability')}｜{signal.get('human_comment')}"
            )
    else:
        lines.append("- 暂无低分信号。")
    source_type_summary = summary.get("source_type_summary", {})
    lines.extend(["", "## 按来源类型汇总", ""])
    if source_type_summary:
        for source_type, stats in source_type_summary.items():
            lines.append(
                f"- {source_type}: 样本 {stats.get('evaluated_signal_count', 0)}，"
                f"相关性 {stats.get('average_relevance')}，"
                f"摘要准确性 {stats.get('average_summary_accuracy')}，"
                f"行动建议可执行性 {stats.get('average_actionability')}，"
                f"值得打开原文 {stats.get('worth_opening_original_yes_count', 0)}，"
                f"新视角 {stats.get('adds_new_perspective_average')}，"
                f"follow-up 有用性 {stats.get('follow_up_useful_average')}，"
                f"人工 high {stats.get('human_high_priority_count', 0)}，"
                f"AI high {stats.get('ai_high_priority_count', 0)}"
            )
    else:
        lines.append("- 暂无按来源类型汇总；可使用 source_stratified_review 样本生成。")
    lines.extend(["", "## 优化建议", ""])
    for recommendation in summary.get("recommendations", []):
        lines.append(f"- {recommendation}")
    lines.append("")
    return "\n".join(lines)


def build_quality_recommendations(
    relevance_scores: list[int],
    summary_scores: list[int],
    actionability_scores: list[int],
    low_score_signals: list[dict[str, Any]],
    priority_agreement: float | None = None,
    review_type_counts: dict[str, int] | None = None,
    should_have_entered_top_count: int = 0,
    worth_opening_original_yes_count: int = 0,
    adds_new_perspective_average: float = 0.0,
    follow_up_useful_average: float = 0.0,
    community_supplement_keep_recommendation: bool = False,
) -> list[str]:
    recommendations: list[str] = []
    review_type_counts = review_type_counts or {}
    if review_type_counts.get("top_signal_review") and not review_type_counts.get("source_stratified_review"):
        recommendations.append("本次主要评估 top signals，能说明用户最先看到的内容质量，但不能代表所有来源质量。建议补充分层来源评估。")
    if review_type_counts.get("source_stratified_review"):
        recommendations.append("本次包含分层来源评估，可用于观察不同来源经过筛选和 AI 分析后的稳定性。")
    if review_type_counts.get("hacker_news_cross_run_review"):
        recommendations.append("本次包含 Hacker News 跨轮专项评估，可用于判断 HN 未进入 top signals 是质量问题还是排序/权重低估。")
        if should_have_entered_top_count >= 2 and _rounded_mean(relevance_scores) >= 4:
            recommendations.append("HN 可能存在被低估信号：建议先复核原文，再考虑轻量 source diversity 权重。")
        else:
            recommendations.append("HN 暂无足够证据支持立即调整 source_weighting；建议继续观察或扩大人工样本。")
    if review_type_counts.get("community_exploration_review"):
        recommendations.append(
            "Community exploration review is a supplemental weak-signal quality check; keep it separate from the formal ai_coding_tools daily-report ranking."
        )
        if _rounded_mean(relevance_scores) >= 3.5 and _rounded_mean(actionability_scores) >= 3.5 and should_have_entered_top_count >= 2:
            recommendations.append(
                "Community samples show enough value to consider a separate community weak-signal supplement section, without changing formal top-signal ranking."
            )
        else:
            recommendations.append(
                "Community samples are not strong enough for a formal-report supplement yet; keep community_exploration as an independent exploration preset."
            )
    if review_type_counts.get("community_supplement_review"):
        recommendations.append(
            "Community supplement review checks whether HN / Dev.to weak signals are worth opening as a separate exploration section; it must not change formal top_signals ranking."
        )
        if community_supplement_keep_recommendation:
            recommendations.append(
                "Keep the community weak-signal supplement as a stable optional section for community_exploration, while keeping it out of formal top_signals."
            )
        else:
            recommendations.append(
                "Community supplement evidence is not strong enough for a stable section yet; keep it as an experiment inside community_exploration."
            )
        recommendations.append(
            f"Supplement review metrics: worth_opening_original=yes {worth_opening_original_yes_count}, adds_new_perspective {adds_new_perspective_average}, follow_up_useful {follow_up_useful_average}."
        )
    has_traditional_scores = any(value > 0 for value in relevance_scores + summary_scores + actionability_scores)
    if has_traditional_scores and _rounded_mean(relevance_scores) < 3.5:
        recommendations.append("相关性偏低：建议收紧 preset 的 include_keywords、enabled_categories 或 min_source_credibility。")
    if has_traditional_scores and _rounded_mean(summary_scores) < 3.5:
        recommendations.append("摘要准确性偏低：建议优化 AI prompt，明确事实边界，区分原文事实、产品推断和建议动作。")
    if has_traditional_scores and _rounded_mean(actionability_scores) < 3.5:
        recommendations.append("行动建议可执行性偏低：建议收紧 suggested_follow_up，要求输出 1-3 天内可执行且能被验证的 PM 动作。")
    if priority_agreement is not None and priority_agreement < 0.6:
        recommendations.append("AI 与人工高优先级一致度偏低：建议复查 mock/API 评分阈值、preset 关键词命中和来源权重。")
    if low_score_signals:
        recommendations.append("存在低分信号：建议复查这些信号的来源、关键词命中和 AI 评分规则。")
    if not recommendations:
        recommendations.append("整体质量较稳定：可以继续用当前 preset，并扩大真实数据样本观察。")
    return recommendations


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=EVALUATION_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in EVALUATION_FIELDS})


def _evaluation_row(
    signal: dict[str, Any],
    run_id: str,
    actual_ai_mode: str,
    review_type: str,
    sampling_reason: str,
    source_rank_in_report: int | str,
    is_top_signal: bool,
) -> dict[str, Any]:
    source = signal.get("source", {}) if isinstance(signal.get("source"), dict) else {}
    processor = signal.get("processor", {}) if isinstance(signal.get("processor"), dict) else {}
    scores = signal.get("scores", {}) if isinstance(signal.get("scores"), dict) else {}
    return {
        "review_type": review_type,
        "run_id": run_id,
        "signal_id": signal.get("signal_id", ""),
        "source_type": signal.get("source_type") or source.get("type", ""),
        "source_name": signal.get("source_name") or source.get("name", ""),
        "original_title": signal.get("original_title") or signal.get("title", ""),
        "url": signal.get("url", ""),
        "category": signal.get("category", ""),
        "ai_score": signal.get("total_score", scores.get("total", "")),
        "source_credibility": signal.get("source_credibility", source.get("credibility", "")),
        "relevance_score": signal.get("relevance_score", ""),
        "matched_keywords": _join_list(signal.get("matched_keywords", [])),
        "evidence_status": signal.get("evidence_status", ""),
        "actual_ai_mode": actual_ai_mode,
        "signal_ai_mode": signal.get("processor_mode") or processor.get("mode", ""),
        "sampling_reason": sampling_reason,
        "source_rank_in_report": source_rank_in_report,
        "is_top_signal": str(bool(is_top_signal)).lower(),
        "zh_summary": signal.get("zh_summary") or signal.get("summary", ""),
        "zh_impact": signal.get("zh_impact") or signal.get("impact", ""),
        "suggested_follow_up": signal.get("suggested_follow_up") or signal.get("zh_suggested_follow_up", ""),
        "ai_priority": signal.get("priority", ""),
        "reason_not_top": signal.get("reason_not_top", ""),
        "human_relevance_score": "",
        "human_summary_accuracy": "",
        "human_actionability": "",
        "human_priority": "",
        "human_comment": "",
        "should_have_entered_top": "",
        "reason_not_top_comment": "",
    }


def _processed_signal_pool(trend_report_data: dict[str, Any]) -> list[dict[str, Any]]:
    for key in ["processed_signal_summaries", "processed_signals", "signals"]:
        value = trend_report_data.get(key)
        if isinstance(value, list) and value:
            return [item for item in value if isinstance(item, dict)]
    return [item for item in trend_report_data.get("top_signals", []) if isinstance(item, dict)]


def _signal_source_type(signal: dict[str, Any]) -> str:
    source = signal.get("source", {}) if isinstance(signal.get("source"), dict) else {}
    return str(signal.get("source_type") or source.get("type") or "")


def _signal_sort_score(signal: dict[str, Any]) -> float:
    scores = signal.get("scores", {}) if isinstance(signal.get("scores"), dict) else {}
    for key in ["total_score", "ai_score"]:
        try:
            return float(signal.get(key))
        except (TypeError, ValueError):
            pass
    try:
        return float(scores.get("total", 0))
    except (TypeError, ValueError):
        return 0.0


def _select_hn_samples(signals: list[dict[str, Any]], max_per_run: int) -> list[dict[str, Any]]:
    return sorted(signals, key=_signal_sort_score, reverse=True)[:max_per_run]


def _top_score_threshold(report: dict[str, Any]) -> float:
    top_scores = [_signal_sort_score(signal) for signal in report.get("top_signals", []) if isinstance(signal, dict)]
    return min(top_scores) if top_scores else 0.0


def _reason_not_top(signal: dict[str, Any], top_threshold: float) -> str:
    score = _signal_sort_score(signal)
    evidence = str(signal.get("evidence_status") or "")
    relevance = signal.get("relevance_score", "")
    credibility = signal.get("source_credibility", "")
    if top_threshold and score < top_threshold:
        return f"AI score {score:g} below current top threshold {top_threshold:g}; evidence={evidence}; relevance={relevance}; credibility={credibility}."
    return f"Not in top signals; inspect ranking context manually. evidence={evidence}; relevance={relevance}; credibility={credibility}."


def _is_acceptance_run_record(run: dict[str, Any]) -> bool:
    return (
        run.get("acceptance_success") is True
        and run.get("actual_mode") == "live"
        and run.get("actual_ai_mode") == "api"
        and not run.get("debug_partial_run")
    )


def _is_formal_live_api_report(report: dict[str, Any]) -> bool:
    run_summary = report.get("run_summary", {})
    ai_summary = run_summary.get("ai", {})
    return (
        run_summary.get("actual_mode") == "live"
        and ai_summary.get("actual_ai_mode") == "api"
        and not run_summary.get("data_fallback_used")
        and not run_summary.get("ai_fallback_used")
        and not ai_summary.get("debug_partial_run")
        and int(ai_summary.get("api_fallback_count", 0) or 0) == 0
    )


def _human_priority_distribution(rows: list[dict[str, str]]) -> dict[str, int]:
    distribution: dict[str, int] = {}
    for row in rows:
        priority = str(row.get("human_priority") or "unknown").strip().lower() or "unknown"
        distribution[priority] = distribution.get(priority, 0) + 1
    return distribution


def _should_have_entered_top_count(rows: list[dict[str, str]]) -> int:
    return sum(1 for row in rows if str(row.get("should_have_entered_top", "")).strip().lower() in {"true", "yes", "1", "y"})


def _worth_opening_original_yes_count(rows: list[dict[str, str]]) -> int:
    return sum(1 for row in rows if str(row.get("worth_opening_original", "")).strip().lower() in {"yes", "true", "1", "y"})


def _community_supplement_keep_recommendation(
    rows: list[dict[str, str]],
    worth_opening_original_yes_count: int,
    adds_new_perspective_average: float,
    follow_up_useful_average: float,
) -> bool:
    if not any(row.get("review_type") == "community_supplement_review" for row in rows):
        return False
    return (
        worth_opening_original_yes_count >= 3
        and adds_new_perspective_average >= 3.5
        and follow_up_useful_average >= 3.5
    )


def _hacker_news_undervaluation_signal(rows: list[dict[str, str]], average_relevance: float, average_actionability: float) -> bool:
    if not any(row.get("review_type") == "hacker_news_cross_run_review" for row in rows):
        return False
    return _should_have_entered_top_count(rows) >= 2 and average_relevance >= 4 and average_actionability >= 3.5


def _run_id(trend_report_data: dict[str, Any]) -> str:
    archive_info = trend_report_data.get("archive_info", {})
    return archive_info.get("run_id") or trend_report_data.get("report_id", "")


def _actual_ai_mode(trend_report_data: dict[str, Any]) -> str:
    run_summary = trend_report_data.get("run_summary", {})
    return run_summary.get("ai", {}).get("actual_ai_mode") or trend_report_data.get("metadata", {}).get("ai_mode", "")


def _review_type_counts(rows: list[dict[str, str]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        review_type = str(row.get("review_type") or "top_signal_review")
        counts[review_type] = counts.get(review_type, 0) + 1
    return counts


def _source_type_counts(rows: list[dict[str, str]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        source_type = str(row.get("source_type") or "unknown")
        counts[source_type] = counts.get(source_type, 0) + 1
    return counts


def _source_type_summary(rows: list[dict[str, str]]) -> dict[str, dict[str, Any]]:
    by_source: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        by_source.setdefault(str(row.get("source_type") or "unknown"), []).append(row)
    return {
        source_type: {
            "evaluated_signal_count": len(source_rows),
            "average_relevance": _rounded_mean([_score(row.get("human_relevance_score")) for row in source_rows]),
            "average_summary_accuracy": _rounded_mean([_score(row.get("human_summary_accuracy")) for row in source_rows]),
            "average_actionability": _rounded_mean([_score(row.get("human_actionability")) for row in source_rows]),
            "worth_opening_original_yes_count": _worth_opening_original_yes_count(source_rows),
            "adds_new_perspective_average": _rounded_mean([_score(row.get("adds_new_perspective")) for row in source_rows]),
            "follow_up_useful_average": _rounded_mean([_score(row.get("follow_up_useful")) for row in source_rows]),
            "human_high_priority_count": sum(1 for row in source_rows if row.get("human_priority") == "high"),
            "ai_high_priority_count": sum(1 for row in source_rows if row.get("ai_priority") == "high"),
        }
        for source_type, source_rows in by_source.items()
    }


def _is_evaluated(row: dict[str, str]) -> bool:
    return any(
        str(row.get(field, "")).strip()
        for field in ["human_relevance_score", "human_summary_accuracy", "human_actionability", "human_priority", "human_comment"]
    )


def _has_traditional_quality_scores(row: dict[str, str]) -> bool:
    return all(
        str(row.get(field, "")).strip()
        for field in ["human_relevance_score", "human_summary_accuracy", "human_actionability"]
    )


def _score(value: Any) -> int:
    try:
        number = int(float(str(value).strip()))
    except (TypeError, ValueError):
        return 0
    return max(1, min(5, number))


def _rounded_mean(values: list[int]) -> float:
    valid_values = [value for value in values if value > 0]
    return round(mean(valid_values), 2) if valid_values else 0.0


def _low_score_signal(row: dict[str, str]) -> dict[str, Any]:
    return {
        "signal_id": row.get("signal_id", ""),
        "title": row.get("original_title", ""),
        "human_relevance_score": _score(row.get("human_relevance_score")),
        "human_summary_accuracy": _score(row.get("human_summary_accuracy")),
        "human_actionability": _score(row.get("human_actionability")),
        "human_priority": row.get("human_priority", ""),
        "human_comment": row.get("human_comment", ""),
    }


def _join_list(value: Any) -> str:
    if isinstance(value, list):
        return "; ".join(str(item) for item in value)
    return str(value or "")


def _format_optional(value: Any) -> str:
    if value is None:
        return "-"
    return str(value)


def _format_counts(value: Any) -> str:
    if isinstance(value, dict) and value:
        return ", ".join(f"{key}: {count}" for key, count in value.items())
    return "-"
