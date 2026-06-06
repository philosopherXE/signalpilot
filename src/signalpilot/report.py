"""Markdown report rendering for SignalPilot."""

from __future__ import annotations

from .models import ProcessedSignal, TrendReport


def render_markdown_report(
    report: TrendReport,
    signals: list[ProcessedSignal],
    source_diversity: dict | None = None,
) -> str:
    signal_map = {signal.signal_id: signal for signal in signals}
    run_summary = report.run_summary
    ai_summary = run_summary.get("ai", {})
    dedup_summary = run_summary.get("dedup", {})
    filtering = run_summary.get("filtering", {})
    source_governance = run_summary.get("source_governance", {})
    lines: list[str] = [
        f"# {report.title}",
        "",
        f"生成时间：{report.generated_at}",
        f"监测主题：{report.monitoring_topic}",
        "适用对象：产品经理、运营、行业研究人员",
        "",
        "## 本次运行摘要",
        "",
        f"- 请求数据模式：`{run_summary.get('requested_mode')}`",
        f"- 实际数据模式：`{run_summary.get('actual_mode')}`",
        f"- 请求 AI 模式：`{ai_summary.get('requested_ai_mode', 'mock')}`",
        f"- 实际 AI 模式：`{ai_summary.get('actual_ai_mode', 'mock')}`",
        f"- AI provider/model：`{ai_summary.get('provider', 'mock')}` / `{ai_summary.get('model', 'mock-signalpilot-v1')}`",
        f"- AI endpoint_url：`{ai_summary.get('endpoint_url') or run_summary.get('ai_endpoint_url') or '-'}`",
        f"- 输入条数：{run_summary.get('input_item_count')}",
        f"- 输出信号数：{run_summary.get('processed_signal_count')}",
        f"- 高优先级信号数：{run_summary.get('high_priority_signal_count')}",
        f"- 数据源数量：{run_summary.get('source_count')}",
        f"- 数据 fallback：{run_summary.get('fallback_used')}",
        f"- AI fallback 次数：{ai_summary.get('api_fallback_count', 0)}",
        f"- Warning 数量：{run_summary.get('warnings_count')}",
        "",
        "## 日报时间窗口",
        "",
        f"- Time window hours: {run_summary.get('time_window_hours', 24)}",
        f"- Time window applied: {run_summary.get('time_window_applied', False)}",
        f"- Window start UTC: {run_summary.get('time_window_start') or '-'}",
        f"- Items before time window: {run_summary.get('items_before_time_window', 0)}",
        f"- Items after time window: {run_summary.get('items_after_time_window', 0)}",
        f"- Missing or invalid published_at kept: {run_summary.get('items_kept_without_valid_published_at', run_summary.get('missing_or_invalid_published_at_count', 0))}",
        "- Mock mode is not filtered by the daily time window.",
        "",
        "## API analysis scope",
        "",
        f"- Scope: {_api_scope_label(ai_summary)}",
        f"- API validation mode: `{ai_summary.get('api_validation_mode', run_summary.get('api_validation_mode', 'full'))}`",
        f"- max_api_items: {ai_summary.get('max_api_items') or run_summary.get('max_api_items') or '-'}",
        f"- API items requested: {ai_summary.get('api_items_requested', 0)}",
        f"- API items analyzed: {ai_summary.get('api_call_success_count', ai_summary.get('api_items_analyzed', 0))}",
        f"- API items skipped: {ai_summary.get('api_items_skipped', 0)}",
        f"- API fallback count: {ai_summary.get('api_fallback_count', 0)}",
        f"- API success rate: {_api_success_rate(ai_summary)}",
        f"- API total elapsed seconds: {ai_summary.get('api_total_elapsed_seconds', 0)}",
        f"- API average elapsed ms: {ai_summary.get('api_avg_elapsed_ms', 0)}",
        f"- API timeout count: {ai_summary.get('api_timeout_count', 0)}",
        f"- API retry count: {ai_summary.get('api_retry_count', 0)}",
        f"- Analysis concurrency / throttle / timeout: {ai_summary.get('analysis_concurrency', '-')} / {ai_summary.get('throttle_sec', '-')}s / {ai_summary.get('request_timeout_seconds', '-')}s",
        f"- Provider / Model / Endpoint: {ai_summary.get('provider', 'mock')} / {ai_summary.get('model', 'mock-signalpilot-v1')} / {ai_summary.get('endpoint_url') or '-'}",
        _small_batch_note(ai_summary),
        "",
        "## 当前主题策略",
        "",
        f"- 策略名称：{run_summary.get('preset_name', '默认筛选策略')}",
        f"- 策略 ID：`{run_summary.get('preset_id', 'default')}`",
        f"- 策略说明：{run_summary.get('preset_description', '使用默认 filtering 配置。')}",
        f"- 推荐使用场景：{run_summary.get('recommended_use_case', '适合日常轻量监测和本地验证。')}",
        "",
        "## 信息来源概览",
        "",
        f"- 启用来源：{_format_list(run_summary.get('enabled_sources', []))}",
        f"- 成功来源：{_format_list(run_summary.get('successful_sources', []))}",
        f"- 失败来源：{_format_list(run_summary.get('failed_sources', []))}",
        f"- 来源抓取数量：{_format_source_counts(run_summary.get('source_counts', {}))}",
        "",
        "## 信息去重说明",
        "",
        f"- 去重前原始条目：{dedup_summary.get('raw_items_before_dedup', run_summary.get('raw_items_before_dedup'))}",
        f"- 去重后有效条目：{dedup_summary.get('raw_items_after_dedup', run_summary.get('raw_items_after_dedup'))}",
        f"- 移除重复条目：{dedup_summary.get('duplicate_items_removed', run_summary.get('duplicate_items_removed', 0))}",
        f"- URL 重复移除：{dedup_summary.get('duplicate_url_removed', 0)}",
        f"- 标题相似移除：{dedup_summary.get('duplicate_title_removed', 0)}",
        "- 去重基于规范化 URL 和轻量标题相似度，目的是减少同一信息源或转载内容对趋势判断的重复影响。",
        "",
        "## 筛选策略说明",
        "",
        f"- 当前策略：{run_summary.get('preset_name', '默认筛选策略')}",
        f"- 关注关键词：{_format_keywords(filtering.get('include_keywords', []))}",
        f"- 排除关键词：{_format_keywords(filtering.get('exclude_keywords', []))}",
        f"- 是否强制关键词命中：{filtering.get('require_keyword_match', False)}",
        f"- 允许来源类型：{_format_list(filtering.get('enabled_source_types', []))}",
        f"- 允许类别：{_format_keywords(filtering.get('enabled_categories', []))}",
        f"- 最低来源可信度：{filtering.get('min_source_credibility', 0)}",
        f"- AI 分析前保留上限：{filtering.get('max_items_before_ai', '-')}",
        "- 关注关键词默认用于排序和解释；只有开启强制关键词命中时，未命中内容才会被过滤。",
        "",
        "## 筛选结果概览",
        "",
        f"- 筛选前条目：{filtering.get('items_before_filter', run_summary.get('raw_items_after_dedup', '-'))}",
        f"- 筛选后条目：{filtering.get('items_after_filter', run_summary.get('processed_signal_count', '-'))}",
        f"- 过滤条目：{filtering.get('filtered_out', 0)}",
        f"- 来源类型过滤：{filtering.get('filtered_by_source_type', 0)}",
        f"- 类别过滤：{filtering.get('filtered_by_category', 0)}",
        f"- 来源可信度过滤：{filtering.get('filtered_by_credibility', 0)}",
        f"- 排除关键词过滤：{filtering.get('filtered_by_exclude_keywords', 0)}",
        f"- 未命中关注关键词过滤：{filtering.get('filtered_by_missing_include_keywords', 0)}",
        f"- 上限截断：{filtering.get('truncated_by_max_items', 0)}",
        "",
        "## 来源贡献概览",
        "",
        _format_source_governance(source_governance),
        "",
        "## 评估覆盖说明",
        "",
        "- `top_signal_review`：评估最终报告最重要的 top signals，回答“用户最先看到的内容质量如何”。",
        "- `source_stratified_review`：按来源分层抽样，回答“不同来源经过筛选和 AI 分析后质量是否稳定”。",
        "- Top signals 抽样合理但不等于全量质量评估；如果 top signals 来源集中，应补充分层来源评估。",
        "- 可填写 `data/evaluation/source_stratified_evaluation_template.csv`，再运行 `python -m src.signalpilot.main --summarize-evaluation --evaluation-file data/evaluation/source_stratified_evaluation_template.csv`。",
        "",
        "## 来源多样性提示",
        "",
        _format_source_diversity(source_diversity or getattr(report, "metadata", {}).get("source_diversity_diagnosis", {})),
        "",
    ]

    if report.warnings:
        lines.extend(["### Warning / Fallback 提示", ""])
        for warning in _display_warnings(report.warnings):
            lines.append(f"- {warning}")
        lines.append("")

    lines.extend(["## 今日关键信号", ""])
    for index, top_signal in enumerate(report.top_signals[:5], start=1):
        signal = signal_map[top_signal["signal_id"]]
        credibility = top_signal.get("source_credibility", signal.source.get("credibility", 0.7))
        trust_level = top_signal.get("source_trust_level", signal.source.get("trust_level", "medium"))
        lines.extend(
            [
                f"{index}. {signal.title}",
                f"   - 原始标题：{top_signal.get('original_title', signal.original_title or signal.title)}",
                f"   - 中文解读：{top_signal.get('zh_summary', signal.zh_summary or signal.summary)}",
                f"   - 来源：{signal.source.get('name', 'Unknown')}",
                f"   - 原文链接：{signal.url}",
                f"   - 命中关键词：{_format_keywords(top_signal.get('matched_keywords', getattr(signal, 'matched_keywords', [])))}",
                f"   - 主题相关性分：{top_signal.get('relevance_score', getattr(signal, 'relevance_score', 1.0))}",
                f"   - AI 重要性评分：{signal.scores['total']}",
                f"   - 来源可信度：{_format_credibility(credibility, trust_level)}",
                f"   - 模型置信度：{top_signal.get('confidence', 'medium')}",
                f"   - 证据状态：{_evidence_note(signal, top_signal)}",
                f"   - 优先级：{signal.priority}",
                f"   - 分类：{signal.category}",
                f"   - 信号摘要：{signal.summary}",
                f"   - 为什么值得关注：{signal.why_it_matters}",
                f"   - 产品影响判断：{top_signal.get('impact', signal.zh_impact or signal.user_impact)}",
                f"   - 建议跟进行动：{top_signal.get('suggested_follow_up', signal.zh_suggested_follow_up or signal.suggested_follow_up)}",
                "",
            ]
        )

    community_supplement = _community_supplement(report)
    if community_supplement:
        lines.extend(
            [
                "## 社区弱信号补充区",
                "",
                "- This is an exploration section for HN / Dev.to weak signals.",
                "- This section does not participate in formal top signals ranking.",
                "- Use them for early observation and open the original source before acting.",
                "",
            ]
        )
        for index, signal in enumerate(community_supplement, start=1):
            lines.extend(
                [
                    f"{index}. {signal.get('original_title', 'Untitled community signal')}",
                    f"   - Source: {signal.get('source_name', '-')} / {signal.get('source_type', '-')}",
                    f"   - Original: {signal.get('url', '-')}",
                    f"   - Summary: {signal.get('zh_summary', '-')}",
                    f"   - Why supplement: {signal.get('reason_in_supplement', '-')}",
                    f"   - Why not top signals: {signal.get('not_top_reason', '-')}",
                    f"   - Follow-up: {signal.get('suggested_follow_up', '-')}",
                    f"   - Relevance / credibility / confidence: {signal.get('relevance_score', '-')} / {signal.get('source_credibility', '-')} / {signal.get('confidence', '-')}",
                    "",
                ]
            )

    lines.extend(["## 高优先级趋势", ""])
    for index, trend in enumerate(report.high_priority_trends, start=1):
        lines.extend(
            [
                f"### {index}. {trend['trend']}",
                "",
                f"- 证据来源：{', '.join(trend['evidence_signal_ids'])}",
                f"- 优先级：{trend.get('priority', 'medium')}",
                f"- 产品含义：{trend['product_meaning']}",
                "",
            ]
        )

    lines.extend(["## 竞品/行业动态", ""])
    for update in report.competitor_or_industry_updates:
        lines.append(f"- {update['name']}: {update['update']} ({update['related_signal_id']})")
    lines.append("")

    lines.extend(["## 用户影响判断", ""])
    for impact in report.user_impact_assessment:
        lines.append(f"- {impact}")
    lines.append("")

    lines.extend(["## 建议跟进动作", ""])
    for index, action in enumerate(report.recommended_actions, start=1):
        lines.append(f"{index}. {action}")
    lines.append("")

    lines.extend(
        [
        "## 来源可信度说明",
        "",
        "- AI 重要性评分表示内容与监测主题、产品影响和可行动性的综合重要程度。",
        "- 来源可信度表示信息来源本身的可靠程度，例如官方博客通常高于转载或聚合来源。",
        "- 两者不等同：高可信来源的内容不一定重要，高分内容也需要结合来源可靠性判断。",
        "",
        "## 人工评估入口",
        "",
        "- 可在 `data/evaluation/latest_evaluation_template.csv` 中为每条信号填写人工评价。",
        "- 建议评价维度：主题相关性、摘要准确性、行动建议可执行性、人工优先级和备注。",
        "- 填写后运行 `python -m src.signalpilot.main --summarize-evaluation` 生成质量评估汇总。",
        "- 评估结果用于校准主题策略、AI prompt、mock 评分规则和来源配置。",
        "",
        "## 数据来源与可信度说明",
            "",
            f"- 数据模式：`{run_summary.get('actual_mode')}`",
            f"- 数据源数量：{report.source_count}",
            f"- 纳入分析的原始条目：{report.raw_item_count}",
            f"- 生成的信号数量：{report.processed_signal_count}",
            f"- AI 处理模式：{_ai_mode_note(ai_summary)}",
            "- 可信度来自来源配置、评分强度、趋势重复证据和模型/规则判断，不等同于外部事实核验。",
            "- 本报告用于产品情报监测和决策辅助，不应直接替代人工判断。",
            "",
        ]
    )

    if report.warnings:
        lines.extend(["## Fallback / Warning 详情", ""])
        for warning in _display_warnings(report.warnings):
            lines.append(f"- {warning}")
        lines.append("")

    return "\n".join(lines)


