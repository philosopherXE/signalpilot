"""RSS fetching and parsing for SignalPilot.

This module intentionally uses the Python standard library so the RSS mode can
be tested without adding parser dependencies. It keeps failures isolated per
source and returns warnings instead of breaking the full pipeline.
"""

from __future__ import annotations

import html
import re
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable

from .models import RawItem

Fetcher = Callable[[str], str]


@dataclass
class RssFetchResult:
    items: list[RawItem] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def fetch_rss_sources(
    sources: list[dict[str, Any]],
    fetcher: Fetcher | None = None,
    fetched_at: str | None = None,
) -> RssFetchResult:
    fetcher = fetcher or fetch_url
    fetched_at = fetched_at or datetime.now(timezone.utc).isoformat()
    result = RssFetchResult()
    raw_index = 1

    for source_index, source in enumerate(sources, start=1):
        if not source.get("enabled", False):
            continue

        source_name = source.get("name", f"RSS Source {source_index}")
        source_url = source.get("url", "")
        try:
            xml_text = fetcher(source_url)
            entries = parse_rss_entries(xml_text)
            limit = int(source.get("limit") or source.get("fetch_limit") or len(entries))
            for entry in entries[:limit]:
                result.items.append(
                    entry_to_raw_item(
                        entry=entry,
                        source=source,
                        source_index=source_index,
                        raw_index=raw_index,
                        fetched_at=fetched_at,
                    )
                )
                raw_index += 1
        except Exception as exc:  # noqa: BLE001 - per-source isolation is intentional.
            result.warnings.append(f"{source_name} failed: {exc}")

    return result


def fetch_url(url: str) -> str:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "SignalPilot/0.1 RSS Fetcher"},
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        return response.read().decode("utf-8", errors="replace")


def parse_rss_entries(xml_text: str) -> list[dict[str, str | None]]:
    root = ET.fromstring(xml_text)
    entries = root.findall(".//item")
    if not entries:
        entries = root.findall(".//{http://www.w3.org/2005/Atom}entry")
    return [_parse_entry(entry) for entry in entries]


def entry_to_raw_item(
    entry: dict[str, str | None],
    source: dict[str, Any],
    source_index: int,
    raw_index: int,
    fetched_at: str,
) -> RawItem:
    source_name = source.get("name", f"RSS Source {source_index}")
    source_id = source.get("id") or _slug(source_name)
    category = source.get("category") or _first(source.get("topics"), "rss")
    title = entry.get("title") or "Untitled RSS item"
    url = entry.get("url") or source.get("url", "")
    content = entry.get("content") or entry.get("summary") or title

    return RawItem(
        raw_id=f"rss_{raw_index:03d}",
        source_id=source_id,
        source_name=source_name,
        source_type="rss",
        source_url=source.get("url", ""),
        title=_clean_text(title),
        url=url,
        published_at=entry.get("published_at"),
        fetched_at=fetched_at,
        raw_content=_clean_text(content),
        raw_excerpt=_clean_text(entry.get("summary") or content)[:240],
        author=entry.get("author"),
        language=source.get("language", "en"),
        tags=_normalize_tags(source, category),
        metadata={
            "category": category,
            "fetch_method": "rss",
            "mock": False,
            "source_credibility": source.get("credibility"),
            "source_trust_level": source.get("trust_level", "medium"),
        },
    )


def _parse_entry(entry: ET.Element) -> dict[str, str | None]:
    title = _text(entry, "title")
    link = _link(entry)
    published_at = _text(entry, "pubDate") or _text(entry, "published") or _text(entry, "updated")
    summary = _text(entry, "description") or _text(entry, "summary")
    content = _text(entry, "encoded") or _text(entry, "content") or summary
    author = _text(entry, "author") or _text(entry, "creator")
    return {
        "title": title,
        "url": link,
        "published_at": published_at,
        "summary": _strip_html(summary),
        "content": _strip_html(content),
        "author": author,
    }


def _text(entry: ET.Element, local_name: str) -> str | None:
    for child in entry.iter():
        if _local_name(child.tag) == local_name and child.text:
            return html.unescape(child.text.strip())
    return None


def _link(entry: ET.Element) -> str | None:
    for child in entry.iter():
        if _local_name(child.tag) != "link":
            continue
        href = child.attrib.get("href")
        if href:
            return href
        if child.text and child.text.strip():
            return child.text.strip()
    return None


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _strip_html(value: str | None) -> str:
    if not value:
        return ""
    without_tags = re.sub(r"<[^>]+>", " ", value)
    return _clean_text(html.unescape(without_tags))


def _clean_text(value: str | None) -> str:
    return " ".join((value or "").replace("\n", " ").split())


def _slug(value: str) -> str:
    lowered = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return f"src_{lowered or 'rss'}"


def _first(values: Any, fallback: str) -> str:
    if isinstance(values, list) and values:
        return str(values[0])
    return fallback


def _normalize_tags(source: dict[str, Any], category: str) -> list[str]:
    tags = source.get("topics") or []
    if not isinstance(tags, list):
        tags = [str(tags)]
    if category not in tags:
        tags.append(category)
    return list(dict.fromkeys(str(tag) for tag in tags))
