# SignalPilot 产品案例

## 背景与问题

产品经理、运营和行业研究人员需要持续跟踪产品发布、开发者生态、竞品动作和用户反馈。公开信息分散在公司博客、社区站点和开发者内容平台里，普通 RSS 阅读器只能列出链接，很难回答：

- 哪些信息值得优先关注？
- 这条信息和产品策略有什么关系？
- 是否出现了重复趋势？
- 下一步应该跟进什么？

SignalPilot 的目标是把公开信息转成可评分、可解释、可复核的产品情报日报。

## 目标用户

- AI coding tools / developer tools 方向的产品经理。
- 需要追踪竞品和技术生态的运营、研究人员。
- 希望用真实 AI API 做信息分析，但又需要质量边界和 fallback 说明的团队。

## 产品目标

SignalPilot 聚焦一个轻量闭环：

```text
公开信息 -> 主题过滤 -> AI 分析 -> 日报报告 -> 人工复核 -> 质量调优
```

第一版不追求生产级监控系统，而是验证产品情报工具最关键的判断链路。

## 核心流程

1. 抓取 mock、RSS、Hacker News、Dev.to 信息。
2. 对真实数据应用过去 24 小时 UTC 日报窗口。
3. 标准化为 RawItem / NormalizedItem / ProcessedSignal / TrendReport。
4. 按主题 preset 去重、过滤、排序。
5. 使用 mock AI 或真实 API AI 生成中文摘要、影响判断和 follow-up。
6. 输出 Markdown 报告、结构化 JSON 和 Web dashboard。
7. 用 regression check 和人工评估判断链路与内容质量。

## 关键产品决策

### 先做可运行原型，不做复杂平台

项目没有引入数据库、多用户权限、定时任务或告警系统。原因是第一阶段更重要的是验证“信息到洞察”的闭环，而不是堆集成。

### mock、fallback、debug、acceptance 分开

SignalPilot 不把“命令跑完”当成真实成功：

- mock：用于本地稳定开发。
- fallback：用于容错，不代表真实验收成功。
- debug partial run：用于 API 成本和超时定位。
- acceptance：真实数据和真实 API 都成功，且没有 fallback。

### 正式日报与社区探索分开

`ai_coding_tools` 面向高相关、高可信的正式日报。`community_exploration` 面向 HN / Dev.to 的社区弱信号，不改变正式 top signals 排序。

### 社区弱信号只做补充区

社区补充区解决“可见性”问题，不解决“提高排名”问题。它让用户看到值得打开原文的弱信号，但不把它们塞进正式优先级列表。

## 数据与 AI 设计

核心数据结构：

- RawItem：原始抓取条目。
- NormalizedItem：统一字段、来源、关键词和可信度。
- ProcessedSignal：AI 分析后的信号。
- TrendReport：日报级输出。

AI 设计：

- mock AI 保证本地可测和可解释。
- API AI 支持 provider/model/endpoint_url 配置。
- API 失败时 fallback 到 mock AI，并标注 evidence_status。
- API 调用有并发、节流、超时、重试和统计。

## 质量治理

SignalPilot 的质量治理不是单点功能，而是一组边界：

- regression check 判断真实链路是否成功。
- acceptance criteria 区分真实成功和 fallback。
- evaluation template 让人工复核摘要、相关性、行动建议。
- source diversity diagnosis 诊断来源集中但不强制改排序。
- community supplement review 判断社区补充区是否值得保留。

## 真实验收结果

项目已经完成过正式 live/API 验收：

- `actual_mode=live`
- `actual_ai_mode=api`
- RSS / Hacker News / Dev.to 成功进入真实链路
- API 分析成功率达到 1.0 的正式 run
- fallback 未被包装成真实成功

第 36 步补充了日报时间窗口和 RSS 来源扩展。最近一次 RSS + mock AI 验证：

- `actual_mode=rss`
- `actual_ai_mode=mock`
- `fallback_used=false`
- `items_before_time_window=62`
- `items_after_time_window=5`
- `items_kept_without_valid_published_at=0`

这说明项目已经能围绕“过去 24 小时”生成更接近日报语义的报告。

## 当前限制

- 不是生产级系统，没有后台任务、数据库和权限管理。
- RSS 源可能失效或长时间不更新。
- API 成功不等于质量成功，仍需人工抽样。
- 社区信号噪声更高，需要明确标注为探索层。
- 当前默认主题偏 AI coding tools，不适合所有行业直接复用。

## 后续计划

- 整理最终截图和演示流程。
- 固化一套可复现 demo 数据和真实运行说明。
- 继续用人工样本评估社区补充区。
- 根据真实用户反馈决定是否做多主题配置和定时运行。
