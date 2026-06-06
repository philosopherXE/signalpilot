from __future__ import annotations

import subprocess
import sys

from src.signalpilot.config import load_json
from src.signalpilot.history import compare_history, generate_history_comparison, load_history_index
from src.signalpilot.pipeline import run_mock_pipeline


def test_can_read_history_index(project_root):
    run_mock_pipeline(project_root)
    history = load_history_index(project_root)

    assert history
    assert "run_id" in history[0]
    assert "processed_signals" in history[0]


def test_can_generate_history_comparison(project_root):
    run_mock_pipeline(project_root)
    run_mock_pipeline(project_root)

    comparison = compare_history(project_root, limit=5)

    assert comparison["comparison_range"]["runs_compared"] >= 1
    assert "high_priority_direction" in comparison["changes"]
    assert isinstance(comparison["frequent_categories"], list)
    assert isinstance(comparison["repeated_keywords"], list)
    assert isinstance(comparison["new_high_priority_signals"], list)


def test_empty_history_or_short_history_does_not_crash(tmp_path):
    comparison = compare_history(tmp_path, limit=5)

    assert comparison["comparison_range"]["runs_compared"] == 0
    assert comparison["changes"]["high_priority_direction"] == "insufficient_history"
    assert comparison["recommended_actions"]


def test_generate_history_comparison_outputs_reports(project_root):
    run_mock_pipeline(project_root)
    outputs = generate_history_comparison(project_root, limit=5)

    assert outputs["markdown_report"].exists()
    assert outputs["web_comparison"].exists()
    markdown = outputs["markdown_report"].read_text(encoding="utf-8")
    web_data = load_json(outputs["web_comparison"])
    assert "SignalPilot History Comparison" in markdown
    assert "comparison_range" in web_data


def test_compare_history_command_does_not_error(project_root):
    run_mock_pipeline(project_root)
    result = subprocess.run(
        [sys.executable, "-m", "src.signalpilot.main", "--compare-history", "--history-limit", "5"],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "SignalPilot history comparison" in result.stdout
    assert (project_root / "reports" / "history_comparison.md").exists()
    assert (project_root / "web" / "history_comparison.json").exists()

