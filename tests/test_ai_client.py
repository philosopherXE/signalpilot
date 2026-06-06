from __future__ import annotations

import pytest
import urllib.request

from src.signalpilot.ai_client import (
    AIClientError,
    AIResponseError,
    MissingAPIKeyError,
    build_signal_prompt,
    build_processed_signal_from_ai,
    parse_ai_json,
    process_item_with_api,
)
from src.signalpilot.pipeline import normalize_raw_item


def test_missing_api_key_is_clear(monkeypatch, raw_item):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    normalized = normalize_raw_item(raw_item, 1)

    with pytest.raises(MissingAPIKeyError) as error:
        process_item_with_api(
            normalized,
            1,
            {
                "provider": "gemini",
                "model": "gemini-1.5-flash",
                "api_key_env": "GEMINI_API_KEY",
                "timeout_seconds": 10,
            },
        )

    assert "GEMINI_API_KEY" in str(error.value)


def test_ai_json_can_be_parsed_from_fenced_response():
    parsed = parse_ai_json(
        """```json
        {"score": {"relevance": 8, "importance": 7, "novelty": 6, "actionability": 7, "total": 28}, "category": "market_signal"}
        ```"""
    )

    assert parsed["category"] == "market_signal"
    assert parsed["score"]["total"] == 28


def test_non_json_response_raises_response_error():
    with pytest.raises(AIResponseError):
        parse_ai_json("This is not JSON.")


