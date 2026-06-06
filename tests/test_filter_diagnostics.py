from __future__ import annotations

import sys

from src.signalpilot.config import load_config, load_json
from src.signalpilot.filter_diagnostics import build_filter_diagnostics, run_filter_diagnostics
from src.signalpilot.main import main
from src.signalpilot.models import RawItem
from src.signalpilot.presets import apply_filter_preset, get_filter_preset


def test_filter_diagnostics_counts_source_flow(project_root):
    config = _preset_config(project_root)
    raw_items = [
        _raw("rss_1", "rss", "GitHub Blog AI", "AI coding agent workflow", ["developer workflow"], "developer workflow", 0.92),
        _raw("hn_1", "hacker_news", "Hacker News", "Redis 8.8 release", ["AI coding tools", "developer workflow"], "developer community", 0.78),
        _raw("dev_1", "devto", "Dev.to", "CSS layout tutorial", ["css", "webdev", "developer community"], "developer community", 0.74),
    ]

    diagnosis = build_filter_diagnostics(raw_items, config, "live", "live", _source_summary(raw_items), [])

    assert diagnosis["formal_diagnosis_success"] is True
    assert diagnosis["source_type_diagnostics"]["rss"]["raw_count"] == 1
    assert diagnosis["source_type_diagnostics"]["hacker_news"]["kept_count"] == 1
    assert diagnosis["source_type_diagnostics"]["devto"]["raw_count"] == 1
    assert diagnosis["source_type_diagnostics"]["devto"]["kept_count"] == 0
    assert diagnosis["source_type_diagnostics"]["devto"]["main_filter_reason"] == "filtered_by_missing_include_keywords"


def test_filter_diagnostics_handles_devto_zero_processed(project_root):
    config = _preset_config(project_root)
    raw_items = [
        _raw("dev_1", "devto", "Dev.to", "CSS layout tutorial", ["css", "webdev", "developer community"], "developer community", 0.74),
        _raw("dev_2", "devto", "Dev.to", "Frontend forms guide", ["forms", "webdev", "developer community"], "developer community", 0.74),
    ]

    diagnosis = build_filter_diagnostics(raw_items, config, "live", "live", _source_summary(raw_items), [])
    devto = diagnosis["source_type_diagnostics"]["devto"]

    assert devto["raw_count"] == 2
    assert devto["kept_count"] == 0
    assert any("Dev.to" in item for item in diagnosis["devto_diagnosis"]["findings"])


def test_filter_diagnostics_detects_category_mismatch(project_root):
    config = _preset_config(project_root)
    raw_items = [
        _raw("dev_1", "devto", "Dev.to", "AI coding guide", ["AI coding"], "tutorial", 0.74),
    ]

    diagnosis = build_filter_diagnostics(raw_items, config, "live", "live", _source_summary(raw_items), [])
    devto = diagnosis["source_type_diagnostics"]["devto"]

    assert devto["kept_count"] == 0
    assert devto["main_filter_reason"] == "filtered_by_category"
    assert "check_devto_mapping" in " ".join(diagnosis["suggested_actions"])


def test_filter_diagnostics_separates_content_and_config_keyword_hits(project_root):
    config = _preset_config(project_root)
    raw_items = [
        _raw("hn_1", "hacker_news", "Hacker News", "Redis 8.8 release", ["AI coding tools", "developer workflow"], "developer community", 0.78),
    ]

    diagnosis = build_filter_diagnostics(raw_items, config, "live", "live", _source_summary(raw_items), [])
    hn = diagnosis["source_type_diagnostics"]["hacker_news"]

    assert hn["include_keyword_hit_rate"] == 1.0
    assert hn["content_keyword_hit_rate"] == 0.0
    assert hn["config_tag_only_keyword_hit_rate"] == 1.0
    assert "hn_exploration" in " ".join(diagnosis["suggested_actions"])


def test_run_filter_diagnostics_writes_outputs_without_ai(project_root):
    outputs = run_filter_diagnostics(project_root, mode="mock", preset_id="ai_coding_tools")

    assert outputs["json"].exists()
    assert outputs["markdown"].exists()
    assert outputs["web"].exists()
    assert outputs["preset_json"].exists()
    assert outputs["preset_markdown"].exists()
    assert outputs["preset_json"].name == "filter_diagnostics_ai_coding_tools.json"
    diagnosis = load_json(outputs["json"])
    assert "source_type_diagnostics" in diagnosis
    assert diagnosis["requested_mode"] == "mock"


def test_community_exploration_diagnostics_keeps_community_sources(project_root):
    config = load_config(project_root)
    config = apply_filter_preset(config, get_filter_preset(project_root, "community_exploration"))
    raw_items = [
        _raw("hn_1", "hacker_news", "Hacker News", "Show HN: local model workflow automation", ["developer community"], "developer community", 0.78),
        _raw("dev_1", "devto", "Dev.to", "Developer productivity feedback from open source tools", ["webdev"], "developer community", 0.74),
    ]

    diagnosis = build_filter_diagnostics(raw_items, config, "live", "live", _source_summary(raw_items), [])

    assert diagnosis["preset_id"] == "community_exploration"
    assert diagnosis["source_type_diagnostics"]["hacker_news"]["kept_count"] == 1
    assert diagnosis["source_type_diagnostics"]["devto"]["kept_count"] == 1
    assert "community_supplement" in " ".join(diagnosis["suggested_actions"])


def test_diagnose_filtering_command_generates_outputs(monkeypatch, project_root):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "signalpilot",
            "--diagnose-filtering",
            "--mode",
            "mock",
            "--preset",
            "ai_coding_tools",
        ],
    )

    main()

    diagnosis = load_json(project_root / "data" / "generated" / "filter_diagnostics.json")
    assert diagnosis["requested_mode"] == "mock"
    assert (project_root / "reports" / "filter_diagnostics.md").exists()
    assert (project_root / "web" / "filter_diagnostics.json").exists()


def test_fallback_filter_diagnostics_not_formal(project_root):
    config = _preset_config(project_root)

    diagnosis = build_filter_diagnostics([], config, "live", "live_fetch_failed", {}, ["network failed"])

    assert diagnosis["formal_diagnosis_success"] is False
    assert diagnosis["generated_from_fallback"] is True
    assert diagnosis["warnings"] == ["network failed"]


def _preset_config(project_root):
    config = load_config(project_root)
    return apply_filter_preset(config, get_filter_preset(project_root, "ai_coding_tools"))


def _raw(raw_id, source_type, source_name, title, tags, category, credibility):
    return RawItem(
        raw_id=raw_id,
        source_id=f"src_{source_type}",
        source_name=source_name,
        source_type=source_type,
        source_url="https://example.com",
        title=title,
        url=f"https://example.com/{raw_id}",
        published_at="2026-06-05T00:00:00+00:00",
        fetched_at="2026-06-05T00:00:00+00:00",
        raw_content=title,
        raw_excerpt=title,
        author=None,
        language="en",
        tags=tags,
        metadata={
            "category": category,
            "source_credibility": credibility,
            "source_trust_level": "medium",
        },
    )


def _source_summary(raw_items):
    counts = {}
    for item in raw_items:
        counts[item.source_type] = counts.get(item.source_type, 0) + 1
    return {
        "enabled_sources": sorted(counts),
        "successful_sources": sorted(counts),
        "failed_sources": [],
        "source_counts": counts,
    }
