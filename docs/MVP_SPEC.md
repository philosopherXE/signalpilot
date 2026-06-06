# SignalPilot MVP Specification

## 1. MVP Goal

SignalPilot 的 MVP 目标是把 Horizon 的核心信息监测思想简化为一个适合个人使用、适合产品经理实习简历展示的 AI 信息监测闭环。

MVP 不追求复杂平台能力，而是验证一个清晰的产品价值：

> 用户配置少量信息源后，SignalPilot 可以抓取信息、过滤噪音、用 AI 评分和摘要，并输出一份可阅读的趋势洞察报告。

这个版本需要体现：

- 信息聚合能力：从 RSS 或简单网页中收集信息。
- AI 判断能力：对信息进行 relevance、importance、novelty、actionability 评分。
- 内容压缩能力：生成摘要、关键点和建议行动。
- 产品洞察能力：从多个信号中提炼主题、趋势、机会和风险。
- 自动化工作流意识：从配置到报告形成完整闭环。

## 2. User Workflow

### Step 1: Define Monitoring Topic

用户先确定一个监测主题，例如：

- AI coding tools.
- AI search products.
- Cross-border ecommerce policy.
- New consumer brands.
- Enterprise SaaS pricing changes.

MVP 阶段通过配置文件填写主题，不做复杂 UI。

### Step 2: Configure Sources

用户在 `data/config.example.json` 的基础上创建自己的配置文件，填写少量 RSS 或网页信息源。

每个信息源包含：

- Source name.
- Source type: `rss` or `web`.
- URL.
- Topic tags.
- Fetch limit.
- Enable or disable status.

### Step 3: Fetch RSS Or Web Content

系统读取配置文件并抓取内容：

- RSS 源优先解析标题、链接、发布时间、摘要。
- 网页源先支持简单页面文本抽取。
- 每次抓取结果保存到本地 raw data，方便回溯。

### Step 4: Normalize Items

不同来源的信息会被转成统一结构：

- `id`
- `title`
- `url`
- `source`
- `source_type`
- `published_at`
- `fetched_at`
- `content`
- `topic_tags`

这一步让后续 AI 评分、摘要和报告生成不用关心原始来源差异。

### Step 5: AI Score And Classify

系统对每条信息进行评分和分类。

评分维度：

- `relevance`: 与监测主题的相关度。
- `importance`: 对产品、运营、研究工作的潜在重要性。
- `novelty`: 是否包含新变化、新趋势或新信息。
- `actionability`: 是否能引出后续行动、调研或判断。

分类示例：

- `product_update`
- `market_signal`
- `competitor_move`
- `policy_or_regulation`
- `funding_or_business`
- `technology_trend`
- `user_need`
- `other`

MVP 必须支持 `mock` 模式。mock 模式下不调用真实 AI API，而是用规则或样例结果生成评分与摘要，保证项目可以先完整跑通。

### Step 6: Generate Summary

系统为每条有效信号生成结构化摘要：

- One-sentence summary.
- Key points.
- Why it matters.
- Suggested follow-up.

摘要要面向产品经理、运营、行业研究等用户，而不是只复述新闻内容。

### Step 7: Generate Trend Insights

系统聚合多条信号，输出趋势洞察：

- Top signals.
- Repeated themes.
- Emerging changes.
- Opportunities.
- Risks.
- Recommended next actions.

趋势洞察是 SignalPilot 最适合写进简历的部分，因为它体现的不只是信息抓取，而是从信息到判断的产品价值。

### Step 8: Local Report Display

MVP 阶段使用本地 Markdown 报告作为展示方式。

报告保存到：

```text
data/reports/
```

后续可以再升级为简单网页或命令行查看入口。

## 3. Core Feature List

### P0: Required For MVP

- Read local JSON config.
- Support RSS source configuration.
- Support simple web page source configuration.
- Fetch source items manually.
- Store raw fetched data locally.
- Normalize source items.
- Support mock AI processing mode.
- Score information by relevance, importance, novelty, and actionability.
- Classify signals into basic categories.
- Generate item-level summaries.
- Generate a Markdown trend report.

### P1: Nice To Have

- Deduplicate items by URL or title similarity.
- Add simple keyword filtering.
- Add weekly report mode.
- Add sample dataset for demo.
- Add basic command entry point.
- Add lightweight HTML report page.

### P2: Future Exploration

- Real AI API integration.
- More robust webpage parsing.
- Source health status.
- Saved report history.
- Minimal local dashboard.

## 4. Features Not Included For Now

SignalPilot MVP will not include:

- MCP integration.
- Email subscription or email delivery.
- Twitter/X monitoring.
- OpenBB or financial data platform integration.
- Complex webhook automation.
- Docker deployment.
- Multi-user accounts.
- Team collaboration.
- Permission system.
- Real-time monitoring.
- Browser extension.
- Production database.

These are intentionally removed so the MVP stays focused on product logic and resume-ready demonstration.

## 5. Data Flow

```text
data/config.json
  -> Source Loader
  -> RSS/Web Fetcher
  -> Raw Data Storage
  -> Normalizer
  -> AI Processor
       -> Mock Mode or Real API Mode
  -> Scored Signal Storage
  -> Trend Analyzer
  -> Markdown Report Generator
  -> Local Report Review
```

### Main Data Objects

#### Source Config

Describes what to monitor.

```json
{
  "name": "Example RSS",
  "type": "rss",
  "url": "https://example.com/feed.xml",
  "topics": ["AI tools"],
  "enabled": true,
  "limit": 10
}
```

#### Raw Item

Stores original fetched content.

```json
{
  "title": "Example title",
  "url": "https://example.com/article",
  "source": "Example RSS",
  "published_at": "2026-06-03T09:00:00Z",
  "fetched_at": "2026-06-03T10:00:00Z",
  "raw_content": "Original content or excerpt"
}
```

#### Processed Signal

Stores AI-ready and report-ready result.

```json
{
  "title": "Example title",
  "url": "https://example.com/article",
  "source": "Example RSS",
  "category": "technology_trend",
  "scores": {
    "relevance": 8,
    "importance": 7,
    "novelty": 6,
    "actionability": 7,
    "total": 28
  },
  "summary": "One-sentence summary.",
  "key_points": ["Point 1", "Point 2"],
  "why_it_matters": "Why this signal matters to the target user.",
  "suggested_follow_up": "A suggested question or action."
}
```

#### Trend Report

Stores the final local report.

```text
# SignalPilot Weekly Insight Report

## Top Signals
## Repeated Themes
## Emerging Changes
## Opportunities
## Risks
## Recommended Actions
```

## 6. Acceptance Criteria

The MVP is considered complete when:

- A user can define a monitoring topic and at least 3 information sources in a local config file.
- The system can read the config and process enabled sources.
- The system can fetch or simulate at least 10 raw items.
- Raw items can be normalized into a consistent schema.
- Mock AI mode can score and classify every normalized item without requiring an API key.
- Each processed signal includes scores, category, summary, key points, why-it-matters, and suggested follow-up.
- The system can rank top signals by total score.
- The system can generate at least 2 repeated themes or trend insights from processed signals.
- A Markdown report can be generated locally.
- The final demo can clearly explain how SignalPilot supports product managers, operators, or industry researchers.

## 7. Resume-Oriented Outcome

After MVP completion, SignalPilot should support this resume story:

> Built an AI information monitoring MVP inspired by Horizon, converting RSS/web content into scored signals, summaries, and trend reports through a mockable AI workflow, helping product and research users reduce information overload and identify actionable market insights.

