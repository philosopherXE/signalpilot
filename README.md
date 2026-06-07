# SignalPilot

SignalPilot 是一个本地优先的 AI 产品情报日报原型。它从 RSS、Hacker News 和 Dev.to 收集公开信息，按主题策略过滤和去重，再用 mock AI 或真实 AI API 生成中文摘要、影响判断、建议动作、Markdown 报告和 Web dashboard。

它不是生产级监控系统，也不是通用新闻聚合器。它的目标是验证一个清晰闭环：

```text
公开信息 -> 主题过滤 -> AI 分析 -> 产品情报日报 -> 人工评估 -> 质量复盘
```

## 适用场景

- 产品经理追踪 AI coding tools、开发者工具和竞品更新。
- 运营或研究人员整理过去 24 小时的公开产品信号。
- 团队评估真实 AI API 输出是否具体、保守、可执行。
- 用 mock / fallback / acceptance 区分“能跑通”和“真实验收成功”。

## 核心能力

- 多源输入：mock、RSS、Hacker News、Dev.to。
- 日报时间窗口：真实数据默认只处理过去 24 小时内的条目。
- 主题 preset：`ai_coding_tools`、`community_exploration`、`broad_watch`、`product_ops`。
- AI 分析：mock AI 可本地稳定验证；API 模式支持 Wanfeng / OpenAI / Gemini / DeepSeek 风格配置。
- 质量边界：区分 mock、fallback、debug partial run、formal acceptance run。
- 报告输出：Markdown 报告、JSON 数据、Web dashboard、历史归档。
- 质量治理：回归检查、人工评估、来源多样性诊断、社区弱信号复核。

## 界面预览

Dashboard 总览展示当前主题、运行 ID、归档状态和核心运行指标。

![SignalPilot dashboard 总览](docs/assets/SignalPilot1.png)

日报区展示 24 小时时间窗口、重点信号、趋势雷达和可跟进行动。

![SignalPilot 日报与重点信号](docs/assets/SignalPilot3.png)

筛选与来源治理区用于查看 preset 过滤结果、来源保留率和过滤原因。

![SignalPilot 筛选策略与来源治理](docs/assets/SignalPilot2.png)

质量评估区展示人工评估摘要、来源分层质量和来源多样性诊断。

![SignalPilot 质量评估与来源诊断](docs/assets/SignalPilot5.png)

历史趋势与 preset 对比用于复盘多轮运行稳定性，并比较正式日报和探索策略的差异。

![SignalPilot 历史趋势与 preset 对比](docs/assets/SignalPilot4.png)

[查看完整 dashboard 长截图](docs/assets/SignalPilot0.png)

## 工作流

1. 抓取公开信息源。
2. 按 `published_at` 应用 UTC 日报窗口。
3. 标准化为统一数据结构。
4. 去重并按 preset 过滤。
5. 使用 mock AI 或 API AI 生成信号。
6. 生成 top signals、趋势、建议动作和社区补充区。
7. 输出 Markdown / JSON / dashboard。
8. 用 regression check 和人工评估判断质量。

## 快速开始

安装依赖：

```bash
python -m pip install -r requirements.txt
```

运行本地 mock：

```bash
python -m src.signalpilot.main --mode mock --ai-mode mock
```

运行 RSS 日报，仍使用 mock AI：

```bash
python -m src.signalpilot.main --mode rss --ai-mode mock
```

运行 live 多源日报，仍使用 mock AI：

```bash
python -m src.signalpilot.main --mode live --ai-mode mock --preset ai_coding_tools
```

生成正式回归检查：

```bash
python -m src.signalpilot.main --regression-check --mode live --ai-mode api --preset ai_coding_tools
```

## 配置真实 AI API

复制环境变量模板：

```bash
copy .env.example .env
```

在 `.env` 中填入密钥。不要把真实 API Key 写入仓库。

```text
WANFENG_API_KEY=your_key_here
OPENAI_API_KEY=your_key_here
GEMINI_API_KEY=your_key_here
DEEPSEEK_API_KEY=your_key_here
```