def _ai_mode_note(ai_summary: dict) -> str:
    actual_mode = ai_summary.get("actual_ai_mode", "mock")
    provider = ai_summary.get("provider", "mock")
    model = ai_summary.get("model", "mock-signalpilot-v1")
    fallback_count = ai_summary.get("api_fallback_count", 0)
    if actual_mode == "mock":
        return f"mock 规则评分，未调用真实 AI API（model: {model}）。"
    if actual_mode == "api":
        return f"真实 AI API（provider: {provider}, model: {model}）。"
    return f"请求真实 AI API，但有 {fallback_count} 条信号 fallback 到 mock 规则（provider: {provider}, model: {model}）。"


def _community_supplement(report: TrendReport) -> list[dict]:
    supplement = report.metadata.get("community_supplement", {})
    if isinstance(supplement, list):
        return [item for item in supplement if isinstance(item, dict)]
    return []



def _api_scope_label(ai_summary: dict) -> str:
    if ai_summary.get("requested_ai_mode") != "api":
        return "mock AI mode; no real API call."
    if ai_summary.get("api_validation_mode") == "debug_partial":
        return "debug partial API analysis."
    return "full candidate API analysis."


def _small_batch_note(ai_summary: dict) -> str:
    if ai_summary.get("api_validation_mode") == "debug_partial":
        return "- Note: debug partial run is for development probing and cost control. It is not formal live/API acceptance."
    return "- Note: no debug partial API limit is active."


