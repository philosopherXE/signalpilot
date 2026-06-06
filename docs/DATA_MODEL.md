# SignalPilot Data Model

This document defines the core data structures used by SignalPilot. The goal is to make the MVP workflow clear and executable before connecting real RSS sources or real AI APIs.

SignalPilot uses four main models:

- `RawItem`: original fetched content.
- `NormalizedItem`: cleaned and standardized information item.
- `ProcessedSignal`: signal enriched by AI or mock AI scoring, classification, and summary.
- `TrendReport`: final report generated from processed signals.

## 1. Data Flow

```text
RawItem
  -> NormalizedItem
  -> ProcessedSignal
  -> TrendReport
```

Each model keeps a stable ID and a reference to the previous stage, so later development can trace how one final insight was produced from original source content.

## 2. RawItem

### Purpose

`RawItem` stores the original content collected from RSS feeds, simple web pages, or mock fetchers.

It should preserve enough source context for debugging and traceability. At this stage, content can still be messy or incomplete.

### Fields

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `raw_id` | string | yes | Unique ID for the raw item. |
| `source_id` | string | yes | Stable ID of the configured source. |
| `source_name` | string | yes | Human-readable source name. |
| `source_type` | string | yes | Source type, such as `rss`, `web`, or `mock`. |
| `source_url` | string | yes | URL of the source feed or page. |
| `title` | string | yes | Original title from the source. |
| `url` | string | yes | Original item URL. |
| `published_at` | string or null | no | Published time in ISO 8601 format if available. |
| `fetched_at` | string | yes | Time when SignalPilot fetched or mocked the item. |
| `raw_content` | string | yes | Original content, summary, or extracted body text. |
| `raw_excerpt` | string | no | Short excerpt for quick inspection. |
| `author` | string or null | no | Author if available. |
| `language` | string | no | Language code, such as `en` or `zh`. |
| `tags` | array of strings | no | Source-level or topic-level tags. |
| `metadata` | object | no | Extra source-specific information. |

### Example JSON

```json
{
  "raw_id": "raw_001",
  "source_id": "src_openai_blog",
  "source_name": "OpenAI Blog",
  "source_type": "rss",
  "source_url": "https://openai.com/blog/rss.xml",
  "title": "Mock: OpenAI releases a coding agent workspace",
  "url": "https://example.com/openai-coding-agent-workspace",
  "published_at": "2026-06-03T08:00:00Z",
  "fetched_at": "2026-06-03T10:00:00+08:00",
  "raw_content": "OpenAI introduced a coding agent workspace that can inspect repositories, suggest changes, and generate implementation plans.",
  "raw_excerpt": "OpenAI introduced a coding agent workspace for repository-level coding tasks.",
  "author": null,
  "language": "en",
  "tags": ["AI tools", "AI product updates"],
  "metadata": {
    "mock": true,
    "fetch_method": "mock_seed"
  }
}
```

## 3. NormalizedItem

### Purpose

`NormalizedItem` converts different raw source formats into one consistent structure. This model is the input for AI or mock AI processing.

The normalizer should clean text, add source context, extract basic keywords, and keep a reference to the original `raw_id`.

### Fields

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `item_id` | string | yes | Unique ID for the normalized item. |
| `raw_id` | string | yes | Reference to the original raw item. |
| `title` | string | yes | Cleaned title. |
| `url` | string | yes | Canonical item URL. |
| `source` | object | yes | Source metadata including ID, name, type, and URL. |
| `published_at` | string or null | no | Published time if available. |
| `fetched_at` | string | yes | Fetch time from the raw item. |
| `content` | string | yes | Cleaned content used for scoring and summarization. |
| `content_preview` | string | yes | Short preview for UI or reports. |
| `topic_tags` | array of strings | yes | Monitoring topics associated with the item. |
| `keywords` | array of strings | no | Extracted or mock keywords. |
| `detected_language` | string | no | Detected language code. |
| `content_hash` | string | no | Hash-like value for deduplication later. |
| `status` | string | yes | Processing status, usually `ready`. |
| `normalization_notes` | array of strings | no | Notes about cleanup or missing fields. |

### Example JSON

```json
{
  "item_id": "item_001",
  "raw_id": "raw_001",
  "title": "OpenAI releases a coding agent workspace",
  "url": "https://example.com/openai-coding-agent-workspace",
  "source": {
    "source_id": "src_openai_blog",
    "name": "OpenAI Blog",
    "type": "rss",
    "url": "https://openai.com/blog/rss.xml"
  },
  "published_at": "2026-06-03T08:00:00Z",
  "fetched_at": "2026-06-03T10:00:00+08:00",
  "content": "OpenAI introduced a coding agent workspace that can inspect repositories, suggest changes, and generate implementation plans.",
  "content_preview": "OpenAI introduced a coding agent workspace for repository-level coding tasks.",
  "topic_tags": ["AI coding tools", "AI product updates"],
  "keywords": ["coding agent", "workspace", "repository", "developer tools"],
  "detected_language": "en",
  "content_hash": "mock_hash_001",
  "status": "ready",
  "normalization_notes": ["Mock item normalized from seeded RSS-style data."]
}
```

## 4. ProcessedSignal

### Purpose

`ProcessedSignal` is the core product output before report generation. It represents an information item after AI or mock AI has evaluated its value.

This model supports the resume-relevant part of SignalPilot: turning raw information into scored, summarized, product-oriented signals.

