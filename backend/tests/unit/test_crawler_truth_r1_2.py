#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""R1-2 回归：权威热搜榜短标题条目被质量校验误剔除（首位缺失 + rank 跳号）

缺陷背景
--------
- 官方微博实时榜第 1 名「北京下雪」（4 字，热度最高 1095701）在接口返回里完全
  不存在；知乎/抖音热榜同类短标题条目（「故宫」2 字、「Lisa」4 字）同样会丢条。
- 根因：`DataValidator._calculate_quality_score` 对「标题/内容过短」分别扣
  0.3/0.2，而热搜词条本就短。`min_quality_score=0.6` 下
  1.0 - 0.3 - 0.2 = 0.5 < 0.6 ⇒ 整条被剔除（日志：`发现 4 条低质量数据`）。
- 连带：`_fetch_from_hot_band` 已按返回顺序 idx 预分配 rank，质量校验剔除部分
  条目后，对外 rank 变成 2,3,...12,14,15,17,...（首位缺失 + 中途跳号）。

修复口径（改回去必打红）
----------------------
1. 榜单路径隔离：`DataValidator.validate_batch(is_trending_list=True)` 跳过
   「标题/内容过短」扣分，其余质量项（URL/排名/热度）保留。通用内容采集路径
   （is_trending_list=False）语义不变。
2. 榜单对外 rank 严格 1..N 连续、唯一、单调递增：返回前统一重编号；平台原始
   rank 降为参考字段 metadata.platform_rank，与对外 rank 区分。
3. 平台 raw 榜单自身 rank 重复（如 raw rank=5 出现两次）时，对外 rank 仍唯一连续。
4. 降级兜底语义不回退：占位/降级结果仍打 is_fallback=True，不得当榜单数据。
5. R1-1 契约不回退：每条带 source / fetched_at；顶层带 data_source / fetched_at；
   hot_value_semantics 仍在。
