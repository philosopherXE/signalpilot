from __future__ import annotations

import json

from src.signalpilot.config import load_json
from src.signalpilot.models import RawItem
from src.signalpilot.pipeline import (
    apply_time_window_to_raw_items,
    build_community_supplement,
    deduplicate_normalized_items,
    normalize_raw_item,
    run_mock_pipeline,
)


def test_pipeline_generates_trend_report_from_mock_raw_items(project_root):
    outputs = run_mock_pipeline(project_root)

    assert outputs["normalized"].exists()
    assert outputs["processed"].exists()
    assert outputs["trend_report"].exists()
    assert outputs["markdown_report"].exists()

    trend_report = load_json(outputs["trend_report"])
    assert trend_report["monitoring_topic"] == "AI coding tools"
    assert trend_report["raw_item_count"] == 6
    assert trend_report["processed_signal_count"] == 6
    assert trend_report["run_summary"]["actual_mode"] == "mock"
    assert trend_report["run_summary"]["input_item_count"] == 6
    assert trend_report["run_summary"]["high_priority_signal_count"] >= 1
    assert trend_report["run_summary"]["fallback_used"] is False
    assert trend_report["run_summary"]["warnings_count"] == 0
    assert trend_report["run_summary"]["time_window_applied"] is False
    assert trend_report["run_summary"]["time_window_hours"] == 24
    assert trend_report["run_summary"]["items_before_time_window"] == 0
    assert trend_report["run_summary"]["ai"]["actual_ai_mode"] == "mock"
    assert "filtering" in trend_report["run_summary"]
    assert "source_governance" in trend_report["run_summary"]
    assert trend_report["run_summary"]["filtering"]["items_before_filter"] == 6
    assert trend_report["run_summary"]["filtering"]["items_after_filter"] == 6
    assert trend_report["run_summary"]["source_governance"]["source_effectiveness"]
    assert trend_report["run_summary"]["raw_items_before_dedup"] == 6
    assert trend_report["run_summary"]["raw_items_after_dedup"] == 6
    assert trend_report["run_summary"]["duplicate_items_removed"] == 0
    assert len(trend_report["top_signals"]) >= 3
    assert len(trend_report["processed_signal_summaries"]) == trend_report["processed_signal_count"]
    summary = trend_report["processed_signal_summaries"][0]
    for field in [
        "signal_id",
        "source_type",
        "source_name",
        "original_title",
        "url",
        "category",
        "total_score",
        "source_credibility",
        "matched_keywords",
        "zh_summary",
        "suggested_follow_up",
        "evidence_status",
        "relevance_score",
    ]:
        assert field in summary
    assert "impact" in trend_report["top_signals"][0]
    assert "confidence" in trend_report["top_signals"][0]
    assert "suggested_follow_up" in trend_report["top_signals"][0]
    assert "source_credibility" in trend_report["top_signals"][0]
    assert "source_trust_level" in trend_report["top_signals"][0]
    assert "matched_keywords" in trend_report["top_signals"][0]
    assert "relevance_score" in trend_report["top_signals"][0]
    assert len(trend_report["high_priority_trends"]) >= 1
    assert trend_report["metadata"]["mode"] == "mock"

    processed = json.loads(outputs["processed"].read_text(encoding="utf-8"))
    assert len(processed) == 6
    assert all(signal["summary"] for signal in processed)
    assert all("credibility" in signal["source"] for signal in processed)
    assert all("matched_keywords" in signal for signal in processed)


def test_rss_fallback_warnings_are_written_to_report(monkeypatch, project_root):
    from src.signalpilot import pipeline
    from src.signalpilot.rss_fetcher import RssFetchResult

    def fake_fetch_rss_sources(sources):
        return RssFetchResult(items=[], warnings=["Broken RSS failed: timeout"])

    monkeypatch.setattr(pipeline, "fetch_rss_sources", fake_fetch_rss_sources)

    outputs = pipeline.run_pipeline(project_root, mode="rss")
    trend_report = load_json(outputs["trend_report"])
    markdown = outputs["markdown_report"].read_text(encoding="utf-8")

    assert trend_report["run_summary"]["requested_mode"] == "rss"
    assert trend_report["run_summary"]["actual_mode"] == "mock_fallback"
    assert trend_report["run_summary"]["fallback_used"] is True
    assert trend_report["run_summary"]["warnings_count"] == 2
    assert "Broken RSS failed: timeout" in trend_report["warnings"]
    assert "RSS mode produced no items. Falling back to mock data." in markdown
    assert "Broken RSS failed: timeout" in markdown


