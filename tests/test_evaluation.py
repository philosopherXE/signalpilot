from __future__ import annotations

import csv
import json

from src.signalpilot.config import load_json
from src.signalpilot.evaluation import (
    EVALUATION_FIELDS,
    build_evaluation_summary,
    build_hacker_news_cross_run_rows,
    build_source_stratified_evaluation_rows,
    generate_evaluation_template,
    generate_hacker_news_cross_run_evaluation_template,
    is_formal_acceptance_for_quality_review,
    load_recent_formal_acceptance_reports,
    summarize_evaluation,
)
from src.signalpilot.pipeline import run_pipeline


def test_generate_evaluation_template_csv_and_json(project_root):
    outputs = run_pipeline(project_root, mode="mock", ai_mode="mock", preset_id="ai_coding_tools")
    report = load_json(outputs["trend_report"])
    paths = generate_evaluation_template(project_root, report)

    assert paths["csv"].exists()
    assert paths["json"].exists()
    assert paths["source_stratified_csv"].exists()
    assert paths["source_stratified_json"].exists()

    with paths["csv"].open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        assert reader.fieldnames == EVALUATION_FIELDS
        rows = list(reader)

    assert rows
    assert rows[0]["signal_id"]
    assert rows[0]["review_type"] == "top_signal_review"
    assert "human_relevance_score" in rows[0]


def test_empty_human_fields_show_not_filled(project_root):
    outputs = run_pipeline(project_root, mode="mock", ai_mode="mock", preset_id="ai_coding_tools")
    summary_outputs = summarize_evaluation(project_root, outputs["evaluation_csv"])
    summary = load_json(summary_outputs["json"])

    assert summary["evaluated_signal_count"] == 0
    assert summary["status"] == "尚未填写人工评价"
    assert "填写人工评价" in summary["recommendations"][0]


def test_sample_evaluation_generates_summary(project_root):
    sample = project_root / "data" / "evaluation" / "sample_evaluation_filled.csv"
    outputs = summarize_evaluation(project_root, sample)

    assert outputs["markdown"].exists()
    assert outputs["json"].exists()
    assert outputs["web"].exists()

    summary = load_json(outputs["json"])
    assert summary["evaluated_signal_count"] == 4
    assert summary["average_relevance"] == 4.0
    assert summary["average_summary_accuracy"] == 3.25
    assert summary["average_actionability"] == 3.5
    assert summary["human_high_priority_count"] == 2
    assert summary["low_score_signals"]
    assert any(signal["signal_id"] == "sig_004" for signal in summary["low_score_signals"])


def test_build_evaluation_summary_average_scores_and_low_scores():
    rows = [
        {
            "review_type": "top_signal_review",
            "signal_id": "sig_a",
            "original_title": "Strong signal",
            "ai_priority": "high",
            "human_relevance_score": "5",
            "human_summary_accuracy": "4",
            "human_actionability": "5",
            "human_priority": "high",
            "human_comment": "Good.",
        },
        {
            "review_type": "top_signal_review",
            "signal_id": "sig_b",
            "original_title": "Weak signal",
            "ai_priority": "high",
            "human_relevance_score": "2",
            "human_summary_accuracy": "2",
            "human_actionability": "1",
            "human_priority": "low",
            "human_comment": "Not useful.",
        },
    ]

    summary = build_evaluation_summary(rows)

    assert summary["average_relevance"] == 3.5
    assert summary["average_summary_accuracy"] == 3.0
    assert summary["average_actionability"] == 3.0
    assert summary["low_score_signals"][0]["signal_id"] == "sig_b"
    assert summary["ai_human_high_priority_agreement"] == 0.5
    assert summary["evaluated_review_type_counts"] == {"top_signal_review": 2}
    assert any("suggested_follow_up" in item for item in summary["recommendations"])
    assert any("一致度偏低" in item for item in summary["recommendations"])


