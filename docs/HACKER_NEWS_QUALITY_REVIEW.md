# SignalPilot Hacker News 跨轮质量复核

## 复核目的

第 29 步的 3 轮正式 live/API 验收都显示 top signals 稳定集中在 `rss / GitHub Blog AI`，而 Hacker News 每轮都有 10 条 processed signals，却没有任何一条进入 top signals。

本次复核要回答的问题是：Hacker News 没有进入 top signals，是因为内容质量和当前 `ai_coding_tools` 主题匹配度确实不如 GitHub 官方来源，还是因为排序/来源权重系统性低估了 HN。

本轮不修改 `source_weighting`、ranking 逻辑或 preset，只形成评估证据。

## 抽样来源

最近 3 个正式验收 run 均满足：

- `acceptance_success=true`
- `actual_mode=live`
- `actual_ai_mode=api`
- `data_fallback_used=false`
- `ai_fallback_used=false`
- `debug_partial_run=false`

| run_id | history JSON | HN processed | HN top |
| --- | --- | ---: | ---: |
| `20260605_132915_757679` | `data/history/trend_report_20260605_132915_757679.json` | 10 | 0 |
| `20260605_133218_229872` | `data/history/trend_report_20260605_133218_229872.json` | 10 | 0 |
| `20260605_133519_363081` | `data/history/trend_report_20260605_133519_363081.json` | 10 | 0 |

## 抽样方法

- 每轮最多抽取 3 条 Hacker News processed signals。
- 优先选择 HN 中 AI score 最高的信号。
- 不抽 top signals，因为 3 轮中 HN 均未进入 top signals。
- 保留 `run_id`、`signal_id`、标题、URL、AI score、分类、摘要、follow-up、关键词、相关性、来源可信度和 `reason_not_top`。

生成的模板：

- `data/evaluation/hacker_news_cross_run_evaluation_template.csv`
- `data/evaluation/hacker_news_cross_run_evaluation_template.json`

填写后的样例：

- `data/evaluation/hacker_news_cross_run_evaluation_sample.csv`

评估口径为 `hacker_news_cross_run_review`。

## 抽样信号

| run_id | signal_id | title | AI score | human_priority | should_have_entered_top |
| --- | --- | --- | ---: | --- | --- |
| `20260605_132915_757679` | `sig_020` | Redis 8.8: New array data structure, rate limiter, performance improvements | 25 | medium | false |
| `20260605_132915_757679` | `sig_017` | Changing How We Develop Ladybird | 22 | low | false |
| `20260605_132915_757679` | `sig_019` | Mouseless - keyboard-driven control of macOS/Linux/Windows | 22 | medium | false |
| `20260605_133218_229872` | `sig_020` | Redis 8.8: New array data structure, rate limiter, performance improvements | 24 | medium | false |
| `20260605_133218_229872` | `sig_019` | Mouseless - keyboard-driven control of macOS/Linux/Windows | 23 | medium | false |
| `20260605_133218_229872` | `sig_021` | databow: a Rust CLI to query any database with an ADBC driver | 21 | medium | false |
| `20260605_133519_363081` | `sig_020` | Redis 8.8: New array data structure, rate limiter, performance improvements | 24 | medium | false |
| `20260605_133519_363081` | `sig_019` | Mouseless - keyboard-driven control of macOS/Linux/Windows | 23 | medium | false |
| `20260605_133519_363081` | `sig_017` | Changing How We Develop Ladybird | 22 | low | false |

## 人工评估结果

评估汇总输出：

- `reports/evaluation_summary.md`
- `data/generated/evaluation_summary.json`
- `web/evaluation_summary.json`

关键结果：

- 样本数：9
- 平均相关性：2.78 / 5
- 平均摘要准确性：3.44 / 5
- 平均行动建议可执行性：3.44 / 5
- human_priority 分布：medium 7，low 2
- human high priority：0
- AI high priority：0
- `should_have_entered_top=true`：0
- `hacker_news_undervaluation_signal=false`

## 质量观察

Redis 8.8、Mouseless 和 databow 都有一定开发者工具或基础设施价值，但它们更多是开发工作流、数据库/缓存/桌面效率层面的信号，不是当前 `ai_coding_tools` preset 最核心的 AI coding、agent、IDE、Copilot、PR automation 方向。

Ladybird 相关信号更偏浏览器项目开发流程，和 AI coding tools 的直接关系较弱，因此被评为 low priority 是合理的。

这些 HN 信号的共同特点是：可以作为背景观察或竞品矩阵补充，但还不足以压过 GitHub Blog AI 中更直接、更高可信度、更贴近 agentic workflow / Copilot / PR review 的官方信号。

## 未进入 top signals 的主要原因

- 内容主题相关性中等或偏弱。
- 多数信号不是 AI coding tools 的核心方向。
- `source_credibility=0.78`，低于 GitHub Blog AI 等官方来源。
- `evidence_status=low_confidence_review_required`，仍需要打开原文核验。
- AI score 低于当轮 top threshold。
- GitHub 官方 AI 内容在主题贴合度、来源可信度和产品行动价值上更强。

## 是否建议调整 source_weighting

当前不建议调整 `source_weighting`。

理由：

- 9 条 HN 样本中没有人工标记为 high priority 的信号。
- `should_have_entered_top=true` 为 0。
- 平均相关性 2.78，低于触发轻量 source diversity 权重的建议阈值。
- HN 没进 top signals 更像是当前样本质量和主题贴合度不足，而不是明显被系统性低估。

## 是否建议调整 preset

当前也不建议立即调整 preset。

可以继续观察两个方向：

- 如果 HN 长期进入 processed signals 但人工相关性持续低于 3.5，可以考虑收紧 HN 进入 AI 分析前的主题相关要求。
- 如果未来 HN 样本出现多条高相关、高行动价值但仍进不了 top signals，再考虑轻量 source diversity 权重，而不是直接大幅调整 preset。

## 结论

基于最近 3 轮正式验收的 9 条 HN processed signals 抽样，暂未发现 Hacker News 被系统性低估的证据。GitHub Blog AI 主导 top signals 在当前主题下是合理结果。

下一步更稳妥的方向不是立刻改权重，而是继续保留 HN 专项复核口径，在后续多轮正式 live/API 中观察是否出现真正高价值但长期进不了 top 的 HN 信号。


## Step 31 ???HN ???? filtering ??

? 31 ???????HN ????????????? filtering ???????????????? item ???? `AI coding tools` ???HN ?? topics ??????????? `require_keyword_match=true`????????????????????

??????????? content keyword hit ? config/tag only keyword hit?? HN ???????????????????????????????????????????? `source_weighting`?

## Step 32 follow-up: community exploration

The HN cross-run review did not show clear evidence that HN was systemically undervalued under `ai_coding_tools`. The better follow-up is therefore not to change ranking or source weighting, but to create a separate exploration preset.

`community_exploration` keeps HN and Dev.to useful as a community weak-signal lens. If future community-exploration runs reveal consistently high-relevance HN/Dev.to signals, that evidence can inform a later preset or source-diversity decision. Until then, `ai_coding_tools` remains the formal daily-report preset.

## Step 33 community exploration update

In the community exploration run, HN entered processed signals but still did not enter top signals. Manual sampling found one useful HN weak-signal candidate, but the overall HN quality remained mixed. This reinforces the prior conclusion: HN should stay visible in exploration mode, but there is still not enough evidence to change formal ranking or source weighting.
