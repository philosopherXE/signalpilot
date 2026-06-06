# SignalPilot Product Requirements Document

## 1. Background

Product managers, operators, and industry researchers often need to follow large amounts of fragmented information: company updates, product launches, policy changes, market activity, technology trends, and competitor movements.

The challenge is not only collecting information, but deciding what matters. Existing tools are often too broad, too manual, or too complex for a lightweight personal workflow.

SignalPilot aims to provide a simplified AI-assisted monitoring workflow that turns scattered information into scored, summarized, and insight-oriented signals.

## 2. Product Goal

Build a lightweight AI information monitoring MVP inspired by Horizon.

The product should demonstrate:

- Understanding of AI-assisted product workflows.
- Ability to simplify a complex product into a focused MVP.
- Information aggregation and normalization logic.
- AI-based relevance scoring and summarization.
- Trend insight extraction for product or research decisions.

## 3. Target Users

### Product Manager

Needs to track competitor releases, industry changes, AI tool updates, and user demand signals. Wants concise daily or weekly summaries instead of manually reading many sources.

### Operations Specialist

Needs to monitor campaigns, communities, policies, brand activity, and market changes. Wants to quickly identify information that may affect execution or growth.

### Industry Researcher

Needs to follow companies, technologies, investment trends, and regulation. Wants structured insight notes that can support reports or analysis.

## 4. User Problems

- Information is scattered across many sources.
- Manual reading takes too much time.
- Important updates are mixed with low-value noise.
- Users need summaries and judgment, not just raw links.
- Repeated signals over time are hard to identify manually.

## 5. Product Positioning

SignalPilot is a personal AI signal monitoring assistant.

It is not a full enterprise monitoring platform. It focuses on helping one user define a monitoring topic, collect information from selected sources, let AI evaluate the information, and produce concise insight reports.

## 6. Core Workflow

1. User defines a monitoring topic, such as "AI coding tools" or "cross-border ecommerce policy".
2. User configures a small number of information sources.
3. SignalPilot fetches recent information from those sources.
4. The system normalizes items into a consistent structure.
5. AI scores each item by relevance, importance, novelty, and actionability.
6. AI generates concise summaries and key takeaways.
7. The system groups repeated themes and produces a trend insight report.
8. User reviews the final signal list and report.

## 7. MVP Scope

### In Scope

- Basic project structure and documentation.
- Source list configuration.
- Manual or simple scheduled fetching.
- RSS or web page based information collection.
- Local storage for raw and processed data.
- AI scoring prompt design.
- AI summary prompt design.
- Daily or weekly report generation.
- Simple local review workflow.

### Out of Scope

- MCP integration.
- Email subscriptions.
- Twitter/X source integration.
- OpenBB or professional finance data integration.
- Complex webhook automation.
- Docker deployment.
- Enterprise login or team collaboration.
- Paid billing or subscription logic.

## 8. Functional Requirements

### Source Management

- User can define a small list of sources.
- Each source should include name, URL, type, and target topic.
- MVP can begin with static configuration instead of a full UI.

### Information Fetching

- System can fetch recent items from configured sources.
- System stores raw fetched content for traceability.
- MVP should prioritize reliable sources and simple formats.

### Data Normalization

Each item should be normalized into fields such as:

- Title.
- URL.
- Source.
- Published time if available.
- Fetched time.
- Raw text or excerpt.
- Topic tag.

### AI Scoring

AI should evaluate each item using a consistent rubric:

- Relevance to the monitoring topic.
- Importance to the target user.
- Novelty compared with common knowledge.
- Actionability for product, operation, or research work.

### AI Summary

AI should produce:

- One-sentence summary.
- Key points.
- Potential impact.
- Suggested follow-up question or action.

### Trend Insight Report

The report should include:

- Top signals.
- Repeated themes.
- Emerging changes.
- Possible opportunities or risks.
- Recommended next actions.

## 9. Non-Functional Requirements

- Keep the MVP simple and explainable.
- Prefer local files and lightweight workflows.
- Keep data formats readable for demo and debugging.
- Make the project easy to present in a resume or interview.
- Avoid unnecessary infrastructure before the core product value is proven.

## 10. Success Metrics

For the MVP, success is measured by whether SignalPilot can:

- Reduce manual reading effort.
- Filter low-value information.
- Produce useful summaries.
- Identify at least 2-3 repeated trends from collected items.
- Support a clear demo story for a product manager internship interview.

## 11. Demo Scenario

Example topic: AI coding tools.

SignalPilot monitors several public sources about AI developer tools. It fetches recent updates, scores each item, summarizes the highest-value signals, and generates a weekly insight report showing major themes such as agentic coding, IDE integration, enterprise adoption, and pricing changes.

## 12. Resume Description

Possible resume bullet:

> Built SignalPilot, an AI-powered information monitoring MVP for product managers and researchers, enabling source aggregation, AI relevance scoring, automated summarization, and trend insight reporting for faster market and competitor analysis.

## 13. Development Milestones

### Milestone 1: Product Definition

- Create project skeleton.
- Write README.
- Write PRD.
- Document Codex-assisted workflow.

### Milestone 2: Data Ingestion MVP

- Define source configuration format.
- Fetch information from selected sources.
- Store raw and normalized data locally.

### Milestone 3: AI Processing

- Design scoring prompt.
- Design summary prompt.
- Process collected items into scored signals.

### Milestone 4: Insight Report

- Rank top signals.
- Group themes.
- Generate daily or weekly report.

### Milestone 5: Demo Polish

- Add sample data.
- Add screenshots or demo output.
- Refine README for portfolio and resume use.