def _api_success_rate(ai_summary: dict) -> float:
    requested = int(ai_summary.get("api_items_requested", 0) or 0)
    success = int(ai_summary.get("api_call_success_count", ai_summary.get("api_items_analyzed", 0)) or 0)
    return round(success / requested, 3) if requested else 0.0

def _evidence_note(signal: ProcessedSignal, top_signal: dict) -> str:
    evidence_status = top_signal.get("evidence_status", "")
    if evidence_status == "api_debug_skipped_review_required":
        return "本条因调试参数限制未调用真实 API，由本地规则补充解读，不应作为正式验收结论。"
    if evidence_status == "api_fallback_mock_review_required":
        return "真实 AI 未完成分析，本条由本地规则兜底生成，建议先核对原文。"
    if evidence_status == "low_confidence_review_required":
        return "模型置信度较低，应作为待复核线索，不宜直接作为确定结论。"
    if evidence_status == "no_keyword_match_review_required":
        return "未命中当前关注关键词，应结合原文判断是否保留。"
    if evidence_status == "topic_matched_follow_up_ready":
        return "已命中当前主题策略，可作为产品情报线索继续跟进。"
    if signal.processor.get("fallback_reason") or signal.processor.get("mode") == "api_fallback_mock":
        return "真实 AI 未完成分析，本条由本地规则兜底生成，建议先核对原文。"
    if top_signal.get("confidence") == "low":
        return "模型置信度较低，应作为待复核线索，不宜直接作为确定结论。"
    if not getattr(signal, "matched_keywords", []):
        return "未命中当前关注关键词，应结合原文判断是否保留。"
    return "已命中当前主题策略，可作为产品情报线索继续跟进。"


