"""关键词指标数据源（搜索量 / 竞争度 / CPC）。

**为什么需要这一层（B-S2 / N7 根因）**：`/seo/keywords/discover` 此前把
`expand_keywords()` 的**字符串数组**直接透传给前端，而前端按
`row.search_volume / row.competition / row.intent / row.cpc` 取值 ⇒ 对字符串取属性
全为 undefined ⇒ 渲染成「/月」「¥」空壳。

补齐这些字段**不能靠占位符**：搜索量 / CPC / 竞争度只能来自真实的关键词指标数据源。
本仓库既有的这类通道是 **DataForSEO**（`backend/services/serp_api_client.py`、
`backend/services/seo_api_config.py` 已把它登记为 dataforseo provider，key 走
`DATAFORSEO_API_KEY`，UI「设置 → API 服务」可配）。因此本模块**复用既有通道**，
不另造新的第三方依赖：

- 已配置 `DATAFORSEO_API_KEY` ⇒ 调 Google Ads 关键词数据接口取回真实指标，
  并逐条校验成「非空数值 + 合法枚举」；
- 未配置 ⇒ 抛 `KeywordMetricsNotConfiguredError`，由路由层转成**可读错误**
  （写明缺什么、去哪配），⛔ 绝不返回 20 条空壳。

⚠️ 本模块**不推导、不估算、不填充**搜索量/CPC —— 那等于把缺陷藏起来。
搜索意图（intent）不在此处：它可由关键词形态确定性推导，见
`backend/routers/seo_keywords.py::_derive_intent`。
"""

from __future__ import annotations

import logging
import os
from typing import Any, Iterable

import httpx

logger = logging.getLogger(__name__)

# 竞争度只允许这三个枚举值（与前端 getCompetitionType 的映射一致）
VALID_COMPETITION = {"low", "medium", "high"}

# 数据源 key 的环境变量名（与 seo_api_config.PROVIDERS / serp_api_client 一致）
DATAFORSEO_KEY_ENV = "DATAFORSEO_API_KEY"
# 关键词指标只支持走 DataForSEO 的 Google Ads 关键词数据接口
DATAFORSEO_VOLUME_URL = "https://api.dataforseo.com/v3/keywords_data/google_ads/search_volume/live"


class KeywordMetricsNotConfiguredError(Exception):
    """关键词指标数据源未配置。

    message 必须是可读中文，写明「缺什么配置项 + 去哪配」，供路由层原样透出。
    """


class KeywordMetricsInvalidError(Exception):
    """数据源已配置，但返回的指标不完整/不可用（不可当成功，也不可填假值）。"""


