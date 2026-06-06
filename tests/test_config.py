from __future__ import annotations

from src.signalpilot.config import get_ai_config, get_mock_model, get_monitoring_topic, get_rss_sources, load_config


def test_config_example_can_be_loaded(project_root):
    config = load_config(project_root)

    assert config["project"]["name"] == "SignalPilot"
    assert get_monitoring_topic(config) == "AI coding tools"
    assert get_mock_model(config) == "mock-signalpilot-v1"
    assert config["ai"]["mode"] == "mock"
    assert config["ai"]["provider"] in {"wanfeng", "openai", "gemini", "deepseek"}
    assert config["ai"]["api_key_env"]
    assert config["ai"]["fallback_to_mock"] is True
    assert get_ai_config(config)["timeout_seconds"] > 0
    ai_config = get_ai_config(config)
    assert ai_config["request_timeout_seconds"] > 0
    assert ai_config["analysis_concurrency"] >= 1
    assert ai_config["throttle_sec"] >= 0
    assert ai_config["max_retries"] >= 0
    assert ai_config["retry_backoff_seconds"] >= 0
    assert ai_config["fail_fast_on_api_error"] is False
    assert "debug_max_api_items" in ai_config
    assert config["runtime"]["mode"] == "mock"
    assert "rss" in config["runtime"]["available_modes"]
    assert config["filtering"]["time_window_hours"] == 24
    rss_sources = get_rss_sources(config)
    assert len(rss_sources) >= 9
    required_fields = {"id", "name", "url", "category", "topics", "trust_level", "credibility", "enabled", "limit"}
    assert all(required_fields.issubset(source) for source in rss_sources)
    assert {"OpenAI Blog", "Google AI Blog", "GitHub Blog AI"}.issubset({source["name"] for source in rss_sources})
    assert "Simon Willison" in {source["name"] for source in rss_sources}
