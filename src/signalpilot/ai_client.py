"""Real AI API client and output validation for SignalPilot."""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any, Callable

from .models import NormalizedItem, ProcessedSignal


class AIClientError(RuntimeError):
    """Base error for AI API failures."""


class MissingAPIKeyError(AIClientError):
    """Raised when the configured API key environment variable is missing."""


class AIResponseError(AIClientError):
    """Raised when the provider response cannot be parsed into a signal."""


HttpPost = Callable[[str, dict[str, str], dict[str, Any], int], dict[str, Any]]


def process_item_with_api(
    item: NormalizedItem,
    index: int,
    ai_config: dict[str, Any],
    http_post: HttpPost | None = None,
    warnings: list[str] | None = None,
) -> ProcessedSignal:
    provider = str(ai_config.get("provider", "wanfeng")).lower()
    model = str(ai_config.get("model", "gpt-5.5"))
    api_key_env = str(ai_config.get("api_key_env", "WANFENG_API_KEY"))
    timeout = int(ai_config.get("request_timeout_seconds", ai_config.get("timeout_seconds", 30)))
    endpoint_url = str(ai_config.get("endpoint_url", ""))
    api_style = str(ai_config.get("api_style", "")).lower()
    api_key = os.environ.get(api_key_env)
    if not api_key:
        raise MissingAPIKeyError(f"Missing API key environment variable: {api_key_env}")

    started = time.perf_counter()
    safe_endpoint_url = _safe_endpoint_url(provider, model, endpoint_url, api_style)
    try:
        prompt = build_signal_prompt(item)
        caller = http_post or _http_post_json
        if provider == "gemini":
            response_text = _call_gemini(model, api_key, prompt, timeout, caller, endpoint_url)
        elif provider == "deepseek":
            response_text = _call_openai_compatible_chat(
                provider=provider,
                model=model,
                api_key=api_key,
                prompt=prompt,
                timeout=timeout,
                http_post=caller,
                endpoint_url=endpoint_url or "https://api.deepseek.com/chat/completions",
            )
        elif provider == "openai":
            response_text = _call_openai(
                model=model,
                api_key=api_key,
                prompt=prompt,
                timeout=timeout,
                http_post=caller,
                endpoint_url=endpoint_url,
                api_style=api_style,
            )
        elif provider == "wanfeng":
            response_text = _call_wanfeng(
                model=model,
                api_key=api_key,
                prompt=prompt,
                timeout=timeout,
                http_post=caller,
                endpoint_url=endpoint_url,
                api_style=api_style,
            )
        else:
            raise AIClientError(f"Unsupported AI provider: {provider}")
    except Exception:
        raise

    parsed = parse_ai_json(response_text)
    signal = build_processed_signal_from_ai(
        item,
        index,
        parsed,
        provider,
        model,
        warnings=warnings,
        endpoint_url=safe_endpoint_url,
    )
    signal.processor["api_success"] = True
    signal.processor["api_error_short"] = ""
    signal.processor["elapsed_ms"] = round((time.perf_counter() - started) * 1000)
    return signal


def build_signal_prompt(item: NormalizedItem) -> str:
    return f"""
You are SignalPilot, a product intelligence analyst.

Analyze the following information item for product managers and industry researchers.
Return JSON only. No markdown.
Write all human-facing fields in natural Simplified Chinese.
Do not mention resumes, interviews, demos, portfolios, or that this is a sample project.
Make the judgement concrete: name the affected user, workflow, product decision, or market movement when possible.
Use score differentiation. Reserve total scores above 32 for signals with clear product impact, source evidence, and a concrete follow-up path.
The follow-up action must be executable by a PM within 1-3 days, such as adding an item to a competitor matrix, checking adoption evidence, or interviewing a specific user group.
Stay inside the evidence. Do not invent features, metrics, launches, users, or market claims that are not present in the item.
Separate facts, inferences, and recommendations: summary should state what happened; why_it_matters and impact may explain implications; suggested_follow_up should be an action, not a conclusion.
If the evidence is thin, indirect, low-relevance, or mostly keyword overlap, lower confidence and avoid high scores.
For low-evidence or low-relevance content, keep total score below 28 unless the item contains a clear product/user impact and a practical follow-up.
The summary should answer in order: what happened, which target user/product workflow may be affected, and why it deserves attention.

Required JSON schema:
{{
  "score": {{
    "relevance": 0-10,
    "importance": 0-10,
    "novelty": 0-10,
    "actionability": 0-10,
    "total": 0-40
  }},
  "category": "product_update | market_signal | competitor_move | policy_or_regulation | funding_or_business | technology_trend | user_need | other",
  "summary": "one concise Simplified Chinese summary, no more than 40 Chinese characters",
  "key_points": ["2-3 specific Simplified Chinese bullet points"],
  "why_it_matters": "why a product or operation owner should care, in Simplified Chinese",
  "impact": "specific user, workflow, or market impact, in Simplified Chinese",
  "confidence": "high | medium | low",
  "suggested_follow_up": "one concrete PM follow-up action in Simplified Chinese",
  "trend_tags": ["short lowercase tags such as agentic_coding, pricing, developer_workflow"]
}}

Keep the original title, source, URL, and language context unchanged. Your Chinese fields are interpretation, not a replacement translation.

Title: {item.title}
Source: {item.source.get("name", "")}
Source credibility: {item.source.get("credibility", 0.7)} ({item.source.get("trust_level", "medium")})
URL: {item.url}
Topic tags: {", ".join(item.topic_tags)}
Keywords: {", ".join(item.keywords)}
Content preview: {item.content_preview}
Content: {item.content[:2500]}
""".strip()


