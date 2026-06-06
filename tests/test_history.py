from __future__ import annotations

import subprocess
import sys

from src.signalpilot.config import load_json
from src.signalpilot.pipeline import run_mock_pipeline


def test_pipeline_archives_json_and_markdown(project_root):
    outputs = run_mock_pipeline(project_root)
    trend_report = load_json(outputs["trend_report"])

    assert "archive_info" in trend_report
    assert outputs["json_archive"].exists()
    assert outputs["markdown_archive"].exists()
    assert trend_report["archive_info"]["json_archive_path"].startswith("data/history/")
    assert trend_report["archive_info"]["markdown_archive_path"].startswith("reports/history/")

    archived_json = load_json(outputs["json_archive"])
    archived_markdown = outputs["markdown_archive"].read_text(encoding="utf-8")
    assert archived_json["archive_info"]["run_id"] == trend_report["archive_info"]["run_id"]
    assert "SignalPilot 产品情报日报" in archived_markdown


def test_history_index_is_updated(project_root):
    outputs = run_mock_pipeline(project_root)
    trend_report = load_json(outputs["trend_report"])
    index = load_json(project_root / "data" / "history" / "index.json")

    assert index
    assert index[0]["run_id"] == trend_report["archive_info"]["run_id"]
    assert index[0]["mode"] == trend_report["run_summary"]["actual_mode"]
    assert index[0]["processed_signals"] == trend_report["run_summary"]["processed_signal_count"]
    assert index[0]["json_archive_path"] == trend_report["archive_info"]["json_archive_path"]
    assert index[0]["markdown_archive_path"] == trend_report["archive_info"]["markdown_archive_path"]


def test_list_history_command_does_not_error(project_root):
    run_mock_pipeline(project_root)
    result = subprocess.run(
        [sys.executable, "-m", "src.signalpilot.main", "--list-history"],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "Recent SignalPilot runs:" in result.stdout
