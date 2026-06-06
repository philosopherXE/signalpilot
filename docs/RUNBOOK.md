# SignalPilot Runbook

## 环境准备

安装依赖：

```bash
python -m pip install -r requirements.txt
```

确认测试可运行：

```bash
python -m pytest
```

## .env 配置

复制模板：

```bash
copy .env.example .env
```

只在 `.env` 中写真实密钥，不要提交真实 API Key。

```text
WANFENG_API_KEY=your_key_here
OPENAI_API_KEY=your_key_here
GEMINI_API_KEY=your_key_here
DEEPSEEK_API_KEY=your_key_here
```

API provider、model、endpoint_url 在 `data/config.example.json` 中配置。

## 运行 mock

```bash
python -m src.signalpilot.main --mode mock --ai-mode mock
```

用途：

- 本地开发。
- 演示基本报告。
- 不访问网络，不调用 API。

## 运行 RSS 日报

```bash
python -m src.signalpilot.main --mode rss --ai-mode mock
```

用途：

- 抓取 RSS。
- 使用过去 24 小时日报窗口。
- 不调用真实 AI API。

## 运行 live 日报

```bash
python -m src.signalpilot.main --mode live --ai-mode mock --preset ai_coding_tools
```

用途：

- 抓取 RSS、Hacker News、Dev.to。
- 使用 mock AI 验证多源链路。

## 使用真实 API

正式 live/API：

```bash
python -m src.signalpilot.main --mode live --ai-mode api --preset ai_coding_tools
```

正式验收推荐使用 regression check：

```bash
python -m src.signalpilot.main --regression-check --mode live --ai-mode api --preset ai_coding_tools
```

成功判断看 `data/generated/regression_check.json` 中的：

```text
acceptance_success=true
```

## 调试参数

`--max-api-items` 只用于调试，不是正式验收。

```bash
python -m src.signalpilot.main --regression-check --mode live --ai-mode api --preset ai_coding_tools --max-api-items 5
```

如果使用了该参数，应把结果理解为 debug partial run。

## 查看报告

Markdown：

```text
reports/generated_report.md
```

JSON：

```text
data/generated/trend_report.json
```

Web 数据：

```text
web/trend_report.json
```

## 打开 dashboard

```bash
python -m http.server 8000 --directory web
```

访问：

```text
http://localhost:8000
```

Dashboard 会展示：

- 运行模式和 fallback 状态。
- 日报时间窗口。
- API 分析范围。
- top signals。
- 社区弱信号补充区。
- regression / evaluation / diversity 诊断数据。

## 人工评估

默认评估模板：

```text
data/evaluation/latest_evaluation_template.csv
```

生成汇总：

```bash
python -m src.signalpilot.main --summarize-evaluation --evaluation-file data/evaluation/latest_evaluation_template.csv
```

社区补充区复核：

```bash
python -m src.signalpilot.main --summarize-evaluation --evaluation-file data/evaluation/community_supplement_review_sample.csv
```

## 常见失败与解释

### 网络失败

RSS / HN / Dev.to 可能因为网络权限、DNS、404 或限流失败。单个来源失败不会中断整体流程。

如果所有真实来源失败，系统会 fallback 到 mock 数据。此时不能算真实数据验收成功。

### API fallback

API Key 缺失、网络失败、超时、非 JSON 响应或 provider 错误都可能触发 API fallback。

API fallback 表示容错成功，不表示真实 AI 分析成功。

### debug partial run

使用 `--max-api-items` 时，系统只分析部分条目。这适合排查 API 成本和超时，不适合正式验收。

### RSS 源 404

RSS 源可能失效。配置中可以保留该源，但建议将 `enabled` 改为 `false`，避免默认运行反复 warning。

### acceptance_success

正式成功至少需要：

- `actual_mode=live` 或 `rss`
- `actual_ai_mode=api`
- `data_fallback_used=false`
- `ai_fallback_used=false`
- `api_fallback_count=0`
- `debug_partial_run=false`
- `acceptance_success=true`

详情见 `docs/LIVE_ACCEPTANCE_CRITERIA.md`。
