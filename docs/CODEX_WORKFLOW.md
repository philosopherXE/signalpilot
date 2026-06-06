# SignalPilot 项目协作方法

本文记录 SignalPilot 如何用 AI 编程助手辅助产品原型开发。重点不是展示“AI 写了多少代码”，而是说明如何把一个模糊想法拆成可运行、可验证、可复盘的产品闭环。

## 协作原则

- 先明确用户问题，再写代码。
- 先跑通 MVP，再扩展真实数据源。
- 先用 mock 验证稳定性，再接入真实网络和真实 API。
- 先定义验收标准，再判断成功。
- fallback 是容错，不是成功证明。
- API 成功不等于内容质量成功。
- 产品判断由人完成，AI 工具负责执行、检查和沉淀。

## 需求拆解

初始问题是：产品经理如何从分散公开信息中快速得到可行动的产品情报。

拆解后的最小闭环：

1. 收集信息。
2. 标准化字段。
3. 过滤噪声。
4. 生成 AI 摘要和建议动作。
5. 输出日报。
6. 记录历史。
7. 用人工评估校准质量。

这个拆解避免了一开始就做复杂平台、订阅系统或多用户协作。

## MVP 定义

MVP 只需要证明：

- 数据能从 RawItem 流到 TrendReport。
- mock AI 能稳定生成结构化信号。
- Markdown 报告能让用户理解“发生了什么”和“下一步做什么”。
- 测试能保护核心链路。

因此早期重点是数据模型、mock 数据、mock pipeline 和报告结构。

## mock 验证

mock 模式承担两个作用：

- 本地开发不依赖网络和 API。
- 让评分、过滤、报告和评估逻辑可重复测试。

mock 不伪装成真实结果。报告会标注当前 `actual_mode` 和 `actual_ai_mode`。

## 真实数据接入

真实数据按阶段加入：

- RSS：官方博客和信息源。
- Hacker News：社区讨论与开发者注意力。
- Dev.to：开发者文章和实践反馈。

真实来源失败时，系统记录 warning。只有所有真实来源都失败时，才 fallback 到 mock 数据。

第 36 步增加了过去 24 小时日报窗口，使 RSS / HN / Dev.to 的真实数据更符合“日报”语义。

## API AI 接入

API AI 使用同一套 ProcessedSignal 数据结构，避免报告层关心 provider 差异。

关键治理点：

- provider/model/endpoint_url 可配置。
- API Key 只放 `.env`。
- API 失败可以 fallback 到 mock AI。
- fallback 信号降级并标注 evidence_status。
- 并发、节流、超时、重试都进入 run_summary。

## fallback 与验收标准

项目明确区分：

- fallback validation：证明容错可用。
- debug partial run：用于调试 API 成本和超时。
- full acceptance run：真实数据和真实 API 都成功。

正式验收以 `acceptance_success=true` 为准。任何 data fallback、AI fallback 或 debug partial run 都不能被描述为正式成功。

## 质量评估

质量评估分多层：

- top_signal_review：用户最先看到的重点信号质量。
- source_stratified_review：不同来源的质量是否稳定。
- hacker_news_cross_run_review：HN 是否被系统低估。
- community_exploration_review：社区探索 preset 是否有价值。
- community_supplement_review：社区补充区是否值得用户打开原文。

这些评估帮助项目避免凭直觉改权重或改排序。

## 迭代调优

每轮迭代遵循同一节奏：

1. 发现具体问题。
2. 先诊断，不急着改策略。
3. 只做小范围修正。
4. 跑测试和回归。
5. 把判断写进文档。

例如来源集中问题没有直接改 `source_weighting`，而是先做多轮验收、分层评估、HN 专项复核和社区探索 preset。

## 文档沉淀

文档分三类：

- 使用文档：README、RUNBOOK、FINAL_CHECKLIST。
- 质量文档：LIVE_ACCEPTANCE_CRITERIA、REAL_DATA_REGRESSION、评估复核文档。
- 产品文档：PORTFOLIO_CASE、社区探索和补充区复核。

文档目标是让项目可运行、可解释、可复现，而不是堆过程记录。

## 最终状态

SignalPilot 已经形成一个完整 AI 产品情报原型：

- 可本地 mock 运行。
- 可真实 RSS/live 运行。
- 可接真实 AI API。
- 可明确判断 fallback、debug 和 acceptance。
- 可通过人工评估复核内容质量。
- 可展示正式日报和社区探索的不同产品边界。

下一步适合冻结功能，整理截图和最终提交。