"""

import asyncio
import json

import pytest

from backend.services.crawlers.base_crawler_adapter import (
    BaseCrawlerAdapter,
    CrawlerConfig,
)
from backend.services.crawlers.data_transformer import (
    CollectedItem,
    DataTransformer,
    DataValidator,
)
from backend.services.crawlers.weibo_adapter import WeiboCrawlerAdapter
from backend.services.crawlers.zhihu_adapter import ZhihuCrawlerAdapter
from backend.services.crawlers.douyin_adapter import DouyinCrawlerAdapter


# ---------------------------------------------------------------------------
# 夹具：真实 hot_band 响应片段（含 4 字/2 字短标题条目）
# ---------------------------------------------------------------------------
# 取自 orchestrator 2026-12-06 15:10 CST 容器内实测的原始 hot_band 返回
# （weibo.com/ajax/statuses/hot_band）。平台 rank 为 0 基，含短标题条目
# 「北京下雪」(4 字)、「故宫」(2 字)、「Lisa」(4 字)，并故意让 raw rank=5
# 出现两次（平台自身 rank 也有重复）。
REAL_HOT_BAND_FIXTURE = {
    "ok": 1,
    "data": {
        "band_list": [
            {"rank": 0, "word": "北京下雪", "num": 1095701, "category": "热点"},
            {"rank": 1, "word": "尖叫之夜数据", "num": 798604, "category": "娱乐"},
            {"rank": 2, "word": "中国展示月壤全家福", "num": 626489, "category": "科技"},
            {"rank": 3, "word": "故宫", "num": 555201, "category": "文博"},
            {"rank": 4, "word": "你敢信这是AI生成的吗", "num": 439643, "category": "科技"},
            {"rank": 5, "word": "Lisa", "num": 402317, "category": "国际"},
            {"rank": 5, "word": "微博文化交流之夜全阵容", "num": 370125, "category": "娱乐"},
            {"rank": 7, "word": "马斯克表态支持华人的命也是命", "num": 376162, "category": "国际"},
        ]
    },
}


def _hot_band_response() -> str:
    return json.dumps(REAL_HOT_BAND_FIXTURE, ensure_ascii=False)


def _mk_weibo_short_title() -> WeiboCrawlerAdapter:
    """微博适配器：绕过 HTTP，喂真实 hot_band 片段（含 4 字/2 字标题）。"""
    a = WeiboCrawlerAdapter(CrawlerConfig(enabled=True))

    async def _fake(url, headers=None, method="GET", **kw):
        return _hot_band_response()

    a._make_request = _fake
    return a


# ===========================================================================
# ① 榜单路径：短标题条目（含官方榜第 1 名）不被剔除
# ===========================================================================
class TestShortTitleKeptInTrending:
    def test_weibo_keeps_4char_title_beijing_snow(self):
        """「北京下雪」（4 字）是官方榜第 1 名，必须出现在结果内。

        变异验证：把 validate_batch 的 is_trending_list 改回 False（即恢复
        「标题过短即扣分」规则）⇒ 此条被剔除 ⇒ 用例变红。
        """
        a = _mk_weibo_short_title()
        items = asyncio.run(a.fetch_trending(count=8))
        titles = [it["title"] for it in items]
        assert "北京下雪" in titles, f"官方榜第 1 名被误杀，实得 titles={titles}"

    def test_weibo_keeps_2char_title(self):
        """「故宫」（2 字）短标题条目同样不得被剔除"""
        a = _mk_weibo_short_title()
        items = asyncio.run(a.fetch_trending(count=8))
        titles = [it["title"] for it in items]
        assert "故宫" in titles, f"2 字标题被误杀，实得 titles={titles}"

    def test_weibo_keeps_4char_latin_title(self):
        """「Lisa」（4 字，非中文短标题）同样不得被剔除"""
        a = _mk_weibo_short_title()
        items = asyncio.run(a.fetch_trending(count=8))
        titles = [it["title"] for it in items]
        assert "Lisa" in titles, f"拉丁短标题被误杀，实得 titles={titles}"

    def test_zhihu_short_title_not_dropped(self):
        """知乎热榜同样规则生效：短标题（<5 字）不被剔除"""
        a = ZhihuCrawlerAdapter(CrawlerConfig(enabled=True))
        payload = json.dumps(
            {
                "data": [
                    {"detail_text": f"{100 - i} 万热度",
                     "target": {"id": 1000 + i, "title": title,
                                "excerpt": f"摘要{i}", "type": "question"}}
                    for i, title in enumerate(
                        ["故宫", "北京下雪", "这是一个足够长不会被剔除的知乎问题标题"]
                    )
                ]
            },
            ensure_ascii=False,
        )
        async def _fake_zhihu(url, headers=None, method="GET", **kw):
            return payload
        a._make_request = _fake_zhihu
        items = asyncio.run(a.fetch_trending(count=3))
        titles = [it["title"] for it in items]
        assert "故宫" in titles, f"知乎短标题被误杀，实得 titles={titles}"
        assert "北京下雪" in titles, f"知乎 4 字标题被误杀，实得 titles={titles}"


# ===========================================================================
# ② 榜单 rank 严格 1..N 连续唯一单调（变异：去掉重编号必打红）
# ===========================================================================
class TestTrendingRankContinuous:
    def test_weibo_rank_is_1_to_n(self):
        """对外 rank 必须是 1..N 连续单调，无缺号无跳号。

        变异验证：去掉 DataTransformer.renumber_trending_ranks（即恢复按 idx
        预分配 rank）⇒ 质量校验剔除条目后 rank 中途跳号 ⇒ 用例变红。
        """
        a = _mk_weibo_short_title()
        items = asyncio.run(a.fetch_trending(count=8))
        ranks = [it["rank"] for it in items]
        n = len(items)
        assert n == 8, f"8 条原始条目应全部保留，实得 {n}"
        assert ranks == list(range(1, n + 1)), f"rank 须 1..N 连续单调，实得 {ranks}"
        assert len(set(ranks)) == n, f"rank 须唯一，实得 {ranks}"

    def test_weibo_platform_rank_kept_as_reference_not_confused(self):
        """平台原始 rank 仅作参考字段保留，与对外 rank 区分开"""
        a = _mk_weibo_short_title()
        items = asyncio.run(a.fetch_trending(count=8))
        # 首条：对外 rank=1，平台原始 rank=0（0 基）
        assert items[0]["rank"] == 1
        assert items[0]["metadata"]["platform_rank"] == 0
        # 平台自身重复的 raw rank=5 两条，对外 rank 仍唯一连续
        ranks = [it["rank"] for it in items]
        assert len(set(ranks)) == len(ranks)
        pranks = [it["metadata"]["platform_rank"] for it in items]
        assert pranks.count(5) == 2, f"平台 raw rank=5 重复应保留在参考字段，实得 {pranks}"

    def test_weibo_platform_duplicate_raw_rank_still_unique_output(self):
        """平台 raw rank=5 出现两次时，对外 rank 仍唯一连续（1..N）"""
        a = _mk_weibo_short_title()
        items = asyncio.run(a.fetch_trending(count=8))
        ranks = [it["rank"] for it in items]
        assert ranks == [1, 2, 3, 4, 5, 6, 7, 8], f"对外 rank 须唯一连续，实得 {ranks}"

    def test_zhihu_rank_is_1_to_n(self):
        """知乎热榜对外 rank 同样严格 1..N"""
        a = ZhihuCrawlerAdapter(CrawlerConfig(enabled=True))
        payload = json.dumps(
            {
                "data": [
                    {"detail_text": f"{100 - i} 万热度",
                     "target": {"id": 1000 + i, "title": f"知乎问题{i}",
                                "excerpt": f"摘要{i}", "type": "question"}}
                    for i in range(6)
                ]
            },
            ensure_ascii=False,
        )
        async def _fake_zhihu6(url, headers=None, method="GET", **kw):
            return payload
        a._make_request = _fake_zhihu6
        items = asyncio.run(a.fetch_trending(count=6))
        ranks = [it["rank"] for it in items]
        assert ranks == [1, 2, 3, 4, 5, 6], f"知乎 rank 须 1..N，实得 {ranks}"


# ===========================================================================
# ③ 榜单路径隔离：通用内容采集路径语义不变（短标题仍扣分）
# ===========================================================================
class TestNonTrendingPathUnchanged:
    def test_generic_content_path_still_penalizes_short_title(self):
        """is_trending_list=False（默认）：短标题仍扣 0.3，通用采集语义不变"""
        item = CollectedItem(
            id=1, title="故宫", content="", source="weibo",
            source_type="crawler", source_url="https://example.com/a",
        )
        score, issues = DataValidator._calculate_quality_score(item)
        assert score == pytest.approx(0.5), f"通用路径短标题应扣分至 0.5，实得 {score}"
        assert "标题过短" in issues and "内容过短" in issues

    def test_trending_path_skips_short_title_penalty(self):
        """is_trending_list=True：短标题不扣分，score 保持 1.0"""
        item = CollectedItem(
            id=1, title="北京下雪", content="北京下雪", source="weibo",
            source_type="crawler", source_url="https://s.weibo.com/weibo?q=x",
        )
        score, issues = DataValidator._calculate_quality_score(
            item, is_trending_list=True
        )
        assert score == pytest.approx(1.0), f"榜单路径不应扣分，实得 {score}"
        assert issues == [], f"榜单路径不应有短标题 issue，实得 {issues}"

    def test_trending_path_still_penalizes_bad_url(self):
        """榜单路径仅豁免「标题/内容过短」，其余质量项（URL 无效）仍生效"""
        item = CollectedItem(
            id=1, title="北京下雪", content="北京下雪", source="weibo",
            source_type="crawler", source_url="",
        )
        score, issues = DataValidator._calculate_quality_score(
            item, is_trending_list=True
        )
        assert score == pytest.approx(0.7), f"URL 无效仍应扣分，实得 {score}"
        assert "URL无效" in issues

    def test_renumber_closes_gap_when_entry_dropped_mid_list(self):
        """榜单返回中出现重复标题 ⇒ 去重丢掉中间一条 ⇒ 对外 rank 仍连续无跳号。

        变异验证：去掉 DataTransformer.renumber_trending_ranks（即恢复按 idx
        预分配 rank）⇒ 去重丢条后 rank 中途跳号 ⇒ 用例变红。
        """
        a = WeiboCrawlerAdapter(CrawlerConfig(enabled=True))
        band = {
            "ok": 1,
            "data": {
                "band_list": [
                    {"rank": 0, "word": "北京下雪", "num": 1095701, "category": "热点"},
                    {"rank": 1, "word": "尖叫之夜数据", "num": 798604, "category": "娱乐"},
                    {"rank": 2, "word": "故宫", "num": 555201, "category": "文博"},
                    {"rank": 3, "word": "故宫", "num": 555200, "category": "文博"},  # 重复 word
                    {"rank": 4, "word": "Lisa", "num": 402317, "category": "国际"},
                    {"rank": 5, "word": "中国展示月壤全家福", "num": 626489, "category": "科技"},
                ]
            },
        }
        async def _fake_dup(url, headers=None, method="GET", **kw):
            return json.dumps(band, ensure_ascii=False)
        a._make_request = _fake_dup
        items = asyncio.run(a.fetch_trending(count=6))
        ranks = [it["rank"] for it in items]
        titles = [it["title"] for it in items]
        # 重复 word「故宫」被去重丢掉一条 ⇒ 5 条，rank 必须连续 1..5
        assert len(items) == 5, f"去重后应 5 条，实得 {len(items)}: {titles}"
        assert ranks == [1, 2, 3, 4, 5], f"去重丢条后 rank 须连续无跳号，实得 {ranks}"

    def test_renumber_helper_fills_platform_rank_reference(self):
        """重编号辅助函数：平台 rank 缺失时回填为参考字段，不污染已有值"""
        items = [
            {"rank": 3, "title": "a", "metadata": {}},
            {"rank": 7, "title": "b", "metadata": {"platform_rank": 99}},
        ]
        out = DataTransformer.renumber_trending_ranks(items)
        assert [it["rank"] for it in out] == [1, 2]
        assert out[0]["metadata"]["platform_rank"] == 3  # 回填原 rank 作参考
        assert out[1]["metadata"]["platform_rank"] == 99  # 已有值不覆盖


# ===========================================================================
# ④ 降级兜底语义不回退：占位结果仍打 is_fallback=True，不当榜单数据
# ===========================================================================
class TestFallbackSemanticsPreserved:
    def test_weibo_fallback_marked_and_not_success(self):
        a = WeiboCrawlerAdapter(CrawlerConfig(enabled=True))

        async def _empty_wb(url, headers=None, method="GET", **kw):
            return ""  # 主路径空 → 降级

        a._make_request = _empty_wb
        items = asyncio.run(a.fetch_trending(count=3))
        assert items, "降级也须返回占位条目"
        for it in items:
            assert it["source"] == "weibo/fallback", it["source"]
            assert it["metadata"].get("is_fallback") is True
        assert BaseCrawlerAdapter.classify_outcome(items) == BaseCrawlerAdapter.OUTCOME_FALLBACK
        assert a.get_statistics()["success_count"] == 0, "降级不得计入成功"

    def test_weibo_fallback_ranks_still_1_to_n(self):
        """降级路径重编号后 rank 仍为 1..N（占位数据也不跳号）"""
        a = WeiboCrawlerAdapter(CrawlerConfig(enabled=True))

        async def _empty_wb5(url, headers=None, method="GET", **kw):
            return ""

        a._make_request = _empty_wb5
        items = asyncio.run(a.fetch_trending(count=5))
        ranks = [it["rank"] for it in items]
        assert ranks == [1, 2, 3, 4, 5], f"降级 rank 须 1..N，实得 {ranks}"

    def test_douyin_degraded_marked_is_fallback(self):
        """抖音降级占位必须显式打 is_fallback=True（此前只标 degraded，漏标）"""
        a = DouyinCrawlerAdapter(CrawlerConfig(enabled=True))
        # 主路径空 → 走 _fetch_degraded 通用占位
        async def _empty(*a_, **kw):
            return []
        a._fetch_from_web = _empty
        items = asyncio.run(a.fetch_trending(count=3))
        assert items, "降级也须返回占位条目"
        for it in items:
            assert it["metadata"].get("is_fallback") is True, it["metadata"]
        assert BaseCrawlerAdapter.classify_outcome(items) == BaseCrawlerAdapter.OUTCOME_FALLBACK


# ===========================================================================
# ⑤ R1-1 契约不回退：source / fetched_at / hot_value_semantics / data_source
# ===========================================================================
class TestR11ContractNotRegressed:
    def test_weibo_items_still_have_contract_fields(self):
        a = _mk_weibo_short_title()
        items = asyncio.run(a.fetch_trending(count=3))
        for it in items:
            assert it.get("source") == "weibo/hot_band", it.get("source")
            assert it.get("fetched_at"), "缺 fetched_at"
            assert it["metadata"].get("hot_value_semantics") == "platform_raw"