def test_gemini_response_builds_processed_signal(monkeypatch, raw_item):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    normalized = normalize_raw_item(raw_item, 1)

    def fake_http_post(url, headers, payload, timeout):
        assert "generativelanguage.googleapis.com" in url
        return {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": """
                                {
                                  "score": {"relevance": 9, "importance": 8, "novelty": 7, "actionability": 8, "total": 32},
                                  "category": "product_update",
                                  "summary": "这是一个真实 API 返回格式的产品更新信号。",
                                  "key_points": ["产品方向更偏工作流", "需要关注信任机制"],
                                  "why_it_matters": "PM 需要关注工具是否能完成多步骤任务。",
                                  "impact": "用户可能提高对端到端自动化的期待。",
                                  "confidence": "high",
                                  "suggested_follow_up": "对比竞品的工作流覆盖范围。",
                                  "trend_tags": ["agentic_coding", "developer_workflow"]
                                }
                                """
                            }
                        ]
                    }
                }
            ]
        }

    signal = process_item_with_api(
        normalized,
        1,
        {
            "provider": "gemini",
            "model": "gemini-1.5-flash",
            "api_key_env": "GEMINI_API_KEY",
            "timeout_seconds": 10,
        },
        http_post=fake_http_post,
    )

    assert signal.signal_id == "sig_001"
    assert signal.processor["mode"] == "api"
    assert signal.processor["provider"] == "gemini"
    assert signal.scores["total"] == 32
    assert signal.summary


def test_deepseek_response_builds_processed_signal(monkeypatch, raw_item):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
    normalized = normalize_raw_item(raw_item, 1)

    def fake_http_post(url, headers, payload, timeout):
        assert "api.deepseek.com" in url
        assert headers["Authorization"].startswith("Bearer ")
        return {
            "choices": [
                {
                    "message": {
                        "content": """
                        {
                          "score": {"relevance": 8, "importance": 8, "novelty": 6, "actionability": 7, "total": 29},
                          "category": "competitor_move",
                          "summary": "DeepSeek 兼容接口返回了一条竞品动态。",
                          "impact": "用户可能比较不同工具的自动化能力。",
                          "confidence": "medium",
                          "suggested_follow_up": "补充竞品矩阵。",
                          "trend_tags": ["developer_workflow"]
                        }
                        """
                    }
                }
            ]
        }

    signal = process_item_with_api(
        normalized,
        1,
        {
            "provider": "deepseek",
            "model": "deepseek-chat",
            "api_key_env": "DEEPSEEK_API_KEY",
            "timeout_seconds": 10,
        },
        http_post=fake_http_post,
    )

    assert signal.processor["provider"] == "deepseek"
    assert signal.category == "competitor_move"
    assert signal.priority == "medium"


def test_openai_responses_provider_uses_configured_endpoint(monkeypatch, raw_item):
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    normalized = normalize_raw_item(raw_item, 1)

    def fake_http_post(url, headers, payload, timeout):
        assert url == "https://api.openai.com/v1/responses"
        assert headers["Authorization"] == "Bearer test-openai-key"
        assert payload["model"] == "gpt-5.5"
        assert payload["input"][1]["content"][0]["text"]
        return {
            "output_text": """
            {
              "score": {"relevance": 8, "importance": 7, "novelty": 7, "actionability": 8, "total": 30},
              "category": "technology_trend",
              "summary": "OpenAI 返回了一条中文产品情报解读。",
              "impact": "开发团队可能调整 AI 编码工作流。",
              "confidence": "medium",
              "suggested_follow_up": "补充竞品矩阵中的 OpenAI 能力变化。",
              "trend_tags": ["developer_workflow"]
            }
            """
        }

    signal = process_item_with_api(
        normalized,
        1,
        {
            "provider": "openai",
            "model": "gpt-5.5",
            "api_key_env": "OPENAI_API_KEY",
            "endpoint_url": "https://api.openai.com/v1/responses",
            "api_style": "responses",
            "timeout_seconds": 10,
        },
        http_post=fake_http_post,
    )

    assert signal.processor["provider"] == "openai"
    assert signal.processor["model"] == "gpt-5.5"
    assert signal.processor["endpoint_url"] == "https://api.openai.com/v1/responses"
    assert signal.original_title == normalized.title
    assert signal.zh_summary == signal.summary


def test_openai_chat_completions_provider_uses_configured_endpoint(monkeypatch, raw_item):
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    normalized = normalize_raw_item(raw_item, 1)

    def fake_http_post(url, headers, payload, timeout):
        assert url == "https://api.openai.com/v1/chat/completions"
        assert payload["model"] == "gpt-5.5"
        return {
            "choices": [
                {
                    "message": {
                        "content": """
                        {
                          "score": {"relevance": 7, "importance": 7, "novelty": 6, "actionability": 7, "total": 27},
                          "category": "product_update",
                          "summary": "Chat Completions 返回中文解读。",
                          "impact": "用户会比较不同编码助手的工作流覆盖。",
                          "confidence": "medium",
                          "suggested_follow_up": "检查产品路线图中的工作流覆盖差距。",
                          "trend_tags": ["developer_workflow"]
                        }
                        """
                    }
                }
            ]
        }

    signal = process_item_with_api(
        normalized,
        1,
        {
            "provider": "openai",
            "model": "gpt-5.5",
            "api_key_env": "OPENAI_API_KEY",
            "endpoint_url": "https://api.openai.com/v1/chat/completions",
            "api_style": "chat_completions",
            "timeout_seconds": 10,
        },
        http_post=fake_http_post,
    )

    assert signal.processor["provider"] == "openai"
    assert signal.processor["endpoint_url"] == "https://api.openai.com/v1/chat/completions"


def test_wanfeng_responses_provider_uses_configured_endpoint(monkeypatch, raw_item):
    monkeypatch.setenv("WANFENG_API_KEY", "test-wanfeng-key")
    normalized = normalize_raw_item(raw_item, 1)

    def fake_http_post(url, headers, payload, timeout):
        assert url == "https://api.wanfeng.me/v1/responses"
        assert headers["Authorization"] == "Bearer test-wanfeng-key"
        assert payload["model"] == "gpt-5.5"
        return {
            "output_text": """
            {
              "score": {"relevance": 8, "importance": 8, "novelty": 7, "actionability": 8, "total": 31},
              "category": "market_signal",
              "summary": "Wanfeng 返回了一条中文产品情报解读。",
              "impact": "产品团队可能重新评估 AI 编码工具路线。",
              "confidence": "medium",
              "suggested_follow_up": "补充竞品矩阵中的 Wanfeng 模型调用结果。",
              "trend_tags": ["developer_workflow"]
            }
            """
        }

    signal = process_item_with_api(
        normalized,
        1,
        {
            "provider": "wanfeng",
            "model": "gpt-5.5",
            "api_key_env": "WANFENG_API_KEY",
            "endpoint_url": "https://api.wanfeng.me/v1/responses",
            "api_style": "responses",
            "timeout_seconds": 10,
        },
        http_post=fake_http_post,
    )

    assert signal.processor["provider"] == "wanfeng"
    assert signal.processor["endpoint_url"] == "https://api.wanfeng.me/v1/responses"
    assert signal.summary


def test_wanfeng_chat_completions_provider_uses_configured_endpoint(monkeypatch, raw_item):
    monkeypatch.setenv("WANFENG_API_KEY", "test-wanfeng-key")
    normalized = normalize_raw_item(raw_item, 1)

    def fake_http_post(url, headers, payload, timeout):
        assert url == "https://api.wanfeng.me/v1/chat/completions"
        assert headers["Authorization"] == "Bearer test-wanfeng-key"
        assert payload["model"] == "gpt-5.5"
        return {
            "choices": [
                {
                    "message": {
                        "content": """
                        {
                          "score": {"relevance": 7, "importance": 7, "novelty": 6, "actionability": 7, "total": 27},
                          "category": "product_update",
                          "summary": "Wanfeng 兼容接口返回中文解读。",
                          "impact": "用户会比较不同编码助手的工作流覆盖。",
                          "confidence": "medium",
                          "suggested_follow_up": "检查产品路线图中的工作流覆盖差距。",
                          "trend_tags": ["developer_workflow"]
                        }
                        """
                    }
                }
            ]
        }

    signal = process_item_with_api(
        normalized,
        1,
        {
            "provider": "wanfeng",
            "model": "gpt-5.5",
            "api_key_env": "WANFENG_API_KEY",
            "endpoint_url": "https://api.wanfeng.me/v1/chat/completions",
            "api_style": "chat_completions",
            "timeout_seconds": 10,
        },
        http_post=fake_http_post,
    )

    assert signal.processor["provider"] == "wanfeng"
    assert signal.processor["endpoint_url"] == "https://api.wanfeng.me/v1/chat/completions"


def test_ai_output_quality_validation_clips_and_defaults(raw_item):
    normalized = normalize_raw_item(raw_item, 1)
    warnings = []

    signal = build_processed_signal_from_ai(
        normalized,
        1,
        {
            "score": {"relevance": 99, "importance": -3, "novelty": "bad"},
            "category": "",
            "summary": "",
            "confidence": "certain",
            "suggested_follow_up": "",
        },
        "gemini",
        "gemini-1.5-flash",
        warnings=warnings,
    )

    assert signal.scores["relevance"] == 10
    assert signal.scores["importance"] == 0
    assert signal.scores["novelty"] == 6
    assert signal.category == "other"
    assert signal.processor["confidence"] == "medium"
    assert signal.summary
    assert signal.suggested_follow_up
    assert any("score.relevance out of 0-10 range" in warning for warning in warnings)
    assert any("category missing or invalid" in warning for warning in warnings)
    assert any("summary missing" in warning for warning in warnings)


def test_prompt_contains_quality_tuning_requirements(raw_item):
    normalized = normalize_raw_item(raw_item, 1)

    prompt = build_signal_prompt(normalized)

    assert "Do not invent features" in prompt
    assert "Separate facts, inferences, and recommendations" in prompt
    assert "lower confidence" in prompt
    assert "1-3 days" in prompt
    assert "low-evidence or low-relevance" in prompt


def test_http_post_timeout_is_wrapped_as_ai_client_error(monkeypatch):
    def fake_urlopen(request, timeout):
        raise TimeoutError("The read operation timed out")

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)

    from src.signalpilot.ai_client import _http_post_json

    with pytest.raises(AIClientError) as error:
        _http_post_json("https://api.example.test", {"Content-Type": "application/json"}, {"ping": "pong"}, 1)

    assert "timeout" in str(error.value).lower()
