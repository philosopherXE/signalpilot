# SignalPilot API 调试运行指南

## 定位

`--max-api-items` 是开发和调试参数，不是正式产品能力，也不是正式验收标准。它用于：

- 探测 API Key、endpoint、模型和返回格式是否可用。
- 控制调试阶段的 API 成本和耗时。
- 在 30 条全量分析超时前，快速定位是网络、额度、格式还是单条请求问题。

正式 live/API 验收不应设置 `--max-api-items`。正式成功以 `regression_check.acceptance_success=true` 为准。

## 调试命令

```bash
python -m src.signalpilot.main --mode rss --ai-mode api --max-api-items 5
```

```bash
python -m src.signalpilot.main --regression-check --mode rss --ai-mode api --preset ai_coding_tools --max-api-items 5
```

```bash
python -m src.signalpilot.main --mode live --ai-mode api --preset ai_coding_tools --max-api-items 5
```

## 与正式验收的区别

- `max_items_before_ai`：过滤阶段最多保留多少候选，影响进入 AI 分析前的候选池。
- `--max-api-items`：真实 API 最多调用多少条，超过部分仍进入报告，但会标记为本地规则补充分析。

当启用 `--max-api-items` 时，报告和 regression check 会标记：

- `api_validation_mode=debug_partial`
- `debug_partial_run=true`
- `run_type=debug_partial_run`
- `acceptance_success=false`

## 如何阅读调试结果

重点看这些字段：

- `api_items_requested`
- `api_call_success_count`
- `api_items_skipped`
- `api_fallback_count`
- `api_success_rate`
- `api_avg_elapsed_ms`
- `api_timeout_count`
- `api_retry_count`
- `analysis_concurrency`
- `throttle_sec`
- `request_timeout_seconds`

如果 `api_fallback_count>0`，说明真实 API 并未完整成功。应继续排查 API Key、endpoint、额度、超时、并发或响应格式。

## 已知成功探针

2026-06-05 用户在额外真实链路验收中确认：

- 5 条真实 RSS 数据
- 5 次 Wanfeng API 分析
- 数据模式：`rss`
- AI 模式：`api`
- Provider/model：`wanfeng / gpt-5.4-mini`
- Endpoint：`https://api.wanfeng.me/v1/responses`
- 数据 fallback：false
- AI fallback：false
- warnings：0
- 耗时约 46 秒

这说明 SignalPilot 具备小批量真实链路调试能力，但不代表 30 条全量运行、长期成本或生产稳定性已经通过。

## 下一步

调试成功后，应运行正式验收命令：

```bash
python -m src.signalpilot.main --regression-check --mode rss --ai-mode api --preset ai_coding_tools
```

如果正式验收失败，再回到调试命令观察超时、重试和 fallback 指标。
