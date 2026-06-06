# SignalPilot Real Data Regression Check

- Report ID: `report_20260606_131516_live`
- Generated at: 2026-06-06T13:15:16.850992+00:00
- Requested/actual data mode: `live` / `live`
- Requested/actual AI mode: `api` / `api`
- Signal analysis mode: `api`
- Run type: `full_acceptance_run`
- Acceptance success: `True`
- Acceptance failures: -
- Provider / Model: `wanfeng` / `gpt-5.4-mini`
- Endpoint URL: `https://api.wanfeng.me/v1/responses`
- Preset: AI 编程工具聚焦 (`ai_coding_tools`)

## Core Metrics

- Input items: 21
- Processed signals: 13
- Visible signals: 5
- High priority signals: 0
- Medium priority signals: 3
- Low priority signals: 2
- High priority ratio: 0.0
- Data fallback: False
- AI fallback: False
- Fallback reason: -
- API fallback mock count: 0
- Low confidence count: 2
- Signals without matched keywords: 0
- Average relevance score: 1.48
- Average source credibility: 0.792

## API Analysis Scope

- API validation mode: `full`
- Debug partial run: False
- max_api_items: -
- API items requested: 13
- API items analyzed: 13
- API items skipped: 0
- API fallback count: 0
- API success rate: 1.0
- API total elapsed seconds: 115.411
- API average elapsed ms: 14669
- API timeout count: 0
- API retry count: 1
- Analysis concurrency: 2
- Throttle seconds: 0.5
- Request timeout seconds: 45

## Evidence Status Distribution

- topic_matched_follow_up_ready: 3
- low_confidence_review_required: 2

## Source Status

- Successful sources: rss, hacker_news, devto
- Failed sources: -
- Source counts: rss: 62, hacker_news: 10, devto: 10

## Regression Judgements

- Formal acceptance passed: real data and API AI succeeded without data or AI fallback.

## Manual Review Focus

- Review low-confidence, keyword-missing, and fallback mock signals before treating them as product conclusions.
- Compare original titles, Chinese interpretations, and follow-up actions for over-inference.
- If API AI is used, check whether API fallback mock signals were incorrectly prioritized.