### Fields

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `signal_id` | string | yes | Unique ID for the processed signal. |
| `item_id` | string | yes | Reference to the normalized item. |
| `title` | string | yes | Signal title. |
| `url` | string | yes | Source article or page URL. |
| `source` | object | yes | Source metadata. |
| `category` | string | yes | Signal category. |
| `priority` | string | yes | `high`, `medium`, or `low`. |
| `scores` | object | yes | Relevance, importance, novelty, actionability, and total score. |
| `summary` | string | yes | One-sentence summary. |
| `key_points` | array of strings | yes | Important points extracted from the item. |
| `why_it_matters` | string | yes | Product, operation, or research impact. |
| `user_impact` | string | yes | Likely impact on target users or market users. |
| `suggested_follow_up` | string | yes | Recommended next question or action. |
| `trend_tags` | array of strings | no | Tags used for trend grouping. |
| `processed_at` | string | yes | Processing time. |
| `processor` | object | yes | AI or mock processor metadata. |

### Score Object

Each score uses a 1-10 scale.

| Field | Type | Description |
| --- | --- | --- |
| `relevance` | number | Topic relevance. |
| `importance` | number | Business or product importance. |
| `novelty` | number | Newness of the signal. |
| `actionability` | number | Usefulness for follow-up action. |
| `total` | number | Sum of all dimensions. |

### Example JSON

```json
{
  "signal_id": "sig_001",
  "item_id": "item_001",
  "title": "OpenAI releases a coding agent workspace",
  "url": "https://example.com/openai-coding-agent-workspace",
  "source": {
    "source_id": "src_openai_blog",
    "name": "OpenAI Blog",
    "type": "rss"
  },
  "category": "product_update",
  "priority": "high",
  "scores": {
    "relevance": 10,
    "importance": 9,
    "novelty": 8,
    "actionability": 9,
    "total": 36
  },
  "summary": "OpenAI is moving coding agents from single-turn assistance toward repository-level workspaces.",
  "key_points": [
    "The workspace focuses on repository inspection and implementation planning.",
    "This strengthens the trend of AI tools becoming task agents instead of chat assistants."
  ],
  "why_it_matters": "Product managers should watch whether developer tools shift from assistant features to workflow ownership.",
  "user_impact": "Developer users may expect AI tools to understand project context and complete larger coding tasks.",
  "suggested_follow_up": "Compare this workflow with Cursor, GitHub Copilot, and other agentic IDE experiences.",
  "trend_tags": ["agentic_coding", "developer_workflow", "AI IDE"],
  "processed_at": "2026-06-03T10:10:00+08:00",
  "processor": {
    "mode": "mock",
    "model": "mock-signalpilot-v1"
  }
}
```

## 5. TrendReport

### Purpose

`TrendReport` is the final product-facing output. It groups processed signals into a readable report for product managers, operators, and industry researchers.

The report should not only list news. It should explain what changed, why it matters, and what to do next.

### Fields

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `report_id` | string | yes | Unique report ID. |
| `title` | string | yes | Report title. |
| `monitoring_topic` | string | yes | Topic being monitored. |
| `period` | object | yes | Start and end time of the report period. |
| `generated_at` | string | yes | Report generation time. |
| `source_count` | number | yes | Number of sources represented. |
| `raw_item_count` | number | yes | Count of raw items considered. |
| `processed_signal_count` | number | yes | Count of processed signals. |
| `top_signals` | array of objects | yes | Highest priority signals. |
| `high_priority_trends` | array of objects | yes | Main trends requiring attention. |
| `competitor_or_industry_updates` | array of objects | yes | Competitor or market changes. |
| `user_impact_assessment` | array of strings | yes | Impact on users or target market. |
| `recommended_actions` | array of strings | yes | Follow-up actions. |
| `metadata` | object | no | Report mode, processor, and mock flags. |

### Example JSON

```json
{
  "report_id": "report_2026_06_03_mock",
  "title": "SignalPilot Daily Insight Report: AI Coding Tools",
  "monitoring_topic": "AI coding tools",
  "period": {
    "start": "2026-06-03T00:00:00+08:00",
    "end": "2026-06-03T23:59:59+08:00"
  },
  "generated_at": "2026-06-03T10:30:00+08:00",
  "source_count": 4,
  "raw_item_count": 8,
  "processed_signal_count": 8,
  "top_signals": [
    {
      "signal_id": "sig_001",
      "title": "OpenAI releases a coding agent workspace",
      "priority": "high",
      "total_score": 36
    }
  ],
  "high_priority_trends": [
    {
      "trend": "Coding tools are shifting from autocomplete to agentic task execution.",
      "evidence_signal_ids": ["sig_001", "sig_002", "sig_003"],
      "product_meaning": "Users may start evaluating AI coding tools by workflow completion rate, not suggestion quality."
    }
  ],
  "competitor_or_industry_updates": [
    {
      "name": "GitHub Copilot",
      "update": "Mock signal indicates deeper pull request automation."
    }
  ],
  "user_impact_assessment": [
    "Developers may expect tools to understand repository context by default."
  ],
  "recommended_actions": [
    "Build a comparison table for agentic coding workflows across OpenAI, Cursor, GitHub Copilot, and Google."
  ],
  "metadata": {
    "mode": "mock",
    "model": "mock-signalpilot-v1"
  }
}
```

## 6. Design Notes For Future Development

- The mock data should have the same shape as future real pipeline output.
- Real AI API mode should only replace the content inside `ProcessedSignal`, not the model structure.
- Report generation should work from `processed_signals.json` even when network fetching is unavailable.
- Deduplication can later use `url`, `title`, and `content_hash`.
- The data model favors explainability over database optimization because the MVP is local-first and resume-oriented.

