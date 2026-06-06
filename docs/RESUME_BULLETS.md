# SignalPilot Resume Bullets

## 简历项目名称

SignalPilot - AI 信息监测与趋势洞察 MVP

## 项目描述版本

### 简洁版

设计并实现 SignalPilot，一个面向产品经理和行业研究场景的 AI 信息监测 MVP，支持 RSS/mock 数据输入、信号评分、摘要生成、趋势报告、历史归档和静态 dashboard 展示。

### 产品经理导向版

围绕产品经理“持续追踪竞品和行业信号”的痛点，设计并实现 SignalPilot 信息监测 MVP，将分散信息转化为高优先级趋势、用户影响判断和建议跟进动作，形成从信息源配置到报告复盘的完整产品闭环。

### AI 工具/自动化导向版

参考 Horizon 的信息监测思路，搭建 SignalPilot AI 自动化工作流：通过 RSS/mock 输入、规则化 mock AI 评分、分类摘要、趋势洞察、历史对比和 HTML dashboard，实现可离线演示、可测试、可迭代的信息聚合系统。

## 可直接放入简历的 Bullet

- 参考 Horizon 信息监测产品逻辑，拆解并简化为适合个人完成的 MVP，保留信息抓取、AI 评分、摘要生成和趋势洞察四个核心环节。
- 面向产品经理、运营和行业研究用户，设计从信息源配置、内容抓取、信号处理到本地报告展示的端到端数据流闭环。
- 定义 RawItem、NormalizedItem、ProcessedSignal、TrendReport 四层数据模型，降低真实 RSS、mock 数据和后续真实 AI API 之间的耦合。
- 设计可解释 mock AI 规则，模拟 relevance、importance、novelty、actionability 等维度评分，并输出分类、摘要、用户影响和建议动作。
- 接入 RSS 模式并保留 mock fallback，在网络失败或数据源不可用时仍能稳定生成报告，提升 Demo 可靠性。
- 构建 Markdown 报告和静态 HTML dashboard，突出高优先级趋势、竞品动态、可信度说明和 PM 跟进建议，便于作品集截图展示。
- 增加历史报告归档和历史趋势对比能力，支持持续监测复盘，识别高频类别、重复关键词和新增高优先级信号。
- 使用 pytest 覆盖配置读取、数据模型、mock AI、RSS 解析、pipeline、报告生成和历史对比等关键逻辑，保证 MVP 可验证、可迭代。

## 推荐最终简历写法

**SignalPilot - AI 信息监测与趋势洞察 MVP**

- 面向产品经理和行业研究场景，参考 Horizon 的信息监测思路，独立设计并实现一个可离线演示的 AI 信息监测 MVP。
- 搭建从 RSS/mock 数据输入、RawItem 标准化、mock AI 评分分类、摘要生成、趋势报告到 HTML dashboard 展示的完整数据闭环。
- 增加历史归档与趋势对比能力，支持复盘最近多次运行中的高优先级信号变化、高频类别、重复关键词和新增重点信号。
- 通过 fallback 机制和 pytest 测试覆盖提升 Demo 稳定性，使项目能够在无网络、无真实 AI API 的情况下完整展示产品价值。