def test_pipeline_api_failure_falls_back_to_mock(monkeypatch, project_root):
    from src.signalpilot import pipeline
    from src.signalpilot.ai_client import MissingAPIKeyError

    def fake_process_item_with_api(item, index, ai_config, warnings=None, **kwargs):
        raise MissingAPIKeyError("Missing API key environment variable: GEMINI_API_KEY")

    monkeypatch.setattr(pipeline, "process_item_with_api", fake_process_item_with_api)

    outputs = pipeline.run_pipeline(project_root, mode="mock", ai_mode="api")
    trend_report = load_json(outputs["trend_report"])
    markdown = outputs["markdown_report"].read_text(encoding="utf-8")

    assert trend_report["run_summary"]["ai"]["requested_ai_mode"] == "api"
    assert trend_report["run_summary"]["ai"]["actual_ai_mode"] == "api_with_mock_fallback"
    assert trend_report["run_summary"]["ai"]["api_fallback_count"] == trend_report["processed_signal_count"]
    assert "AI API fallback" in trend_report["warnings"][0]
    assert "fallback 到 mock" in markdown

    processed = json.loads(outputs["processed"].read_text(encoding="utf-8"))
    assert all(signal["processor"]["mode"] == "api_fallback_mock" for signal in processed)
    assert all(signal["scores"]["total"] <= 27 for signal in processed)
    assert all(signal["priority"] != "high" for signal in processed)


def test_max_api_items_limits_real_api_calls(monkeypatch, project_root):
    from src.signalpilot import pipeline
    from src.signalpilot.ai_client import build_processed_signal_from_ai

    calls = []

    def fake_process_item_with_api(item, index, ai_config, warnings=None, **kwargs):
        calls.append(item.item_id)
        return build_processed_signal_from_ai(
            item,
            index,
            {
                "score": {
                    "relevance": 8,
                    "importance": 7,
                    "novelty": 6,
                    "actionability": 7,
                    "total": 28,
                },
                "category": "product_update",
                "summary": "API summary",
                "why_it_matters": "API why",
                "impact": "API impact",
                "confidence": "medium",
                "suggested_follow_up": "API follow up",
                "trend_tags": ["agentic_coding"],
            },
            provider="wanfeng",
            model="gpt-5.4-mini",
            warnings=warnings,
            endpoint_url="https://api.wanfeng.me/v1/responses",
        )

    monkeypatch.setattr(pipeline, "process_item_with_api", fake_process_item_with_api)

    outputs = pipeline.run_pipeline(project_root, mode="mock", ai_mode="api", max_api_items=2)
    trend_report = load_json(outputs["trend_report"])
    processed = json.loads(outputs["processed"].read_text(encoding="utf-8"))

    assert len(calls) == 2
    assert trend_report["run_summary"]["ai"]["api_validation_mode"] == "debug_partial"
    assert trend_report["run_summary"]["ai"]["debug_partial_run"] is True
    assert trend_report["run_summary"]["ai"]["max_api_items"] == 2
    assert trend_report["run_summary"]["ai"]["api_items_requested"] == 2
    assert trend_report["run_summary"]["ai"]["api_items_analyzed"] == 2
    assert trend_report["run_summary"]["ai"]["api_call_success_count"] == 2
    assert trend_report["run_summary"]["ai"]["api_items_skipped"] == 4
    assert trend_report["run_summary"]["max_api_items"] == 2
    assert trend_report["run_summary"]["debug_partial_run"] is True
    assert "api_total_elapsed_seconds" in trend_report["run_summary"]["ai"]
    assert "api_avg_elapsed_ms" in trend_report["run_summary"]["ai"]
    assert trend_report["run_summary"]["ai"]["analysis_concurrency"] >= 1
    assert trend_report["run_summary"]["ai"]["request_timeout_seconds"] > 0
    assert sum(1 for signal in processed if signal["processor"]["mode"] == "api") == 2
    assert sum(1 for signal in processed if signal["processor"]["mode"] == "api_skipped_mock") == 4


