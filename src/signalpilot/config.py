"""Configuration helpers for the local SignalPilot pipeline."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def load_config(project_root: Path) -> dict[str, Any]:
    load_env_file(project_root)
    config_path = project_root / "data" / "config.example.json"
    return load_json(config_path)


def get_monitoring_topic(config: dict[str, Any]) -> str:
    return config.get("project", {}).get("monitoring_topic", "AI coding tools")


def get_mock_model(config: dict[str, Any]) -> str:
    ai_config = config.get("ai", {})
    return ai_config.get("mock_model") or ai_config.get("model", "mock-signalpilot-v1")


def get_ai_config(config: dict[str, Any], override_mode: str | None = None) -> dict[str, Any]:
    ai_config = dict(config.get("ai", {}))
    ai_config.setdefault("mode", "mock")
    ai_config.setdefault("provider", "wanfeng")
    ai_config.setdefault("model", "gpt-5.5")
    ai_config.setdefault("api_key_env", "WANFENG_API_KEY")
    ai_config.setdefault("endpoint_url", "")
    ai_config.setdefault("api_style", "")
    ai_config.setdefault("timeout_seconds", 30)
    ai_config.setdefault("request_timeout_seconds", ai_config.get("timeout_seconds", 30))
    ai_config.setdefault("analysis_concurrency", 2)
    ai_config.setdefault("throttle_sec", 0.0)
    ai_config.setdefault("max_retries", 1)
    ai_config.setdefault("retry_backoff_seconds", 2.0)
    ai_config.setdefault("fail_fast_on_api_error", False)
    ai_config.setdefault("debug_max_api_items", None)
    ai_config.setdefault("fallback_to_mock", True)
    ai_config.setdefault("mock_model", "mock-signalpilot-v1")
    if override_mode:
        ai_config["mode"] = override_mode
    return ai_config


def get_runtime_mode(config: dict[str, Any]) -> str:
    return config.get("runtime", {}).get("mode", "mock")


def get_rss_sources(config: dict[str, Any]) -> list[dict[str, Any]]:
    sources = config.get("sources", {})
    if isinstance(sources, dict) and "rss_sources" in sources:
        return sources["rss_sources"]
    if "rss_sources" in config:
        return config["rss_sources"]
    return [source for source in config.get("sources", []) if source.get("type") == "rss"]


def get_hacker_news_config(config: dict[str, Any]) -> dict[str, Any]:
    sources = config.get("sources", {})
    if isinstance(sources, dict):
        return dict(sources.get("hacker_news", {}))
    return dict(config.get("hacker_news", {}))


def get_devto_config(config: dict[str, Any]) -> dict[str, Any]:
    sources = config.get("sources", {})
    if isinstance(sources, dict):
        return dict(sources.get("devto", {}))
    return dict(config.get("devto", {}))


def load_env_file(project_root: Path) -> None:
    env_path = project_root / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value
