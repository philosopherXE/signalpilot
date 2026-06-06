# SignalPilot Filtering Diagnostics

- Requested / actual mode: `live` / `live`
- Preset: `community_exploration`
- Formal diagnosis success: `True`
- Generated from fallback: `False`

## Pipeline Counts

- raw_items: 50
- normalized_items: 50
- deduped_items: 50
- filtering_before: 50
- filtering_after: 30
- filtered_out: 20

## Preset / Filtering Rules

- require_keyword_match: `False`
- enabled_source_types: rss, hacker_news, devto, web
- enabled_categories: AI product updates, AI research, developer workflow, developer community, ai-tools, developer-tools, product, pricing, market_signal, user_need, AI IDE, AI models, AI tools
- min_source_credibility: 0.5
- max_items_before_ai: 30
- include_keywords: agent, AI, coding, developer, workflow, IDE, tools, open source, productivity, automation, evaluation, local model, feedback, MCP, LLM, security
- source_weighting: rss: 0.85, hacker_news: 1.15, devto: 1.1, web: 0.9

## Source Flow

| Source | Raw | Normalized | Deduped | Kept | Filtered | Retention | Main filter reason | Content hit rate | Config/tag only hit rate | Avg relevance |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| devto | 10 | 10 | 10 | 10 | 0 | 1.0 | - | 0.6 | 0.4 | 1.672 |
| hacker_news | 10 | 10 | 10 | 10 | 0 | 1.0 | - | 0.0 | 1.0 | 1.794 |
| rss | 30 | 30 | 30 | 10 | 20 | 0.333 | truncated_by_max_items | 0.633 | 0.367 | 1.315 |

## Dev.to Diagnosis

- Dev.to fetched 10 items and kept 10 before AI analysis.
- Configured Dev.to tags: ai, webdev; category: developer community; credibility: 0.74.

## Hacker News Diagnosis

- Hacker News fetched 10 items and kept 10 before AI analysis.
- Average relevance score is 1.794; content keyword hit rate is 0.0.
- HN appears to be kept largely by configured source topics rather than actual story text, which explains low manual relevance.
- Configured HN story_type: top; min_score: 20; limit: 10.

## Suggested Actions

- keep_current: Do not adjust source_weighting from this diagnostic alone.
- community_supplement: Treat this as a community weak-signal view, not a replacement for the formal ai_coding_tools daily report.
- hn_exploration: HN is often kept by configured topics rather than article text; consider an HN exploration preset instead of ranking changes.
- product_ops_check: Dev.to may be more useful under product_ops or broad_watch than under ai_coding_tools.
