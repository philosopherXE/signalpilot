from __future__ import annotations

import sys

from src.signalpilot.config import load_json
from src.signalpilot.evaluation import build_evaluation_rows
from src.signalpilot.main import main
from src.signalpilot.regression import build_regression_batch, build_regression_check, write_regression_check


def test_build_regression_check_from_trend_report(project_root):
    report = {
        "report_id": "report_test",
        "generated_at": "2026-06-04T00:00:00+00:00",
        "run_summary": {
            "requested_mode": "live",
            "actual_mode": "live",
            "input_item_count": 3,
            "processed_signal_count": 2,
            "high_priority_signal_count": 1,
            "fallback_used": False,
            "ai": {
                "requested_ai_mode": "mock",
                "actual_ai_mode": "mock",
                "provider": "mock",
                "model": "mock-signalpilot-v1",
                "api_fallback_count": 0,
                "max_api_items": 5,
                "api_items_requested": 5,
                "api_items_analyzed": 4,
                "api_call_success_count": 4,
                "api_items_skipped": 2,
                "api_validation_mode": "debug_partial",
                "debug_partial_run": True,
                "api_total_elapsed_seconds": 12.5,
                "api_avg_elapsed_ms": 2500,
                "api_timeout_count": 1,
                "api_retry_count": 2,
                "analysis_concurrency": 2,
                "throttle_sec": 0.5,
                "request_timeout_seconds": 45,
            },
            "preset_id": "ai_coding_tools",
            "preset_name": "AI 编程工具聚焦",
        },
        "top_signals": [
            {
                "signal_id": "sig_001",
                "confidence": "medium",
                "matched_keywords": ["agent"],
                "relevance_score": 1.8,
                "source_credibility": 0.9,
                "evidence_status": "topic_matched_follow_up_ready",
            },
            {
                "signal_id": "sig_002",
                "confidence": "low",
                "matched_keywords": [],
                "relevance_score": 0.8,
                "source_credibility": 0.6,
            },
        ],
    }

    check = build_regression_check(report)

    assert check["input_items"] == 3
    assert check["processed_signals"] == 2
    assert check["low_confidence_count"] == 1
    assert check["signals_without_matched_keywords"] == 1
    assert check["average_relevance_score"] == 1.3
    assert check["high_priority_ratio"] == 0.5
    assert check["api_validation_mode"] == "debug_partial"
    assert check["debug_partial_run"] is True
    assert check["max_api_items"] == 5
    assert check["api_success_rate"] == 0.8
    assert check["api_total_elapsed_seconds"] == 12.5
    assert check["api_avg_elapsed_ms"] == 2500
    assert check["api_timeout_count"] == 1
    assert check["api_retry_count"] == 2
    assert check["analysis_concurrency"] == 2
    assert check["request_timeout_seconds"] == 45
    assert check["acceptance_success"] is False
    assert check["run_type"] == "debug_partial_run"
    assert check["medium_priority_count"] == 0
    assert check["evidence_status_distribution"]["topic_matched_follow_up_ready"] == 1


def test_regression_check_handles_empty_signals(project_root):
    check = build_regression_check({"run_summary": {"fallback_used": False}, "top_signals": []})

    assert check["visible_signal_count"] == 0
    assert check["average_relevance_score"] == 0.0
    assert check["quality_judgements"]


def test_regression_check_fallback_judgement():
    check = build_regression_check(
        {
            "run_summary": {
                "fallback_used": True,
                "processed_signal_count": 4,
                "high_priority_signal_count": 4,
            },
            "top_signals": [],
        }
    )

    assert any("fallback" in item for item in check["quality_judgements"])
    assert check["high_priority_ratio"] == 1.0
    assert check["acceptance_success"] is False
    assert check["run_type"] == "fallback_validation_run"


def test_regression_acceptance_success_for_full_real_api_report():
    check = build_regression_check(
        {
            "run_summary": {
                "requested_mode": "rss",
                "actual_mode": "rss",
                "input_item_count": 3,
                "processed_signal_count": 2,
                "high_priority_signal_count": 1,
                "fallback_used": False,
                "data_fallback_used": False,
                "ai_fallback_used": False,
                "successful_sources": ["rss"],
                "failed_sources": [],
                "warnings_count": 0,
                "ai": {
                    "requested_ai_mode": "api",
                    "actual_ai_mode": "api",
                    "provider": "wanfeng",
                    "model": "gpt-5.4-mini",
                    "api_items_requested": 2,
                    "api_call_success_count": 2,
                    "api_fallback_count": 0,
                    "api_validation_mode": "full",
                    "debug_partial_run": False,
                },
            },
            "warnings": [],
            "top_signals": [],
        }
    )

    assert check["run_type"] == "full_acceptance_run"
    assert check["acceptance_success"] is True
    assert check["acceptance_failures"] == []


