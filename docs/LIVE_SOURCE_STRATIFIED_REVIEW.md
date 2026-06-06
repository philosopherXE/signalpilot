# SignalPilot 真实分层来源质量复核

## 评估对象

- report_id: `report_20260605_125357_live`
- run_id: `20260605_125357_650453`
- preset: `ai_coding_tools`
- actual_mode: `live`
- actual_ai_mode: `api`
- data_fallback_used: `false`
- ai_fallback_used: `false`
- api_fallback_count: `0`
- api_success_rate: `1.0`
- debug_partial_run: `false`
- acceptance_success: `true`

本次复核对象满足正式 live/API 验收条件，可以作为真实报告质量评估对象。此前 fallback 或 partial debug run 不纳入本次质量结论。

## 来源覆盖情况

本次 live 抓取成功来源包括：

- RSS
- Hacker News
- Dev.to

过滤和 AI 分析后，`processed_signal_summaries` 中保留 25 条信号，分布如下：

- RSS: 15
- Hacker News: 10
- Dev.to: 0

来源名称分布：

- GitHub Blog AI: 10
- Hacker News: 10
- OpenAI Blog: 4
- Google AI Blog: 1

Top signals 分布：

- RSS: 5
- GitHub Blog AI: 5

Dev.to 本轮抓取成功，但在当前 `ai_coding_tools` preset 下过滤后没有保留信号，因此不伪造 Dev.to 样本。

## 来源多样性诊断

- dominant_source_type: `rss`
- dominant_source_name: `GitHub Blog AI`
- top_source_concentration: `1.0`
- missing_source_types_in_top_signals: `hacker_news`

结论：来源集中现象在本轮正式 live/API 重跑后仍然存在。GitHub Blog AI 继续主导 top signals；Hacker News 有 10 条保留信号，但没有进入 top signals；Dev.to 无保留信号。

这还不足以证明排序一定有问题。官方 GitHub AI 内容在 `ai_coding_tools` 主题下确实更贴近 agent、Copilot、PR、workflow 等关键词，也具备更高来源可信度。当前应继续用分层评估判断非 top 来源质量，而不是马上强行加来源配额。

## 分层抽样样本

样本文件：

```text
data/evaluation/live_source_stratified_evaluation_sample.csv
```

抽样 4 条，覆盖 RSS 和 Hacker News：

| signal_id | source_type | source_name | title | sampling_reason | is_top_signal | human_priority |
| --- | --- | --- | --- | --- | --- | --- |
| `sig_008` | rss | GitHub Blog AI | Validating agentic behavior when “correct” isn’t deterministic | top_signal_by_source | true | high |
| `sig_001` | rss | GitHub Blog AI | Agent pull requests are everywhere. Here’s how to review them. | top_signal_by_source | true | high |
| `sig_018` | hacker_news | Hacker News | Anthropic's open-source framework for AI-powered vulnerability discovery | source_coverage_supplement | false | medium |
| `sig_016` | hacker_news | Hacker News | Changing How We Develop Ladybird | source_coverage_supplement | false | low |

## 评估汇总

评估汇总输出：

- `reports/evaluation_summary.md`
- `data/generated/evaluation_summary.json`
- `web/evaluation_summary.json`

整体样本：

- 已评价信号数: 4
- 平均相关性: 4.0
- 平均摘要准确性: 3.5
- 平均行动建议可执行性: 4.25
- AI high vs human high 一致度: 1.0
- 低分信号: `sig_016`

按来源类型：

- RSS: 2 条；相关性 5.0；摘要准确性 4.0；行动建议可执行性 5.0；人工 high 2 条。
- Hacker News: 2 条；相关性 3.0；摘要准确性 3.0；行动建议可执行性 3.5；人工 high 0 条。
- Dev.to: 无保留样本，不能做质量判断。

## 来源质量观察

RSS 样本质量较强。两条 GitHub Blog AI top signals 都与 agentic workflow、Agent PR review、Copilot/PR/CI 等主题高度相关，follow-up 具体到竞品矩阵、验证方案、审查流程和风险提醒，适合作为产品情报日报的重点推荐。

Hacker News 样本质量混合。`sig_018` 与 AI-powered vulnerability discovery 有一定主题相关性，但需要打开 GitHub README 核验框架能力边界；`sig_016` 更偏浏览器项目开发流程变化，与 AI coding tools 的直接相关性较弱，因此人工优先级为 low。

Dev.to 本轮没有保留信号。这个结果可能说明当前 preset 对 Dev.to 的内容过滤较严格，也可能说明本轮 Dev.to 热门内容与 AI coding tools 主题不匹配。需要多轮观察后再判断是否调整 preset。

## 是否调整 source_weighting

当前不建议立即调整 source_weighting。

理由：

- RSS / GitHub Blog AI 样本质量明显高于本轮 HN 样本。
- HN 虽然有 10 条保留信号，但抽样质量并未显示出被明显低估的高价值内容。
- Dev.to 本轮没有保留信号，缺少质量样本，不能仅凭缺席就提高权重。
- 来源集中已经连续出现，应继续监测，但还需要更多轮正式 live/API 数据支撑。

## 是否调整 preset

当前只建议观察和小范围复查，不建议马上收窄或放宽 preset。

可关注的后续问题：