def _format_credibility(value: object, trust_level: object) -> str:
    try:
        percent = round(float(value) * 100)
    except (TypeError, ValueError):
        percent = 70
    return f"{trust_level} / {percent}%"


def _format_list(values: object) -> str:
    if isinstance(values, list) and values:
        return ", ".join(_source_label(value) for value in values)
    return "-"


def _format_source_counts(counts: object) -> str:
    if isinstance(counts, dict) and counts:
        return ", ".join(f"{_source_label(key)}: {value}" for key, value in counts.items())
    return "-"


def _format_keywords(values: object) -> str:
    if isinstance(values, list) and values:
        return ", ".join(str(value) for value in values)
    return "-"


def _format_source_governance(source_governance: object) -> str:
    if not isinstance(source_governance, dict):
        return "- 暂无来源贡献统计。"
    effectiveness = source_governance.get("source_effectiveness", {})
    if not isinstance(effectiveness, dict) or not effectiveness:
        before = source_governance.get("source_counts_before_filter", {})
        after = source_governance.get("source_counts_after_filter", {})
        return f"- 筛选前：{_format_source_counts(before)}\n- 筛选后：{_format_source_counts(after)}"

    lines = []
    for source_type, stats in effectiveness.items():
        if not isinstance(stats, dict):
            continue
        retention = round(float(stats.get("retention_rate", 0)) * 100)
        lines.append(
            f"- {_source_label(source_type)}：抓取 {stats.get('fetched', 0)} 条，保留 {stats.get('kept', 0)} 条，过滤 {stats.get('filtered', 0)} 条，保留率 {retention}%"
        )
    failed = source_governance.get("failed_sources", [])
    if failed:
        lines.append(f"- 失败来源：{_format_list(failed)}")
    return "\n".join(lines) if lines else "- 暂无来源贡献统计。"


