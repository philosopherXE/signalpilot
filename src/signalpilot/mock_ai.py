"""Explainable mock AI logic for scoring, classification, and summaries."""

from __future__ import annotations

from datetime import datetime, timezone

from .models import NormalizedItem, ProcessedSignal


KEYWORD_RULES = {
    "agentic_coding": ["agent", "workspace", "multi-file", "workflow", "pull request"],
    "developer_workflow": ["repository", "review", "test", "merge", "diff"],
    "local_models": ["local", "lightweight", "latency", "model"],
    "pricing": ["pricing", "usage", "premium", "context", "plan"],
    "non_technical_users": ["founder", "non-technical", "plain-language", "scaffolding"],
}


SOURCE_IMPORTANCE = {
    "OpenAI Blog": 2,
    "GitHub Blog": 2,
    "Cursor Changelog": 2,
    "Google AI Blog": 1,
    "Product Hunt": 1,
    "SaaS Weekly": 1,
}


def process_item(item: NormalizedItem, index: int, model: str, analysis_mode: str = "mock") -> ProcessedSignal:
    text = f"{item.title} {item.content} {' '.join(item.keywords)}".lower()
    trend_tags = _detect_trend_tags(text)
    category = _classify(text, item.source.get("name", ""), trend_tags)
    scores = _score(item, text, trend_tags, analysis_mode=analysis_mode)
    priority = _priority(scores["total"])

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
        priority=priority,
        scores=scores,
        summary=_summary(item, category, trend_tags),
        key_points=_key_points(item, category, trend_tags),
        why_it_matters=_why_it_matters(category, trend_tags),
        user_impact=_user_impact(category, trend_tags),
        suggested_follow_up=_follow_up(item, category, trend_tags),
        trend_tags=trend_tags,
        processed_at=datetime.now(timezone.utc).isoformat(),
        processor={"mode": analysis_mode, "model": model},
        original_title=item.title,
        original_excerpt=item.content_preview,
        zh_summary=_summary(item, category, trend_tags),
        zh_impact=_user_impact(category, trend_tags),
        zh_suggested_follow_up=_follow_up(item, category, trend_tags),
        matched_keywords=item.matched_keywords,
        relevance_score=item.relevance_score,
        source_weight=item.source_weight,
    )


def _detect_trend_tags(text: str) -> list[str]:
    tags: list[str] = []
    for tag, keywords in KEYWORD_RULES.items():
        if any(keyword in text for keyword in keywords):
            tags.append(tag)
    return tags or ["general_signal"]


def _classify(text: str, source_name: str, trend_tags: list[str]) -> str:
    if "github" in source_name.lower() or "copilot" in text:
        return "competitor_move"
    if "pricing" in trend_tags:
        return "market_signal"
    if "non_technical_users" in trend_tags:
        return "user_need"
    if "local_models" in trend_tags:
        return "technology_trend"
    if "openai" in text or "cursor" in text or "workspace" in text:
        return "product_update"
    return "other"


def _score(item: NormalizedItem, text: str, trend_tags: list[str], analysis_mode: str = "mock") -> dict[str, int]:
    relevance = 6
    if "coding" in text or "developer" in text or "code" in text:
        relevance += 2
    if "agentic_coding" in trend_tags:
        relevance += 1
    if "AI coding tools" in item.topic_tags:
        relevance += 1

    importance = 5 + SOURCE_IMPORTANCE.get(item.source.get("name", ""), 0)
    if {"agentic_coding", "developer_workflow"} & set(trend_tags):
        importance += 2
    if "pricing" in trend_tags:
        importance += 1

    novelty = 5
    if any(word in text for word in ["new", "introduces", "releases", "expands", "improves", "shift"]):
        novelty += 2
    if "local_models" in trend_tags or "non_technical_users" in trend_tags:
        novelty += 1

    actionability = 5
    if any(tag in trend_tags for tag in ["pricing", "developer_workflow", "non_technical_users"]):
        actionability += 2
    if "agentic_coding" in trend_tags:
        actionability += 1
    if "diff" in text or "review" in text:
        actionability += 1
    if _is_generic_match(item):
        actionability -= 2
        importance -= 1
    if item.relevance_score < 1.2:
        relevance -= 2
        actionability -= 1
    if not item.matched_keywords:
        relevance -= 2
        importance -= 1
        actionability -= 2
    if float(item.source.get("credibility", 0.7)) < 0.65:
        importance -= 1

    scores = {
        "relevance": _bounded_score(relevance),
        "importance": _bounded_score(importance),
        "novelty": _bounded_score(novelty),
        "actionability": _bounded_score(actionability),
    }
    scores["total"] = sum(scores.values())
    if _should_cap_priority(item):
        scores["total"] = min(scores["total"], 30)
    if analysis_mode in {"data_fallback_mock", "api_fallback_mock"}:
        scores = _apply_fallback_conservative_cap(scores, item, trend_tags)
    return scores


def _priority(total_score: int) -> str:
    if total_score >= 32:
        return "high"
    if total_score >= 26:
        return "medium"
    return "low"


