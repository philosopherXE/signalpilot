# SignalPilot API 超时分析

## 问题背景

第 24 步确认 5 条 RSS 数据可以完成 5 次 Wanfeng API 分析，但 30 条全量 API 分析容易超时。正确处理方式不是把 5 条包装成正式验收标准，而是治理 API 调用策略。

## 可能原因

- 串行调用耗时过长：如果单条平均 8-10 秒，30 条会超过 4-5 分钟。
- 单条请求 timeout 不清晰：旧配置只有 `timeout_seconds`，没有明确区分单条 API 请求超时和整体运行耗时。
- provider 限流：连续请求可能触发频率限制或排队延迟。
- Responses endpoint 延迟：部分 provider 的 responses 风格接口可能比 chat completions 更慢。
- 缺少并发控制：完全串行会慢，完全并发又容易触发限流。
- 缺少分阶段进度：单条失败可能拖慢用户对整体状态的判断。
- fallback 等待策略不够细：如果全部调用失败后才 fallback，用户会等很久。

## Horizon 参考

参考 Horizon 项目：

- `analysis_concurrency`：用有限并发提升吞吐。
- `throttle_sec`：在请求之间增加轻量节流，降低限流概率。
- batch analyze：按批处理，单条失败不拖垮整体。
- 单条失败隔离：失败项 fallback 或记录错误，其他项继续分析。
- token/usage 记录：后续可扩展为成本估算和模型对比。

SignalPilot 目前采用标准库线程池实现有限并发，不引入新依赖。

## 本轮引入的治理配置

`data/config.example.json` 的 `ai` 配置新增：

```json
{
  "request_timeout_seconds": 45,
  "analysis_concurrency": 2,
  "throttle_sec": 0.5,
  "max_retries": 1,
  "retry_backoff_seconds": 2.0,
  "fail_fast_on_api_error": false,
  "debug_max_api_items": null
}
```

含义：

- `analysis_concurrency`：同时分析的 API 条数，默认 2，避免 30 条完全串行。
- `throttle_sec`：提交请求之间的间隔，默认 0.5 秒。
- `request_timeout_seconds`：单条 API 请求超时。
- `max_retries`：单条失败后的重试次数。
- `retry_backoff_seconds`：重试退避基数。
- `fail_fast_on_api_error`：是否遇到单条 API 错误就停止整个 run，默认 false。
- `debug_max_api_items`：配置层面的调试上限，等价于开发阶段的 `--max-api-items`。

## 当前实现策略

- API 分析使用有限并发，默认并发 2。
- 每条 item 独立计时、独立重试、独立 fallback。
- 单条失败不会拖垮整个 pipeline。
- run_summary 记录：
  - `api_total_elapsed_seconds`
  - `api_avg_elapsed_ms`
  - `api_success_count`
  - `api_fallback_count`
  - `api_timeout_count`
  - `api_retry_count`
  - `analysis_concurrency`
  - `throttle_sec`
  - `request_timeout_seconds`

## 后续建议

- 如果超时仍多，先把 `analysis_concurrency` 降到 1，并提高 `request_timeout_seconds`。
- 如果 provider 支持更快的 chat completions，可对比 responses 与 chat completions 的耗时。
- 后续可增加 token/usage 记录，用于真实成本估算。
- 不要把 fallback 报告当作真实验收成功；只把它当作容错能力验证。