def test_web_evaluation_summary_is_generated(project_root):
    sample = project_root / "data" / "evaluation" / "sample_evaluation_filled.csv"
    outputs = summarize_evaluation(project_root, sample)

    assert outputs["web"] == project_root / "web" / "evaluation_summary.json"
    assert outputs["web"].exists()


def test_live_acceptance_evaluation_sample_generates_summary(project_root):
    sample = project_root / "data" / "evaluation" / "live_acceptance_evaluation_sample.csv"
    outputs = summarize_evaluation(project_root, sample)
    summary = load_json(outputs["json"])

    assert summary["evaluated_signal_count"] == 5
    assert summary["average_relevance"] == 4.6
    assert summary["average_summary_accuracy"] == 3.6
    assert summary["average_actionability"] == 5
    assert summary["ai_human_high_priority_agreement"] == 0.667
    assert summary["evaluated_review_type_counts"]["top_signal_review"] == 5
    assert summary["recommendations"]


def test_source_stratified_evaluation_template_covers_non_top_sources():
    report = {
        "archive_info": {"run_id": "run_1"},
        "run_summary": {"ai": {"actual_ai_mode": "api"}},
        "top_signals": [
            _signal("sig_1", "rss", "GitHub Blog AI", 35),
            _signal("sig_2", "rss", "GitHub Blog AI", 34),
            _signal("sig_3", "rss", "GitHub Blog AI", 33),
        ],
        "processed_signal_summaries": [
            _signal("sig_1", "rss", "GitHub Blog AI", 35),
            _signal("sig_2", "rss", "GitHub Blog AI", 34),
            _signal("sig_3", "rss", "GitHub Blog AI", 33),
            _signal("sig_4", "hacker_news", "Hacker News", 30),
            _signal("sig_5", "hacker_news", "Hacker News", 29),
            _signal("sig_6", "hacker_news", "Hacker News", 28),
            _signal("sig_7", "devto", "Dev.to", 27),
        ],
    }

    rows = build_source_stratified_evaluation_rows(report)
    by_source = {}
    for row in rows:
        by_source.setdefault(row["source_type"], []).append(row)

    assert set(by_source) == {"rss", "hacker_news", "devto"}
    assert all(len(source_rows) <= 2 for source_rows in by_source.values())
    assert any(row["sampling_reason"] == "source_coverage_supplement" for row in by_source["hacker_news"])
    assert any(row["sampling_reason"] == "source_coverage_supplement" for row in by_source["devto"])


def test_formal_acceptance_gate_blocks_mock_report():
    ok, blockers = is_formal_acceptance_for_quality_review(
        {
            "run_summary": {
                "actual_mode": "mock",
                "data_fallback_used": False,
                "ai_fallback_used": False,
                "debug_partial_run": False,
                "ai": {"actual_ai_mode": "mock", "api_fallback_count": 0},
            }
        },
        {"acceptance_success": False},
    )

    assert ok is False
    assert any("acceptance_success" in item for item in blockers)
    assert any("actual_mode" in item for item in blockers)


def test_formal_acceptance_gate_allows_live_api_report():
    ok, blockers = is_formal_acceptance_for_quality_review(
        {
            "run_summary": {
                "actual_mode": "live",
                "data_fallback_used": False,
                "ai_fallback_used": False,
                "debug_partial_run": False,
                "ai": {"actual_ai_mode": "api", "api_fallback_count": 0, "debug_partial_run": False},
            }
        },
        {"acceptance_success": True},
    )

    assert ok is True
    assert blockers == []


def test_quality_tuning_notes_exist(project_root):
    path = project_root / "docs" / "QUALITY_TUNING_NOTES.md"

    assert path.exists()
    text = path.read_text(encoding="utf-8")
    assert "低分信号" in text or "浣庡垎淇″彿" in text


def test_live_report_quality_review_exists(project_root):
    path = project_root / "docs" / "LIVE_REPORT_QUALITY_REVIEW.md"

    assert path.exists()
    text = path.read_text(encoding="utf-8")
    assert "acceptance_success" in text
    assert "4.6" in text
    assert "GitHub Blog AI" in text