def _summary(item: NormalizedItem, category: str, trend_tags: list[str]) -> str:
    title_text = item.title.lower()
    if "cursor" in title_text and "multi-file" in title_text:
        return "Cursor 强化多文件 agent 编辑和 diff 预览，影响开发者对 AI 改动可控性的判断。"
    if "pull request" in title_text or "pr" in title_text:
        return "GitHub Copilot 将能力延伸到 PR 自动化，可能影响代码评审和合并工作流。"
    if "lightweight" in title_text or "local" in title_text:
        return "轻量代码模型指向更低延迟的本地开发体验，值得观察模型路由和隐私诉求。"
    if "agentic_coding" in trend_tags:
        return f"{item.source['name']} 释放出 AI 编程工具向工作流级任务执行演进的信号。"
    if "local_models" in trend_tags:
        return "轻量代码模型可能让更快、更低成本的开发流程变得可行。"
    if "non_technical_users" in trend_tags:
        return "AI 编程工具正在从专业开发者扩展到非技术构建者。"
    if category == "market_signal":
        return "AI 开发者工具正在尝试与 agent 用量和高级能力绑定的定价方式。"
    return f"{item.source['name']} 提供了一条值得跟踪的 AI 编程工具市场信号。"


def _key_points(item: NormalizedItem, category: str, trend_tags: list[str]) -> list[str]:
    points = [item.content_preview.rstrip(".") + "."]
    if "agentic_coding" in trend_tags:
        points.append("产品方向正在从代码建议转向任务承接。")
    elif "local_models" in trend_tags:
        points.append("延迟、隐私和成本可能成为更强的产品差异点。")
    elif "non_technical_users" in trend_tags:
        points.append("新手用户需要脚手架、解释和部署引导。")
    elif category == "market_signal":
        points.append("定价设计可能影响 agent 的采用率和使用深度。")
    else:
        points.append("该条目可作为辅助市场信号继续观察。")
    return points


def _why_it_matters(category: str, trend_tags: list[str]) -> str:
    if "agentic_coding" in trend_tags:
        return "产品负责人需要用任务完成率、信任控制和集成深度来评估 AI 编程工具。"
    if "local_models" in trend_tags:
        return "模型速度和部署方式会影响开发者体验，也会影响企业采用意愿。"
    if "non_technical_users" in trend_tags:
        return "市场可能分化为专家开发工具和面向新手的引导式构建工具。"
    if category == "market_signal":
        return "在推理成本波动的 AI 工具中，定价和包装是核心产品杠杆。"
    return "该信号有助于维持对 AI 开发者工具市场的最新判断。"


def _user_impact(category: str, trend_tags: list[str]) -> str:
    if "agentic_coding" in trend_tags:
        return "开发者可能会期待 AI 工具理解仓库上下文，并完成多步骤任务。"
    if "local_models" in trend_tags:
        return "用户可能会期待常规编码任务响应更快，并拥有更注重隐私的模型选项。"
    if "non_technical_users" in trend_tags:
        return "非技术用户可能需要更清晰的构建、调试和部署引导。"
    if category == "market_signal":
        return "用户在依赖 agent 前，可能需要成本预估、用量限制和更清晰的价值指标。"
    return "用户会受益于更清晰的产品对比和更简单的决策支持。"


def _follow_up(item: NormalizedItem, category: str, trend_tags: list[str]) -> str:
    title_text = item.title.lower()
    if "cursor" in title_text and "multi-file" in title_text:
        return "在竞品表中补充 Cursor 多文件编辑、diff 预览和回滚控制，并抽查 3 个开发者对可控性的担忧。"
    if "pull request" in title_text or "pr" in title_text:
        return "记录 GitHub Copilot 在 PR 摘要、评审建议和测试推荐上的覆盖范围，并对比团队现有评审流程。"
    if "lightweight" in title_text or "local" in title_text:
        return "验证该模型是否支持本地/低延迟场景，并记录其对隐私、成本和响应速度的产品影响。"
    return _specific_follow_up(category, trend_tags)


def _specific_follow_up(category: str, trend_tags: list[str]) -> str:
    if "agentic_coding" in trend_tags:
        return "对比 OpenAI、GitHub Copilot、Cursor 和 Google 在工作流覆盖上的差异。"
    if "local_models" in trend_tags:
        return "跟踪 AI 编程工具是否提供模型路由、本地模式或延迟控制。"
    if "non_technical_users" in trend_tags:
        return "访谈新手构建者，确认脚手架、调试和部署环节的阻塞点。"
    if category == "market_signal":
        return "建立价格对比矩阵，记录 agent 运行次数、上下文长度和高级模型权限。"
    return "加入下一次周度情报复盘，并观察是否出现重复信号。"


def _bounded_score(value: int) -> int:
    return max(1, min(value, 10))


def _is_generic_match(item: NormalizedItem) -> bool:
    generic_keywords = {"AI", "agent", "developer tools", "product"}
    matched = set(item.matched_keywords)
    return bool(matched) and matched.issubset(generic_keywords) and item.relevance_score < 1.35


def _should_cap_priority(item: NormalizedItem) -> bool:
    return (
        not item.matched_keywords
        or item.relevance_score < 1.2
        or float(item.source.get("credibility", 0.7)) < 0.65
    )


def _apply_fallback_conservative_cap(
    scores: dict[str, int],
    item: NormalizedItem,
    trend_tags: list[str],
) -> dict[str, int]:
    capped_scores = dict(scores)
    if not _has_strong_fallback_evidence(item, capped_scores, trend_tags):
        capped_scores["total"] = min(capped_scores["total"], 31)
    else:
        capped_scores["total"] = min(capped_scores["total"], 33)
    return capped_scores


def _has_strong_fallback_evidence(
    item: NormalizedItem,
    scores: dict[str, int],
    trend_tags: list[str],
) -> bool:
    try:
        credibility = float(item.source.get("credibility", 0.7))
    except (TypeError, ValueError):
        credibility = 0.7
    return (
        bool(item.matched_keywords)
        and len(item.matched_keywords) >= 4
        and item.relevance_score >= 1.7
        and credibility >= 0.8
        and scores.get("actionability", 0) >= 8
        and len(trend_tags) >= 2
    )
