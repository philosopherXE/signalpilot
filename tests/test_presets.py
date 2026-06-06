from __future__ import annotations

import pytest

from src.signalpilot.config import load_config, load_json
from src.signalpilot.presets import (
    PresetError,
    apply_filter_preset,
    compare_filter_presets,
    get_filter_preset,
    load_filter_presets,
)
from src.signalpilot.pipeline import run_pipeline


def test_load_filter_presets(project_root):
    presets = load_filter_presets(project_root)

    assert {preset["id"] for preset in presets} >= {
        "broad_watch",
        "ai_coding_tools",
        "product_ops",
        "community_exploration",
    }
    assert all("filtering" in preset for preset in presets)


def test_community_exploration_preset_is_supplemental(project_root):
    ai_coding_tools = get_filter_preset(project_root, "ai_coding_tools")
    community = get_filter_preset(project_root, "community_exploration")

    assert community["filtering"]["require_keyword_match"] is False
    assert community["filtering"]["min_source_credibility"] <= ai_coding_tools["filtering"]["min_source_credibility"]
    assert community["filtering"]["source_weighting"]["hacker_news"] >= 1.0
    assert community["filtering"]["source_weighting"]["devto"] >= 1.0
    assert ai_coding_tools["filtering"]["require_keyword_match"] is True
    assert ai_coding_tools["filtering"]["max_items_before_ai"] == 25


def test_preset_overrides_default_filtering(project_root):
    config = load_config(project_root)
    preset = get_filter_preset(project_root, "ai_coding_tools")

    updated = apply_filter_preset(config, preset)

    assert updated["filtering"]["require_keyword_match"] is True
    assert updated["filtering"] != config["filtering"]
    assert updated["active_preset"]["preset_id"] == "ai_coding_tools"


def test_unknown_preset_raises_clear_error(project_root):
    with pytest.raises(PresetError, match="Unknown filtering preset"):
        get_filter_preset(project_root, "not_real")


def test_run_summary_contains_preset_info(project_root):
    outputs = run_pipeline(project_root, mode="mock", ai_mode="mock", preset_id="broad_watch")
    report = load_json(outputs["trend_report"])

    assert report["run_summary"]["preset_id"] == "broad_watch"
    assert report["run_summary"]["preset_name"] == "宽松观察"
    assert report["run_summary"]["filtering"]["preset"]["preset_id"] == "broad_watch"


def test_without_preset_keeps_default_behavior(project_root):
    outputs = run_pipeline(project_root, mode="mock", ai_mode="mock")
    report = load_json(outputs["trend_report"])

    assert report["run_summary"]["preset_id"] == "default"
    assert report["run_summary"]["preset_name"] == "默认筛选策略"


def test_compare_presets_generates_outputs(project_root):
    comparison = compare_filter_presets(project_root)

    markdown = project_root / "reports" / "preset_comparison.md"
    json_path = project_root / "data" / "generated" / "preset_comparison.json"
    web_path = project_root / "web" / "preset_comparison.json"

    assert markdown.exists()
    assert json_path.exists()
    assert web_path.exists()
    assert comparison["presets_compared"] >= 4
    assert "community_exploration" in {result["preset_id"] for result in comparison["results"]}
    assert all("top_signal_titles" in result for result in comparison["results"])
    assert "community_exploration" in comparison["summary"]
    assert "宽松观察" in markdown.read_text(encoding="utf-8")