def test_source_stratified_evaluation_sample_generates_summary(project_root):
    sample = project_root / "data" / "evaluation" / "source_stratified_evaluation_sample.csv"
    if not sample.exists():
        return
    outputs = summarize_evaluation(project_root, sample)
    summary = load_json(outputs["json"])

    assert summary["evaluated_review_type_counts"].get("source_stratified_review", 0) >= 1


def test_evaluation_summary_groups_scores_by_source_type():
    rows = [
        _evaluation_row("sig_rss", "rss", 5, 4, 5, "high"),
        _evaluation_row("sig_hn", "hacker_news", 3, 3, 4, "medium"),
        _evaluation_row("sig_devto", "devto", 2, 2, 3, "low"),
    ]

    summary = build_evaluation_summary(rows)

    assert summary["evaluated_source_type_counts"] == {"rss": 1, "hacker_news": 1, "devto": 1}
    assert summary["source_type_summary"]["rss"]["average_relevance"] == 5.0
    assert summary["source_type_summary"]["hacker_news"]["average_summary_accuracy"] == 3.0
    assert summary["source_type_summary"]["devto"]["average_actionability"] == 3.0


def test_evaluation_summary_markdown_includes_source_type_summary(project_root):
    sample = project_root / "data" / "evaluation" / "live_source_stratified_evaluation_sample.csv"
    outputs = summarize_evaluation(project_root, sample)
    text = outputs["markdown"].read_text(encoding="utf-8")

    assert "按来源类型汇总" in text
    assert "rss" in text
    assert "hacker_news" in text


def test_live_source_stratified_review_exists(project_root):
    path = project_root / "docs" / "LIVE_SOURCE_STRATIFIED_REVIEW.md"

    assert path.exists()
    text = path.read_text(encoding="utf-8")
    assert "report_20260605_125357_live" in text
    assert "top_source_concentration" in text
    assert "Hacker News" in text
    assert "Dev.to" in text


def test_hacker_news_cross_run_template_extracts_recent_formal_runs(tmp_path):
    project = tmp_path
    (project / "data" / "generated").mkdir(parents=True)
    (project / "data" / "history").mkdir(parents=True)

    runs = []
    for index in range(1, 4):
        run_id = f"run_{index}"
        runs.append(
            {
                "run_id": run_id,
                "acceptance_success": True,
                "actual_mode": "live",
                "actual_ai_mode": "api",
                "debug_partial_run": False,
            }
        )
        report = _acceptance_report(run_id)
        (project / "data" / "history" / f"trend_report_{run_id}.json").write_text(
            json.dumps(report),
            encoding="utf-8",
        )
    (project / "data" / "generated" / "acceptance_batch.json").write_text(
        json.dumps({"runs": runs}),
        encoding="utf-8",
    )

    reports = load_recent_formal_acceptance_reports(project, limit=3)
    rows = build_hacker_news_cross_run_rows(project, max_runs=3, max_per_run=3)
    paths = generate_hacker_news_cross_run_evaluation_template(project, max_runs=3, max_per_run=3)

    assert [report["archive_info"]["run_id"] for report in reports] == ["run_1", "run_2", "run_3"]
    assert len(rows) == 9
    assert all(row["review_type"] == "hacker_news_cross_run_review" for row in rows)
    assert all(row["source_type"] == "hacker_news" for row in rows)
    assert all(row["is_top_signal"] == "false" for row in rows)
    assert max(
        sum(1 for row in rows if row["run_id"] == run_id)
        for run_id in ["run_1", "run_2", "run_3"]
    ) == 3
    assert paths["csv"].exists()
    assert paths["json"].exists()


