from __future__ import annotations

from src.signalpilot.config import load_json
from src.signalpilot.pipeline import run_mock_pipeline


def test_web_assets_exist(project_root):
    assert (project_root / "web" / "index.html").exists()
    assert (project_root / "web" / "styles.css").exists()
    assert (project_root / "web" / "app.js").exists()


def test_pipeline_syncs_web_trend_report(project_root):
    outputs = run_mock_pipeline(project_root)
    web_report_path = project_root / "web" / "trend_report.json"

    assert outputs["web_trend_report"] == web_report_path
    assert web_report_path.exists()

    report = load_json(web_report_path)
    assert report["run_summary"]["actual_mode"] == "mock"
    assert "archive_info" in report
    assert "top_signals" in report
    assert "high_priority_trends" in report
    assert "filtering" in report["run_summary"]
    assert "source_governance" in report["run_summary"]


def test_dashboard_supports_filtering_and_source_governance(project_root):
    html = (project_root / "web" / "index.html").read_text(encoding="utf-8")
    app_js = (project_root / "web" / "app.js").read_text(encoding="utf-8")

    assert "filteringSummary" in html
    assert "sourceGovernance" in html
    assert "apiScope" in html
    assert "timeWindow" in html
    assert "renderFiltering" in app_js
    assert "renderSourceGovernance" in app_js
    assert "renderApiScope" in app_js
    assert "renderTimeWindow" in app_js
    assert "matched_keywords" in app_js
    assert "presetInfo" in html
    assert "presetComparison" in html
    assert "loadPresetComparison" in app_js
    assert "renderPresetComparison" in app_js
    assert "evaluationSummary" in html
    assert "loadEvaluationSummary" in app_js
    assert "renderEvaluationSummary" in app_js
    assert "regressionCheck" in html
    assert "loadRegressionCheck" in app_js
    assert "renderRegressionCheck" in app_js
    assert "loadRegressionBatch" in app_js
    assert "renderRegressionBatch" in app_js
    assert "sourceDiversity" in html
    assert "loadSourceDiversity" in app_js
    assert "renderSourceDiversity" in app_js
    assert "acceptanceBatch" in html
    assert "loadAcceptanceBatch" in app_js
    assert "renderAcceptanceBatch" in app_js
    assert "filterDiagnostics" in html
    assert "loadFilterDiagnostics" in app_js
    assert "renderFilterDiagnostics" in app_js
    assert "communitySupplement" in html
    assert "renderCommunitySupplement" in app_js
    assert "community_supplement" in app_js
