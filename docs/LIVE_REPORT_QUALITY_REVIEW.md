# SignalPilot 真实报告质量复核

## 评估对象

- run_id：`20260605_115925_252076`
- report_id：`report_20260605_115925_live`
- 数据模式：`live`
- AI 模式：`api`
- provider/model：`wanfeng / gpt-5.4-mini`
- endpoint：`https://api.wanfeng.me/v1/responses`
- acceptance_success：true
- data_fallback_used：false
- ai_fallback_used：false
- api_fallback_count：0
- debug_partial_run：false

本次评估对象满足正式 live/API 验收条件，适合作为真实报告质量复核对象。

## 抽样范围

抽样文件：

```text
data/evaluation/live_acceptance_evaluation_sample.csv
```

抽样数量：5 条，均来自最新报告的 top signals。

来源覆盖情况：

- RSS：5 条
- Hacker News：0 条
- Dev.to：0 条

偏差说明：虽然本次 live 抓取中 RSS、Hacker News、Dev.to 均成功，但 top 5 全部来自 RSS，且全部来自 `GitHub Blog AI`。这说明当前 `ai_coding_tools` preset 和排序逻辑对 GitHub 官方 AI 内容非常敏感，有利于捕捉高可信开发者工具动态，但会降低多来源视角。

## 评估汇总

评估汇总输出：

- `reports/evaluation_summary.md`
- `data/generated/evaluation_summary.json`
- `web/evaluation_summary.json`

人工评估结果：

- 已评价信号数：5
- 平均相关性：4.6 / 5
- 平均摘要准确性：3.6 / 5
- 平均行动建议可执行性：5.0 / 5
- AI 高优先级数量：2
- 人工高优先级数量：3
- AI / 人工高优先级一致度：0.667
- 低分信号：无

## 抽样信号

1. `sig_003` - Take your local GitHub sessions anywhere
   - 人工判断：high
   - 评价：摘要基本可信，follow-up 具体；但“审批、PR、权限控制能力”需要打开原文核验。

2. `sig_008` - Validating agentic behavior when “correct” isn’t deterministic
   - 人工判断：high
   - 评价：相关性强，行动建议很好；“CI 需看结果而非脚本”需要核验原文措辞。

3. `sig_001` - Agent pull requests are everywhere. Here’s how to review them.
   - 人工判断：high
   - 评价：AI 给 medium，但人工认为 high；摘要里的“代码债”需要打开原文确认。

4. `sig_004` - Improving token efficiency in GitHub Agentic Workflows
   - 人工判断：medium
   - 评价：成本治理方向有价值；“CI 维护流程”属于产品化推断，需要核验。

5. `sig_007` - Building a general-purpose accessibility agent—and what we learned in the process
   - 人工判断：medium
   - 评价：建议动作具体；但把 accessibility agent 归为“辅助 PR 审查”可能收窄了原文场景。

## 质量结论

当前报告可以作为真实产品情报日报使用，但建议定位为“高质量初筛 + 人工复核入口”，而不是完全自动化结论。

可直接信任的部分：

- 主题相关性整体较高，top signals 与 AI 编程工具、agent workflow、Copilot、PR/CI 工作流高度相关。
- follow-up 质量明显较好，基本都能在 1-3 天内执行，例如补竞品矩阵、核对自家 CI/PR 审查流程、梳理高频 AI 任务清单。
- 来源可信度较高，top 5 均来自 GitHub 官方博客。

需要打开原文核验的部分：

- 摘要中的具体场景归纳，例如“审批、PR、权限控制”“代码债”“CI 维护流程”“辅助 PR 审查”。
- AI 对标题和 excerpt 之外内容的推断边界。
- 单一来源集中导致的视角偏差。

## 发现的真实质量问题

