from __future__ import annotations

from src.signalpilot.devto_fetcher import fetch_devto


def test_devto_article_can_be_converted_to_raw_item():
    config = {
        "enabled": True,
        "tags": ["ai"],
        "limit": 2,
        "category": "developer community",
        "trust_level": "medium",
        "credibility": 0.74,
    }

    def fake_fetcher(url: str):
        assert "tag=ai" in url
        return [
            {
                "title": "Building an AI coding workflow",
                "url": "https://dev.to/example/ai-coding",
                "description": "A practical workflow for AI assisted development.",
                "published_at": "2026-06-04T08:00:00Z",
                "tag_list": ["ai", "productivity"],
                "public_reactions_count": 42,
                "comments_count": 8,
                "user": {"username": "dev_user"},
            }
        ]

    result = fetch_devto(config, fetcher=fake_fetcher, fetched_at="2026-06-04T00:00:00+00:00")

    assert result.warnings == []
    assert len(result.items) == 1
    item = result.items[0]
    assert item.source_type == "devto"
    assert item.title == "Building an AI coding workflow"
    assert item.metadata["tags"] == ["ai", "productivity"]
    assert item.metadata["reactions_count"] == 42
    assert item.metadata["comments_count"] == 8
    assert item.metadata["source_credibility"] == 0.74


def test_devto_failure_returns_warning():
    config = {"enabled": True, "tags": ["ai"], "limit": 2}

    def fake_fetcher(url: str):
        raise TimeoutError("network timeout")

    result = fetch_devto(config, fetcher=fake_fetcher)

    assert result.items == []
    assert len(result.warnings) == 1
    assert "Dev.to failed" in result.warnings[0]
