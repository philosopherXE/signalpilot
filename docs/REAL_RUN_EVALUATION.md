# SignalPilot 真实链路验收与效果校准

## 验收对象

- 最近一次检查的报告：`data/generated/trend_report.json`
- 对应历史报告：`reports/history/report_20260604_085022.md`
- 运行 ID：`20260604_085022`
- 运行模式：`rss`
- AI 模式：`api`
- Provider / model：`gemini` / `gemini-3.5-flash`

## 链路判断

这次运行确实使用了真实 RSS 数据。`run_summary.requested_mode` 和 `actual_mode` 都是 `rss`，`fallback_used=false`，输入条数为 30，数据源数量为 3，`metadata.generated_from` 为 `configured rss_sources`。这说明数据不是从 `data/mock/raw_items.json` 回退生成的。

AI 链路没有真正完成。`requested_ai_mode=api`，`actual_ai_mode=api_with_mock_fallback`，30 条信号全部因为 Gemini quota/rate limit 回退到 mock AI。也就是说，这次报告可以证明 RSS 链路跑通，也能证明 API fallback 机制生效，但不能证明本轮报告内容由真实 AI API 分析生成。

## 报告质量评价

- 信息来源：标题和来源来自 OpenAI、Google AI、GitHub Blog AI 等真实 RSS 源，来源可信度较高。
- 标题质量：部分 GitHub RSS 标题出现编码异常，例如 `Gartner庐`、`鈥渃orrect鈥?`。这会影响阅读信任，需要在标准化阶段做轻量清洗。
- 摘要质量：API 成功的条目比 mock 规则更具体，但在部分环境中出现中文编码显示异常；mock fallback 条目的摘要偏泛。
- AI 评分：本轮 API 全部 fallback，因此主要验证的是 mock fallback 评分是否可控。校准后 top signals 没有出现 high priority，避免了 API 失败后的高优先级误报。
- 分类：整体可用，`competitor_move`、`product_update` 等分类符合产品情报场景；但 fallback 条目容易因为来源规则被判成竞品动态。
- suggested_follow_up：API 额度不足时，fallback 动作会提示先查看原文、等待额度恢复后重跑分析，避免把本地规则结果包装成高置信度结论。
- 中文表达：报告结构中文化较完整，但真实 AI 内容仍可能受模型输出或终端编码影响，需要继续观察。
- dashboard：适合真实阅读，能看到运行模式、AI 状态、fallback、去重、来源可信度和关键信号；warning 已从原始 provider 错误改为可读原因。

## 发现的问题

1. API 额度不足时，fallback 信号可能因为 mock 评分偏高而排到最前面。
2. warning 里包含过长的 provider 原始错误，不适合放进报告或 dashboard。
3. prompt 对“具体用户影响”和“可执行跟进动作”的要求还不够硬，容易生成泛泛的分析。
4. RSS 标题存在少量常见编码噪声。
5. 报告和推荐动作中不应出现“作品集/简历/demo”式表达。
6. mock fallback 的摘要和影响判断原本有英文，中文报告里显得割裂。

## 已完成校准

- API fallback 信号现在会标记为 `api_fallback_mock`，并把总分封顶到中优先级，避免 mock fallback 盖过真实 API 分析结果。
- AI API warning 改为短原因，例如 quota/rate limit、API Key/权限、网络/超时，不再把整段 provider JSON 暴露给报告。
- Markdown 报告会合并重复 quota warning，JSON 归档仍保留完整 warning 列表。
- AI prompt 增加了中文、产品情报、具体用户影响、1-3 天可执行跟进动作和评分区分度要求。
- 标准化阶段增加了少量常见 mojibake 清洗，用于修正 RSS 标题中的 `庐`、`鈩?`、`鈥檛` 等符号异常。
- mock AI 的摘要、用户影响和建议动作已中文化，保证 API fallback 时报告仍能阅读。
- 推荐动作改成真实产品情报复盘语气，不再把报告描述为展示项目。

## 当前结论

当前版本已经可以用于轻量真实产品情报监测：真实 RSS 可以进入 pipeline，真实 AI API 失败时也能通过 mock fallback 保持报告可用，并清楚标注 fallback 状态。

但这份最新报告还不适合当作“真实 AI 洞察”直接使用，因为本轮 30 条信号全部触发 AI fallback。若要用于稳定的日常决策，需要更稳定的 API 额度和模型配置，并继续优化 RSS 正文编码、来源质量和重复转载识别。

## 下一步建议

- 用稳定 API Key 连续跑 3-5 次，观察 API fallback 比例是否下降。
- 增加一个小型“报告抽样校对表”，人工标记摘要是否准确、follow-up 是否可执行。
- 根据真实使用反馈微调 RSS 源，保留高质量官方来源，减少过宽泛的信息源。
