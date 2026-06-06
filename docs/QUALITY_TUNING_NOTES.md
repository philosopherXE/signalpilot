# SignalPilot 质量调优记录

## 本次评估数据来源

- 评估文件：`data/evaluation/sample_evaluation_filled.csv`
- 汇总报告：`reports/evaluation_summary.md`
- 汇总数据：`data/generated/evaluation_summary.json`
- 样本范围：AI 编程工具聚焦 preset 下的 4 条 mock 信号

## 关键质量问题

- 平均相关性为 4.0，说明主题策略整体可用。
- 平均摘要准确性为 3.25，低于理想阈值，说明摘要存在泛化表达。
- 平均行动建议可执行性为 3.5，处在临界值，说明部分 follow-up 仍偏模板化。
- AI / 人工高优先级一致度为 0.5，说明 AI/mock 评分比人工更激进。
- 低分信号为 `sig_004`：Cursor 多文件 agent 编辑。

## 低分信号原因分析

`sig_004` 的人工备注是：“摘要和建议动作都过于模板化，需要更贴近 Cursor 多文件编辑。”

这说明问题不在于该条信息完全无关，而在于：

- mock 摘要把 Cursor 的具体能力泛化成“工作流级任务执行”。
- follow-up 没有围绕多文件编辑、diff 预览、回滚控制等具体产品点展开。
- AI/mock 高优先级判断没有充分考虑人工对证据具体性的要求。

## 调整项列表

1. AI prompt
   - 增加“不要扩写原文没有的信息”。
   - 要求区分事实、推断和建议。
   - 要求证据不足时降低 confidence。
   - 要求低证据或低相关内容不要给过高分。
   - 要求摘要优先回答发生了什么、影响谁、为什么值得关注。

2. mock AI 规则
   - 对低 `relevance_score`、低来源可信度或空 `matched_keywords` 的内容限制高优先级。
   - 对只命中泛化关键词但缺少明确用户/产品影响的内容降低 actionability 和 importance。
   - 为 Cursor 多文件编辑、PR 自动化、本地轻量模型增加更具体的摘要和 follow-up。

3. preset
   - `ai_coding_tools` 中减少单独泛化关键词 `agent` 的影响，改为加入 `AI agent`、`agent workflow`、`developer experience`、`workflow`、`multi-file`、`diff` 等更有上下文的关键词。
   - `product_ops` 继续保持产品/增长/用户反馈方向，并降低 Hacker News / Dev.to 等偏技术社区来源的权重。

4. evaluation summary 建议
   - 当摘要准确性偏低时，建议优化 prompt 的事实边界。
   - 当行动建议可执行性偏低时，建议收紧 suggested_follow_up。
   - 当 AI/人工高优先级一致度偏低时，建议复查评分阈值、preset 和来源权重。

5. 报告表达
   - 每条信号增加“证据状态”。
   - 对 fallback 或低置信度信号给出复核提示，避免被包装成确定结论。

## 调整前后预期变化

- Cursor 多文件编辑信号的摘要会更具体，不再只写成通用“工作流级 agent”。
- Cursor 的建议动作会聚焦多文件编辑、diff 预览和回滚控制。
- 未命中关键词、低相关或低可信来源的内容不容易进入 high priority。
- 评估汇总会更明确指出应该调 prompt、follow-up、评分阈值还是 preset。

## 暂不处理的问题

- 不做自动训练或自动改 prompt。
- 不引入数据库记录多轮人工标注。
- 不做复杂的人工标注 UI。
- 不把一次 sample evaluation 当成稳定统计结论。

## 后续需要真实数据验证的点

- 在真实 RSS + API AI 下，摘要准确性是否高于 mock 规则。
- API AI 是否仍会给低证据信号过高 confidence。
- `ai_coding_tools` preset 是否会漏掉没有显式关键词但实际重要的工具更新。
- 人工高优先级与 AI 高优先级一致度能否从 0.5 提升到 0.7 以上。
