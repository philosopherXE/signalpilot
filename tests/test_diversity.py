from __future__ import annotations

from src.signalpilot.config import load_json
from src.signalpilot.diversity import build_source_diversity_diagnosis, write_source_diversity_diagnosis


def test_diversity_diagnosis_detects_top_source_concentration(project_root):
    trend_report = {
        "report_id": "report_1",
        "run_summary": {
            "processed_signal_count": 7,
            "source_governance": {
                "source_counts_after_filter": {"rss": 5, "hacker_news": 1, "devto": 1},
                "source_name_counts_after_filter": {"GitHub Blog AI": 5, "Hacker News": 1, "Dev.to": 1},
            },
        },
        "top_signals": [_signal(f"sig_{index}", "rss", "GitHub Blog AI", 35 - index) for index in range(5)],
        "processed_signal_summaries": [
            *[_signal(f"sig_{index}", "rss", "GitHub Blog AI", 35 - index) for index in range(5)],
            _signal("sig_hn", "hacker_news", "Hacker News", 28),
            _signal("sig_devto", "devto", "Dev.to", 27),
        ],
    }

    diagnosis = build_source_diversity_diagnosis(trend_report)

    assert diagnosis["dominant_source_name"] == "GitHub Blog AI"
    assert diagnosis["top_source_concentration"] == 1.0
    assert "hacker_news" in diagnosis["missing_source_types_in_top_signals"]
    assert "devto" in diagnosis["missing_source_types_in_top_signals"]
    assert diagnosis["diversity_warning"]
    assert "does not change ranking" in diagnosis["diagnosis_note"]


def test_diversity_diagnosis_mixed_sources_has_no_warning():
    trend_report = {
        "report_id": "report_2",
        "run_summary": {"processed_signal_count": 5, "source_governance": {}},
        "top_signals": [
            _signal("sig_1", "rss", "GitHub Blog AI", 35),
            _signal("sig_2", "rss", "OpenAI Blog", 34),
            _signal("sig_3", "hacker_news", "Hacker News", 31),
            _signal("sig_4", "devto", "Dev.to", 30),
            _signal("sig_5", "rss", "Google AI Blog", 29),
        ],
    }

    diagnosis = build_source_diversity_diagnosis(trend_report)

    assert diagnosis["top_source_concentration"] == 0.2
    assert diagnosis["warnings"] == []


def test_diversity_outputs_json_markdown_and_web(project_root):
    diagnosis = build_source_diversity_diagnosis(
        {
            "report_id": "report_3",
            "run_summary": {"processed_signal_count": 1},
            "top_signals": [_signal("sig_1", "rss", "GitHub Blog AI", 35)],
        }
    )

    outputs = write_source_diversity_diagnosis(project_root, diagnosis)

    assert outputs["json"].exists()
    assert outputs["web"].exists()
    assert outputs["markdown"].exists()
    assert load_json(outputs["json"])["report_id"] == "report_3"


def _signal(signal_id: str, source_type: str, source_name: str, total_score: int) -> dict:
    return {
        "signal_id": signal_id,
        "source_type": source_type,
        "source_name": source_name,
        "original_title": f"{source_name} {signal_id}",
        "total_score": total_score,
        "priority": "high" if total_score >= 32 else "medium",
    }