- Dev.to 是否长期 0 保留。如果多轮都为 0，可以复查 enabled_categories、关键词和 Dev.to 标签映射。
- HN 的 `AI coding` / `workflow` 命中是否过宽。如果低相关 HN 内容持续进入 processed signals，可以提高 HN 进入 AI 分析前的相关性要求。
- GitHub Blog AI 是否长期占据 top 5。如果 RSS 质量稳定较高，集中本身不是坏事；如果用户需要社区视角，再考虑轻量 source diversity weight。

## 结论

第 28 步验证了两个事实：

1. 正式 live/API 链路可以重新跑通，并保存足够完整的 processed signal 摘要供分层评估使用。
2. 来源集中不是第 26 步的一次性偶然；新一轮正式报告仍由 GitHub Blog AI 主导 top signals。

但分层人工评估也显示，本轮 RSS 样本质量确实强于 HN 样本。因此当前最稳妥的产品动作不是强行改排序，而是继续积累 2-3 轮正式 live/API 分层评估，再决定是否调整 source_weighting 或 preset。

## 第 29 步补充：多轮正式验收结果

第 29 步连续运行 3 轮正式 live/API acceptance batch，未使用 `--max-api-items`：

```bash
python -m src.signalpilot.main --acceptance-runs 3 --mode live --ai-mode api --preset ai_coding_tools
```

输出文件：

- `reports/acceptance_batch.md`
- `data/generated/acceptance_batch.json`
- `web/acceptance_batch.json`

3 轮结果均满足正式验收：

| run_id | acceptance_success | processed signals | dominant source | top_source_concentration | HN processed/top | Dev.to processed/top | API success |
| --- | --- | ---: | --- | ---: | --- | --- | ---: |
| `20260605_132915_757679` | true | 25 | GitHub Blog AI | 1.0 | 10/0 | 0/0 | 1.0 |
| `20260605_133218_229872` | true | 25 | GitHub Blog AI | 1.0 | 10/0 | 0/0 | 1.0 |
| `20260605_133519_363081` | true | 25 | GitHub Blog AI | 1.0 | 10/0 | 0/0 | 1.0 |

多轮结论：

- 来源集中是稳定现象：3/3 轮 `top_source_concentration=1.0`。
- dominant source 稳定为 `GitHub Blog AI`。
- Hacker News 每轮都有 10 条 processed signals，但 3 轮都没有进入 top signals。
- Dev.to 每轮抓取成功，但过滤后 processed signals 都为 0。
- 3 轮 API success rate 都为 1.0，没有 API fallback。

当前仍不建议立即调整 `source_weighting`。更稳妥的下一步是抽取这 3 轮中的 HN processed signals 做更系统的 source-stratified 人工评估。如果 HN 样本质量长期不如 RSS，GitHub Blog AI 主导 top signals 是合理结果；如果 HN 样本质量也高但始终进不了 top，再考虑轻量来源多样性权重。


## Step 30 ???Hacker News ??????

? 29 ??????????????3/3 ?????? top signals ?? `GitHub Blog AI` ???Hacker News ??? 10 ? processed signals ? 0 ??? top?? 30 ?????? 3 ???? HN processed signals ????????

???????

- `data/evaluation/hacker_news_cross_run_evaluation_template.csv`
- `data/evaluation/hacker_news_cross_run_evaluation_sample.csv`
- `docs/HACKER_NEWS_QUALITY_REVIEW.md`

?????9 ? HN ??????? 2.78?????? 3.44????????? 3.44??? high priority ? 0?`should_have_entered_top=true` ? 0?

????? HN ??? top signals ????????????????????????????????? `source_weighting` ? preset?????? HN ?????????????????????? top ??????????????????


## Step 31 ?????? filtering????????

Dev.to processed signals ? 0?HN ???????????????????????? 31 ??? filtering diagnostics???????? raw ? filtered/kept ??????

???????Dev.to ???? category/tag ????????????????? max_items ??????HN ??????? topics ??????????????????????????? `source_weighting`??????????????

## Step 32 follow-up: separate community preset

Source-stratified review showed that RSS/GitHub Blog AI was stronger for the formal `ai_coding_tools` report, while HN quality was mixed and Dev.to had no retained samples. Step 32 keeps that evidence boundary clear by adding `community_exploration` instead of loosening the formal preset.

Use `ai_coding_tools` when the goal is a high-confidence product intelligence daily report. Use `community_exploration` when the goal is to inspect community discussions, early developer feedback, and weak signals from HN/Dev.to. The two presets answer different questions and should be compared, not merged by default.

## Step 33 community exploration update

`community_exploration` changed the processed-signal coverage: HN, Dev.to, and RSS each contributed 10 processed signals in the formal live/API run. However, top signals still came from RSS/GitHub Blog AI. The source-stratified implication is that community sources are useful for supplement discovery, not yet for replacing formal top-signal ranking.

## Step 34 community supplement update

The next report-shape step keeps the same source-stratified conclusion. `community_supplement` makes HN / Dev.to weak signals visible only in `community_exploration` reports, while preserving the formal top-signal ranking.

This solves a visibility problem, not a ranking problem. If future multi-run human reviews show consistently strong HN / Dev.to signals, the supplement can be refined. Until then, it should stay clearly labeled as exploratory and should not be merged into formal `ai_coding_tools` ranking.
