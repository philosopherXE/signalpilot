from __future__ import annotations

from src.signalpilot.rss_fetcher import fetch_rss_sources


RSS_XML = """<?xml version="1.0" encoding="UTF-8" ?>
<rss version="2.0">
  <channel>
    <title>Example Feed</title>
    <item>
      <title>AI coding tool launches agent workflow</title>
      <link>https://example.com/agent-workflow</link>
      <pubDate>Wed, 03 Jun 2026 08:00:00 GMT</pubDate>
      <description><![CDATA[<p>A new workflow helps developers review code changes.</p>]]></description>
    </item>
    <item>
      <title>Entry without summary</title>
      <link>https://example.com/no-summary</link>
    </item>
  </channel>
</rss>
"""


def test_rss_entry_can_be_converted_to_raw_item():
    sources = [
        {
            "id": "src_example",
            "name": "Example RSS",
            "url": "https://example.com/feed.xml",
            "category": "AI coding tools",
            "enabled": True,
            "limit": 2,
        }
    ]

    result = fetch_rss_sources(sources, fetcher=lambda url: RSS_XML, fetched_at="2026-06-03T10:00:00+08:00")

    assert result.warnings == []
    assert len(result.items) == 2
    assert result.items[0].raw_id == "rss_001"
    assert result.items[0].source_name == "Example RSS"
    assert result.items[0].source_type == "rss"
    assert result.items[0].title == "AI coding tool launches agent workflow"
    assert result.items[0].url == "https://example.com/agent-workflow"
    assert result.items[0].published_at == "Wed, 03 Jun 2026 08:00:00 GMT"
    assert result.items[0].raw_content == "A new workflow helps developers review code changes."
    assert result.items[0].metadata["category"] == "AI coding tools"

    assert result.items[1].title == "Entry without summary"
    assert result.items[1].raw_content == "Entry without summary"


def test_disabled_source_is_not_fetched():
    calls: list[str] = []
    sources = [
        {
            "name": "Disabled RSS",
            "url": "https://example.com/disabled.xml",
            "category": "AI coding tools",
            "enabled": False,
        }
    ]

    def fake_fetcher(url: str) -> str:
        calls.append(url)
        return RSS_XML

    result = fetch_rss_sources(sources, fetcher=fake_fetcher)

    assert calls == []
    assert result.items == []
    assert result.warnings == []


def test_single_source_failure_does_not_stop_all_sources():
    sources = [
        {
            "name": "Broken RSS",
            "url": "https://example.com/broken.xml",
            "category": "AI coding tools",
            "enabled": True,
        },
        {
            "name": "Working RSS",
            "url": "https://example.com/working.xml",
            "category": "AI coding tools",
            "enabled": True,
        },
    ]

    def fake_fetcher(url: str) -> str:
        if "broken" in url:
            raise TimeoutError("network timeout")
        return RSS_XML

    result = fetch_rss_sources(sources, fetcher=fake_fetcher)

    assert len(result.items) == 2
    assert len(result.warnings) == 1
    assert "Broken RSS failed" in result.warnings[0]