def test_max_api_items_does_not_limit_mock_ai(project_root):
    outputs = run_mock_pipeline(project_root, ai_mode="mock", max_api_items=1)
    trend_report = load_json(outputs["trend_report"])

    assert trend_report["processed_signal_count"] == 6
    assert trend_report["run_summary"]["ai"]["actual_ai_mode"] == "mock"
    assert trend_report["run_summary"]["ai"]["api_items_requested"] == 0
    assert trend_report["run_summary"]["ai"]["api_items_skipped"] == 0
    assert trend_report["run_summary"]["ai"]["debug_partial_run"] is False
    assert trend_report["run_summary"]["ai"]["api_validation_mode"] == "full"


def test_max_api_items_counts_api_fallback(monkeypatch, project_root):
    from src.signalpilot import pipeline
    from src.signalpilot.ai_client import MissingAPIKeyError

    def fake_process_item_with_api(item, index, ai_config, warnings=None, **kwargs):
        raise MissingAPIKeyError("Missing API key environment variable: WANFENG_API_KEY")

    monkeypatch.setattr(pipeline, "process_item_with_api", fake_process_item_with_api)

    outputs = pipeline.run_pipeline(project_root, mode="mock", ai_mode="api", max_api_items=2)
    trend_report = load_json(outputs["trend_report"])

    assert trend_report["run_summary"]["ai"]["api_items_requested"] == 2
    assert trend_report["run_summary"]["ai"]["api_items_analyzed"] == 0
    assert trend_report["run_summary"]["ai"]["api_fallback_count"] == 2
    assert trend_report["run_summary"]["ai"]["api_items_skipped"] == 4
    assert trend_report["run_summary"]["ai"]["debug_partial_run"] is True


def test_community_supplement_only_for_community_exploration():
    top = [_community_signal("top_rss", "rss", 40)]
    signals = [
        top[0],
        _community_signal("hn_1", "hacker_news", 29),
        _community_signal("dev_1", "devto", 28),
    ]

    formal = build_community_supplement(signals, [_top_entry(top[0])], {"preset_id": "ai_coding_tools"})
    community = build_community_supplement(signals, [_top_entry(top[0])], {"preset_id": "community_exploration"})

    assert formal == []
    assert {item["source_type"] for item in community} == {"hacker_news", "devto"}
    assert all(item["signal_id"] != "top_rss" for item in community)


def test_community_supplement_caps_each_source_type():
    signals = [_community_signal(f"hn_{index}", "hacker_news", 30 - index) for index in range(5)]
    signals += [_community_signal(f"dev_{index}", "devto", 30 - index) for index in range(4)]

    supplement = build_community_supplement(signals, [], {"preset_id": "community_exploration"})

    assert sum(1 for item in supplement if item["source_type"] == "hacker_news") == 3
    assert sum(1 for item in supplement if item["source_type"] == "devto") == 3
    assert len(supplement) == 6


def test_time_window_filters_real_items_and_keeps_invalid_published_at(raw_item):
    recent = RawItem.from_dict({**raw_item.to_dict(), "raw_id": "recent", "published_at": "2026-06-06T01:00:00+00:00"})
    old = RawItem.from_dict({**raw_item.to_dict(), "raw_id": "old", "published_at": "2026-06-04T01:00:00+00:00"})
    missing = RawItem.from_dict({**raw_item.to_dict(), "raw_id": "missing", "published_at": None})
    invalid = RawItem.from_dict({**raw_item.to_dict(), "raw_id": "invalid", "published_at": "not a date"})

    from src.signalpilot import pipeline

    original_datetime = pipeline.datetime

    class FixedDateTime:
        @classmethod
        def now(cls, tz=None):
            return original_datetime(2026, 6, 6, 2, 0, tzinfo=tz)

        @classmethod
        def fromisoformat(cls, value):
            return original_datetime.fromisoformat(value)

        @classmethod
        def fromtimestamp(cls, value, tz=None):
            return original_datetime.fromtimestamp(value, tz=tz)

    pipeline.datetime = FixedDateTime
    try:
        summary = {"items": [recent, old, missing, invalid]}
        window = apply_time_window_to_raw_items(summary, {"time_window_hours": 24})
    finally:
        pipeline.datetime = original_datetime

    assert [item.raw_id for item in summary["items"]] == ["recent", "missing", "invalid"]
    assert window["time_window_applied"] is True
    assert window["items_before_time_window"] == 4
    assert window["items_after_time_window"] == 3
    assert window["items_kept_without_valid_published_at"] == 2
    assert window["missing_or_invalid_published_at_count"] == 2