def parse_ai_json(text: str) -> dict[str, Any]:
    cleaned = _strip_json_fences(text)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as error:
        raise AIResponseError(f"AI response is not valid JSON: {error}") from error
    if not isinstance(data, dict):
        raise AIResponseError("AI response JSON must be an object.")
    return data


def build_processed_signal_from_ai(
    item: NormalizedItem,
    index: int,
    data: dict[str, Any],
    provider: str,
    model: str,
    warnings: list[str] | None = None,
    endpoint_url: str = "",
) -> ProcessedSignal:
    warnings = warnings if warnings is not None else []
    warning_prefix = f"AI output quality warning for {item.item_id}:"
    scores = _normalize_scores(data.get("score", data.get("scores", {})), warnings, warning_prefix)
    category = _normalize_category(data.get("category"), warnings, warning_prefix)
    confidence = _normalize_confidence(data.get("confidence"), warnings, warning_prefix)

    summary = _text(data.get("summary"))
    if not summary:
        warnings.append(f"{warning_prefix} summary missing; default summary used.")
        summary = f"{item.source['name']} 提供了一条值得关注的产品情报信号。"

    impact = _text(data.get("impact") or data.get("user_impact"))
    if not impact:
        warnings.append(f"{warning_prefix} impact missing; default impact used.")
        impact = "需要结合用户场景继续评估影响。"

    why_it_matters = _text(data.get("why_it_matters"))
    if not why_it_matters:
        warnings.append(f"{warning_prefix} why_it_matters missing; default explanation used.")
        why_it_matters = "这条信息可能影响产品方向、竞品判断或用户需求优先级。"

    follow_up = _text(data.get("suggested_follow_up"))
    if not follow_up:
        warnings.append(f"{warning_prefix} suggested_follow_up missing; default follow-up used.")
        follow_up = "加入下一次产品情报复盘。"

    trend_tags = _normalize_string_list(data.get("trend_tags")) or ["api_signal"]
    key_points = _normalize_string_list(data.get("key_points")) or [summary, impact]

    return ProcessedSignal(
        signal_id=f"sig_{index:03d}",
        item_id=item.item_id,
        title=item.title,
        url=item.url,
        source={
            "source_id": item.source["source_id"],
            "name": item.source["name"],
            "type": item.source["type"],
            "category": item.source.get("category", ""),
            "credibility": item.source.get("credibility", 0.7),
            "trust_level": item.source.get("trust_level", "medium"),
        },
        category=category,
        priority=_priority(scores["total"]),
        scores=scores,
        summary=summary,
        key_points=key_points[:3],
        why_it_matters=why_it_matters,
        user_impact=impact,
        suggested_follow_up=follow_up,
        trend_tags=trend_tags[:5],
        processed_at=datetime.now(timezone.utc).isoformat(),
        processor={
            "mode": "api",
            "provider": provider,
            "model": model,
            "confidence": confidence,
            "endpoint_url": endpoint_url,
        },
        original_title=item.title,
        original_excerpt=item.content_preview,
        zh_summary=summary,
        zh_impact=impact,
        zh_suggested_follow_up=follow_up,
        matched_keywords=item.matched_keywords,
        relevance_score=item.relevance_score,
        source_weight=item.source_weight,
    )