def test_hacker_news_cross_run_summary_tracks_should_have_entered_top():
    rows = [
        _hn_evaluation_row("sig_hn_1", 5, 4, 4, "high", "true"),
        _hn_evaluation_row("sig_hn_2", 4, 4, 4, "high", "true"),
        _hn_evaluation_row("sig_hn_3", 3, 3, 3, "medium", "false"),
    ]

    summary = build_evaluation_summary(rows)

    assert summary["evaluated_review_type_counts"] == {"hacker_news_cross_run_review": 3}
    assert summary["evaluated_source_type_counts"] == {"hacker_news": 3}
    assert summary["human_priority_distribution"] == {"high": 2, "medium": 1}
    assert summary["should_have_entered_top_count"] == 2
    assert summary["hacker_news_undervaluation_signal"] is True


def test_hacker_news_quality_review_exists(project_root):
    path = project_root / "docs" / "HACKER_NEWS_QUALITY_REVIEW.md"

    assert path.exists()
    text = path.read_text(encoding="utf-8")
    assert "hacker_news_cross_run_review" in text
    assert "20260605_132915_757679" in text
    assert "should_have_entered_top" in text


def test_community_exploration_review_summary_groups_sources():
    rows = [
        _community_evaluation_row("hn_1", "hacker_news", 4, 4, 4, "medium", "true"),
        _community_evaluation_row("hn_2", "hacker_news", 2, 3, 3, "low", "false"),
        _community_evaluation_row("dev_1", "devto", 4, 4, 5, "medium", "true"),
        _community_evaluation_row("dev_2", "devto", 4, 3, 4, "medium", "true"),
        _community_evaluation_row("rss_1", "rss", 5, 4, 5, "high", "true"),
    ]

    summary = build_evaluation_summary(rows)

    assert summary["evaluated_review_type_counts"] == {"community_exploration_review": 5}
    assert summary["source_type_summary"]["hacker_news"]["evaluated_signal_count"] == 2
    assert summary["source_type_summary"]["devto"]["average_relevance"] == 4.0
    assert summary["source_type_summary"]["rss"]["human_high_priority_count"] == 1
    assert any("community weak-signal supplement section" in item for item in summary["recommendations"])
    assert any("formal ai_coding_tools" in item for item in summary["recommendations"])


def test_community_exploration_review_docs_exist(project_root):
    review = project_root / "docs" / "COMMUNITY_EXPLORATION_REVIEW.md"
    readme = project_root / "README.md"

    assert review.exists()
    review_text = review.read_text(encoding="utf-8")
    readme_text = readme.read_text(encoding="utf-8")
    assert "community_exploration" in review_text
    assert "community weak-signal supplement" in review_text
    assert "community_exploration" in readme_text
    assert "ai_coding_tools" in readme_text


def test_community_supplement_review_summary_tracks_lightweight_metrics():
    rows = [
        _community_supplement_row("hn_1", "hacker_news", "yes", 4, 4, "medium"),
        _community_supplement_row("hn_2", "hacker_news", "unsure", 3, 3, "medium"),
        _community_supplement_row("dev_1", "devto", "yes", 5, 5, "medium"),
        _community_supplement_row("dev_2", "devto", "yes", 4, 4, "low"),
    ]

    summary = build_evaluation_summary(rows)

    assert summary["evaluated_review_type_counts"] == {"community_supplement_review": 4}
    assert summary["worth_opening_original_yes_count"] == 3
    assert summary["adds_new_perspective_average"] == 4.0
    assert summary["follow_up_useful_average"] == 4.0
    assert summary["community_supplement_keep_recommendation"] is True
    assert summary["source_type_summary"]["hacker_news"]["worth_opening_original_yes_count"] == 1
    assert summary["source_type_summary"]["devto"]["adds_new_perspective_average"] == 4.5
    assert summary["low_score_signals"] == []
    assert any("stable optional section" in item for item in summary["recommendations"])


def test_community_supplement_review_doc_exists(project_root):
    path = project_root / "docs" / "COMMUNITY_SUPPLEMENT_REVIEW.md"

    assert path.exists()
    text = path.read_text(encoding="utf-8")
    assert "community_supplement_review" in text
    assert "worth_opening_original" in text
    assert "top_signals" in text


