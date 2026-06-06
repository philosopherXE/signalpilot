# SignalPilot live/API 抽样评估总结

## 评估文件

- 抽样文件：`data/evaluation/live_api_evaluation_sample.csv`
- 汇总报告：`reports/evaluation_summary.md`
- 汇总数据：`data/generated/evaluation_summary.json`

## 抽样范围

本轮抽样 4 条信号。需要特别说明：本轮 live/API 验收没有真正成功，样本均来自 `mock_fallback + api_fallback_mock`，因此这是“降级样本质量评估”，不是完整真实 API AI 质量评估。

## 汇总结果

- evaluated_signal_count：4
- average_relevance：4.25
- average_summary_accuracy：3.25
- average_actionability：3.25
- human_high_priority_count：0
- ai_high_priority_count：0
- ai_human_high_priority_agreement：无。AI 与人工均未标记 high priority，因此没有可计算的一致度。
- low_score_signals：无

## 人工备注中的主要问题

- 主题相关性可以接受，说明 `ai_coding_tools` preset 对 mock fallback 样本仍能保留相关内容。
- 摘要准确性和行动建议可执行性只有 3.25，主要原因不是内容完全错误，而是 API 未真正完成，摘要只能作为本地规则兜底。
- 建议动作偏保守，主要是“等待 API 恢复后重新分析”，适合降级状态，但不适合当作真实产品情报动作。
- Cursor 样本相对更具体，因为它包含 multi-file editing 和 diff preview 等明确产品点。

## 对 prompt / preset / source 的建议

- prompt 暂不继续调整，因为本轮没有拿到真实 API 输出，无法判断真实 prompt 效果。
- preset 暂不继续收紧，因为当前问题来自网络/API 不可用，而不是主题过滤失效。
- source 配置暂不调整，优先解决执行环境网络权限。
- fallback 文案已经小修：data fallback + AI fallback 同时发生时，会明确标注为降级 mock 分析。

## 当前结论

SignalPilot 的 fallback 与质量评估闭环可用，但第 23 步的真实 live/API 成功验收尚未完成。下一次需要在网络和 API 都可用的环境中重新运行，再判断真实 AI 输出是否保守、具体、可执行。
