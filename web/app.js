const state = {
  report: null,
  comparison: null,
  presetComparison: null,
  evaluationSummary: null,
  regressionCheck: null,
  regressionBatch: null,
  acceptanceBatch: null,
  sourceDiversity: null,
  filterDiagnostics: null,
};

const fallbackReport = {
  title: "SignalPilot 产品情报报告",
  monitoring_topic: "AI coding tools",
  generated_at: "请先运行 pipeline 生成 web/trend_report.json",
  run_summary: {
    requested_mode: "mock",
    actual_mode: "mock",
    input_item_count: 0,
    processed_signal_count: 0,
    high_priority_signal_count: 0,
    source_count: 0,
    fallback_used: false,
    warnings_count: 0,
    ai: {
      requested_ai_mode: "mock",
      actual_ai_mode: "mock",
      provider: "mock",
      model: "mock-signalpilot-v1",
      api_fallback_count: 0,
    },
    dedup: {
      raw_items_before_dedup: 0,
      raw_items_after_dedup: 0,
      duplicate_items_removed: 0,
      duplicate_url_removed: 0,
      duplicate_title_removed: 0,
    },
  },
  top_signals: [],
  high_priority_trends: [],
  competitor_or_industry_updates: [],
  user_impact_assessment: [],
  recommended_actions: [],
  warnings: [],
};