def test_single_api_timeout_falls_back_without_breaking_pipeline(monkeypatch, project_root):
    from src.signalpilot import pipeline
    from src.signalpilot.ai_client import AIClientError, build_processed_signal_from_ai

    calls = []

    def fake_process_item_with_api(item, index, ai_config, warnings=None, **kwargs):
        calls.append((item.item_id, ai_config["request_timeout_seconds"], ai_config["analysis_concurrency"]))
        if index == 1:
            raise AIClientError("AI provider network timeout")
        return build_processed_signal_from_ai(
            item,
            index,
            {
                "score": {"relevance": 8, "importance": 7, "novelty": 6, "actionability": 7, "total": 28},
                "category": "product_update",
                "summary": "API summary",
                "confidence": "medium",
                "suggested_follow_up": "API follow up",
            },
            provider="wanfeng",
            model="gpt-5.4-mini",
            warnings=warnings,
            endpoint_url="https://api.wanfeng.me/v1/responses",
        )

    monkeypatch.setattr(pipeline, "process_item_with_api", fake_process_item_with_api)

    outputs = pipeline.run_pipeline(project_root, mode="mock", ai_mode="api", max_api_items=2)
    trend_report = load_json(outputs["trend_report"])

    assert len(calls) >= 2
    assert trend_report["run_summary"]["ai"]["api_call_success_count"] == 1
    assert trend_report["run_summary"]["ai"]["api_fallback_count"] == 1
    assert trend_report["run_summary"]["ai"]["api_timeout_count"] == 1
    assert trend_report["run_summary"]["ai"]["api_retry_count"] >= 1
    assert trend_report["run_summary"]["ai"]["analysis_concurrency"] == 2


def test_url_dedup_removes_duplicate(raw_item):
    duplicate = RawItem.from_dict({**raw_item.to_dict(), "raw_id": "raw_dup"})
    items = [normalize_raw_item(raw_item, 1), normalize_raw_item(duplicate, 2)]
    warnings = []

    deduped, summary = deduplicate_normalized_items(items, warnings)

    assert len(deduped) == 1
    assert summary["duplicate_url_removed"] == 1
    assert any("Duplicate removed by URL" in warning for warning in warnings)


def test_title_similarity_dedup_removes_near_duplicate(raw_item):
    near_duplicate = RawItem.from_dict(
        {
            **raw_item.to_dict(),
            "raw_id": "raw_title_dup",
            "url": "https://example.com/different-url",
            "title": "OpenAI releases coding agent workspace",
        }
    )
    items = [normalize_raw_item(raw_item, 1), normalize_raw_item(near_duplicate, 2)]
    warnings = []

    deduped, summary = deduplicate_normalized_items(items, warnings)

    assert len(deduped) == 1
    assert summary["duplicate_title_removed"] == 1
    assert any("Duplicate removed by similar title" in warning for warning in warnings)


