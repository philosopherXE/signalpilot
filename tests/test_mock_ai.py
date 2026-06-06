from __future__ import annotations

from src.signalpilot.mock_ai import process_item
from src.signalpilot.pipeline import normalize_raw_item


def test_mock_ai_generates_scored_processed_signal(raw_item):
    normalized = normalize_raw_item(raw_item, 1)
    signal = process_item(normalized, 1, "mock-signalpilot-v1")

    assert signal.signal_id == "sig_001"
    assert signal.category in {
        "product_update",
        "market_signal",
        "competitor_move",
        "technology_trend",
        "user_need",
        "other",
    }
    assert signal.summary
    assert signal.suggested_follow_up
    assert signal.processor["mode"] == "mock"

    for key in ["relevance", "importance", "novelty", "actionability", "total"]:
        assert key in signal.scores
        assert isinstance(signal.scores[key], int)

    assert signal.scores["total"] == (
        signal.scores["relevance"]
        + signal.scores["importance"]
        + signal.scores["novelty"]
        + signal.scores["actionability"]
    )


def test_mock_ai_caps_low_relevance_or_empty_keyword_signal(raw_item):
    normalized = normalize_raw_item(raw_item, 1)
    normalized.matched_keywords = []
    normalized.relevance_score = 1.0

    signal = process_item(normalized, 1, "mock-signalpilot-v1")

    assert signal.priority != "high"
    assert signal.scores["total"] <= 30


def test_data_fallback_mock_is_more_conservative(raw_item):
    normalized = normalize_raw_item(raw_item, 1)
    normalized.matched_keywords = ["AI coding", "coding agent", "repository"]
    normalized.relevance_score = 1.65
    normalized.source["credibility"] = 0.9

    normal_signal = process_item(normalized, 1, "mock-signalpilot-v1")
    fallback_signal = process_item(normalized, 1, "mock-signalpilot-v1", analysis_mode="data_fallback_mock")

    assert normal_signal.priority == "high"
    assert fallback_signal.priority != "high"
    assert fallback_signal.scores["total"] <= 31
    assert fallback_signal.processor["mode"] == "data_fallback_mock"


def test_api_fallback_mock_defaults_to_non_high(raw_item):
    normalized = normalize_raw_item(raw_item, 1)
    normalized.matched_keywords = ["AI coding", "coding agent", "repository"]
    normalized.relevance_score = 1.65

    signal = process_item(normalized, 1, "mock-signalpilot-v1", analysis_mode="api_fallback_mock")

    assert signal.priority != "high"


def test_mock_ai_generates_specific_cursor_follow_up(raw_item):
    cursor_item = normalize_raw_item(
        raw_item.__class__.from_dict(
            {
                **raw_item.to_dict(),
                "raw_id": "raw_cursor_test",
                "source_name": "Cursor Changelog",
                "source_type": "web",
                "title": "Cursor improves multi-file agent editing",
                "raw_content": "Cursor improved multi-file agent editing with clearer diff previews.",
                "raw_excerpt": "Cursor improves multi-file agent editing with better diff previews.",
                "url": "https://example.com/cursor-test",
                "tags": ["AI IDE", "agentic coding"],
            }
        ),
        1,
    )
    cursor_item.matched_keywords = ["AI coding", "Cursor", "multi-file", "diff"]
    cursor_item.relevance_score = 1.5

    signal = process_item(cursor_item, 1, "mock-signalpilot-v1")

    assert "多文件" in signal.summary
    assert "diff 预览" in signal.suggested_follow_up
