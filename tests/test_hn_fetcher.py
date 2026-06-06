from __future__ import annotations

from src.signalpilot.hn_fetcher import fetch_hacker_news


def test_hacker_news_story_can_be_converted_to_raw_item():
    config = {
        "enabled": True,
        "story_type": "top",
        "limit": 2,
        "min_score": 10,
        "category": "developer community",
        "trust_level": "medium",
        "credibility": 0.78,
    }

    def fake_fetcher(url: str):
        if url.endswith("topstories.json"):
            return [101, 102, 103]
        if url.endswith("101.json"):
            return {
                "id": 101,
                "title": "AI coding agents in production",
                "url": "https://example.com/ai-agents",
                "score": 120,
                "descendants": 35,
                "by": "alice",
                "time": 1780464000,
            }
        if url.endswith("102.json"):
            return {
                "id": 102,
                "title": "Low score item",
                "score": 3,
                "descendants": 1,
            }
        return {
            "id": 103,
            "title": "Repository workflow automation",
            "score": 80,
            "descendants": 10,
        }

    result = fetch_hacker_news(config, fetcher=fake_fetcher, fetched_at="2026-06-04T00:00:00+00:00")

    assert result.warnings == []
    assert len(result.items) == 2
    assert result.items[0].source_type == "hacker_news"
    assert result.items[0].title == "AI coding agents in production"
    assert result.items[0].metadata["score"] == 120
    assert result.items[0].metadata["comments_count"] == 35
    assert result.items[0].metadata["hn_item_id"] == 101
    assert result.items[0].metadata["discussion_url"] == "https://news.ycombinator.com/item?id=101"
    assert result.items[0].metadata["source_credibility"] == 0.78


def test_hacker_news_failure_returns_warning():
    config = {"enabled": True, "story_type": "top", "limit": 2}

    def fake_fetcher(url: str):
        raise TimeoutError("network timeout")

    result = fetch_hacker_news(config, fetcher=fake_fetcher)

    assert result.items == []
    assert len(result.warnings) == 1
    assert "Hacker News failed" in result.warnings[0]
