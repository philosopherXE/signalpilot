from __future__ import annotations

from src.signalpilot.config import get_mock_model, get_monitoring_topic, load_config, load_json
from src.signalpilot.mock_ai import process_item
from src.signalpilot.models import RawItem
from src.signalpilot.pipeline import build_trend_report, normalize_raw_item
from src.signalpilot.report import render_markdown_report


def test_report_contains_pm_facing_sections(project_root):
    config = load_config(project_root)
    raw_items = [
        RawItem.from_dict(item)
        for item in load_json(project_root / "data" / "mock" / "raw_items.json")
    ]
    normalized = [normalize_raw_item(item, index) for index, item in enumerate(raw_items, start=1)]
    signals = [
        process_item(item, index, get_mock_model(config))
        for index, item in enumerate(normalized, start=1)
    ]
    trend_report = build_trend_report(get_monitoring_topic(config), raw_items, signals)

    markdown = render_markdown_report(trend_report, signals)

    assert "本次运行摘要" in markdown
    assert "当前主题策略" in markdown
    assert "今日关键信号" in markdown
    assert "高优先级趋势" in markdown
    assert "建议跟进动作" in markdown
    assert "数据来源与可信度说明" in markdown
    assert "信息去重说明" in markdown
    assert "筛选策略说明" in markdown
    assert "筛选结果概览" in markdown
    assert "来源贡献概览" in markdown
    assert "来源可信度说明" in markdown
    assert "日报时间窗口" in markdown
    assert "Time window hours" in markdown
    assert "命中关键词" in markdown
    assert "主题相关性分" in markdown
    assert "为什么值得关注" in markdown
    assert "建议跟进" in markdown
    assert "未调用真实 AI API" in markdown


def test_report_collapses_repeated_ai_quota_warnings(project_root):
    config = load_config(project_root)
    raw_items = [
        RawItem.from_dict(item)
        for item in load_json(project_root / "data" / "mock" / "raw_items.json")
    ]
    normalized = [normalize_raw_item(item, index) for index, item in enumerate(raw_items, start=1)]
    signals = [
        process_item(item, index, get_mock_model(config))
        for index, item in enumerate(normalized, start=1)
    ]
    trend_report = build_trend_report(
        get_monitoring_topic(config),
        raw_items,
        signals,
        warnings=[
            "AI API fallback for item_001: AI provider quota or rate limit exceeded; used mock fallback for this item.",
            "AI API fallback for item_002: AI provider quota or rate limit exceeded; used mock fallback for this item.",
            "AI API fallback for item_003: AI provider quota or rate limit exceeded; used mock fallback for this item.",
        ],
    )

    markdown = render_markdown_report(trend_report, signals)

    assert "AI API 额度或频率限制触发 3 次" in markdown
    assert "AI API fallback for item_001" not in markdown



def test_report_contains_debug_partial_api_scope(project_root):
    config = load_config(project_root)
    raw_items = [
        RawItem.from_dict(item)
        for item in load_json(project_root / "data" / "mock" / "raw_items.json")
    ]
    normalized = [normalize_raw_item(item, index) for index, item in enumerate(raw_items, start=1)]
    signals = [
        process_item(item, index, get_mock_model(config))
        for index, item in enumerate(normalized, start=1)
    ]
    trend_report = build_trend_report(
        get_monitoring_topic(config),
        raw_items,
        signals,
        ai_run_summary={
            "requested_ai_mode": "api",
            "actual_ai_mode": "api_partial",
            "signal_analysis_mode": "api_partial",
            "provider": "wanfeng",
            "model": "gpt-5.4-mini",
            "endpoint_url": "https://api.wanfeng.me/v1/responses",
            "max_api_items": 5,
            "api_items_requested": 5,
            "api_items_analyzed": 5,
            "api_call_success_count": 5,
            "api_items_skipped": 1,
            "api_fallback_count": 0,
            "api_validation_mode": "debug_partial",
            "debug_partial_run": True,
            "api_total_elapsed_seconds": 8.5,
            "api_avg_elapsed_ms": 1700,
            "api_timeout_count": 0,
            "api_retry_count": 1,
            "analysis_concurrency": 2,
            "throttle_sec": 0.5,
            "request_timeout_seconds": 45,
        },
    )

    markdown = render_markdown_report(trend_report, signals)

    assert "API analysis scope" in markdown
    assert "debug partial API analysis" in markdown
    assert "not formal live/API acceptance" in markdown
    assert "max_api_items: 5" in markdown
    assert "API average elapsed ms: 1700" in markdown


def test_report_contains_evaluation_coverage_and_source_diversity_notes(project_root):
    config = load_config(project_root)
    raw_items = [RawItem.from_dict(item) for item in load_json(project_root / "data" / "mock" / "raw_items.json")]
    normalized = [normalize_raw_item(item, index) for index, item in enumerate(raw_items, start=1)]
    signals = [process_item(item, index, get_mock_model(config)) for index, item in enumerate(normalized, start=1)]
    trend_report = build_trend_report(get_monitoring_topic(config), raw_items, signals)

    markdown = render_markdown_report(
        trend_report,
        signals,
        {
            "top_source_concentration": 1.0,
            "dominant_source_type": "rss",
            "dominant_source_name": "GitHub Blog AI",
            "missing_source_types_in_top_signals": ["hacker_news"],
            "diversity_warning": "Top signals 来源集中度较高。",
            "suggested_actions": ["先补充分层来源人工评估。"],
        },
    )

    assert "评估覆盖说明" in markdown
    assert "来源多样性提示" in markdown
    assert "top_signal_review" in markdown
    assert "source_stratified_review" in markdown
    assert "GitHub Blog AI" in markdown


def test_report_contains_community_supplement_only_when_present(project_root):
    config = load_config(project_root)
    raw_items = [RawItem.from_dict(item) for item in load_json(project_root / "data" / "mock" / "raw_items.json")]
    normalized = [normalize_raw_item(item, index) for index, item in enumerate(raw_items, start=1)]
    signals = [process_item(item, index, get_mock_model(config)) for index, item in enumerate(normalized, start=1)]
    trend_report = build_trend_report(
        get_monitoring_topic(config),
        raw_items,
        signals,
        filtering_summary={"preset": {"preset_id": "community_exploration"}},
    )
    trend_report.metadata["community_supplement"] = [
        {
            "original_title": "Community signal",
            "source_name": "Dev.to",
            "source_type": "devto",
            "url": "https://example.com/community",
            "zh_summary": "Community summary",
            "reason_in_supplement": "Useful weak signal.",
            "not_top_reason": "Official-source signals ranked higher.",
            "suggested_follow_up": "Open the source and verify.",
            "relevance_score": 1.5,
            "source_credibility": 0.74,
            "confidence": "medium",
        }
    ]
    top_before = [signal["signal_id"] for signal in trend_report.top_signals]

    markdown = render_markdown_report(trend_report, signals)

    assert "社区弱信号补充区" in markdown
    assert "does not participate in formal top signals ranking" in markdown
    assert "Community signal" in markdown
    assert [signal["signal_id"] for signal in trend_report.top_signals] == top_before
