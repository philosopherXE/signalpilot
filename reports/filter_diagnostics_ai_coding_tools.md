# SignalPilot Filtering Diagnostics

- Requested / actual mode: `mock` / `mock`
- Preset: `ai_coding_tools`
- Formal diagnosis success: `True`
- Generated from fallback: `False`

## Pipeline Counts

- raw_items: 6
- normalized_items: 6
- deduped_items: 6
- filtering_before: 6
- filtering_after: 4
- filtered_out: 2

## Preset / Filtering Rules

- require_keyword_match: `True`
- enabled_source_types: rss, hacker_news, devto, web
- enabled_categories: AI product updates, AI research, developer workflow, developer community, ai-tools, developer-tools, AI IDE, AI models
- min_source_credibility: 0.6
- max_items_before_ai: 25
- include_keywords: AI coding, coding agent, AI agent, agent workflow, IDE, developer tools, developer experience, workflow, Copilot, Cursor, repository, pull request, code model, multi-file, diff
- source_weighting: rss: 1.05, hacker_news: 1.1, devto: 0.9, web: 0.9

## Source Flow

| Source | Raw | Normalized | Deduped | Kept | Filtered | Retention | Main filter reason | Content hit rate | Config/tag only hit rate | Avg relevance |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| rss | 4 | 4 | 4 | 3 | 1 | 0.75 | filtered_by_category | 1.0 | 0.0 | 1.539 |
| web | 2 | 2 | 2 | 1 | 1 | 0.5 | filtered_by_category | 1.0 | 0.0 | 1.341 |

## Dev.to Diagnosis

- Dev.to was not present in this diagnostic run.

## Hacker News Diagnosis

- Hacker News was not present in this diagnostic run.

## Suggested Actions

- keep_current: Do not adjust source_weighting from this diagnostic alone.
- product_ops_check: Dev.to may be more useful under product_ops or broad_watch than under ai_coding_tools.
