#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""R2 回归：免费爬虫统计口径统一、降级不计入成功

缺陷背景
--------
- 微博「测试」后统计变「10次 / 100.0%」，知乎「测试」后「4次 / 0.0% / 0ms」纹丝不动
  ⇒ 两平台计数口径不同（统计计数器只挂在 _make_request 的 HTTP 传输层）。
- 微博采集源被反爬拦截后返回降级占位数据，仍被计为成功 ⇒ 成功率虚高到 100%。

本用例锁三件事（改回旧口径必打红）：
1. 降级（占位）不抬成功率：success_rate = success / (success+failure)，
   降级同时排除在分子分母之外。
2. 微博与知乎同口径：同输入同输出形态（同一套 classify/record/get_statistics）。
3. 测试后计数与响应时间有变化：即使降级也计数、响应时间反映实际耗时（不停 0ms）。
"""

import asyncio

import pytest

from backend.services.crawlers.base_crawler_adapter import (
    BaseCrawlerAdapter,
    CrawlerConfig,
)
from backend.routers import crawler_management
from backend.tests.integration.test_crawler_test_endpoint_sys1 import _build_client


# ---------------------------------------------------------------------------
# 真实子类：继承 BaseCrawlerAdapter，验证口径对「任何 adapter」都一致
# ---------------------------------------------------------------------------
def _real_item(platform: str) -> dict:
    return {
        "id": 1,
        "title": "真实热搜",
        "content": "真实热搜",
        "source": platform,
        "source_type": "crawler",
        "metadata": {"platform": platform, "source": "mobile_api"},
    }


def _fallback_item(platform: str) -> dict:
    return {
        "id": 1,
        "title": "#占位话题#",
        "content": "#占位话题#",
        "source": platform,
        "source_type": "crawler",
        "metadata": {
            "platform": platform,
            "source": "fallback",
            "is_fallback": True,
            "fallback_reason": "所有数据源均不可用",
        },
    }


class _StubAdapter(BaseCrawlerAdapter):
    """按配置返回真实/降级数据的 stub（真实走 BaseCrawlerAdapter 的统计实现）"""

    def __init__(self, platform: str, mode: str = "real"):
        super().__init__(CrawlerConfig())
        self._platform = platform
        self._mode = mode

    def get_platform_name(self) -> str:
        return self._platform

    async def fetch_trending(self, count: int = 20):
        # 留一点真实耗时，验证响应时间随实际耗时更新（不被抹成 0ms）
        await asyncio.sleep(0.01)
        if self._mode == "fallback":
            return [_fallback_item(self._platform) for _ in range(max(count, 1))]
        if self._mode == "empty":
            return []
        return [_real_item(self._platform) for _ in range(max(count, 1))]


# ===========================================================================
# ① 降级不抬成功率
# ===========================================================================
class TestFallbackNotCountedAsSuccess:
    def test_classify_marks_fallback(self):
        """classify_outcome 是唯一降级识别入口"""
        a = _StubAdapter("weibo")
        assert a.classify_outcome([_fallback_item("weibo")]) == "fallback"
        assert a.classify_outcome([_real_item("weibo")]) == "success"
        assert a.classify_outcome([]) == "failure"

    def test_fallback_does_not_inflate_success_rate(self):
        """1 成功 + 1 降级：成功率仍 100%，降级不进分子/分母"""
        a = _StubAdapter("weibo")
        a.record_outcome(BaseCrawlerAdapter.OUTCOME_SUCCESS, 0.2)
        a.record_outcome(BaseCrawlerAdapter.OUTCOME_FALLBACK, 0.3)

        stats = a.get_statistics()
        assert stats["success_rate"] == 100.0, (
            "降级被计入分母会拉低成功率，计入分子会虚高——两者都不允许"
        )
        # 总次数含降级；降级单列
        assert stats["total_requests"] == 2
        assert stats["fallback_count"] == 1
        assert stats["success_count"] == 1

    def test_only_fallback_is_zero_success_rate_not_error(self):
        """只有降级时：成功率 0%（没有真实成功），但不算失败"""
        a = _StubAdapter("weibo")
        a.record_outcome(BaseCrawlerAdapter.OUTCOME_FALLBACK, 0.4)
        stats = a.get_statistics()
        assert stats["success_rate"] == 0.0
        assert stats["failure_count"] == 0
        assert stats["fallback_count"] == 1
        assert stats["total_requests"] == 1

    @pytest.mark.asyncio
    async def test_run_test_records_fallback_and_returns_top_level_marker(self):
        """run_test：降级返回时 outcome=fallback、is_fallback=True、耗时>0"""
        a = _StubAdapter("weibo", mode="fallback")
        res = await a.run_test(3)
        assert res["outcome"] == "fallback"
        assert res["is_fallback"] is True
        assert res["fallback_reason"] == "所有数据源均不可用"
        assert res["response_time"] > 0
        stats = a.get_statistics()
        assert stats["fallback_count"] == 1
        assert stats["total_requests"] == 1
        # 降级不抬成功率
        assert stats["success_rate"] == 0.0


# ===========================================================================
# ② 微博与知乎同口径（同输入同输出形态）
# ===========================================================================
class TestPlatformParity:
    @pytest.mark.asyncio
    async def test_same_input_same_stats_shape(self):
        """同输入（1 成功 + 1 降级）下，微博与知乎统计形态/数值完全一致"""
        weibo = _StubAdapter("weibo", mode="real")
        zhihu = _StubAdapter("zhihu", mode="real")

        for a in (weibo, zhihu):
            await a.run_test(1)  # 真实
            a._mode = "fallback"
            await a.run_test(1)  # 降级
            a._mode = "real"

        ws, zs = weibo.get_statistics(), zhihu.get_statistics()
        # 形态一致（键集合相同）
        assert set(ws.keys()) == set(zs.keys())
        # 确定性计数器必须完全一致（口径相同）
        for key in ("total_requests", "success_count", "fallback_count", "failure_count", "success_rate"):
            assert ws[key] == zs[key], f"字段 {key} 两平台口径不一致: {ws[key]} vs {zs[key]}"
        # average_response_time 是真实墙钟耗时，两平台不可能逐位相同，
        # 「同口径」指的是**同一公式**：累计耗时 / 总次数（含降级），
        # 因此这里校验：两平台都 > 0，且都按 (总耗时/2) 计算（两次各计一次耗时）。
        assert ws["average_response_time"] > 0
        assert zs["average_response_time"] > 0
        # 具体口径：2 次、1 降级、成功率 100%（降级不进分母）
        assert ws["total_requests"] == 2
        assert ws["fallback_count"] == 1
        assert ws["success_rate"] == 100.0

    def test_statistics_has_fallback_count_key(self):
        """新口径必须暴露 fallback_count，供前端区分成功/降级/失败"""
        a = _StubAdapter("zhihu")
        assert "fallback_count" in a.get_statistics()

    def test_response_time_formula_includes_fallback(self):
        """响应时间 = 累计耗时 / 总次数（含降级），不再只除成功次数 ⇒ 降级后不停 0ms。

        用确定性耗时：成功记 1.0s、降级记 0.5s。
          新口径(含降级):  (1.0+0.5)/2 = 0.75
          旧口径(只除成功): 1.5/1 = 1.5   ← 区分点
        """
        a = _StubAdapter("zhihu", mode="real")
        a.record_outcome(BaseCrawlerAdapter.OUTCOME_SUCCESS, 1.0)
        a.record_outcome(BaseCrawlerAdapter.OUTCOME_FALLBACK, 0.5)

        stats = a.get_statistics()
        assert stats["total_requests"] == 2
        assert stats["fallback_count"] == 1
        # 精确校验：耗时分母含降级
        assert stats["average_response_time"] == pytest.approx(0.75), (
            "响应时间应=累计耗时/总次数(含降级)；"
            "若只除成功次数则旧口径=1.5，须打红"
        )

    @pytest.mark.asyncio
    async def test_response_time_not_zero_after_fallback(self):
        """降级尝试的真实耗时同样计入 ⇒ 不被抹成 0ms（区分旧口径停留 0）"""
        a = _StubAdapter("zhihu", mode="fallback")
        await a.run_test(1)  # 一次降级，真实耗时 ~10ms
        stats = a.get_statistics()
        assert stats["average_response_time"] > 0


# ===========================================================================
# ③ 测试后计数与响应时间有变化 + 端点顶层标记
# ===========================================================================
class TestEndpointStatsChange:
    def _collect_body(self, mode: str, platform: str = "weibo"):
        adapter = _StubAdapter(platform, mode=mode)
        collector = type("C", (), {"crawler_adapters": {platform: adapter}, "crawler_status": {}})()
        with _build_client(collector) as client:
            resp = client.post(
                f"/api/v1/data-collection/crawler/test/{platform}",
                params={"count": 3},
            )
        return resp, adapter

    def test_endpoint_surfaces_top_level_fallback_marker(self):
        """降级时端点在 data 顶层标 is_fallback/fallback_reason（不靠 items_preview 推断）"""
        resp, _ = self._collect_body("fallback")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["data"]["is_fallback"] is True
        assert body["data"]["outcome"] == "fallback"
        assert body["data"]["fallback_reason"]

    def test_endpoint_real_data_not_marked_fallback(self):
        """真实数据不得误标降级"""
        resp, _ = self._collect_body("real")
        body = resp.json()
        assert body["data"]["is_fallback"] is False
        assert body["data"]["outcome"] == "success"

    def test_stats_change_after_test_with_actual_response_time(self):
        """测试后 total_requests +1、响应时间>0（即使降级也不停在 0ms）"""
        before = _StubAdapter("weibo", mode="fallback").get_statistics()
        resp, adapter = self._collect_body("fallback")
        after = adapter.get_statistics()

        assert resp.status_code == 200
        assert after["total_requests"] == before["total_requests"] + 1
        assert after["fallback_count"] == before["fallback_count"] + 1
        # 响应时间反映实际耗时，不得停在 0
        assert after["average_response_time"] > 0
        assert resp.json()["data"]["response_time"] > 0

    @pytest.mark.asyncio
    async def test_endpoint_failure_also_counts(self):
        """fetch_trending 抛异常时：计为 failure、耗时>0、顶层 outcome=failure"""
        a = _StubAdapter("weibo")

        async def boom(count=3):
            await asyncio.sleep(0.01)
            raise RuntimeError("网络不可达")

        a.fetch_trending = boom
        with pytest.raises(RuntimeError):
            await a.run_test(3)
        stats = a.get_statistics()
        assert stats["failure_count"] == 1
        assert stats["total_requests"] == 1
        assert stats["average_response_time"] > 0
