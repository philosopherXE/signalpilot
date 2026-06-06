from __future__ import annotations

from src.signalpilot.filtering import apply_filters
from src.signalpilot.models import NormalizedItem, RawItem
from src.signalpilot.pipeline import normalize_raw_item


def make_item(
    raw_item: RawItem,
    index: int,
    title: str,
    source_type: str = "rss",
    category: str = "developer-tools",
    credibility: float = 0.8,
    content: str | None = None,
) -> NormalizedItem:
    raw = RawItem.from_dict(
        {
            **raw_item.to_dict(),
            "raw_id": f"raw_filter_{index}",
            "title": title,
            "url": f"https://example.com/filter/{index}",
            "source_type": source_type,
            "raw_content": content if content is not None else f"{title} for AI developer tools and product analytics.",
            "tags": [category],
            "metadata": {
                **raw_item.metadata,
                "category": category,
                "source_credibility": credibility,
            },
        }
    )
    return normalize_raw_item(raw, index)


def base_config(**overrides):
    config = {
        "include_keywords": ["AI coding", "developer tools", "agent"],
        "exclude_keywords": ["sponsored", "coupon"],
        "require_keyword_match": False,
        "enabled_source_types": ["rss", "hacker_news", "devto"],
        "enabled_categories": ["developer-tools", "product"],
        "min_source_credibility": 0.6,
        "max_items_before_ai": 30,
        "source_weighting": {"rss": 1.0, "hacker_news": 1.1, "devto": 0.9},
    }
    config.update(overrides)
    return config


def test_include_keywords_enter_matched_keywords_and_sort_first(raw_item):
    matched = make_item(raw_item, 1, "AI coding agent improves developer tools")
    unmatched = make_item(raw_item, 2, "Quarterly company update")

    result = apply_filters([unmatched, matched], base_config())

    assert result.kept_items[0].item_id == matched.item_id
    assert "AI coding" in result.kept_items[0].matched_keywords
    assert "agent" in result.kept_items[0].matched_keywords
    assert result.filter_stats["items_after_filter"] == 2


def test_require_keyword_match_false_keeps_unmatched_items(raw_item):
    item = make_item(raw_item, 1, "Quarterly company update", content="Quarterly company operating update.")

    result = apply_filters([item], base_config(include_keywords=["quantum database"], require_keyword_match=False))

    assert len(result.kept_items) == 1
    assert result.filter_stats["filtered_by_missing_include_keywords"] == 0


def test_require_keyword_match_true_filters_unmatched_items(raw_item):
    item = make_item(raw_item, 1, "Quarterly company update", content="Quarterly company operating update.")

    result = apply_filters([item], base_config(include_keywords=["quantum database"], require_keyword_match=True))

    assert len(result.kept_items) == 0
    assert result.filtered_items[0].filter_reason == "missing_include_keywords"
    assert result.filter_stats["filtered_by_missing_include_keywords"] == 1


def test_exclude_keywords_filter_item(raw_item):
    item = make_item(raw_item, 1, "Sponsored AI coding coupon roundup")

    result = apply_filters([item], base_config())

    assert len(result.kept_items) == 0
    assert result.filtered_items[0].filter_reason == "exclude_keywords"
    assert result.filter_stats["filtered_by_exclude_keywords"] == 1


def test_source_type_filter(raw_item):
    item = make_item(raw_item, 1, "AI coding update", source_type="web")

    result = apply_filters([item], base_config(enabled_source_types=["rss"]))

    assert len(result.kept_items) == 0
    assert result.filter_stats["filtered_by_source_type"] == 1


def test_category_filter(raw_item):
    item = make_item(raw_item, 1, "AI coding update", category="finance")

    result = apply_filters([item], base_config(enabled_categories=["developer-tools"]))

    assert len(result.kept_items) == 0
    assert result.filter_stats["filtered_by_category"] == 1


def test_source_credibility_filter(raw_item):
    item = make_item(raw_item, 1, "AI coding update", credibility=0.4)

    result = apply_filters([item], base_config(min_source_credibility=0.6))

    assert len(result.kept_items) == 0
    assert result.filter_stats["filtered_by_credibility"] == 1


def test_max_items_before_ai_truncates_after_sorting(raw_item):
    items = [
        make_item(raw_item, 1, "AI coding agent update"),
        make_item(raw_item, 2, "Developer tools release"),
        make_item(raw_item, 3, "Product analytics update"),
    ]

    result = apply_filters(items, base_config(max_items_before_ai=2))

    assert len(result.kept_items) == 2
    assert len(result.filtered_items) == 1
    assert result.filter_stats["truncated_by_max_items"] == 1


def test_source_weighting_does_not_raise_and_affects_score(raw_item):
    rss_item = make_item(raw_item, 1, "AI coding update", source_type="rss")
    hn_item = make_item(raw_item, 2, "AI coding update from HN", source_type="hacker_news")

    result = apply_filters([rss_item, hn_item], base_config(source_weighting={"rss": 0.8, "hacker_news": 1.2}))

    assert len(result.kept_items) == 2
    assert result.kept_items[0].source["type"] == "hacker_news"
    assert result.filter_stats["source_weighting"]["hacker_news"] == 1.2


def test_filter_stats_counts_are_consistent(raw_item):
    kept = make_item(raw_item, 1, "AI coding agent update")
    excluded = make_item(raw_item, 2, "Sponsored coupon for developer tools")

    result = apply_filters([kept, excluded], base_config())

    assert result.filter_stats["items_before_filter"] == 2
    assert result.filter_stats["items_after_filter"] == 1
    assert result.filter_stats["filtered_out"] == 1
    assert result.filter_stats["source_counts_before_filter"]["rss"] == 2
    assert result.filter_stats["source_counts_after_filter"]["rss"] == 1


def test_short_keyword_does_not_match_inside_word(raw_item):
    item = make_item(raw_item, 1, "Frontend forms guide", content="A practical frontend forms guide.")

    result = apply_filters([item], base_config(include_keywords=["IDE"], require_keyword_match=True))

    assert len(result.kept_items) == 0
    assert result.filtered_items[0].filter_reason == "missing_include_keywords"
