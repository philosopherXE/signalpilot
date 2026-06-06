from __future__ import annotations

from src.signalpilot.models import NormalizedItem, RawItem
from src.signalpilot.pipeline import normalize_raw_item


def test_raw_item_can_be_created_from_dict(raw_item):
    assert isinstance(raw_item, RawItem)
    assert raw_item.raw_id == "raw_001"
    assert raw_item.source_name == "OpenAI Blog"


def test_raw_item_can_be_normalized(raw_item):
    normalized = normalize_raw_item(raw_item, 1)

    assert isinstance(normalized, NormalizedItem)
    assert normalized.item_id == "item_001"
    assert normalized.raw_id == raw_item.raw_id
    assert normalized.title == "OpenAI releases a coding agent workspace"
    assert normalized.source["name"] == "OpenAI Blog"
    assert normalized.status == "ready"
    assert "AI tools" in normalized.topic_tags
    assert normalized.content_hash


def test_normalization_does_not_inject_monitoring_topic(raw_item):
    raw = RawItem.from_dict(
        {
            **raw_item.to_dict(),
            "raw_id": "raw_no_topic",
            "title": "General developer update",
            "tags": ["developer community"],
        }
    )

    normalized = normalize_raw_item(raw, 1)

    assert "AI coding tools" not in normalized.topic_tags
    assert normalized.topic_tags == ["developer community"]
