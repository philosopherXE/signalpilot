# SignalPilot live/API 验收记录

## 验证日期

2026-06-05

## 使用策略

- preset：`ai_coding_tools`
- 命令：`python -m src.signalpilot.main --regression-check --mode live --ai-mode api --preset ai_coding_tools`
- 批量命令：本轮未继续跑 `--regression-runs 3`，因为单次真实 live/API 已经明确进入 data fallback 和 AI fallback。

## 信息源与 AI 配置

- 请求数据模式：`live`
- 实际数据模式：`mock_fallback`
- 请求 AI 模式：`api`
- 实际 AI 模式：`api_with_mock_fallback`
- provider：`wanfeng`
- model：`gpt-5.4-mini`
- endpoint_url：`https://api.wanfeng.me/v1/responses`

API Key 仍通过 `.env` / 环境变量读取，未写入配置文件或文档。

## 是否真实 live 成功

未成功。

当前环境访问 RSS、Hacker News、Dev.to 时仍触发 `WinError 10013`，所有 live 来源失败：

- successful_sources：`[]`
- failed_sources：`rss`, `hacker_news`, `devto`
- source_counts：`rss=0`, `hacker_news=0`, `devto=0`

因此本次输入不是新的真实 live 数据，而是 pipeline 自动回退到 mock 数据。

## 是否真实 API AI 成功

未成功。

虽然请求了 `--ai-mode api`，但 4 条进入分析的信号均触发 API fallback：

- actual_ai_mode：`api_with_mock_fallback`
- api_fallback_mock_count：4
- ai_fallback_used：true
- evidence_status：4 条均为 `api_fallback_mock_review_required`

失败原因在 warning 中被归类为 provider network or timeout issue。

## 回归指标

- input_items：6
- processed_signals：4
- high_priority_signals：0
- medium_priority_count：4
- low_priority_count：0
- high_priority_ratio：0.0
- low_confidence_count：4
- average_relevance_score：1.685
- average_source_credibility：0.9
- warnings_count：10

## 质量观察

- 第 22 步的 fallback 保守策略生效：本次 data fallback + AI fallback 下没有 high priority 信号。
- 报告明确标注 `data_fallback_used=true` 和 `ai_fallback_used=true`，没有把降级结果包装成真实 AI 结论。
- 每条信号的 `evidence_status` 都是 `api_fallback_mock_review_required`，适合进入人工复核。
- 当前结果只能验证 fallback 稳定性，不能评价真实 live/API 分析质量。

## 本轮小修

修正 API fallback 摘要文案：当 live 数据源也失败时，不再写“真实 RSS 信号已抓取”，而是明确写成“live 数据源与 provider API 均未完成，本条为降级 mock 分析”。这避免了 data fallback 和 AI fallback 同时发生时的表述矛盾。

## 风险与限制

- 当前机器或执行环境仍阻止真实网络请求，live 验收未完成。
- API 调用也未成功，无法判断真实 AI 输出是否更具体、更自然或更准确。
- 抽样人工评估只能评价降级样本，不代表真实 API AI 质量。

## 后续建议

- 在确认网络可访问 RSS/HN/Dev.to 的环境中重新运行 live/API 回归。
- 使用稳定 API Key 连续运行 3 次，观察 `api_fallback_mock_count` 是否下降到 0。
- 真正拿到 API 输出后，再抽样 3-5 条评价摘要准确性、行动建议可执行性和优先级判断。

## Step 24 update: debug partial RSS/API probe

After the fallback-only validation above, an additional real-link check succeeded outside the restricted environment:

- 5 real RSS items
- 5 Wanfeng API analyses
- mode: `rss`
- ai_mode: `api`
- provider/model: `wanfeng / gpt-5.4-mini`
- endpoint_url: `https://api.wanfeng.me/v1/responses`
- data fallback: false
- AI fallback: false
- warnings: 0
- duration: about 46 seconds

In Step 25 this result was reclassified as a debug probe, not formal acceptance. It can be repeated through:

```bash
python -m src.signalpilot.main --mode rss --ai-mode api --max-api-items 5
python -m src.signalpilot.main --regression-check --mode rss --ai-mode api --max-api-items 5
```

This proves the real chain can run for a controlled sample, but it is not full acceptance. Formal acceptance must run without `--max-api-items` and requires `acceptance_success=true`.

Formal command:

```bash
python -m src.signalpilot.main --regression-check --mode rss --ai-mode api --preset ai_coding_tools
```

