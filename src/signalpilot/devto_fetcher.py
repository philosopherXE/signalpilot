"""Dev.to fetching for SignalPilot."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable

from .models import RawItem

JsonFetcher = Callable[[str], Any]

DEVTO_ARTICLES_URL = "https://dev.to/api/articles"


@dataclass
class DevtoFetchResult:
    items: list[RawItem] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def fetch_devto(
    config: dict[str, Any],
    fetcher: JsonFetcher | None = None,
    fetched_at: str | None = None,
) -> DevtoFetchResult:
    result = DevtoFetchResult()
    if not config.get("enabled", False):
        return result

    fetcher = fetcher or fetch_json
    fetched_at = fetched_at or datetime.now(timezone.utc).isoformat()
    limit = int(config.get("limit", 10))
    tags = config.get("tags") or []
    if isinstance(tags, str):
        tags = [tags]
    tag = str(tags[0]) if tags else ""

    query = {"per_page": str(limit)}
    if tag:
        query["tag"] = tag
    url = f"{DEVTO_ARTICLES_URL}?{urllib.parse.urlencode(query)}"

    try:
        articles = fetcher(url)
    except Exception as exc:  # noqa: BLE001
        result.warnings.append(f"Dev.to failed: {exc}")
        return result

    if not isinstance(articles, list):
        result.warnings.append("Dev.to failed: article response was not a list.")
        return result

    for index, article in enumerate(articles[:limit], start=1):
        try:
            result.items.append(article_to_raw_item(article, config, index, fetched_at))
        except Exception as exc:  # noqa: BLE001
            result.warnings.append(f"Dev.to article {index} failed: {exc}")

    return result


def fetch_json(url: str) -> Any:
    request = urllib.request.Request(url, headers={"User-Agent": "SignalPilot/0.1 Dev.to Fetcher"})
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.loads(response.read().decode("utf-8"))


def article_to_raw_item(article: Any, config: dict[str, Any], raw_index: int, fetched_at: str) -> RawItem:
    if not isinstance(article, dict):
        raise ValueError("Dev.to article response was not an object.")
    title = str(article.get("title") or "Untitled Dev.to article").strip()
    url = str(article.get("url") or article.get("canonical_url") or "")
    description = str(article.get("description") or title).strip()
    tag_list = article.get("tag_list") or article.get("tags") or []
    if isinstance(tag_list, str):
        tag_list = [tag.strip() for tag in tag_list.split(",") if tag.strip()]
    category = str(config.get("category") or "developer community")
    comments_count = int(article.get("comments_count") or 0)
    reactions_count = int(article.get("public_reactions_count") or article.get("positive_reactions_count") or 0)

    return RawItem(
        raw_id=f"devto_{raw_index:03d}",
        source_id="src_devto",
        source_name="Dev.to",
        source_type="devto",
        source_url="https://dev.to/",
        title=title,
        url=url,
        published_at=article.get("published_at") or article.get("created_at"),
        fetched_at=fetched_at,
        raw_content=description,
        raw_excerpt=description[:240],
        author=(article.get("user") or {}).get("username") if isinstance(article.get("user"), dict) else None,
        language="en",
        tags=_normalize_tags(config, category, tag_list),
        metadata={
            "category": category,
            "fetch_method": "devto",
            "mock": False,
            "tags": tag_list,
            "reactions_count": reactions_count,
            "comments_count": comments_count,
            "source_credibility": config.get("credibility", 0.74),
            "source_trust_level": config.get("trust_level", "medium"),
        },
    )


def _normalize_tags(config: dict[str, Any], category: str, article_tags: list[Any]) -> list[str]:
    tags: list[str] = []
    configured_tags = config.get("tags") or []
    if isinstance(configured_tags, str):
        configured_tags = [configured_tags]
    tags.extend(str(tag) for tag in configured_tags)
    tags.extend(str(tag) for tag in article_tags)
    tags.append(category)
    return list(dict.fromkeys(tag for tag in tags if tag))
