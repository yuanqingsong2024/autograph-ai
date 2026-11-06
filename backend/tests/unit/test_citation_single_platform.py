#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ACP-02：citation 服务层单平台辅助测试（当次 D-2/D-7 实跑口径钉住）

- FREE_TIER_PLATFORMS 独立白名单：youcom/phind 可作免费档标签，不进入 AI_PLATFORMS
- check_citation 对未知平台抛 UnknownCitationPlatformError（不再静默回落豆包）
- ADR-001 一致性守卫：AI_PLATFORMS 恒为 14，与 FREE_TIER_PLATFORMS 的差集恰为 {youcom, phind}
"""

import asyncio

import pytest

from backend.services.citation_tracker_service import (
    AI_PLATFORMS,
    FREE_TIER_DEFAULT_PLATFORM,
    FREE_TIER_PLATFORMS,
    CitationTracker,
    UnknownCitationPlatformError,
)


def test_ai_platforms_unchanged_count():
    """付费全平台集保持 14，且不含免费档新增的 youcom/phind。"""
    assert len(AI_PLATFORMS) == 14
    assert "youcom" not in AI_PLATFORMS
    assert "phind" not in AI_PLATFORMS


def test_free_tier_whitelist_disjoint_from_ai_platforms():
    """ADR-001 一致性：FREE_TIER_PLATFORMS 与 AI_PLATFORMS 的差集恰为 {youcom, phind}。"""
    extra = set(FREE_TIER_PLATFORMS) - set(AI_PLATFORMS)
    assert extra == {"youcom", "phind"}
    assert FREE_TIER_DEFAULT_PLATFORM == "perplexity"
    assert set(FREE_TIER_PLATFORMS) == {"perplexity", "youcom", "phind", "kimi", "metaso"}


def test_unknown_platform_raises_not_fallback_to_doubao():
    """未知平台抛 UnknownCitationPlatformError（禁止 :228 静默回落豆包）。"""
    tracker = CitationTracker()
    with pytest.raises(UnknownCitationPlatformError):
        # 同步触发仅需取到 resolve_platform_config —— 平台解析在首个 await 之前
        tracker.resolve_platform_config("not-a-platform")


def test_free_tier_label_resolves_config():
    """免费档标签（含非 AI_PLATFORMS 的 youcom/phind）能解析出展示名。"""
    tracker = CitationTracker()
    for pid, expect in [("youcom", "You.com"), ("phind", "Phind"), ("perplexity", "Perplexity")]:
        config = tracker.resolve_platform_config(pid)
        assert config["name"] == expect


@pytest.mark.asyncio
async def test_scan_platforms_explicit_list_counts_calls(monkeypatch):
    """scan_platforms 显式接收平台列表；Jina 计数口径 = _search_with_jina 调用次数。"""
    calls = []

    async def fake(self, keyword, content, title=""):
        calls.append(keyword)
        return {"was_cited": False}

    monkeypatch.setattr(CitationTracker, "_search_with_jina", fake)
    tracker = CitationTracker()

    results = await tracker.scan_platforms(
        content="正文", title="", keywords=["关键词"], platform_ids=["perplexity", "kimi"]
    )
    assert len(results) == 2
    assert len(calls) == 2
    assert [r.platform for r in results] == ["perplexity", "kimi"]
    assert all(r.was_cited is False for r in results)

    # 免费档 5 选 1 逐一扫描均为 1 次 Jina（含 AI_PLATFORMS 外的 youcom/phind）
    for pid in FREE_TIER_PLATFORMS:
        calls.clear()
        one = await tracker.scan_platforms(
            content="正文", title="", keywords=["关键词"], platform_ids=[pid]
        )
        assert len(calls) == 1 and one[0].platform == pid


@pytest.mark.asyncio
async def test_check_citation_free_tier_tag_does_not_fall_back(monkeypatch):
    """check_citation 传 youcom 得到 You.com 结果，而非豆包（旧行为回归守卫）。"""
    calls = []

    async def fake(self, keyword, content, title=""):
        calls.append(keyword)
        return {"was_cited": False}

    monkeypatch.setattr(CitationTracker, "_search_with_jina", fake)
    result = await CitationTracker().check_citation(
        content="正文", title="", platform="youcom", keywords=["关键词"]
    )
    assert result.platform == "youcom"
    assert result.platform_name == "You.com"
    assert len(calls) == 1