def test_debug_partial_and_fallback_never_acceptance_success():
    debug_check = build_regression_check(
        {
            "run_summary": {
                "requested_mode": "rss",
                "actual_mode": "rss",
                "fallback_used": False,
                "data_fallback_used": False,
                "successful_sources": ["rss"],
                "ai": {
                    "requested_ai_mode": "api",
                    "actual_ai_mode": "api",
                    "api_fallback_count": 0,
                    "api_validation_mode": "debug_partial",
                    "debug_partial_run": True,
                },
            },
            "top_signals": [],
        }
    )
    fallback_check = build_regression_check(
        {
            "run_summary": {
                "requested_mode": "rss",
                "actual_mode": "mock_fallback",
                "fallback_used": True,
                "data_fallback_used": True,
                "successful_sources": [],
                "ai": {"requested_ai_mode": "api", "actual_ai_mode": "api_with_mock_fallback", "api_fallback_count": 1},
            },
            "top_signals": [],
        }
    )

    assert debug_check["acceptance_success"] is False
    assert debug_check["run_type"] == "debug_partial_run"
    assert fallback_check["acceptance_success"] is False
    assert fallback_check["run_type"] == "fallback_validation_run"

def test_regression_batch_summary():
    batch = build_regression_batch(
        [
            {"report_id": "report_a", "fallback_used": True, "processed_signals": 4, "high_priority_ratio": 0.5},
            {"report_id": "report_b", "fallback_used": True, "processed_signals": 4, "high_priority_ratio": 0.5},
            {"report_id": "report_c", "fallback_used": True, "processed_signals": 4, "high_priority_ratio": 0.5},
        ]
    )

    assert batch["runs_requested"] == 3
    assert batch["fallback_count"] == 3
    assert batch["average_high_priority_ratio"] == 0.5
    assert "fallback" in batch["conclusion"]


def test_write_regression_check_outputs_json_markdown_and_web(project_root):
    check = build_regression_check({"run_summary": {"fallback_used": True}, "top_signals": []})
    outputs = write_regression_check(project_root, check)

    assert outputs["json"].exists()
    assert outputs["markdown"].exists()
    assert outputs["web"].exists()
    assert load_json(outputs["web"])["fallback_used"] is True


def test_evaluation_template_rows_include_regression_quality_fields():
    rows = build_evaluation_rows(
        {
            "archive_info": {"run_id": "run_1"},
            "run_summary": {"ai": {"actual_ai_mode": "mock"}},
            "top_signals": [
                {
                    "signal_id": "sig_001",
                    "source_type": "rss",
                    "source_name": "OpenAI Blog",
                    "original_title": "Agent update",
                    "category": "ai-tools",
                    "total_score": 31,
                    "source_credibility": 0.9,
                    "relevance_score": 1.8,
                    "matched_keywords": ["agent"],
                    "evidence_status": "topic_matched_follow_up_ready",
                    "processor_mode": "mock",
                }
            ],
        }
    )

    assert rows[0]["evidence_status"] == "topic_matched_follow_up_ready"
    assert rows[0]["relevance_score"] == 1.8
    assert rows[0]["actual_ai_mode"] == "mock"
    assert rows[0]["signal_ai_mode"] == "mock"


def test_regression_check_command_does_not_error(monkeypatch, project_root):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "signalpilot",
            "--regression-check",
            "--mode",
            "mock",
            "--ai-mode",
            "mock",
            "--preset",
            "ai_coding_tools",
        ],
    )

    main()

    assert (project_root / "reports" / "regression_check.md").exists()
    assert (project_root / "web" / "regression_check.json").exists()


def test_regression_runs_command_generates_batch(monkeypatch, project_root):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "signalpilot",
            "--regression-check",
            "--mode",
            "mock",
            "--ai-mode",
            "mock",
            "--preset",
            "ai_coding_tools",
            "--regression-runs",
            "3",
        ],
    )

    main()

    assert (project_root / "reports" / "regression_batch.md").exists()
    assert (project_root / "data" / "generated" / "regression_batch.json").exists()
    assert (project_root / "web" / "regression_batch.json").exists()


def test_regression_check_command_accepts_max_api_items(monkeypatch, project_root):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "signalpilot",
            "--regression-check",
            "--mode",
            "mock",
            "--ai-mode",
            "mock",
            "--max-api-items",
            "5",
        ],
    )

    main()

    check = load_json(project_root / "data" / "generated" / "regression_check.json")
    assert "api_success_rate" in check
    assert check["max_api_items"] == 5
