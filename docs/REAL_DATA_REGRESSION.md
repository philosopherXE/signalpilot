# SignalPilot 真实数据质量回归验证

## 验证目的

第二十步已经基于 sample 人工评估调整了 prompt、mock 评分规则、preset 和报告证据状态。本轮验证的目的不是继续堆功能，而是确认这些调优在 `live/rss` 真实输入链路下是否仍然稳定：能否保守处理低证据信号、能否把 fallback 说清楚、能否继续生成可人工复核的质量材料。

## 验证命令

```bash
python -m src.signalpilot.main --regression-check --mode live --ai-mode mock --preset ai_coding_tools
python -m src.signalpilot.main --summarize-evaluation
```

如果本地 `.env` 中有可用 API Key，也可以额外运行：

```bash
python -m src.signalpilot.main --regression-check --mode live --ai-mode api --preset ai_coding_tools
```

## 本次真实运行样本

本轮在当前环境中执行了：

```bash
python -m src.signalpilot.main --regression-check --mode live --ai-mode mock --preset ai_coding_tools
```

输出文件：

- `reports/regression_check.md`
- `data/generated/regression_check.json`
- `web/regression_check.json`
- `data/evaluation/latest_evaluation_template.csv`
- `data/evaluation/latest_evaluation_template.json`

## 是否使用真实 RSS/live 数据

本次请求模式为 `live`，但当前环境的网络访问被系统权限拦截，RSS、Hacker News、Dev.to 均未抓到真实条目。因此 pipeline 自动 fallback 到 mock 数据。

本次回归结果不能用于评价真实 live 内容质量，但可以验证：

- live 来源全部失败时，流程不会中断。
- fallback 信息会进入 `warnings` 和 `run_summary`。
- 回归检查可以识别 `actual_mode=mock_fallback`。
- 人工评估模板仍会正常生成。
- dashboard 可以读取 `web/regression_check.json` 展示回归结果。

## 是否使用 API AI 或 mock AI

本次使用 `--ai-mode mock`，因此没有调用真实 AI API。验证重点是数据链路、fallback 稳定性、preset 筛选后的质量指标和评估模板字段完整性。

## Fallback 情况

本次发生数据 fallback：

- `requested_mode=live`
- `actual_mode=mock_fallback`
- `fallback_used=true`
- `failed_sources=rss, hacker_news, devto`
- `successful_sources=[]`

回归报告中会明确提示：本次主要验证数据链路和 fallback，不评价真实 AI 效果。

## 关键质量观察

本次回归指标显示：

- 输入条数：6
- 输出信号数：4
- 高优先级信号数：4
- 低置信度信号数：0
- 未命中关注关键词信号数：0
- 平均主题相关性：1.685
- 平均来源可信度：0.9
- 证据状态分布：`topic_matched_follow_up_ready` 4 条

这些指标说明 mock fallback 在 `ai_coding_tools` preset 下仍能产出主题相关结果。第 22 步完成后，fallback mock 的高优先级占比已经从 4/4 降到 1/4，单次回归的 `high_priority_ratio=0.25`，不再触发“降级模式下高优先级占比偏高”的告警。

## 调优后是否更保守

相较于早期版本，本轮已经具备更保守的表达机制：

- 每条 top signal 有 `evidence_status`。
- API fallback 信号会被标记为 `api_fallback_mock_review_required`。
- 低置信度信号会被标记为需要复核。
- 人工评估模板记录 `relevance_score`、`matched_keywords`、`source_credibility`、`actual_ai_mode` 和 `signal_ai_mode`。

第 22 步补充了连续 3 次批量回归验证，三次均进入 `mock_fallback`，且 `high_priority_ratio` 均为 0.25，说明降级模式下的高优先级控制已经比第 21 步更保守。后续如果真实 live/API 环境恢复后仍出现高优先级占比偏高，再继续收紧 mock 高分阈值或 preset 过滤策略。

## 建议动作是否更具体

当前生成报告仍保持“原文标题 + 中文解读 + 产品建议”的结构。回归检查不会直接评估每条建议动作是否可执行，而是通过人工评估模板把这件事交给人工标注。后续应抽样检查：

- follow-up 是否能在 1-3 天内执行。
- 是否明确指向竞品矩阵、用户访谈、原文核查、功能对比或数据验证。
- 是否避免把低证据信号包装成确定结论。

## 仍需人工评价的点

- 在真实网络可用时，连续运行 3-5 次 `live + mock AI`，观察来源成功率和关键词命中情况。
- 在 API Key 可用时，运行 `live + api AI`，检查 API fallback 比例和真实 AI 摘要质量。
- 对低置信度、无关键词命中、fallback mock 的信号做人工抽样评价。
- 如果高优先级占比长期偏高，继续调整 mock 评分阈值和 preset 上限。
## Step 23: live/API 验收补充

2026-06-05 继续尝试 `live + api` 回归：

```bash
python -m src.signalpilot.main --regression-check --mode live --ai-mode api --preset ai_coding_tools
```

本轮仍未完成真实 live/API 成功验收：

- `actual_mode=mock_fallback`
- `actual_ai_mode=api_with_mock_fallback`
- `data_fallback_used=true`
- `ai_fallback_used=true`
- `successful_sources=[]`
- `failed_sources=rss,hacker_news,devto`
- provider/model：`wanfeng` / `gpt-5.4-mini`
- endpoint_url：`https://api.wanfeng.me/v1/responses`
- `api_fallback_mock_count=4`
- `high_priority_ratio=0.0`

这说明第 22 步的保守 fallback 逻辑继续生效：即使 data fallback 和 AI fallback 同时发生，也不会输出高优先级结论。与此同时，本轮不能评价真实 AI 输出质量，因为没有任何信号由真实 API 完成分析。

本轮新增：

- `docs/LIVE_API_VALIDATION.md`
- `docs/LIVE_API_EVALUATION_SUMMARY.md`
- `data/evaluation/live_api_evaluation_sample.csv`

这些文件分别记录 live/API 验收事实、4 条降级样本的抽样人工评估，以及本轮未完成真实成功验收的原因。

## Step 24/25: debug partial API regression and formal acceptance boundary

Step 24 added `--max-api-items` so API probing can be repeated without temporary scripts. Step 25 corrected its positioning: it is a debug/dev control, not a formal acceptance path.

Debug commands:

```bash
python -m src.signalpilot.main --mode rss --ai-mode api --max-api-items 5
python -m src.signalpilot.main --regression-check --mode rss --ai-mode api --max-api-items 5
```

Formal acceptance command:

```bash
python -m src.signalpilot.main --regression-check --mode rss --ai-mode api --preset ai_coding_tools
```

Regression output now records `run_type`, `acceptance_success`, `acceptance_failures`, `api_validation_mode`, `debug_partial_run`, `api_success_rate`, `api_total_elapsed_seconds`, `api_avg_elapsed_ms`, `api_timeout_count`, and `api_retry_count`.

The important product distinction is: debug partial runs help diagnose API availability and cost; formal acceptance checks real user flow; fallback validation checks resilience only.