def _signal(signal_id, source_type, source_name, total_score):
    return {
        "signal_id": signal_id,
        "source_type": source_type,
        "source_name": source_name,
        "original_title": f"{source_name} signal {signal_id}",
        "url": f"https://example.com/{signal_id}",
        "category": "developer-tools",
        "total_score": total_score,
        "source_credibility": 0.8,
        "relevance_score": 1.5,
        "matched_keywords": ["AI coding"],
        "evidence_status": "topic_matched_follow_up_ready",
        "processor_mode": "api",
        "zh_summary": "summary",
        "suggested_follow_up": "follow up",
        "priority": "high" if total_score >= 32 else "medium",
    }


def _acceptance_report(run_id):
    return {
        "archive_info": {"run_id": run_id},
        "run_summary": {
            "actual_mode": "live",
            "data_fallback_used": False,
            "ai_fallback_used": False,
            "debug_partial_run": False,
            "ai": {
                "actual_ai_mode": "api",
                "api_fallback_count": 0,
                "debug_partial_run": False,
            },
        },
        "top_signals": [
            _signal("top_1", "rss", "GitHub Blog AI", 40),
            _signal("top_2", "rss", "GitHub Blog AI", 39),
            _signal("top_3", "rss", "GitHub Blog AI", 38),
        ],
        "processed_signal_summaries": [
            _signal("top_1", "rss", "GitHub Blog AI", 40),
            _signal("hn_1", "hacker_news", "Hacker News", 30),
            _signal("hn_2", "hacker_news", "Hacker News", 29),
            _signal("hn_3", "hacker_news", "Hacker News", 28),
            _signal("hn_4", "hacker_news", "Hacker News", 27),
        ],
    }


def _evaluation_row(signal_id, source_type, relevance, accuracy, actionability, human_priority):
    return {
        "review_type": "source_stratified_review",
        "signal_id": signal_id,
        "source_type": source_type,
        "source_name": source_type,
        "original_title": signal_id,
        "ai_priority": "high" if human_priority == "high" else "medium",
        "human_relevance_score": str(relevance),
        "human_summary_accuracy": str(accuracy),
        "human_actionability": str(actionability),
        "human_priority": human_priority,
        "human_comment": "ok",
    }


def _hn_evaluation_row(signal_id, relevance, accuracy, actionability, human_priority, should_enter_top):
    return {
        "review_type": "hacker_news_cross_run_review",
        "signal_id": signal_id,
        "source_type": "hacker_news",
        "source_name": "Hacker News",
        "original_title": signal_id,
        "ai_priority": "medium",
        "human_relevance_score": str(relevance),
        "human_summary_accuracy": str(accuracy),
        "human_actionability": str(actionability),
        "human_priority": human_priority,
        "human_comment": "reviewed",
        "should_have_entered_top": should_enter_top,
    }


def _community_evaluation_row(signal_id, source_type, relevance, accuracy, actionability, human_priority, should_enter_top):
    return {
        "review_type": "community_exploration_review",
        "signal_id": signal_id,
        "source_type": source_type,
        "source_name": source_type,
        "original_title": signal_id,
        "ai_priority": "high" if human_priority == "high" else "medium",
        "human_relevance_score": str(relevance),
        "human_summary_accuracy": str(accuracy),
        "human_actionability": str(actionability),
        "human_priority": human_priority,
        "human_comment": "reviewed",
        "should_have_entered_top": should_enter_top,
    }


def _community_supplement_row(signal_id, source_type, worth_opening, perspective, follow_up, human_priority):
    return {
        "review_type": "community_supplement_review",
        "signal_id": signal_id,
        "source_type": source_type,
        "source_name": source_type,
        "original_title": signal_id,
        "worth_opening_original": worth_opening,
        "adds_new_perspective": str(perspective),
        "follow_up_useful": str(follow_up),
        "human_priority": human_priority,
        "human_comment": "reviewed",
    }
