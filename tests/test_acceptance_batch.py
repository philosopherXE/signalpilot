from __future__ import annotations

import sys

import pytest

from src.signalpilot.config import load_json
from src.signalpilot.main import main
from src.signalpilot.regression import (
    build_acceptance_batch,
    build_acceptance_run_record,
    run_acceptance_batch,
)


def test_acceptance_batch_builds_stable_concentration_warning():
    records = [
        _record("run_1", concentration=1.0),
        _record("run_2", concentration=0.9),
        _record("run_3", concentration=0.4, hn_top=1, devto_processed=1),
    ]

    batch = build_acceptance_batch(records)

    assert batch["total_runs"] == 3
    assert batch["success_count"] == 3
    assert batch["stable_source_concentration"] is True
    assert batch["concentration_run_count"] == 2
    assert any("stable source concentration" in warning for warning in batch["warnings"])
    assert batch["should_adjust_source_weighting"] is False


def test_acceptance_batch_warns_when_hn_processed_but_not_top():
    batch = build_acceptance_batch([_record("run_1"), _record("run_2"), _record("run_3", hn_top=1)])

    assert batch["hn_processed_no_top_run_count"] == 2
    assert any("Hacker News" in warning for warning in batch["warnings"])


def test_acceptance_batch_warns_when_devto_zero_every_run():
    batch = build_acceptance_batch([_record("run_1"), _record("run_2")])

    assert batch["devto_zero_processed_run_count"] == 2
    assert batch["devto_had_processed_any_run"] is False
    assert any("Dev.to" in warning for warning in batch["warnings"])


def test_acceptance_run_record_combines_regression_and_diversity():
    record = build_acceptance_run_record(
        {"report_id": "report_live", "generated_at": "2026-06-05T00:00:00+00:00", "archive_info": {"run_id": "run_live"}},
        {
            "acceptance_success": True,
            "actual_mode": "live",
            "actual_ai_mode": "api",
            "input_items": 50,
            "processed_signals": 25,
            "source_counts": {"rss": 30, "hacker_news": 10, "devto": 10},
            "api_success_rate": 1.0,
            "api_total_elapsed_seconds": 120.0,
            "warnings_count": 0,
        },
        {
            "processed_source_type_distribution": {"rss": 15, "hacker_news": 10},
            "top_source_type_distribution": {"rss": 5},
            "top_source_name_distribution": {"GitHub Blog AI": 5},
            "dominant_source_name": "GitHub Blog AI",
            "dominant_source_type": "rss",
            "top_source_concentration": 1.0,
        },
    )

    assert record["run_id"] == "run_live"
    assert record["hn_processed_count"] == 10
    assert record["hn_top_count"] == 0
    assert record["devto_processed_count"] == 0
    assert record["top_source_concentration"] == 1.0


def test_acceptance_runs_rejects_max_api_items(project_root):
    with pytest.raises(ValueError, match="max-api-items"):
        run_acceptance_batch(project_root, mode="mock", ai_mode="mock", runs=1, max_api_items=5)


def test_acceptance_runs_command_generates_outputs(monkeypatch, project_root):
    output_paths = [
        project_root / "data" / "generated" / "acceptance_batch.json",
        project_root / "reports" / "acceptance_batch.md",
        project_root / "web" / "acceptance_batch.json",
    ]
    previous_contents = {
        path: path.read_text(encoding="utf-8") if path.exists() else None
        for path in output_paths
    }
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "signalpilot",
            "--acceptance-runs",
            "2",
            "--mode",
            "mock",
            "--ai-mode",
            "mock",
            "--preset",
            "ai_coding_tools",
        ],
    )

    try:
        main()

        json_path = project_root / "data" / "generated" / "acceptance_batch.json"
        assert json_path.exists()
        assert (project_root / "reports" / "acceptance_batch.md").exists()
        assert (project_root / "web" / "acceptance_batch.json").exists()
        batch = load_json(json_path)
        assert batch["total_runs"] == 2
        assert batch["success_count"] == 0
        assert batch["acceptance_batch_success"] is False
    finally:
        for path, content in previous_contents.items():
            if content is None:
                path.unlink(missing_ok=True)
            else:
                path.write_text(content, encoding="utf-8")


def test_fallback_run_does_not_count_as_acceptance_success():
    batch = build_acceptance_batch([_record("run_1", acceptance=False)])

    assert batch["success_count"] == 0
    assert batch["acceptance_batch_success"] is False
    assert any("failed formal acceptance" in warning for warning in batch["warnings"])


def _record(
    run_id: str,
    concentration: float = 1.0,
    hn_processed: int = 10,
    hn_top: int = 0,
    devto_processed: int = 0,
    devto_top: int = 0,
    acceptance: bool = True,
) -> dict:
    return {
        "run_id": run_id,
        "report_id": f"report_{run_id}",
        "generated_at": "2026-06-05T00:00:00+00:00",
        "acceptance_success": acceptance,
        "acceptance_failures": [] if acceptance else ["fallback"],
        "actual_mode": "live" if acceptance else "mock_fallback",
        "actual_ai_mode": "api" if acceptance else "api_with_mock_fallback",
        "input_items": 50,
        "processed_signals": 25,
        "source_counts": {"rss": 30, "hacker_news": 10, "devto": 10},
        "top_source_type_counts": {"rss": 5},
        "top_source_name_counts": {"GitHub Blog AI": 5},
        "dominant_source_name": "GitHub Blog AI",
        "dominant_source_type": "rss",
        "top_source_concentration": concentration,
        "api_success_rate": 1.0 if acceptance else 0.0,
        "api_total_elapsed_seconds": 120.0,
        "warnings_count": 0,
        "hn_processed_count": hn_processed,
        "hn_top_count": hn_top,
        "devto_processed_count": devto_processed,
        "devto_top_count": devto_top,
        "run_type": "full_acceptance_run" if acceptance else "fallback_validation_run",
        "debug_partial_run": False,
    }
