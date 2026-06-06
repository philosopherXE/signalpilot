# SignalPilot 主题策略预设对比

- 对比模式：mock
- 输入条目：6
- 对比预设数：4

## 对比结论

broad_watch kept the most items and is better for broad observation; product_ops kept the fewest items and is better for focused monitoring. Preset differences come from keyword matching, enabled categories, credibility thresholds, and source weighting. ai_coding_tools remains the formal high-relevance daily-report preset; community_exploration is a supplemental community weak-signal view, not a default replacement.

## 各预设结果

### 宽松观察（broad_watch）

- 说明：适合早期发现新趋势，保留更宽的信息入口，用关键词提升排序但不强制过滤。
- 推荐场景：用于周初扫面、发现新方向、观察还没有明确关键词的新兴话题。
- 筛选前数量：6
- 筛选后数量：6
- 过滤数量：0
- 高优先级信号数：4
- 保留来源分布：rss: 4, web: 2
- 命中关键词：AI, agent, developer tools, pricing, product, user, workflow
- Top signal：GitHub Copilot expands pull request automation; OpenAI releases a coding agent workspace; AI developer tools shift pricing toward usage-based plans
- 产品解读：broad_watch kept 6 signals and filtered 0; useful for loose trend observation with manual review.

### AI 编程工具聚焦（ai_coding_tools）

- 说明：聚焦 AI coding、agent、IDE 和 developer tools，适合跟踪 AI 开发工具和竞品动态。
- 推荐场景：用于评估 AI 编程工具市场变化、竞品动作、开发者工作流和模型能力迭代。
- 筛选前数量：6
- 筛选后数量：4
- 过滤数量：2
- 高优先级信号数：3
- 保留来源分布：rss: 3, web: 1
- 命中关键词：AI coding, Copilot, Cursor, IDE, code model, coding agent, developer tools, diff, multi-file, pull request, repository, workflow
- Top signal：GitHub Copilot expands pull request automation; OpenAI releases a coding agent workspace; Cursor improves multi-file agent editing
- 产品解读：ai_coding_tools kept 4 high-relevance AI coding/tooling signals; best for the formal product intelligence daily report.

### 产品与运营洞察（product_ops）

- 说明：聚焦产品增长、用户反馈、留存、定价和产品分析，降低纯技术来源的排序权重。
- 推荐场景：用于运营复盘、增长机会判断、用户需求归纳和产品策略讨论。
- 筛选前数量：6
- 筛选后数量：2
- 过滤数量：4
- 高优先级信号数：1
- 保留来源分布：web: 1, rss: 1
- 命中关键词：deployment, founder, non-technical, pricing, usage
- Top signal：AI developer tools shift pricing toward usage-based plans; New AI coding assistant targets non-technical founders
- 产品解读：product_ops kept 2 product/operations oriented signals; best for growth, pricing, user feedback, and product strategy.

### 社区趋势探索（community_exploration）

- 说明：用于观察 Hacker News / Dev.to 中与开发者工具、AI 工作流、开源生态、产品反馈相关的社区弱信号。
- 推荐场景：当用户想发现社区讨论、早期趋势、开发者反馈，而不是只看高可信官方信号时使用；适合作为正式日报的补充视角。
- 筛选前数量：6
- 筛选后数量：6
- 过滤数量：0
- 高优先级信号数：4
- 保留来源分布：web: 2, rss: 4
- 命中关键词：AI, IDE, agent, automation, coding, developer, tools, workflow
- Top signal：GitHub Copilot expands pull request automation; OpenAI releases a coding agent workspace; AI developer tools shift pricing toward usage-based plans
- 产品解读：community_exploration kept 6 community exploration signals; useful for HN/Dev.to weak signals, developer feedback, and early discussion. It should supplement, not replace, ai_coding_tools.
