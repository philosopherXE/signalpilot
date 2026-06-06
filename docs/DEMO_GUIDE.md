# SignalPilot Demo Guide

## 项目一句话介绍

SignalPilot 是一个面向产品经理、运营和行业研究人员的 AI 信息监测 MVP，可以把分散的 RSS/网页信息转成可评分、可摘要、可复盘的产品洞察报告。

## 面向用户

- 产品经理：追踪竞品更新、技术趋势、用户需求信号。
- 运营同学：追踪行业活动、内容趋势、平台变化。
- 行业研究人员：持续收集公开信息，沉淀高优先级线索。
- 求职展示场景：展示 MVP 设计、AI 工作流、数据闭环和项目复盘能力。

## Demo 前准备

1. 安装依赖：

```bash
python -m pip install -r requirements.txt
```

2. 确认 mock pipeline 可以运行：

```bash
python -m src.signalpilot.main --mode mock
```

3. 生成历史对比结果：

```bash
python -m src.signalpilot.main --compare-history --history-limit 5
```

4. 启动静态展示页：

```bash
python -m http.server 8000 --directory web
```

打开：

```text
http://localhost:8000
```

## Demo 演示顺序

1. 先展示 README，说明项目定位：不是做一个大而全平台，而是复现并简化 Horizon 的核心信息监测闭环。
2. 运行 mock pipeline，证明项目在无网络、无真实 AI API 的情况下也能稳定演示。
3. 打开 `reports/generated_report.md`，展示 PM 视角报告：关键信号、高优先级趋势、用户影响和建议动作。
4. 打开 HTML dashboard，展示更适合作品集截图的工作台视图。
5. 运行 `--list-history`，说明每次运行都会归档，支持持续监测。
6. 运行 `--compare-history --history-limit 5`，展示历史趋势对比和复盘能力。
7. 最后说明 RSS 模式和 fallback：真实数据接入已经有入口，但 Demo 不依赖网络稳定性。

## 推荐截图位置

- README 顶部项目介绍和快速运行命令。
- HTML dashboard 的本次运行摘要和高优先级趋势区域。
- Markdown 报告中的“今日关键信号”和“建议跟进动作”。
- 终端中 `python -m pytest` 通过的结果。
- `--list-history` 输出的最近运行历史。
- `reports/history_comparison.md` 的高频类别、重复关键词和 PM 解读。
- `docs/PORTFOLIO_CASE.md` 中“项目目标”和“结果与产出”部分。

## 面试时如何讲解每一步

- 产品定位：我先识别 Horizon 的核心价值不是复杂集成，而是把信息转成可行动信号。
- MVP 范围：我保留抓取、评分、摘要、趋势洞察，删掉 MCP、邮件订阅、复杂 Webhook、Docker 等不影响第一版验证的能力。
- 数据建模：用 RawItem、NormalizedItem、ProcessedSignal、TrendReport 四层结构，把抓取、处理和展示解耦。
- mock 验证：先用 mock 数据跑通闭环，避免一开始被网络和 API 成本卡住。
- RSS 接入：在核心闭环稳定后，把 RSS 作为 RawItem 输入源接入，并保留 fallback。
- 报告展示：Markdown 适合阅读，HTML dashboard 适合截图和面试讲解。
- 历史归档：从单次报告升级到持续监测，可以支持趋势复盘。
- 历史对比：让 PM 能看出高优先级信号是否上升、哪些主题反复出现、最新新增了什么。

## RSS 网络失败时如何解释 fallback

如果 RSS 网络失败，可以这样解释：

> SignalPilot 的 Demo 默认不依赖真实网络。RSS 模式会尝试抓取真实源，如果网络不可用、源超时或返回空数据，系统会记录 warning，并自动 fallback 到 mock 数据继续生成报告。这样设计是为了保证产品闭环稳定可演示，同时把外部不确定性和核心产品逻辑隔离开。

这体现了两个产品设计点：

- Demo 可靠性：面试和作品集展示不应该因为外部网络失败而中断。
- 渐进式开发：先验证核心价值，再逐步替换真实数据和真实 AI。

## 常见面试追问与回答

### 你为什么要复现并简化 Horizon？

因为 Horizon 代表了一类有价值的产品逻辑：从公开信息中提取高价值信号。但完整复现会被复杂集成拖慢，所以我选择保留核心闭环，把它变成一个可以独立完成、可以讲清楚、可以持续迭代的 MVP。

### mock AI 会不会太假？

mock AI 不是最终目标，而是为了保证工作流稳定、可解释、可测试。当前项目已经支持 Wanfeng / OpenAI / Gemini / DeepSeek API，但 mock AI 仍作为默认模式和 fallback；真实 AI 输出与 mock AI 共用同一套 ProcessedSignal 和 TrendReport 结构。

### 这个项目里产品经理的价值在哪里？

我不是只写了一个脚本，而是完成了用户问题定义、MVP 范围取舍、数据流设计、报告信息架构、fallback 策略、可展示 dashboard、历史复盘能力和面试材料沉淀。这些都是 PM 能力的体现。

### 如果继续迭代，你会先做什么？

我会优先做三件事：优化真实 AI prompt 和解析稳定性；增加去重和来源可信度评分；把历史趋势对比做成更直观的图表，用来支持周报或竞品复盘。