class KeywordMetricsProvider:
    """关键词指标数据源客户端（DataForSEO，未配置即视为不可用）。

    调用的是 DataForSEO 的 Google Ads 关键词数据接口：
        POST {DATAFORSEO_VOLUME_URL}
        Authorization: Basic {DATAFORSEO_API_KEY}
        [{"keywords": ["a", "b"], "location_code": 2154, "language_code": "zh"}]
        ⇒ 200 {"tasks": [{"status_code": 20000, "result": [
              {"keyword": "a", "search_volume": 1200, "competition": "LOW",
               "cpc": 1.23, "low_top_of_page_bid": 0.5}, ...]}]}

    该接口天然提供搜索量 / 竞争度（LOW|MEDIUM|HIGH）/ 平均 CPC，正好是 B-S2
    契约缺的那三项；币种为美元（USD，DataForSEO 口径）。
    """

    def __init__(
        self,
        api_key: str | None = None,
        timeout: float = 20.0,
        location_code: int = 2154,  # DataForSEO 中国
        language_code: str = "zh",
    ) -> None:
        self.api_key = (
            api_key if api_key is not None else os.getenv(DATAFORSEO_KEY_ENV, "")
        ).strip()
        self.timeout = timeout
        self.location_code = location_code
        self.language_code = language_code

    def is_configured(self) -> bool:
        """数据源是否可用（key 非空即认为已配置）。"""
        return bool(self.api_key)

    @property
    def unconfigured_message(self) -> str:
        """未配置时的可读中文原因（写明缺什么、去哪配）。"""
        return (
            "未配置关键词指标数据源，无法返回搜索量 / 竞争度 / CPC 等真实指标。"
            f"当前缺少：{DATAFORSEO_KEY_ENV}（DataForSEO 关键词数据 API 访问密钥）。"
            "请在 设置 → API 服务 中配置 DataForSEO 的 API Key（部署环境变量 "
            f"{DATAFORSEO_KEY_ENV}）后重试；"
            "为避免展示假数据，未配置时不会返回关键词行"
        )

    def require_configured(self) -> None:
        if not self.is_configured():
            raise KeywordMetricsNotConfiguredError(self.unconfigured_message)

    async def fetch_metrics(
        self,
        keywords: Iterable[str],
        language: str | None = None,
    ) -> dict[str, dict[str, Any]]:
        """批量取回指标并**逐条校验**；返回 keyword → 已校验指标。

        校验规则（任一不满足即剔除，绝不补默认值）：
        - search_volume 为整数且 ≥ 0
        - competition ∈ {low, medium, high}
        - cpc 为数值且 ≥ 0
        """
        self.require_configured()
        items = [k for k in keywords if isinstance(k, str) and k.strip()]
        if not items:
            return {}

        payload = [
            {
                "keywords": items,
                "location_code": self.location_code,
                "language_code": language or self.language_code,
            }
        ]
        headers = {
            "Authorization": f"Basic {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(DATAFORSEO_VOLUME_URL, json=payload, headers=headers)
        except Exception as exc:  # noqa: BLE001 — 网络异常统一转可读上游错误
            raise KeywordMetricsInvalidError(
                f"关键词指标数据源请求失败：{type(exc).__name__}。请检查网络连通性后重试"
            ) from exc

        if response.status_code in (401, 403):
            raise KeywordMetricsInvalidError(
                f"关键词指标数据源鉴权失败（HTTP {response.status_code}）："
                f"请检查 {DATAFORSEO_KEY_ENV} 是否有效"
            )
        if response.status_code != 200:
            raise KeywordMetricsInvalidError(
                f"关键词指标数据源返回异常（HTTP {response.status_code}）：请稍后重试"
            )

        try:
            body = response.json()
        except Exception as exc:  # noqa: BLE001
            raise KeywordMetricsInvalidError("关键词指标数据源返回内容不是合法 JSON") from exc

        raw_items = self._extract_result_items(body)
        if raw_items is None:
            raise KeywordMetricsInvalidError(
                "关键词指标数据源响应缺少 tasks/result 字段，无法解析搜索量/竞争度/CPC"
            )

        validated: dict[str, dict[str, Any]] = {}
        for item in raw_items:
            if not isinstance(item, dict):
                continue
            keyword = item.get("keyword")
            if not isinstance(keyword, str) or not keyword.strip():
                continue
            cleaned = self._validate_one(item)
            if cleaned is not None:
                validated[keyword] = cleaned

        if not validated:
            # 已配置但一条可用指标都拿不到 ⇒ 如实报错，⛔ 不回落成空壳行
            raise KeywordMetricsInvalidError(
                "关键词指标数据源未返回任何可用指标（搜索量/竞争度/CPC 均缺失）。"
                "请检查数据源覆盖范围或稍后重试"
            )
        return validated

    @staticmethod
    def _extract_result_items(body: Any) -> list[Any] | None:
        """从 DataForSEO 响应中取出扁平化的 result 条目；结构不符返回 None。"""
        if not isinstance(body, dict):
            return None
        tasks = body.get("tasks")
        if not isinstance(tasks, list) or not tasks:
            return None
        items: list[Any] = []
        for task in tasks:
            if not isinstance(task, dict):
                continue
            result = task.get("result")
            if isinstance(result, list):
                items.extend(result)
        return items

    @staticmethod
    def _validate_one(item: dict[str, Any]) -> dict[str, Any] | None:
        """校验单条指标；不合法返回 None（不补默认值）。"""
        volume = item.get("search_volume")
        if isinstance(volume, bool) or not isinstance(volume, int) or volume < 0:
            return None

        competition = item.get("competition")
        if not isinstance(competition, str) or competition.lower() not in VALID_COMPETITION:
            return None

        cpc = item.get("cpc")
        if cpc is None:
            # DataForSEO 个别词只给 top-of-page bid，无平均 CPC ⇒ 视为指标不全
            return None
        if isinstance(cpc, bool) or not isinstance(cpc, (int, float)) or cpc < 0:
            return None

        return {
            "search_volume": int(volume),
            "competition": competition.lower(),
            "cpc": round(float(cpc), 2),
            # DataForSEO Google Ads 关键词数据口径为美元
            "currency": "USD",
        }