def _community_signal(signal_id, source_type, total_score):
    class Signal:
        pass

    signal = Signal()
    signal.signal_id = signal_id
    signal.title = signal_id
    signal.original_title = f"{source_type} {signal_id}"
    signal.url = f"https://example.com/{signal_id}"
    signal.source = {
        "type": source_type,
        "name": "Hacker News" if source_type == "hacker_news" else "Dev.to" if source_type == "devto" else "GitHub Blog AI",
        "credibility": 0.78 if source_type == "hacker_news" else 0.74 if source_type == "devto" else 0.92,
        "trust_level": "medium" if source_type in {"hacker_news", "devto"} else "high",
    }
    signal.category = "technology_trend"
    signal.priority = "high" if total_score >= 34 else "medium"
    signal.scores = {"total": total_score, "actionability": 4}
    signal.summary = "summary"
    signal.zh_summary = "zh summary"
    signal.suggested_follow_up = "follow up"
    signal.zh_suggested_follow_up = "zh follow up"
    signal.trend_tags = ["agentic_coding"]
    signal.processor = {"mode": "api"}
    signal.matched_keywords = ["AI", "developer"]
    signal.relevance_score = 1.5 + (total_score / 100)
    return signal


def _top_entry(signal):
    return {"signal_id": signal.signal_id}


def test_source_credibility_enters_normalized_item(raw_item):
    raw_item.metadata["source_credibility"] = 0.88
    raw_item.metadata["source_trust_level"] = "high"
    normalized = normalize_raw_item(raw_item, 1)

    assert normalized.source["credibility"] == 0.88
    assert normalized.source["trust_level"] == "high"


def test_live_mode_keeps_running_when_one_source_fails(monkeypatch, project_root, raw_item):
    from src.signalpilot import pipeline
    from src.signalpilot.devto_fetcher import DevtoFetchResult
    from src.signalpilot.hn_fetcher import HackerNewsFetchResult
    from src.signalpilot.rss_fetcher import RssFetchResult

    rss_item = RawItem.from_dict({**raw_item.to_dict(), "raw_id": "rss_live", "source_type": "rss"})
    hn_item = RawItem.from_dict(
        {
            **raw_item.to_dict(),
            "raw_id": "hn_live",
            "source_id": "src_hacker_news",
            "source_name": "Hacker News",
            "source_type": "hacker_news",
            "url": "https://news.ycombinator.com/item?id=1",
        }
    )

    monkeypatch.setattr(pipeline, "fetch_rss_sources", lambda sources: RssFetchResult(items=[rss_item], warnings=[]))
    monkeypatch.setattr(pipeline, "fetch_hacker_news", lambda config: HackerNewsFetchResult(items=[hn_item], warnings=[]))
    monkeypatch.setattr(pipeline, "fetch_devto", lambda config: DevtoFetchResult(items=[], warnings=["Dev.to failed: timeout"]))
    monkeypatch.setattr(pipeline, "_time_window_hours", lambda filtering_config: 24 * 365 * 20)

    outputs = pipeline.run_pipeline(project_root, mode="live", ai_mode="mock")
    trend_report = load_json(outputs["trend_report"])

    assert trend_report["run_summary"]["requested_mode"] == "live"
    assert trend_report["run_summary"]["actual_mode"] == "live"
    assert trend_report["run_summary"]["fallback_used"] is False
    assert trend_report["run_summary"]["enabled_sources"] == ["rss", "hacker_news", "devto"]
    assert trend_report["run_summary"]["successful_sources"] == ["rss", "hacker_news"]
    assert "devto" in trend_report["run_summary"]["failed_sources"]
    assert trend_report["run_summary"]["source_counts"]["rss"] == 1
    assert trend_report["run_summary"]["source_counts"]["hacker_news"] == 1
    assert trend_report["run_summary"]["source_counts"]["devto"] == 0
    assert trend_report["run_summary"]["source_governance"]["source_effectiveness"]["devto"]["fetched"] == 0
    assert "ai_endpoint_url" in trend_report["run_summary"]
    assert "Dev.to failed: timeout" in trend_report["warnings"]


def test_report_keeps_original_title_and_chinese_interpretation(project_root):
    outputs = run_mock_pipeline(project_root)
    trend_report = load_json(outputs["trend_report"])
    markdown = outputs["markdown_report"].read_text(encoding="utf-8")

    assert "original_title" in trend_report["top_signals"][0]
    assert "zh_summary" in trend_report["top_signals"][0]
    assert "原始标题" in markdown
    assert "中文解读" in markdown
