# SignalPilot Project Handoff

## Project Status

SignalPilot is a runnable AI product intelligence MVP. It collects public signals from RSS, Hacker News, and Dev.to, applies a daily time window and topic preset, generates AI-assisted Chinese product intelligence, and exports Markdown, JSON, dashboard data, history, regression checks, and manual evaluation templates.

The current version is suitable for GitHub submission and demo review after confirming no local secrets are staged.

## Run Mock

Use mock data and mock AI when you want a stable local demo without network or API calls.

```bash
python -m src.signalpilot.main --mode mock --ai-mode mock
```

Expected outputs:

- `reports/generated_report.md`
- `data/generated/trend_report.json`
- `web/trend_report.json`
- `data/evaluation/latest_evaluation_template.csv`

## Run RSS

Use RSS mode with mock AI to verify real RSS ingestion without spending API quota.

```bash
python -m src.signalpilot.main --mode rss --ai-mode mock
```

RSS mode applies the configured daily time window to real items. If an RSS source fails, the run should keep going and record a warning.

## Run Live/API

Use live/API mode for formal validation with real data and real AI analysis.

```bash
python -m src.signalpilot.main --regression-check --mode live --ai-mode api --preset ai_coding_tools
```

Do not use `--max-api-items` for formal acceptance. That flag is only for debug partial runs.

## Open Dashboard

Start a local static server:

```bash
python -m http.server 8000 --directory web
```

Then open:

```text
http://localhost:8000
```

Useful dashboard files:

- `web/trend_report.json`
- `web/regression_check.json`
- `web/evaluation_summary.json`
- `web/source_diversity_diagnosis.json`

## Formal Acceptance Criteria

For a live/API run to count as a real acceptance success, check `data/generated/regression_check.json`:

- `acceptance_success=true`
- `actual_mode=live`
- `actual_ai_mode=api`
- `data_fallback_used=false`
- `ai_fallback_used=false`
- `api_fallback_count=0`
- `debug_partial_run=false`

Fallback runs are useful for resilience testing, but they should not be described as real AI acceptance success.

## Manual Evaluation

Generate a summary from an evaluation CSV:

```bash
python -m src.signalpilot.main --summarize-evaluation --evaluation-file data/evaluation/latest_evaluation_template.csv
```

Common evaluation files:

- `data/evaluation/live_acceptance_evaluation_sample.csv`
- `data/evaluation/live_source_stratified_evaluation_sample.csv`
- `data/evaluation/hacker_news_cross_run_evaluation_sample.csv`
- `data/evaluation/community_exploration_evaluation_sample.csv`
- `data/evaluation/community_supplement_review_sample.csv`

Evaluation summaries are written to:

- `reports/evaluation_summary.md`
- `data/generated/evaluation_summary.json`
- `web/evaluation_summary.json`

## Current Known Limits

- This is an MVP prototype, not a production monitoring system.
- RSS freshness depends on each source's publishing cadence and feed availability.
- Community signals can be noisy and should be treated as exploratory.
- AI analysis should be reviewed before being used for high-stakes decisions.
- Formal acceptance requires real network and valid API credentials.

## Before GitHub Submission

Check:

- `.env` is not staged.
- `.env.example` contains placeholders only.
- Generated examples are intentional and safe to publish.
- `.pytest_cache`, `__pycache__`, `*.pyc`, logs, and temporary files are ignored.
- No real API keys appear in README, docs, reports, web assets, source code, or config examples.
- `python -m pytest` passes.
- Mock and RSS demo commands run successfully.

## Recommended Screenshots

Capture:

- `reports/generated_report.md`: final Markdown report.
- Web dashboard home view.
- Top signals section.
- Daily time window / acceptance status area.
- Community supplement section when using `community_exploration`.
- `reports/regression_check.md`: formal acceptance result.
- `reports/evaluation_summary.md`: manual evaluation summary.

## Suggested Commit

After reviewing staged files:

```bash
git commit -m "Finalize SignalPilot product intelligence MVP"
```