def _call_gemini(
    model: str,
    api_key: str,
    prompt: str,
    timeout: int,
    http_post: HttpPost,
    endpoint_url: str = "",
) -> str:
    endpoint = endpoint_url or "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    url = endpoint.format(model=model)
    separator = "&" if "?" in url else "?"
    url = f"{url}{separator}key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "response_mime_type": "application/json",
        },
    }
    data = http_post(url, {"Content-Type": "application/json"}, payload, timeout)
    try:
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError) as error:
        raise AIResponseError("Gemini response did not contain candidates[0].content.parts[0].text.") from error


def _call_openai_compatible_chat(
    provider: str,
    model: str,
    api_key: str,
    prompt: str,
    timeout: int,
    http_post: HttpPost,
    endpoint_url: str,
) -> str:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "Return JSON only for product intelligence analysis."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
    }
    data = http_post(
        endpoint_url,
        {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        payload,
        timeout,
    )
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as error:
        raise AIResponseError(f"{provider} response did not contain choices[0].message.content.") from error


def _call_openai(
    model: str,
    api_key: str,
    prompt: str,
    timeout: int,
    http_post: HttpPost,
    endpoint_url: str,
    api_style: str,
) -> str:
    style = api_style or "responses"
    if style == "responses":
        return _call_openai_responses(
            model=model,
            api_key=api_key,
            prompt=prompt,
            timeout=timeout,
            http_post=http_post,
            endpoint_url=endpoint_url or "https://api.openai.com/v1/responses",
        )
    if style == "chat_completions":
        return _call_openai_compatible_chat(
            provider="openai",
            model=model,
            api_key=api_key,
            prompt=prompt,
            timeout=timeout,
            http_post=http_post,
            endpoint_url=endpoint_url or "https://api.openai.com/v1/chat/completions",
        )
    raise AIClientError(f"Unsupported OpenAI api_style: {api_style}")


def _call_wanfeng(
    model: str,
    api_key: str,
    prompt: str,
    timeout: int,
    http_post: HttpPost,
    endpoint_url: str,
    api_style: str,
) -> str:
    style = api_style or "responses"
    if style == "responses":
        return _call_openai_responses(
            model=model,
            api_key=api_key,
            prompt=prompt,
            timeout=timeout,
            http_post=http_post,
            endpoint_url=endpoint_url or "https://api.wanfeng.me/v1/responses",
        )
    if style == "chat_completions":
        return _call_openai_compatible_chat(
            provider="wanfeng",
            model=model,
            api_key=api_key,
            prompt=prompt,
            timeout=timeout,
            http_post=http_post,
            endpoint_url=endpoint_url or "https://api.wanfeng.me/v1/chat/completions",
        )
    raise AIClientError(f"Unsupported Wanfeng api_style: {api_style}")


def _call_openai_responses(
    model: str,
    api_key: str,
    prompt: str,
    timeout: int,
    http_post: HttpPost,
    endpoint_url: str,
) -> str:
    payload = {
        "model": model,
        "input": [
            {
                "role": "system",
                "content": [{"type": "input_text", "text": "Return JSON only for product intelligence analysis."}],
            },
            {
                "role": "user",
                "content": [{"type": "input_text", "text": prompt}],
            },
        ],
        "text": {"format": {"type": "json_object"}},
    }
    data = http_post(
        endpoint_url,
        {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        payload,
        timeout,
    )
    text = _extract_openai_response_text(data)
    if text:
        return text
    raise AIResponseError("OpenAI responses output did not contain text content.")


def _extract_openai_response_text(data: dict[str, Any]) -> str:
    direct = data.get("output_text")
    if isinstance(direct, str) and direct.strip():
        return direct
    output = data.get("output")
    if isinstance(output, list):
        for item in output:
            if not isinstance(item, dict):
                continue
            content = item.get("content")
            if not isinstance(content, list):
                continue
            for part in content:
                if not isinstance(part, dict):
                    continue
                text = part.get("text")
                if isinstance(text, str) and text.strip():
                    return text
    return ""


def _http_post_json(url: str, headers: dict[str, str], payload: dict[str, Any], timeout: int) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
    except TimeoutError as error:
        raise AIClientError(f"AI provider network timeout after {timeout}s.") from error
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise AIClientError(f"AI provider HTTP {error.code}: {_summarize_http_error(error.code, detail)}") from error
    except urllib.error.URLError as error:
        raise AIClientError(f"AI provider network error: {error.reason}") from error
    try:
        return json.loads(raw)
    except json.JSONDecodeError as error:
        raise AIResponseError(f"AI provider returned non-JSON HTTP body: {error}") from error


def _summarize_http_error(code: int, detail: str) -> str:
    lowered = detail.lower()
    if code == 429 or "quota" in lowered or "rate" in lowered:
        return "quota or rate limit exceeded; enable fallback or wait for provider quota reset."
    if code in {401, 403} or "api key" in lowered or "permission" in lowered:
        return "authentication or permission failed; check API key and provider settings."
    if code >= 500:
        return "provider service error; retry later or use mock fallback."
    compact = " ".join(detail.split())
    return compact[:180]


def _safe_endpoint_url(provider: str, model: str, endpoint_url: str, api_style: str) -> str:
    if endpoint_url:
        return endpoint_url.format(model=model)
    if provider == "openai" and (api_style or "responses") == "responses":
        return "https://api.openai.com/v1/responses"
    if provider == "openai":
        return "https://api.openai.com/v1/chat/completions"
    if provider == "wanfeng" and (api_style or "responses") == "responses":
        return "https://api.wanfeng.me/v1/responses"
    if provider == "wanfeng":
        return "https://api.wanfeng.me/v1/chat/completions"
    if provider == "deepseek":
        return "https://api.deepseek.com/chat/completions"
    if provider == "gemini":
        return f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    return ""


def _strip_json_fences(text: str) -> str:
    stripped = text.strip()
    fence_match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", stripped, re.DOTALL | re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start >= 0 and end > start:
        return stripped[start : end + 1]
    return stripped


def _normalize_scores(
    raw_score: Any,
    warnings: list[str] | None = None,
    warning_prefix: str = "AI output quality warning:",
) -> dict[str, int]:
    warnings = warnings if warnings is not None else []
    if isinstance(raw_score, dict):
        for key in ["relevance", "importance", "novelty", "actionability"]:
            if key not in raw_score:
                warnings.append(f"{warning_prefix} score.{key} missing; default value used.")
            elif not _is_number_in_range(raw_score.get(key), 0, 10):
                warnings.append(f"{warning_prefix} score.{key} out of 0-10 range; value clipped.")
        if "total" in raw_score and not _is_number_in_range(raw_score.get("total"), 0, 40):
            warnings.append(f"{warning_prefix} score.total out of 0-40 range; value clipped.")
        scores = {
            "relevance": _bounded_int(raw_score.get("relevance", 6)),
            "importance": _bounded_int(raw_score.get("importance", 6)),
            "novelty": _bounded_int(raw_score.get("novelty", 6)),
            "actionability": _bounded_int(raw_score.get("actionability", 6)),
        }
        raw_total = raw_score.get("total")
    else:
        warnings.append(f"{warning_prefix} score object missing; total or default score used.")
        total = _bounded_int(raw_score, minimum=0, maximum=40, default=24)
        base = max(1, round(total / 4))
        scores = {
            "relevance": min(base, 10),
            "importance": min(base, 10),
            "novelty": min(base, 10),
            "actionability": _bounded_int(total - min(base, 10) * 3),
        }
        raw_total = total

    total_score = _bounded_int(raw_total, minimum=0, maximum=40, default=sum(scores.values()))
    scores["total"] = total_score
    return scores


def _bounded_int(value: Any, minimum: int = 0, maximum: int = 10, default: int = 6) -> int:
    try:
        number = int(round(float(value)))
    except (TypeError, ValueError):
        number = default
    return max(minimum, min(maximum, number))


def _normalize_category(
    value: Any,
    warnings: list[str] | None = None,
    warning_prefix: str = "AI output quality warning:",
) -> str:
    warnings = warnings if warnings is not None else []
    category = str(value or "").strip()
    allowed = {
        "product_update",
        "market_signal",
        "competitor_move",
        "policy_or_regulation",
        "funding_or_business",
        "technology_trend",
        "user_need",
        "other",
    }
    if category in allowed:
        return category
    warnings.append(f"{warning_prefix} category missing or invalid; defaulted to other.")
    return "other"


def _normalize_confidence(
    value: Any,
    warnings: list[str] | None = None,
    warning_prefix: str = "AI output quality warning:",
) -> str:
    warnings = warnings if warnings is not None else []
    confidence = str(value or "").strip().lower()
    if confidence in {"high", "medium", "low"}:
        return confidence
    warnings.append(f"{warning_prefix} confidence missing or invalid; defaulted to medium.")
    return "medium"


def _is_number_in_range(value: Any, minimum: int, maximum: int) -> bool:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return False
    return minimum <= number <= maximum


def _normalize_string_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [_text(item) for item in value if _text(item)]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def _text(value: Any) -> str:
    return str(value).strip() if value is not None else ""


def _priority(total_score: int) -> str:
    if total_score >= 32:
        return "high"
    if total_score >= 26:
        return "medium"
    return "low"
