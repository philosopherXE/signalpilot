# SignalPilot Final Checklist

## 运行检查

- [ ] `python -m pytest` 通过。
- [ ] `python -m src.signalpilot.main --mode mock --ai-mode mock` 可运行。
- [ ] `python -m src.signalpilot.main --mode rss --ai-mode mock` 可运行。
- [ ] 如需正式验收，`--regression-check --mode live --ai-mode api --preset ai_coding_tools` 结果为 `acceptance_success=true`。
- [ ] 不把 fallback run 当作正式成功。

## 文档检查

- [ ] README 能说明项目是什么、怎么运行、怎么验收。
- [ ] RUNBOOK 覆盖 mock、rss、live、API、dashboard、常见失败。
- [ ] PORTFOLIO_CASE 是产品案例，不是过度包装。
- [ ] CODEX_WORKFLOW 是项目方法论，不是过程堆叠。
- [ ] LIVE_ACCEPTANCE_CRITERIA 仍能解释正式验收标准。

## 展示检查

- [ ] `reports/generated_report.md` 能展示日报时间窗口。
- [ ] `web/index.html` 可通过本地 server 打开。
- [ ] dashboard 能区分正式日报和社区探索。
- [ ] community supplement 明确标注为探索区，不参与正式 top signals。
- [ ] regression / evaluation / source diversity 区域不会把 fallback 描述为成功。

## API Key 安全检查

- [ ] `.env` 不提交。
- [ ] README 和 docs 不包含真实 API Key。
- [ ] `data/config.example.json` 只包含 env var 名称，不包含密钥值。

## fallback 表达检查

- [ ] data fallback 有 warning。
- [ ] AI fallback 有 warning 和 evidence_status。
- [ ] debug partial run 明确不是正式验收。
- [ ] acceptance success 只用于真实成功链路。

## 数据窗口检查

- [ ] `filtering.time_window_hours` 默认为 24。
- [ ] mock 模式不应用时间窗口。
- [ ] rss/live 模式应用 UTC 时间窗口。
- [ ] 缺失或异常 `published_at` 会保守保留并计数。

## 社区探索边界检查

- [ ] `community_exploration` 不是默认正式日报策略。
- [ ] `community_supplement` 只在社区探索报告中展示。
- [ ] 社区补充区不改变 ranking 或 source_weighting。
- [ ] HN / Dev.to 进入补充区不等于进入正式 top signals。

## 临时文件检查

- [ ] 没有新增真实密钥文件。
- [ ] 没有删除历史报告或评估数据。
- [ ] 没有提交缓存目录如 `.pytest_cache`。
- [ ] 生成文件可保留，但需要能解释来源和用途。

## 冻结判断

- [ ] 功能边界清楚。
- [ ] 文档主线统一。
- [ ] 演示命令可复现。
- [ ] 当前版本可以截图、提交和展示。
