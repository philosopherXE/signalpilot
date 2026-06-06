"""Hacker News fetching for SignalPilot."""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable

from .models import RawItem

JsonFetcher = Callable[[str], Any]

HN_BASE_URL = "https://hacker-news.firebaseio.com/v0"
HN_ITEM_URL = "https://news.ycombinator.com/item?id={item_id}"


@dataclass
class HackerNewsFetchResult:
    items: list[RawItem] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def fetch_hacker_news(
    config: dict[str, Any],
    fetcher: JsonFetcher | None = None,
    fetched_at: str | None = None,
) -> HackerNewsFetchResult:
    result = HackerNewsFetchResult()
    if not config.get("enabled", False):
        return result

    if fetcher is None:
        fetcher = fetch_json
    fetched_at = fetched_at or datetime.now(timezone.utc).isoformat()
    story_type = str(config.get("story_type", "top")).lower()
    if story_type not in {"top", "new", "best"}:
        story_type = "top"
    limit = int(config.get("limit", 10))
    min_score = int(config.get("min_score", 0))

    try:
        story_ids = fetcher(f"{HN_BASE_URL}/{story_type}stories.json")
    except Exception as exc:  # noqa: BLE001 - source isolation is intentional.
        result.warnings.append(f"Hacker News failed: {exc}")
        return result

    if not isinstance(story_ids, list):
        result.warnings.append("Hacker News failed: story list response was not a list.")
        return result

    raw_index = 1
    for story_id in story_ids:
        if len(result.items) >= limit:
            break
        try:
            story = fetcher(f"{HN_BASE_URL}/item/{story_id}.json")
            raw_item = story_to_raw_item(story, config, raw_index, fetched_at)
            if int(raw_item.metadata.get("score") or 0) < min_score:
                continue
            result.items.append(raw_item)
            raw_index += 1
        except Exception as exc:  # noqa: BLE001
            result.warnings.append(f"Hacker News item {story_id} failed: {exc}")

    return result


def fetch_json(url: str) -> Any:
    request = urllib.request.Request(url, headers={"User-Agent": "SignalPilot/0.1 HN Fetcher"})
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.loads(response.read().decode("utf-8"))


def story_to_raw_item(story: Any, config: dict[str, Any], raw_index: int, fetched_at: str) -> RawItem:
    if not isinstance(story, dict):
        raise ValueError("HN item response was not an object.")
    title = str(story.get("title") or "Untitled Hacker News story").strip()
    item_id = story.get("id")
    url = str(story.get("url") or HN_ITEM_URL.format(item_id=item_id))
    discussion_url = HN_ITEM_URL.format(item_id=item_id)
    score = int(story.get("score") or 0)
    comments_count = int(story.get("descendants") or 0)
    category = str(config.get("category") or "developer community")

    return RawItem(
        raw_id=f"hn_{raw_index:03d}",
        source_id="src_hacker_news",
        source_name="Hacker News",
        source_type="hacker_news",
        source_url="https://news.ycombinator.com/",
        title=title,
        url=url,
        published_at=_hn_time(story.get("time")),
        fetched_at=fetched_at,
        raw_content=title,
        raw_excerpt=f"Hacker News discussion: {score} points, {comments_count} comments.",
        author=story.get("by"),
        language="en",
        tags=_normalize_tags(config, category),
        metadata={
            "category": category,
            "fetch_method": "hacker_news",
            "mock": False,
            "score": score,
            "descendants": comments_count,
            "comments_count": comments_count,
            "hn_item_id": item_id,
            "discussion_url": discussion_url,
            "source_credibility": config.get("credibility", 0.78),
            "source_trust_level": config.get("trust_level", "medium"),
        },
    )


def _hn_time(value: Any) -> str | None:
    try:
        timestamp = int(value)
    except (TypeError, ValueError):
        return None
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat()


def _normalize_tags(config: dict[str, Any], category: str) -> list[str]:
    tags = config.get("topics") or ["AI coding tools", category]
    if not isinstance(tags, list):
        tags = [str(tags)]
    if category not in tags:
        tags.append(category)
    return list(dict.fromkeys(str(tag) for tag in tags))
