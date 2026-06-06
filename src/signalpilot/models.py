"""Data models for the SignalPilot mock MVP."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class RawItem:
    raw_id: str
    source_id: str
    source_name: str
    source_type: str
    source_url: str
    title: str
    url: str
    published_at: str | None
    fetched_at: str
    raw_content: str
    raw_excerpt: str = ""
    author: str | None = None
    language: str = "en"
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RawItem":
        return cls(**data)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class NormalizedItem:
    item_id: str
    raw_id: str
    title: str
    url: str
    source: dict[str, Any]
    published_at: str | None
    fetched_at: str
    content: str
    content_preview: str
    topic_tags: list[str]
    keywords: list[str]
    detected_language: str
    content_hash: str
    status: str = "ready"
    normalization_notes: list[str] = field(default_factory=list)
    matched_keywords: list[str] = field(default_factory=list)
    filter_reason: str = ""
    relevance_score: float = 1.0
    source_weight: float = 1.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ProcessedSignal:
    signal_id: str
    item_id: str
    title: str
    url: str
    source: dict[str, Any]
    category: str
    priority: str
    scores: dict[str, int]
    summary: str
    key_points: list[str]
    why_it_matters: str
    user_impact: str
    suggested_follow_up: str
    trend_tags: list[str]
    processed_at: str
    processor: dict[str, str]
    original_title: str = ""
    original_excerpt: str = ""
    zh_summary: str = ""
    zh_impact: str = ""
    zh_suggested_follow_up: str = ""
    matched_keywords: list[str] = field(default_factory=list)
    relevance_score: float = 1.0
    source_weight: float = 1.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TrendReport:
    report_id: str
    title: str
    monitoring_topic: str
    period: dict[str, str]
    generated_at: str
    source_count: int
    raw_item_count: int
    processed_signal_count: int
    run_summary: dict[str, Any]
    top_signals: list[dict[str, Any]]
    high_priority_trends: list[dict[str, Any]]
    competitor_or_industry_updates: list[dict[str, Any]]
    user_impact_assessment: list[str]
    recommended_actions: list[str]
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
