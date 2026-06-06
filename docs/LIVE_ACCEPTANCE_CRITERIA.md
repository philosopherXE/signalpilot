# SignalPilot 正式 live/API 验收标准

## 什么算真实验收成功

一次正式验收必须同时满足：

- `actual_mode=live` 或 `actual_mode=rss`
- `data_fallback_used=false`
- 至少一个真实 source 成功，`successful_sources` 非空
- `actual_ai_mode=api`
- `ai_fallback_used=false`
- `api_fallback_count=0`
- warnings 不包含网络、RSS、API、timeout、fallback 失败
- 未设置 `--max-api-items`，即 `debug_partial_run=false`

在 regression check 中，最终以：

```text
acceptance_success=true
```

作为正式验收通过标记。

## 什么只能算 fallback 验证

以下情况只能说明容错链路有效，不能算真实验收成功：

- `data_fallback_used=true`
- `ai_fallback_used=true`
- `actual_mode=mock_fallback`
- `actual_ai_mode=api_with_mock_fallback`
- `api_fallback_count>0`

fallback 是韧性机制，不是成功证明。

## 什么是调试部分运行

如果使用：

```bash
python -m src.signalpilot.main --regression-check --mode rss --ai-mode api --preset ai_coding_tools --max-api-items 5
```

则会标记为：

```text
run_type=debug_partial_run
acceptance_success=false
```

这种运行适合 API 探针、成本控制和问题定位，但不代表正式完整验收。

## 正式验收推荐命令

RSS 正式验收：

```bash
python -m src.signalpilot.main --regression-check --mode rss --ai-mode api --preset ai_coding_tools
```

live 多源正式验收：

```bash
python -m src.signalpilot.main --regression-check --mode live --ai-mode api --preset ai_coding_tools
```

多次稳定性验证：

```bash
python -m src.signalpilot.main --regression-check --mode live --ai-mode api --preset ai_coding_tools --regression-runs 3
```

## 读取验收结果

查看：

- `reports/regression_check.md`
- `data/generated/regression_check.json`
- `web/regression_check.json`

重点字段：

- `run_type`
- `acceptance_success`
- `acceptance_failures`
- `data_fallback_used`
- `ai_fallback_used`
- `api_success_rate`
- `api_timeout_count`
- `api_retry_count`
- `successful_sources`
- `failed_sources`