- 来源集中：top 5 全部来自 GitHub Blog AI，Hacker News 和 Dev.to 没有进入 top signals。
- 摘要准确性中等：平均 3.6，主要问题不是明显错误，而是部分摘要含有需要原文确认的产品化推断。
- AI/人工优先级不完全一致：`sig_001` AI 判为 medium，人工认为 high，说明 AI 对“Agent PR 审查”这类流程治理内容可能略保守。
- 中文摘要整体简洁，但有时压缩过度，容易把原文复杂语境简化成单一场景。

## 小范围修正建议

本轮只做轻量修正：

- 评估汇总和 dashboard 文案改为更稳定、可读的指标展示。
- 增加正式验收质量评估 gate，避免 mock/fallback 报告被误描述为真实质量验收成功。
- 建议后续 prompt 继续强调：如果摘要包含标题或 excerpt 之外的场景归纳，应降低确定性，或在 follow-up 中明确要求打开原文核验。

## 后续调优建议

- 增加 source diversity 指标：top signals 如果全部来自单一来源，应提示用户注意视角偏差。
- 对 top 5 做原文打开核验，尤其核查摘要中的推断短语。
- 在 prompt 中要求 summary 更少压缩关键限定词，follow-up 可以保留具体动作。
- 对 `ai_coding_tools` preset 增加轻量来源多样性约束，避免 GitHub 官方源长期压过 HN/Dev.to 的社区信号。
## 第 27 步补充：评估覆盖范围与来源偏差

第 26 步的 5 条人工评估属于 `top_signal_review`。它回答的是“报告最先推荐给用户的内容是否值得看”，不能被解释成全量质量评估。

本次 top 5 全部来自 `rss / GitHub Blog AI`。这说明当前重点推荐对 GitHub 官方 AI 内容识别较强，适合捕捉高可信开发者工具动态；但它不能代表 Hacker News 和 Dev.to 的信号质量。

第 27 步新增 `source_stratified_review` 口径，用于按来源类型分层抽样。当前归档显示：

- RSS：过滤后保留 15 条，top 5 全部来自 RSS。
- Hacker News：过滤后保留 10 条，但未进入 top signals。
- Dev.to：抓取成功，但过滤后保留 0 条。

来源多样性诊断输出：

- `reports/source_diversity_diagnosis.md`
- `data/generated/source_diversity_diagnosis.json`
- `web/source_diversity_diagnosis.json`

诊断结论是：top signals 存在明显来源集中，dominant source 为 `GitHub Blog AI`，top source concentration 为 `1.0`。当前不建议立刻强行改排序，应先补充 Hacker News 的分层人工评估，并复查 Dev.to 为什么在当前 preset 下全部被过滤。
## 第 28 步补充：正式重跑后的分层来源质量复核

第 28 步重新运行正式 live/API，最新有效报告为 `report_20260605_125357_live`，满足：

- `actual_mode=live`
- `actual_ai_mode=api`
- `data_fallback_used=false`
- `ai_fallback_used=false`
- `api_fallback_count=0`
- `debug_partial_run=false`
- `acceptance_success=true`

新的来源诊断显示：processed signals 中 RSS 15 条、Hacker News 10 条、Dev.to 0 条；top signals 仍全部来自 `rss / GitHub Blog AI`，`top_source_concentration=1.0`。来源集中现象仍然存在。

本轮分层人工评估样本覆盖 RSS 2 条和 Hacker News 2 条，Dev.to 因过滤后无保留信号未纳入样本。结果显示：

- RSS 样本：相关性 5.0，摘要准确性 4.0，行动建议可执行性 5.0。
- Hacker News 样本：相关性 3.0，摘要准确性 3.0，行动建议可执行性 3.5。
- Dev.to：无保留样本，不能做质量结论。

因此，当前不建议立即调整排序或强制来源配额。更稳妥的下一步是继续跑 2-3 轮正式 live/API 分层评估：如果 HN/Dev.to 样本质量持续偏低，集中在 GitHub 官方源是合理结果；如果 HN/Dev.to 样本质量也高但长期进不了 top signals，再考虑调整 `source_weighting` 或 preset。

详细复核记录见 `docs/LIVE_SOURCE_STRATIFIED_REVIEW.md`。
