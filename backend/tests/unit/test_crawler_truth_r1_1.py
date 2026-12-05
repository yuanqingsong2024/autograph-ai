#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""R1-1 回归：免费爬虫返回数据真实性（排名重复/热度异常/缺来源与抓取时间）

缺陷背景
--------
- 微博「测试」返回 5 条，排名 1,1,2,2,3：根因是旧代码
  `'rank': entry.get('rank') or idx`，而微博 hot_band 的平台 rank 是 **0 基**
  (0,1,2,3,4)。rank=0 触发 `or` 短路成 idx=1，rank=1,2 又原样采用
  ⇒ 产出 1,1,2,2,3 重复排名。实测取数时刻 2026-12-06T01:23 CST
  hot_band HTTP=200，band_list[0].rank=0、word='跟妈妈同住一个月听见衰老'。
- 知乎「测试」热度全是整千数（4260000/3090000/...）：实测口径为
  detail_text「602 万热度」→ 万数*10000，是**平台热度原值**（恒为 10000 整数倍），
  非本系统硬凑。整千是平台单位所致，不是异常。
- 页面无来源与抓取时间标识 ⇒ 无法验证是否实时爬取。

本用例锁五件事（改回旧口径必打红）：
1. rank 唯一且单调（5 条 ⇒ 1..5），平台 0 基 rank 只作参考字段保留
2. 每条结果带 source 与 fetched_at；顶层带 data_source 与 fetched_at
3. 缓存命中时 fetched_at = 缓存写入时刻（真实抓取时刻），非当前时刻
4. 降级结果 source 明确标注 fallback，且不计入「成功」（R2 口径不变）
5. 热度口径显式声明 platform_raw（前端可解释），不静默混用
"""

import asyncio
import json
import time

import pytest

from backend.services.crawlers.base_crawler_adapter import (
    BaseCrawlerAdapter,
    CrawlerConfig,
)
from backend.services.crawlers.weibo_adapter import WeiboCrawlerAdapter
from backend.services.crawlers.zhihu_adapter import ZhihuCrawlerAdapter
from backend.services.crawlers.cache_manager import CacheManager
from backend.tests.integration.test_crawler_test_endpoint_sys1 import _build_client


# ---------------------------------------------------------------------------
# 夹具：绕过 HTTP，直接喂平台真实返回体
# ---------------------------------------------------------------------------
def _hot_band_payload(count: int) -> str:
    """模拟微博 hot_band 返回体：平台 rank 为 **0 基**（0,1,2,...）。

    这是复现 1,1,2,2,3 的关键 —— 旧代码对 0 基 rank 用 `or` 会短路。
    """
    band_list = [
        {"rank": i, "word": f"热搜话题{i}", "num": 700000 - i * 5000,
         "category": "hot"}
        for i in range(count)  # 0 基
    ]
    return json.dumps({"ok": 1, "data": {"band_list": band_list}}, ensure_ascii=False)


def _zhihu_payload(count: int) -> str:
    """模拟知乎 topstory 返回体：detail_text 形如「xxx 万热度」。"""
    data = [
        {"detail_text": f"{100 - i} 万热度",
         "target": {"id": 1000 + i, "title": f"知乎问题{i}",
                    "excerpt": f"摘要{i}", "type": "question"},
         }
        for i in range(count)
    ]
    return json.dumps({"data": data}, ensure_ascii=False)


async def _fake_request_ok(payload: str, url, headers=None, method="GET", **kw):
    """绕过真实 HTTP：让 _make_request 直接返回构造好的平台返回体"""
    return payload


def _mk_weibo(payload: str, with_cache: bool = False):
    a = WeiboCrawlerAdapter(CrawlerConfig())
    if with_cache:
        a._cache = CacheManager(ttl=300)
    a._make_request = lambda url, headers=None, method="GET", **kw: _fake_request_ok(
        payload, url, headers, method, **kw
    )
    return a


def _mk_zhihu(payload: str, with_cache: bool = False):
    a = ZhihuCrawlerAdapter(CrawlerConfig())
    if with_cache:
        a._cache = CacheManager(ttl=300)
    a._make_request = lambda url, headers=None, method="GET", **kw: _fake_request_ok(
        payload, url, headers, method, **kw
    )
    return a


# ===========================================================================
# ① rank 唯一且单调（变异：改回 `entry.get('rank') or idx` 应打红）
# ===========================================================================
class TestRankUniqueness:
    def test_weibo_rank_unique_monotonic(self):
        """微博 0 基 rank 不再导致 1,1,2,2,3：以返回顺序重编号 1..N"""
        a = _mk_weibo(_hot_band_payload(5))
        items = asyncio.run(a.fetch_trending(5))
        assert len(items) == 5
        ranks = [it["rank"] for it in items]
        assert ranks == [1, 2, 3, 4, 5], f"排名须唯一单调，实得 {ranks}"
        assert len(set(ranks)) == 5

    def test_weibo_platform_rank_kept_as_reference(self):
        """平台 0 基 rank 保留为参考字段 platform_rank，不参与主排名"""
        a = _mk_weibo(_hot_band_payload(3))
        items = asyncio.run(a.fetch_trending(3))
        pr = [it["metadata"].get("platform_rank") for it in items]
        assert pr == [0, 1, 2], f"平台 rank 参考字段应为 0 基，实得 {pr}"

    def test_zhihu_rank_unique_monotonic(self):
        a = _mk_zhihu(_zhihu_payload(5))
        items = asyncio.run(a.fetch_trending(5))
        ranks = [it["rank"] for it in items]
        assert ranks == [1, 2, 3, 4, 5], f"知乎排名须唯一单调，实得 {ranks}"


# ===========================================================================
# ② 每条带 source / fetched_at；顶层带 data_source / fetched_at
# ===========================================================================
class TestContractFields:
    def test_weibo_item_has_source_and_fetched_at(self):
        a = _mk_weibo(_hot_band_payload(3))
        items = asyncio.run(a.fetch_trending(3))
        for it in items:
            assert it.get("source") == "weibo/hot_band", it.get("source")
            assert it.get("fetched_at"), "缺 fetched_at"
        assert items[0]["metadata"].get("hot_value_semantics") == "platform_raw"

    def test_zhihu_item_has_source_and_fetched_at(self):
        a = _mk_zhihu(_zhihu_payload(3))
        items = asyncio.run(a.fetch_trending(3))
        for it in items:
            assert it.get("source") == "zhihu/topstory_hot_list", it.get("source")
            assert it.get("fetched_at"), "缺 fetched_at"
        assert items[0]["metadata"].get("hot_value_semantics") == "platform_raw_wan"

    def test_router_top_level_data_source_and_fetched_at(self):
        """/crawler/test 端点 data 顶层透出 data_source 与 fetched_at"""
        from fastapi.testclient import TestClient

        class _FakeAdapter:
            async def run_test(self, count):
                items = [{"id": i, "title": f"t{i}", "source": "weibo/hot_band",
                          "fetched_at": "2026-12-06T01:23:00", "metadata": {}}
                         for i in range(1, count + 1)]
                return {"items": items, "outcome": "success", "is_fallback": False,
                        "fallback_reason": None, "response_time": 0.001}

            def get_statistics(self):
                return {"total_requests": 1, "success_rate": 100.0}

        from backend.routers import crawler_management

        class _FakeCollector:
            crawler_adapters = {"weibo": _FakeAdapter()}

        with _build_client(_FakeCollector()) as client:
            resp = client.post(
                "/api/v1/data-collection/crawler/test/weibo",
                params={"count": 3},
            )
        assert resp.status_code == 200, resp.text
        data = resp.json()["data"]
        assert data["data_source"] == "weibo/hot_band", data.get("data_source")
        assert data["fetched_at"] == "2026-12-06T01:23:00", data.get("fetched_at")


# ===========================================================================
# ③ 缓存命中：fetched_at = 缓存写入时刻（真实抓取时刻），非当前时刻
# ===========================================================================
class TestCacheHitFetchedAt:
    def test_weibo_cache_hit_preserves_fetch_time(self):
        a = _mk_weibo(_hot_band_payload(3), with_cache=True)
        first = asyncio.run(a.fetch_trending(3))
        first_ts = first[0]["fetched_at"]
        time.sleep(0.05)  # 真实墙钟流逝；若误写当前时刻，第二次 fetched_at 会不同而打红
        second = asyncio.run(a.fetch_trending(3))
        assert second[0]["fetched_at"] == first_ts, (
            "缓存命中须返回缓存写入时刻（真实抓取时刻），而非当前时刻"
        )

    def test_zhihu_cache_hit_preserves_fetch_time(self):
        a = _mk_zhihu(_zhihu_payload(3), with_cache=True)
        first = asyncio.run(a.fetch_trending(3))
        first_ts = first[0]["fetched_at"]
        time.sleep(0.05)
        second = asyncio.run(a.fetch_trending(3))
        assert second[0]["fetched_at"] == first_ts, (
            "缓存命中须返回缓存写入时刻（真实抓取时刻），而非当前时刻"
        )


# ===========================================================================
# ④ 降级：source 标注 fallback + 不计入「成功」（R2 口径不变）
# ===========================================================================
class TestFallbackMarking:
    def test_weibo_fallback_source_and_not_success(self):
        a = _mk_weibo("")  # 主路径返回空 → 走降级
        items = asyncio.run(a.fetch_trending(3))
        assert items, "降级也须返回占位条目"
        for it in items:
            assert it["source"] == "weibo/fallback", it["source"]
            assert it["metadata"].get("is_fallback") is True
        # R2 口径：降级不抬成功率
        outcome = BaseCrawlerAdapter.classify_outcome(items)
        assert outcome == BaseCrawlerAdapter.OUTCOME_FALLBACK
        stats = a.get_statistics()
        assert stats["success_count"] == 0, "降级不得计入成功"

    def test_zhihu_fallback_source_and_not_success(self):
        a = _mk_zhihu("")  # 主路径返回空 → 走降级
        items = asyncio.run(a.fetch_trending(3))
        assert items, "降级也须返回占位条目"
        for it in items:
            assert it["source"] == "zhihu/fallback", it["source"]
            assert it["metadata"].get("is_fallback") is True
        outcome = BaseCrawlerAdapter.classify_outcome(items)
        assert outcome == BaseCrawlerAdapter.OUTCOME_FALLBACK
        stats = a.get_statistics()
        assert stats["success_count"] == 0, "降级不得计入成功"


# ===========================================================================
# ⑤ 热度口径：平台原值，非硬凑整千（显式声明 semantics）
# ===========================================================================
class TestHotValueSemantics:
    def test_zhihu_hot_value_is_platform_wan(self):
        """整千数 = 平台「xxx 万热度」原值单位，非系统换算硬凑"""
        a = _mk_zhihu(_zhihu_payload(3))
        items = asyncio.run(a.fetch_trending(3))
        hv = items[0]["hot_value"]
        assert hv == 100 * 10000, f"平台原值 100万*10000，实得 {hv}"
        assert items[0]["metadata"]["hot_value_semantics"] == "platform_raw_wan"
        assert "万" in items[0]["metadata"]["hot_value_display"]

    def test_weibo_hot_value_uses_num_field(self):
        """微博 num（真实热度）优先，raw_hot 兜底；语义显式声明 platform_raw"""
        a = _mk_weibo(_hot_band_payload(3))
        items = asyncio.run(a.fetch_trending(3))
        # band_list[0].num = 700000（非整千硬凑）
        assert items[0]["hot_value"] == 700000, items[0]["hot_value"]
        assert items[0]["metadata"]["hot_value_semantics"] == "platform_raw"