def _format_source_diversity(diagnosis: object) -> str:
    if not isinstance(diagnosis, dict) or not diagnosis:
        return "- 暂无来源多样性诊断；运行 pipeline 后会生成 `reports/source_diversity_diagnosis.md`。"
    lines = [
        f"- Top signals 来源集中度：{diagnosis.get('top_source_concentration', 0)}",
        f"- Dominant source type：{diagnosis.get('dominant_source_type') or '-'}",
        f"- Dominant source name：{diagnosis.get('dominant_source_name') or '-'}",
        f"- 缺席 top signals 的已保留来源类型：{_format_list(diagnosis.get('missing_source_types_in_top_signals', []))}",
    ]
    warning = diagnosis.get("diversity_warning")
    if warning:
        lines.append(f"- 诊断提示：{warning}")
    suggested_actions = diagnosis.get("suggested_actions", [])
    if isinstance(suggested_actions, list) and suggested_actions:
        lines.append(f"- 建议动作：{'; '.join(str(item) for item in suggested_actions)}")
    lines.append("- 该诊断只提示来源集中风险，不会强制改变排序或设置来源配额。")
    return "\n".join(lines)


def _source_label(value: object) -> str:
    labels = {
        "rss": "RSS",
        "hacker_news": "Hacker News",
        "devto": "Dev.to",
        "dev.to": "Dev.to",
    }
    return labels.get(str(value), str(value))


def _display_warnings(warnings: list[str], limit: int = 8) -> list[str]:
    if not warnings:
        return []

    quota_warnings = [
        warning
        for warning in warnings
        if "quota or rate limit exceeded" in warning or "rate limit" in warning.lower()
    ]
    other_warnings = [warning for warning in warnings if warning not in quota_warnings]
    display: list[str] = []
    if quota_warnings:
        display.append(f"AI API 额度或频率限制触发 {len(quota_warnings)} 次，相关条目已使用 mock AI fallback。")
    display.extend(other_warnings[:limit])
    remaining = len(other_warnings) - len(other_warnings[:limit])
    if remaining > 0:
        display.append(f"另有 {remaining} 条 warning 已写入 JSON 归档，可在 data/generated/trend_report.json 查看。")
    return display