在 [data/config.example.json](data/config.example.json) 中选择 provider、model、endpoint_url 和 api_style。默认配置使用 Wanfeng compatible Responses 风格。

## 运行模式

- `mock`：读取本地 mock 数据，不访问真实网络。适合开发、测试和演示。
- `rss`：只抓取 RSS 源，适合日报式公开信息聚合。
- `live`：抓取 RSS、Hacker News 和 Dev.to，适合正式多源验收。

AI 模式：

- `mock`：本地规则分析，不消耗 API。
- `api`：调用真实 AI API；如果失败，会按配置 fallback 到 mock AI，并在报告中标注。

## 主题策略

- `ai_coding_tools`：正式日报主策略，偏高相关、高可信 AI coding 产品情报。
- `community_exploration`：社区弱信号探索，允许 HN / Dev.to 提供补充视角。
- `broad_watch`：宽松趋势观察，适合发现潜在新方向。
- `product_ops`：产品运营、增长、定价和用户反馈方向。

示例：

```bash
python -m src.signalpilot.main --mode live --ai-mode mock --preset community_exploration
```

## 日报时间窗口

真实数据默认使用 `filtering.time_window_hours = 24`。

- 比较基准使用 UTC。
- 只保留 `published_at >= 当前 UTC - 24 小时` 的真实条目。
- RSS / Hacker News / Dev.to 都适用。
- mock 模式不受时间窗口影响。
- `published_at` 缺失或格式无法解析时，系统会保守保留并记录数量。

报告和 dashboard 会展示：

- `time_window_hours`
- `time_window_start`
- `items_before_time_window`
- `items_after_time_window`
- `items_kept_without_valid_published_at`

## 正式验收与调试运行

正式验收不要使用 `--max-api-items`。

```bash
python -m src.signalpilot.main --regression-check --mode live --ai-mode api --preset ai_coding_tools
```

调试 API 成本或超时时，可以使用：

```bash
python -m src.signalpilot.main --regression-check --mode live --ai-mode api --preset ai_coding_tools --max-api-items 5
```

判断正式成功以 `acceptance_success=true` 为准。fallback 只能说明容错机制有效，不能算真实验收成功。

## 查看报告

最新 Markdown 报告：

```text
reports/generated_report.md
```

最新结构化报告：

```text
data/generated/trend_report.json
```

启动 dashboard：

```bash
python -m http.server 8000 --directory web
```

然后访问：

```text
http://localhost:8000
```

## 人工评估

每次运行会生成评估模板：

```text
data/evaluation/latest_evaluation_template.csv
```

填写后运行：

```bash
python -m src.signalpilot.main --summarize-evaluation --evaluation-file data/evaluation/latest_evaluation_template.csv
```

社区补充区复核示例：

```bash
python -m src.signalpilot.main --summarize-evaluation --evaluation-file data/evaluation/community_supplement_review_sample.csv
```

## 当前限制

- 不是生产级监控服务，没有定时任务、数据库、多用户权限或告警系统。
- RSS 源可能 404、限流或返回旧内容，报告会记录 warning。
- API 成功不等于内容质量成功，仍需要人工抽样复核。
- 社区弱信号补充区是探索层，不参与正式 top signals 排序。
- 默认配置面向 AI coding tools，不适合所有行业直接复用。

## 后续迭代方向

- 整理最终展示截图。
- 增加更多真实用户样本评估。
- 支持多主题配置文件。
- 增加可选定时运行。
- 优化 dashboard 的筛选和对比体验。

## 常用文档

- [RUNBOOK](docs/RUNBOOK.md)
- [FINAL_CHECKLIST](docs/FINAL_CHECKLIST.md)
- [LIVE_ACCEPTANCE_CRITERIA](docs/LIVE_ACCEPTANCE_CRITERIA.md)
- [COMMUNITY_SUPPLEMENT_REVIEW](docs/COMMUNITY_SUPPLEMENT_REVIEW.md)