async function loadReport() {
  try {
    const response = await fetch("trend_report.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    state.report = await response.json();
  } catch (error) {
    state.report = {
      ...fallbackReport,
      warnings: [
        `无法读取 web/trend_report.json：${error.message}`,
        "请先运行 python -m src.signalpilot.main --mode mock --ai-mode mock，再用 python -m http.server 8000 --directory web 启动页面。",
      ],
    };
  }
  state.comparison = await loadComparison();
  state.presetComparison = await loadPresetComparison();
  state.evaluationSummary = await loadEvaluationSummary();
  state.regressionCheck = await loadRegressionCheck();
  state.regressionBatch = await loadRegressionBatch();
  state.acceptanceBatch = await loadAcceptanceBatch();
  state.sourceDiversity = await loadSourceDiversity();
  state.filterDiagnostics = await loadFilterDiagnostics();
  render();
}

async function loadComparison() {
  try {
    const response = await fetch("history_comparison.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    return await response.json();
  } catch (error) {
    return null;
  }
}

async function loadPresetComparison() {
  try {
    const response = await fetch("preset_comparison.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    return await response.json();
  } catch (error) {
    return null;
  }
}

async function loadEvaluationSummary() {
  try {
    const response = await fetch("evaluation_summary.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    return await response.json();
  } catch (error) {
    return null;
  }
}

async function loadRegressionCheck() {
  try {
    const response = await fetch("regression_check.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    return await response.json();
  } catch (error) {
    return null;
  }
}

async function loadRegressionBatch() {
  try {
    const response = await fetch("regression_batch.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    return await response.json();
  } catch (error) {
    return null;
  }
}

async function loadAcceptanceBatch() {
  try {
    const response = await fetch("acceptance_batch.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    return await response.json();
  } catch (error) {
    return null;
  }
}

async function loadSourceDiversity() {
  try {
    const response = await fetch("source_diversity_diagnosis.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    return await response.json();
  } catch (error) {
    return null;
  }
}

async function loadFilterDiagnostics() {
  try {
    const response = await fetch("filter_diagnostics.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    return await response.json();
  } catch (error) {
    return null;
  }
}

function render() {
  const report = state.report;
  const summary = report.run_summary || fallbackReport.run_summary;

  setText("topic", report.monitoring_topic || "AI coding tools");
  setText("runId", report.archive_info ? `运行 ID ${report.archive_info.run_id}` : "尚未归档");
  setText("generatedAt", `生成时间 ${formatDate(report.generated_at)}`);
  setText("actualMode", summary.actual_mode || "-");
  setText("requestedMode", `请求 ${summary.requested_mode || "-"}`);
  setText("inputCount", summary.input_item_count ?? "-");
  setText("signalCount", summary.processed_signal_count ?? "-");
  setText("highPriorityCount", summary.high_priority_signal_count ?? "-");
  setText("fallbackUsed", summary.fallback_used ? "是" : "否");
  setText("warningCount", `warnings ${summary.warnings_count ?? 0}`);

  renderWarnings(report.warnings || []);
  renderArchiveInfo(report.archive_info);
  renderPresetInfo(summary);
  renderFiltering(summary);
  renderSourceGovernance(summary);
  renderApiScope(summary);
  renderTimeWindow(summary);
  renderSignals(report.top_signals || []);
  renderCommunitySupplement(report.community_supplement || report.metadata?.community_supplement || [], summary);
  renderTrends(report.high_priority_trends || []);
  renderUpdates(report.competitor_or_industry_updates || []);
  renderList("impacts", report.user_impact_assessment || []);
  renderActions(report.recommended_actions || []);
  renderCredibility(report, summary);
  renderHistoryComparison(state.comparison);
  renderPresetComparison(state.presetComparison);
  renderEvaluationSummary(state.evaluationSummary);
  renderSourceDiversity(state.sourceDiversity);
  renderFilterDiagnostics(state.filterDiagnostics);
  renderAcceptanceBatch(state.acceptanceBatch);
  renderRegressionCheck(state.regressionCheck, state.regressionBatch);
}

function renderArchiveInfo(archiveInfo) {
  const panel = document.getElementById("archivePanel");
  if (!archiveInfo) {
    panel.classList.add("hidden");
    panel.innerHTML = "";
    return;
  }
  panel.classList.remove("hidden");
  panel.innerHTML = `
    本报告已归档 · ${escapeHtml(archiveInfo.run_id)}
    <span>JSON: ${escapeHtml(archiveInfo.json_archive_path)}</span>
    <span>Markdown: ${escapeHtml(archiveInfo.markdown_archive_path)}</span>
  `;
}

function renderWarnings(warnings) {
  const panel = document.getElementById("warningPanel");
  if (!warnings.length) {
    panel.classList.add("hidden");
    panel.innerHTML = "";
    return;
  }
  panel.classList.remove("hidden");
  panel.innerHTML = `
    <strong>本次运行存在 warning / fallback / 质量校验提示</strong>
    ${warnings.map((warning) => `<div>${escapeHtml(warning)}</div>`).join("")}
  `;
}

function renderSignals(signals) {
  const container = document.getElementById("topSignals");
  container.innerHTML = signals
    .map((signal) => {
      const sourceCredibility = formatCredibility(signal.source_credibility, signal.source_trust_level);
      return `
        <article class="signal-card">
          <div class="signal-topline">
            <div class="tag-row">
              <span class="tag ${signal.priority === "high" ? "high" : "medium"}">${escapeHtml(signal.priority || "medium")}</span>
              <span class="tag">${escapeHtml(signal.category || "signal")}</span>
              <span class="tag confidence">模型置信度 ${escapeHtml(signal.confidence || "medium")}</span>
              <span class="tag">来源可信度 ${escapeHtml(sourceCredibility)}</span>
              <span class="tag">相关性 ${escapeHtml(signal.relevance_score ?? "1")}</span>
            </div>
            <span class="score">${signal.total_score ?? "-"} 分</span>
          </div>
          <h3 class="signal-title">${escapeHtml(signal.original_title || signal.title || "未命名信号")}</h3>
          <p>${escapeHtml(signal.zh_summary || signal.summary || signal.reason || "这是一条值得继续观察的产品情报信号。")}</p>
          <div class="keyword-row">${renderKeywordTags(signal.matched_keywords || [])}</div>
          <div class="detail-grid">
            <div class="detail-box">
              <b>来源</b>
              <span>${escapeHtml(signal.source_name || "Unknown")} · ${escapeHtml(sourceCredibility)}</span>
            </div>
            <div class="detail-box">
              <b>原文链接</b>
              <span>${signal.url ? `<a href="${escapeHtml(signal.url)}" target="_blank" rel="noreferrer">打开原文</a>` : "暂无链接"}</span>
            </div>
            <div class="detail-box">
              <b>产品影响判断</b>
              <span>${escapeHtml(signal.impact || "影响待进一步评估。")}</span>
            </div>
            <div class="detail-box">
              <b>建议跟进行动</b>
              <span>${escapeHtml(signal.suggested_follow_up || "加入下一次产品情报复盘。")}</span>
            </div>
          </div>
        </article>
      `;
    })
    .join("");
}

function renderCommunitySupplement(signals, summary) {
  const container = document.getElementById("communitySupplement");
  if (!container) return;
  const presetId = summary.preset_id || "default";
  if (presetId !== "community_exploration") {
    container.innerHTML = `
      <article class="history-card">
        <strong>当前 preset 不启用社区补充区</strong>
        <p>社区弱信号补充区只在 <code>community_exploration</code> 报告中展示，不参与正式 top signals 排序。</p>
      </article>
    `;
    return;
  }
  if (!signals.length) {
    container.innerHTML = `
      <article class="history-card">
        <strong>本次没有足够可靠的社区补充信号</strong>
        <p>HN / Dev.to 信号会保留为探索对象，但不会强行进入正式日报或 top signals。</p>
      </article>
    `;
    return;
  }
  container.innerHTML = `
    <article class="history-card">
      <strong>探索区，不参与正式 top signals 排序</strong>
      <p>这些信号来自 HN / Dev.to，用于早期观察和补充视角；建议打开原文核验后再行动。</p>
    </article>
    ${signals
      .map((signal) => {
        const sourceCredibility = formatCredibility(signal.source_credibility, signal.source_trust_level);
        return `
          <article class="signal-card">
            <div class="signal-topline">
              <div class="tag-row">
                <span class="tag">${escapeHtml(signal.source_type || "community")}</span>
                <span class="tag confidence">confidence ${escapeHtml(signal.confidence || "medium")}</span>
                <span class="tag">credibility ${escapeHtml(sourceCredibility)}</span>
                <span class="tag">relevance ${escapeHtml(signal.relevance_score ?? "-")}</span>
              </div>
              <span class="score">${escapeHtml(signal.total_score ?? "-")} 分</span>
            </div>
            <h3 class="signal-title">${escapeHtml(signal.original_title || "Untitled community signal")}</h3>
            <p>${escapeHtml(signal.zh_summary || "社区弱信号，需打开原文核验。")}</p>
            <div class="keyword-row">${renderKeywordTags(signal.matched_keywords || [])}</div>
            <div class="detail-grid">
              <div class="detail-box">
                <b>为什么作为补充信号</b>
                <span>${escapeHtml(signal.reason_in_supplement || "-")}</span>
              </div>
              <div class="detail-box">
                <b>为什么未进入 top signals</b>
                <span>${escapeHtml(signal.not_top_reason || "-")}</span>
              </div>
              <div class="detail-box">
                <b>建议跟进行动</b>
                <span>${escapeHtml(signal.suggested_follow_up || "-")}</span>
              </div>
              <div class="detail-box">
                <b>原文</b>
                <span>${signal.url ? `<a href="${escapeHtml(signal.url)}" target="_blank" rel="noreferrer">打开原文</a>` : "暂无链接"}</span>
              </div>
            </div>
          </article>
        `;
      })
      .join("")}
  `;
}

function renderFiltering(summary) {
  const filtering = summary.filtering || {};
  const container = document.getElementById("filteringSummary");
  const stats = [
    ["筛选前", filtering.items_before_filter ?? "-"],
    ["筛选后", filtering.items_after_filter ?? "-"],
    ["过滤", filtering.filtered_out ?? 0],
    ["上限截断", filtering.truncated_by_max_items ?? 0],
  ];
  const reasons = [
    ["来源类型", filtering.filtered_by_source_type ?? 0],
    ["类别", filtering.filtered_by_category ?? 0],
    ["可信度", filtering.filtered_by_credibility ?? 0],
    ["排除关键词", filtering.filtered_by_exclude_keywords ?? 0],
    ["未命中关键词", filtering.filtered_by_missing_include_keywords ?? 0],
  ];
  container.innerHTML = `
    <div class="filter-stat-row">
      ${stats.map((item) => `<div class="filter-stat"><span>${escapeHtml(item[0])}</span><strong>${escapeHtml(item[1])}</strong></div>`).join("")}
    </div>
    <div class="filter-detail">
      <div>
        <b>关注关键词</b>
        <div class="keyword-row">${renderKeywordTags(filtering.include_keywords || [])}</div>
      </div>
      <div>
        <b>排除关键词</b>
        <div class="keyword-row exclude">${renderKeywordTags(filtering.exclude_keywords || [])}</div>
      </div>
      <div>
        <b>策略</b>
        <p>强制关键词命中：${filtering.require_keyword_match ? "是" : "否"}；AI 前保留上限：${filtering.max_items_before_ai ?? "-"}</p>
      </div>
      <div>
        <b>过滤原因</b>
        <p>${reasons.map((item) => `${item[0]} ${item[1]}`).join(" · ")}</p>
      </div>
    </div>
  `;
}

function renderSourceGovernance(summary) {
  const governance = summary.source_governance || {};
  const effectiveness = governance.source_effectiveness || {};
  const container = document.getElementById("sourceGovernance");
  const rows = Object.entries(effectiveness).map(([sourceType, stats]) => {
    const rate = Math.round(Number(stats.retention_rate || 0) * 100);
    return `
      <article class="source-card">
        <b>${escapeHtml(sourceLabel(sourceType))}</b>
        <span>抓取 ${escapeHtml(stats.fetched ?? 0)} 条</span>
        <span>保留 ${escapeHtml(stats.kept ?? 0)} 条</span>
        <span>过滤 ${escapeHtml(stats.filtered ?? 0)} 条</span>
        <strong>${rate}%</strong>
      </article>
    `;
  });
  const failed = governance.failed_sources || summary.failed_sources || [];
  container.innerHTML = `
    <div class="source-list">${rows.join("") || "<p>暂无来源贡献统计。</p>"}</div>
    <p class="source-note">失败来源：${failed.length ? failed.map(sourceLabel).join("，") : "无"}</p>
  `;
}

function renderApiScope(summary) {
  const container = document.getElementById("apiScope");
  if (!container) return;
  const ai = summary.ai || {};
  const validationMode = ai.api_validation_mode || summary.api_validation_mode || "full";
  const isDebugPartial = validationMode === "debug_partial";
  const requested = Number(ai.api_items_requested || 0);
  const success = Number(ai.api_call_success_count ?? ai.api_items_analyzed ?? 0);
  const successRate = requested ? (success / requested).toFixed(3) : "0";
  container.innerHTML = `
    <div class="filter-stat-row">
      <div class="filter-stat"><span>API scope</span><strong>${escapeHtml(validationMode)}</strong></div>
      <div class="filter-stat"><span>max_api_items</span><strong>${escapeHtml(ai.max_api_items ?? summary.max_api_items ?? "-")}</strong></div>
      <div class="filter-stat"><span>API success</span><strong>${escapeHtml(success)}</strong></div>
      <div class="filter-stat"><span>API fallback</span><strong>${escapeHtml(ai.api_fallback_count ?? 0)}</strong></div>
      <div class="filter-stat"><span>API skipped</span><strong>${escapeHtml(ai.api_items_skipped ?? 0)}</strong></div>
      <div class="filter-stat"><span>Success rate</span><strong>${escapeHtml(successRate)}</strong></div>
      <div class="filter-stat"><span>Avg latency</span><strong>${escapeHtml(ai.api_avg_elapsed_ms ?? summary.api_avg_elapsed_ms ?? 0)}ms</strong></div>
      <div class="filter-stat"><span>Timeout/retry</span><strong>${escapeHtml(ai.api_timeout_count ?? 0)} / ${escapeHtml(ai.api_retry_count ?? 0)}</strong></div>
    </div>
    <p class="source-note">
      ${isDebugPartial ? "Debug partial run: useful for API probing and cost control, not formal acceptance." : "Full run view: no --max-api-items debug limit is active."}
      Concurrency / throttle / timeout: ${escapeHtml(ai.analysis_concurrency ?? "-")} /
      ${escapeHtml(ai.throttle_sec ?? "-")}s /
      ${escapeHtml(ai.request_timeout_seconds ?? "-")}s.
      Provider / model / endpoint: ${escapeHtml(ai.provider || summary.ai_provider || "mock")} /
      ${escapeHtml(ai.model || summary.ai_model || "-")} /
      ${escapeHtml(ai.endpoint_url || summary.ai_endpoint_url || "-")}
    </p>
  `;
}

function renderTimeWindow(summary) {
  const container = document.getElementById("timeWindow");
  if (!container) return;
  container.innerHTML = `
    <div class="filter-stat-row">
      <div class="filter-stat"><span>窗口小时</span><strong>${escapeHtml(summary.time_window_hours ?? 24)}</strong></div>
      <div class="filter-stat"><span>是否应用</span><strong>${summary.time_window_applied ? "是" : "否"}</strong></div>
      <div class="filter-stat"><span>过滤前</span><strong>${escapeHtml(summary.items_before_time_window ?? 0)}</strong></div>
      <div class="filter-stat"><span>过滤后</span><strong>${escapeHtml(summary.items_after_time_window ?? 0)}</strong></div>
    </div>
    <div class="filter-detail">
      <div>
        <b>UTC window start</b>
        <p>${escapeHtml(summary.time_window_start || "-")}</p>
      </div>
      <div>
        <b>published_at 缺失或异常</b>
        <p>保守保留 ${escapeHtml(summary.items_kept_without_valid_published_at ?? summary.missing_or_invalid_published_at_count ?? 0)} 条；mock 模式不应用日报时间窗口。</p>
      </div>
    </div>
  `;
}

function renderPresetInfo(summary) {
  const container = document.getElementById("presetInfo");
  container.innerHTML = `
    <article class="preset-card active">
      <span class="tag keyword">${escapeHtml(summary.preset_id || "default")}</span>
      <h3>${escapeHtml(summary.preset_name || "默认筛选策略")}</h3>
      <p>${escapeHtml(summary.preset_description || "使用默认 filtering 配置。")}</p>
      <b>推荐场景</b>
      <p>${escapeHtml(summary.recommended_use_case || "适合日常轻量监测和本地验证。")}</p>
    </article>
  `;
}

function renderTrends(trends) {
  const container = document.getElementById("trends");
  container.innerHTML = trends
    .map(
      (trend) => `
        <article class="trend-card">
          <h3>${escapeHtml(trend.trend || "趋势")}</h3>
          <p>${escapeHtml(trend.product_meaning || "产品含义待进一步评估。")}</p>
          <div class="tag-row">
            <span class="tag ${trend.priority === "high" ? "high" : "medium"}">${escapeHtml(trend.priority || "medium")}</span>
            <span class="tag">证据 ${(trend.evidence_signal_ids || []).join(", ")}</span>
          </div>
        </article>
      `,
    )
    .join("");
}

function renderUpdates(updates) {
  const list = document.getElementById("updates");
  list.innerHTML = updates
    .map((item) => `<li><b>${escapeHtml(item.name || "Source")}:</b> ${escapeHtml(item.update || "")}</li>`)
    .join("");
}

function renderList(id, items) {
  const list = document.getElementById(id);
  list.innerHTML = items.map((item) => `<li>${escapeHtml(item)}</li>`).join("");
}

function renderActions(actions) {
  const list = document.getElementById("actions");
  list.innerHTML = actions.map((item) => `<li>${escapeHtml(item)}</li>`).join("");
}

function renderCredibility(report, summary) {
  const dedup = summary.dedup || {};
  const notes = [
    ["数据模式", summary.actual_mode || "mock"],
    ["AI 状态", aiModeLabel(summary.ai || {})],
    ["AI endpoint", summary.ai_endpoint_url || summary.ai?.endpoint_url || "-"],
    ["信息来源", sourceOverview(summary)],
    ["去重统计", `${dedup.raw_items_before_dedup ?? 0} -> ${dedup.raw_items_after_dedup ?? 0}，移除 ${dedup.duplicate_items_removed ?? 0} 条`],
    ["来源可信度", "表示来源可靠程度；AI 分数表示内容重要性，二者需要结合判断"],
  ];

  document.getElementById("credibilityNotes").innerHTML = notes
    .map((note) => `<div class="note"><b>${escapeHtml(note[0])}</b>${escapeHtml(note[1])}</div>`)
    .join("");
}

function sourceOverview(summary) {
  const counts = summary.source_counts || {};
  const countText = Object.keys(counts).length
    ? Object.entries(counts).map(([key, value]) => `${key}: ${value}`).join("，")
    : "-";
  const failed = (summary.failed_sources || []).length ? `；失败：${summary.failed_sources.join(", ")}` : "";
  return `${countText}${failed}`;
}

function renderKeywordTags(keywords) {
  if (!keywords.length) {
    return '<span class="tag muted">未命中关注关键词</span>';
  }
  return keywords.map((keyword) => `<span class="tag keyword">${escapeHtml(keyword)}</span>`).join("");
}

function sourceLabel(value) {
  const labels = {
    rss: "RSS",
    hacker_news: "Hacker News",
    devto: "Dev.to",
    web: "Web",
  };
  return labels[String(value)] || String(value);
}

function formatObjectCounts(value) {
  const entries = Object.entries(value || {});
  if (!entries.length) return "-";
  return entries.map(([key, count]) => `${key}: ${count}`).join("; ");
}

function renderHistoryComparison(comparison) {
  const container = document.getElementById("historyComparison");
  if (!comparison) {
    container.innerHTML = `
      <div class="history-card">
        <strong>暂无历史对比</strong>
        <p>运行 <code>python -m src.signalpilot.main --compare-history --history-limit 5</code> 生成历史对比数据。</p>
      </div>
    `;
    return;
  }

  const changes = comparison.changes || {};
  const categories = comparison.frequent_categories || [];
  const keywords = comparison.repeated_keywords || [];
  const newSignals = comparison.new_high_priority_signals || [];

  container.innerHTML = `
    <article class="history-card">
      <span class="tag ${changes.high_priority_direction === "rising" ? "high" : "medium"}">${escapeHtml(changes.high_priority_direction || "stable")}</span>
      <strong>${changes.high_priority_signals >= 0 ? "+" : ""}${changes.high_priority_signals || 0}</strong>
      <p>最近 ${comparison.comparison_range?.runs_compared || 0} 次运行的高优先级信号变化。</p>
      <p>Fallback 次数：${changes.fallback_count || 0}</p>
    </article>
    <article class="history-card">
      <b>高频类别</b>
      <ul>${categories.slice(0, 5).map((item) => `<li>${escapeHtml(item.category)} · ${item.count}</li>`).join("") || "<li>暂无类别历史</li>"}</ul>
      <b>重复关键词</b>
      <ul>${keywords.slice(0, 5).map((item) => `<li>${escapeHtml(item.keyword)} · ${item.count}</li>`).join("") || "<li>暂无关键词历史</li>"}</ul>
    </article>
    <article class="history-card">
      <b>新增高优先级信号</b>
      <ul>${newSignals.slice(0, 5).map((title) => `<li>${escapeHtml(title)}</li>`).join("") || "<li>暂无新增高优先级信号</li>"}</ul>
    </article>
  `;
}

function renderPresetComparison(comparison) {
  const container = document.getElementById("presetComparison");
  if (!comparison) {
    container.innerHTML = `
      <div class="history-card">
        <strong>暂无预设对比</strong>
        <p>运行 <code>python -m src.signalpilot.main --compare-presets</code> 生成预设对比数据。</p>
      </div>
    `;
    return;
  }

  container.innerHTML = `
    <p class="source-note">${escapeHtml(comparison.summary || "")}</p>
    <div class="preset-comparison-grid">
      ${(comparison.results || [])
        .map((result) => {
          const filtering = result.filtering || {};
          return `
            <article class="preset-card">
              <span class="tag">${escapeHtml(result.preset_id || "-")}</span>
              <h3>${escapeHtml(result.preset_name || "策略")}</h3>
              <p>${escapeHtml(result.recommended_use_case || "")}</p>
              <div class="mini-metrics">
                <span>筛选前 ${escapeHtml(filtering.items_before_filter ?? "-")}</span>
                <span>筛选后 ${escapeHtml(filtering.items_after_filter ?? "-")}</span>
                <span>过滤 ${escapeHtml(filtering.filtered_out ?? 0)}</span>
                <span>高优先级 ${escapeHtml(result.high_priority_signal_count ?? 0)}</span>
              </div>
              <b>Top signal</b>
              <p>${escapeHtml((result.top_signal_titles || [])[0] || "暂无")}</p>
            </article>
          `;
        })
        .join("")}
    </div>
  `;
}

function renderEvaluationSummary(summary) {
  const container = document.getElementById("evaluationSummary");
  if (!summary) {
    container.innerHTML = `
      <article class="history-card">
        <strong>No quality evaluation summary yet</strong>
        <p>Fill <code>data/evaluation/latest_evaluation_template.csv</code>, then run <code>python -m src.signalpilot.main --summarize-evaluation</code>.</p>
      </article>
    `;
    return;
  }

  const lowSignals = summary.low_score_signals || [];
  const sourceTypeSummary = summary.source_type_summary || {};
  const sourceRows = Object.entries(sourceTypeSummary)
    .map(
      ([sourceType, stats]) => `
        <tr>
          <td>${escapeHtml(sourceLabel(sourceType))}</td>
          <td>${escapeHtml(stats.evaluated_signal_count ?? 0)}</td>
          <td>${escapeHtml(stats.average_relevance ?? "-")}</td>
          <td>${escapeHtml(stats.average_summary_accuracy ?? "-")}</td>
          <td>${escapeHtml(stats.average_actionability ?? "-")}</td>
          <td>${escapeHtml(stats.human_high_priority_count ?? 0)} / ${escapeHtml(stats.ai_high_priority_count ?? 0)}</td>
        </tr>
      `,
    )
    .join("");
  container.innerHTML = `
    <div class="evaluation-grid">
      <article class="metric-card">
        <span>Evaluated signals</span>
        <strong>${escapeHtml(summary.evaluated_signal_count ?? 0)}</strong>
        <small>Total ${escapeHtml(summary.total_signals ?? 0)}</small>
      </article>
      <article class="metric-card">
        <span>Avg relevance</span>
        <strong>${escapeHtml(summary.average_relevance ?? "-")}</strong>
        <small>1-5 scale</small>
      </article>
      <article class="metric-card">
        <span>Summary accuracy</span>
        <strong>${escapeHtml(summary.average_summary_accuracy ?? "-")}</strong>
        <small>1-5 scale</small>
      </article>
      <article class="metric-card">
        <span>Actionability</span>
        <strong>${escapeHtml(summary.average_actionability ?? "-")}</strong>
        <small>1-5 scale</small>
      </article>
    </div>
    <div class="evaluation-detail">
      <article class="history-card">
        <b>Priority agreement</b>
        <p>AI high ${escapeHtml(summary.ai_high_priority_count ?? 0)}; human high ${escapeHtml(summary.human_high_priority_count ?? 0)}; agreement ${escapeHtml(summary.ai_human_high_priority_agreement ?? "-")}.</p>
      </article>
      <article class="history-card">
        <b>Low-score signals</b>
        <ul>${lowSignals.slice(0, 5).map((signal) => `<li>${escapeHtml(signal.signal_id)} - ${escapeHtml(signal.title)}</li>`).join("") || "<li>No low-score signals in this sample.</li>"}</ul>
      </article>
      <article class="history-card">
        <b>Source-type quality</b>
        <table class="comparison-table">
          <thead>
            <tr><th>Source</th><th>Samples</th><th>Relevance</th><th>Accuracy</th><th>Actionability</th><th>Human/AI high</th></tr>
          </thead>
          <tbody>${sourceRows || `<tr><td colspan="6">No source-stratified summary yet.</td></tr>`}</tbody>
        </table>
      </article>
      <article class="history-card">
        <b>Quality recommendations</b>
        <ul>${(summary.recommendations || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>
      </article>
    </div>
  `;
}

function renderSourceDiversity(diagnosis) {
  const container = document.getElementById("sourceDiversity");
  if (!container) return;
  if (!diagnosis) {
    container.innerHTML = `
      <article class="history-card">
        <strong>No source diversity diagnosis yet</strong>
        <p>Run the pipeline to generate <code>web/source_diversity_diagnosis.json</code>.</p>
      </article>
    `;
    return;
  }
  const warnings = diagnosis.warnings || [];
  const actions = diagnosis.suggested_actions || [];
  container.innerHTML = `
    <div class="evaluation-grid">
      <article class="metric-card">
        <span>Top concentration</span>
        <strong>${escapeHtml(diagnosis.top_source_concentration ?? 0)}</strong>
        <small>Dominant source share</small>
      </article>
      <article class="metric-card">
        <span>Dominant source</span>
        <strong>${escapeHtml(diagnosis.dominant_source_name || "-")}</strong>
        <small>${escapeHtml(diagnosis.dominant_source_type || "-")}</small>
      </article>
      <article class="metric-card">
        <span>Missing in top</span>
        <strong>${escapeHtml((diagnosis.missing_source_types_in_top_signals || []).length)}</strong>
        <small>${escapeHtml((diagnosis.missing_source_types_in_top_signals || []).join(", ") || "None")}</small>
      </article>
      <article class="metric-card">
        <span>Top signals</span>
        <strong>${escapeHtml(diagnosis.top_signal_count ?? 0)}</strong>
        <small>Diagnostic only</small>
      </article>
    </div>
    <article class="history-card">
      <b>Source diversity diagnosis</b>
      <p>${escapeHtml(diagnosis.diversity_warning || "No obvious concentration warning.")}</p>
      <p>Top source types: ${escapeHtml(formatObjectCounts(diagnosis.top_source_type_distribution || {}))}</p>
      <p>Top source names: ${escapeHtml(formatObjectCounts(diagnosis.top_source_name_distribution || {}))}</p>
      <ul>${warnings.map((item) => `<li>${escapeHtml(item)}</li>`).join("") || "<li>No warning.</li>"}</ul>
      <b>Suggested actions</b>
      <ul>${actions.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>
    </article>
  `;
}

function renderFilterDiagnostics(diagnosis) {
  const container = document.getElementById("filterDiagnostics");
  if (!container) return;
  if (!diagnosis) {
    container.innerHTML = `
      <article class="history-card">
        <strong>No filtering diagnostics yet</strong>
        <p>Run <code>python -m src.signalpilot.main --diagnose-filtering --mode live --preset ai_coding_tools</code>.</p>
      </article>
    `;
    return;
  }
  const sourceStats = diagnosis.source_type_diagnostics || {};
  const devto = sourceStats.devto || {};
  const hn = sourceStats.hacker_news || {};
  const actions = diagnosis.suggested_actions || [];
  const isCommunity = diagnosis.preset_id === "community_exploration";
  container.innerHTML = `
    <div class="evaluation-grid">
      <article class="metric-card">
        <span>Diagnosis mode</span>
        <strong>${escapeHtml(diagnosis.actual_mode || "-")}</strong>
        <small>${diagnosis.formal_diagnosis_success ? "real source diagnosis" : "not formal"}</small>
      </article>
      <article class="metric-card">
        <span>Dev.to kept</span>
        <strong>${escapeHtml(devto.kept_count ?? 0)} / ${escapeHtml(devto.raw_count ?? 0)}</strong>
        <small>${escapeHtml(devto.main_filter_reason || "no main reason")}</small>
      </article>
      <article class="metric-card">
        <span>HN content hit</span>
        <strong>${escapeHtml(hn.content_keyword_hit_rate ?? 0)}</strong>
        <small>config/tag only ${escapeHtml(hn.config_tag_only_keyword_hit_rate ?? 0)}</small>
      </article>
      <article class="metric-card">
        <span>HN relevance</span>
        <strong>${escapeHtml(hn.average_relevance_score ?? 0)}</strong>
        <small>kept ${escapeHtml(hn.kept_count ?? 0)} / ${escapeHtml(hn.raw_count ?? 0)}</small>
      </article>
    </div>
    <article class="history-card">
      <b>Filtering diagnostics</b>
      <p>Preset: ${escapeHtml(diagnosis.preset_id || "default")}; generated from fallback: ${diagnosis.generated_from_fallback ? "Yes" : "No"}.</p>
      <p>${isCommunity ? "Current diagnostic strategy: community exploration. Treat HN/Dev.to retention as a supplemental weak-signal view, not a replacement for the formal ai_coding_tools daily report." : "Current diagnostic strategy: formal or general filtering review."}</p>
      <p>Dev.to finding: ${escapeHtml(((diagnosis.devto_diagnosis || {}).findings || [])[0] || "-")}</p>
      <p>HN finding: ${escapeHtml(((diagnosis.hacker_news_diagnosis || {}).findings || [])[0] || "-")}</p>
      <b>Suggested actions</b>
      <ul>${actions.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>
    </article>
  `;
}

function renderAcceptanceBatch(batch) {
  const container = document.getElementById("acceptanceBatch");
  if (!container) return;
  if (!batch) {
    container.innerHTML = `
      <article class="history-card">
        <strong>No formal acceptance batch yet</strong>
        <p>Run <code>python -m src.signalpilot.main --acceptance-runs 3 --mode live --ai-mode api --preset ai_coding_tools</code>.</p>
      </article>
    `;
    return;
  }
  const runs = batch.runs || [];
  container.innerHTML = `
    <div class="evaluation-grid">
      <article class="metric-card ${batch.acceptance_batch_success ? "priority" : ""}">
        <span>Acceptance runs</span>
        <strong>${escapeHtml(batch.success_count ?? 0)} / ${escapeHtml(batch.total_runs ?? 0)}</strong>
        <small>${batch.acceptance_batch_success ? "All passed" : "Some failed"}</small>
      </article>
      <article class="metric-card">
        <span>Stable concentration</span>
        <strong>${batch.stable_source_concentration ? "Yes" : "No"}</strong>
        <small>${escapeHtml(batch.concentration_run_count ?? 0)} concentrated runs</small>
      </article>
      <article class="metric-card">
        <span>HN in top</span>
        <strong>${batch.hn_entered_top_any_run ? "Yes" : "No"}</strong>
        <small>Processed/no-top runs ${escapeHtml(batch.hn_processed_no_top_run_count ?? 0)}</small>
      </article>
      <article class="metric-card">
        <span>Dev.to processed</span>
        <strong>${batch.devto_had_processed_any_run ? "Yes" : "No"}</strong>
        <small>Zero-processed runs ${escapeHtml(batch.devto_zero_processed_run_count ?? 0)}</small>
      </article>
    </div>
    <article class="history-card">
      <b>Formal acceptance batch</b>
      <p>${escapeHtml(batch.recommendation || "")}</p>
      <p>Adjust source_weighting now: ${batch.should_adjust_source_weighting ? "Yes" : "No"}</p>
      <ul>${(batch.warnings || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>
      <table class="comparison-table">
        <thead>
          <tr><th>Run</th><th>Passed</th><th>Dominant</th><th>Concentration</th><th>HN</th><th>Dev.to</th><th>API</th></tr>
        </thead>
        <tbody>
          ${runs
            .map(
              (run) => `
                <tr>
                  <td>${escapeHtml(run.run_id || "-")}</td>
                  <td>${run.acceptance_success ? "Yes" : "No"}</td>
                  <td>${escapeHtml(run.dominant_source_name || "-")}</td>
                  <td>${escapeHtml(run.top_source_concentration ?? 0)}</td>
                  <td>${escapeHtml(run.hn_processed_count ?? 0)} / ${escapeHtml(run.hn_top_count ?? 0)}</td>
                  <td>${escapeHtml(run.devto_processed_count ?? 0)} / ${escapeHtml(run.devto_top_count ?? 0)}</td>
                  <td>${escapeHtml(run.api_success_rate ?? 0)}</td>
                </tr>
              `,
            )
            .join("")}
        </tbody>
      </table>
    </article>
  `;
}

function renderRegressionCheck(check, batch) {
  const container = document.getElementById("regressionCheck");
  if (!container) return;
  if (!check) {
    container.innerHTML = `
      <article class="history-card">
        <strong>No regression check yet</strong>
        <p>Run <code>python -m src.signalpilot.main --regression-check --mode live --ai-mode mock --preset ai_coding_tools</code>.</p>
      </article>
    `;
    return;
  }

  const judgements = check.quality_judgements || [];
  const failures = check.acceptance_failures || [];
  container.innerHTML = `
    <div class="evaluation-grid">
      <article class="metric-card">
        <span>Run type</span>
        <strong>${escapeHtml(check.run_type || "-")}</strong>
        <small>${escapeHtml(check.actual_mode || "-")} / ${escapeHtml(check.actual_ai_mode || "-")}</small>
      </article>
      <article class="metric-card ${check.acceptance_success ? "priority" : ""}">
        <span>Acceptance</span>
        <strong>${check.acceptance_success ? "Passed" : "Not passed"}</strong>
        <small>${escapeHtml(failures[0] || "No blocking item")}</small>
      </article>
      <article class="metric-card">
        <span>Fallback</span>
        <strong>${check.fallback_used ? "Yes" : "No"}</strong>
        <small>API fallback ${escapeHtml(check.api_fallback_mock_count ?? 0)}</small>
      </article>
      <article class="metric-card priority">
        <span>High-priority ratio</span>
        <strong>${escapeHtml(check.high_priority_ratio ?? 0)}</strong>
        <small>Signals ${escapeHtml(check.processed_signals ?? 0)}</small>
      </article>
      <article class="metric-card">
        <span>API latency</span>
        <strong>${escapeHtml(check.api_avg_elapsed_ms ?? 0)}ms</strong>
        <small>Total ${escapeHtml(check.api_total_elapsed_seconds ?? 0)}s</small>
      </article>
      <article class="metric-card">
        <span>Timeout/retry</span>
        <strong>${escapeHtml(check.api_timeout_count ?? 0)} / ${escapeHtml(check.api_retry_count ?? 0)}</strong>
        <small>Success rate ${escapeHtml(check.api_success_rate ?? 0)}</small>
      </article>
    </div>
    <article class="history-card">
      <b>Fallback status</b>
      <p>Data fallback: ${check.data_fallback_used ? "Yes" : "No"}; AI fallback: ${check.ai_fallback_used ? "Yes" : "No"}; debug partial run: ${check.debug_partial_run ? "Yes" : "No"}; analysis mode: ${escapeHtml(check.signal_analysis_mode || "-")}.</p>
      <b>Regression judgement</b>
      <ul>${judgements.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>
    </article>
    ${renderRegressionBatch(batch)}
  `;
}

function renderRegressionBatch(batch) {
  if (!batch) {
    return `
      <article class="history-card">
        <b>Regression batch</b>
        <p>Run <code>python -m src.signalpilot.main --regression-check --mode live --ai-mode mock --preset ai_coding_tools --regression-runs 3</code> to generate a batch summary.</p>
      </article>
    `;
  }
  return `
    <article class="history-card">
      <b>Regression batch summary</b>
      <p>Runs ${escapeHtml(batch.runs_requested ?? 0)}; fallback ${escapeHtml(batch.fallback_count ?? 0)}; acceptance passed ${escapeHtml(batch.acceptance_success_count ?? 0)}; average high-priority ratio ${escapeHtml(batch.average_high_priority_ratio ?? 0)}.</p>
      <p>Average API elapsed ${escapeHtml(batch.average_api_elapsed_seconds ?? 0)}s; timeout ${escapeHtml(batch.total_api_timeout_count ?? 0)}; retry ${escapeHtml(batch.total_api_retry_count ?? 0)}.</p>
      <p>${escapeHtml(batch.conclusion || "")}</p>
    </article>
  `;
}

function aiModeLabel(aiSummary) {
  const actual = aiSummary.actual_ai_mode || "mock";
  const provider = aiSummary.provider || "mock";
  const model = aiSummary.model || "mock-signalpilot-v1";
  const fallbackCount = aiSummary.api_fallback_count || 0;
  if (actual === "mock") return `mock 规则（${model}）`;
  if (actual === "api") return `真实 AI API（${provider} / ${model}）`;
  return `API + mock fallback（${provider} / ${model}，fallback ${fallbackCount} 条）`;
}

function formatCredibility(value, trustLevel) {
  const number = Number(value);
  const percent = Number.isFinite(number) ? Math.round(number * 100) : 70;
  return `${trustLevel || "medium"} / ${percent}%`;
}

function setText(id, value) {
  document.getElementById(id).textContent = value;
}

function formatDate(value) {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

loadReport();
