# SignalPilot Technical Plan

## 1. Technical Principles

SignalPilot should stay lightweight, local-first, and easy to explain in an interview.

Technical decisions should support three goals:

- Build a complete MVP workflow quickly.
- Keep the architecture clear enough for product manager resume presentation.
- Allow AI features to run in mock mode before real API integration.

## 2. Technology Choices

### Language

Python.

Reason:

- Suitable for data processing, RSS parsing, text cleanup, and report generation.
- Easy to demonstrate as a compact MVP.
- Friendly for later integration with AI APIs.

### Configuration

JSON file.

Reason:

- Easy for users to read and edit.
- No database or admin UI required in the MVP.
- Good enough for source configuration and demo scenarios.

### Data Storage

Local files.

Planned storage format:

- Raw fetched data: JSON.
- Processed signals: JSON.
- Reports: Markdown.

Reason:

- Keeps the project simple.
- Makes outputs inspectable.
- Avoids premature database setup.

### Fetching

MVP will support:

- RSS fetching.
- Simple web page fetching.

Suggested libraries for later implementation:

- `feedparser` for RSS.
- `requests` for HTTP fetching.
- `beautifulsoup4` for simple HTML parsing.

### AI Processing

MVP must support two modes:

- `mock`: no API key required, uses deterministic rules or sample responses.
- `api`: reserved for later real AI API integration.

Mock mode is required first so the full product loop can be tested before connecting any paid or external service.

### Report Output

Markdown report.

Reason:

- Easy to generate.
- Easy to read locally.
- Easy to include in portfolio screenshots.
- Can later be converted into HTML.

## 3. Project Directory Design

Current and planned structure:

```text
SignalPilot/
  README.md
  config/
  data/
    config.example.json
    raw/
    processed/
    reports/
  docs/
    PRD.md
    CODEX_WORKFLOW.md
    MVP_SPEC.md
    TECH_PLAN.md
  scripts/
  src/
    signalpilot/
      __init__.py
      config_loader.py
      fetchers/
        __init__.py
        rss_fetcher.py
        web_fetcher.py
      processing/
        __init__.py
        normalizer.py
        ai_processor.py
        trend_analyzer.py
      storage/
        __init__.py
        file_store.py
      reporting/
        __init__.py
        markdown_report.py
      cli.py
  tests/
```

The current step only creates documentation and config template. The code files above are planned for later steps.

## 4. Module Breakdown

### `config_loader.py`

Responsibility:

- Read local config JSON.
- Validate required fields.
- Return project settings and enabled sources.

Planned inputs:

- `data/config.json`

Planned outputs:

- Monitoring topic.
- AI mode.
- Source list.
- Report settings.

### `fetchers/rss_fetcher.py`

Responsibility:

- Fetch RSS feed items.
- Extract title, URL, published time, and summary.
- Return raw item list.

### `fetchers/web_fetcher.py`

Responsibility:

- Fetch simple web pages.
- Extract page title and readable text.
- Return raw item list.

MVP web fetching should stay basic. It does not need to handle JavaScript-heavy websites.

### `processing/normalizer.py`

Responsibility:

- Convert RSS and web results into one unified item schema.
- Add fetched time and source metadata.
- Prepare items for AI processing.

### `processing/ai_processor.py`

Responsibility:

- Score each normalized item.
- Classify each item.
- Generate summaries and key points.
- Support both `mock` and later `api` mode.

Mock mode should be implemented first.

### `processing/trend_analyzer.py`

Responsibility:

- Rank signals by score.
- Group repeated themes by category, keywords, or mock AI output.
- Generate opportunities, risks, and recommended actions.

### `storage/file_store.py`

Responsibility:

- Save raw items to `data/raw/`.
- Save processed signals to `data/processed/`.
- Save reports to `data/reports/`.
- Keep file naming predictable for demo and debugging.

### `reporting/markdown_report.py`

Responsibility:

- Convert processed signals and trend insights into a Markdown report.
- Keep report readable for product and research users.

### `cli.py`

Responsibility:

- Provide a simple local command workflow later.
- Example planned command:

```text
python -m signalpilot.cli run --config data/config.json
```

## 5. Development Order

### Step 1: Product Definition

Completed:

- README.
- PRD.
- Codex workflow document.
- Base directory structure.

### Step 2: Executable MVP Plan

Current step:

- MVP spec.
- Technical plan.
- Example source config.

### Step 3: Data Schema And Sample Data

Next recommended step:

- Define normalized item schema.
- Define processed signal schema.
- Create sample raw data.
- Create sample processed signal data.
- Create one example Markdown report manually or with minimal helper logic.

### Step 4: Config Loader And Mock Pipeline

- Implement config loading.
- Implement mock fetcher.
- Implement normalizer.
- Implement mock AI scoring and summary.
- Generate report from sample data.

### Step 5: RSS Fetching

- Add real RSS fetching.
- Store raw fetched items.
- Run mock AI processing on real RSS results.

### Step 6: Simple Web Fetching

- Add simple static page fetching.
- Add basic text extraction.
- Add graceful fallback when a site cannot be parsed.

### Step 7: Report Polish

- Improve report structure.
- Add top signal ranking.
- Add trend grouping.
- Add demo-ready report example.

### Step 8: Resume And Portfolio Polish

- Update README with demo flow.
- Add screenshots or sample output.
- Write resume bullets.
- Add clear project architecture explanation.

## 6. Testing Plan

### Documentation And Config Checks

- Confirm JSON config can be parsed.
- Confirm required fields are present.
- Confirm disabled sources are ignored.

### Unit Tests

Later tests should cover:

- Config loading.
- Source filtering.
- RSS item normalization.
- Web item normalization.
- Mock AI scoring output shape.
- Trend grouping output shape.
- Markdown report generation.

### Integration Tests

MVP integration test:

1. Load config.
2. Fetch or simulate source items.
3. Normalize items.
4. Run mock AI processing.
5. Generate processed signals.
6. Generate Markdown report.

The first full integration test should run without network access by using mock data.

### Manual Demo Checks

Before presenting the project:

- Can the user explain the monitoring topic in 30 seconds?
- Does the report show useful top signals?
- Are summaries concise and product-oriented?
- Are trends more valuable than raw links?
- Can the full workflow be shown from config to report?

## 7. Risks And Fallback Strategies

### Risk: Web Pages Are Hard To Parse

Fallback:

- Prioritize RSS sources first.
- Keep web fetching limited to simple static pages.
- Allow manual sample data for demo.

### Risk: AI API Is Unavailable Or Costs Money

Fallback:

- Use mock mode as the default.
- Keep output schema identical between mock and real API mode.
- Add real API integration only after the workflow is proven.

### Risk: Reports Become Generic

Fallback:

- Use product-oriented scoring dimensions.
- Include `why_it_matters` and `suggested_follow_up`.
- Make trend sections focus on opportunities, risks, and actions.

### Risk: MVP Becomes Too Large

Fallback:

- Keep P0 limited to config, fetch, normalize, mock AI, and Markdown report.
- Delay UI, database, scheduling, login, and deployment.

### Risk: Network Fetching Is Unstable

Fallback:

- Provide sample raw data.
- Add mock fetch mode.
- Let report generation run from local files.

## 8. Simplified Horizon Mapping

| Horizon Idea | SignalPilot MVP Version |
| --- | --- |
| Multi-source monitoring | Small JSON-configured RSS/web sources |
| AI signal evaluation | Mockable score and category processor |
| Summaries | Item-level summary and key points |
| Trend insight | Markdown report with repeated themes |
| Automation | Manual run first, simple schedule later |
| Integrations | Removed from MVP |

## 9. Definition Of Done

The technical MVP is done when:

- A complete local run can start from a config file.
- Data can move through fetch, normalize, score, summarize, analyze, and report stages.
- Mock mode works without any API key.
- Outputs are stored in readable local files.
- The final report is strong enough to support a product manager internship interview story.

