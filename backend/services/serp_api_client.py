#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
SERP API 客户端

支持多种 SERP API 提供商：
- DataForSEO (https://dataforseo.com)
- SerpAPI (https://serpapi.com)
- 自定义 API

用法:
    client = SerpApiClient(provider="dataforseo")
    result = await client.get_keyword_rankings(keywords, domain, location)
"""
import os
import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

import httpx

try:
    from backend.core.settings import settings
except ImportError:
    from backend.core.settings import settings

logger = logging.getLogger(__name__)


class SerpProvider(str, Enum):
    """SERP API 提供商枚举"""
    DATAFORSEO = "dataforseo"
    SERPAPI = "serpapi"
    CUSTOM = "custom"


@dataclass
class KeywordRanking:
    """关键词排名结果"""
    keyword: str
    position: Optional[int]
    found_url: Optional[str]
    is_ranking: bool
    serp_features: List[str]
    timestamp: datetime
    raw_data: Dict[str, Any]


@dataclass
class RankCheckResult:
    """排名检查结果"""
    keyword: str
    device: str
    location: str
    language: str
    position: Optional[int]
    found_url: Optional[str]
    page_title: Optional[str]
    page_description: Optional[str]
    is_new: bool
    position_change: Optional[int]
    serp_features: List[str]
    timestamp: datetime


class BaseSerpClient(ABC):
    """SERP API 客户端基类"""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        timeout: int = 60,
        max_retries: int = 3
    ):
        self.api_key = api_key or self._get_api_key()
        self.timeout = timeout
        self.max_retries = max_retries
        self._client: Optional[httpx.AsyncClient] = None
    
    def _get_api_key(self) -> Optional[str]:
        """从环境变量获取 API Key"""
        return os.getenv("DATAFORSEO_API_KEY") or os.getenv("SERPAPI_API_KEY")
    
    async def __aenter__(self):
        self._client = httpx.AsyncClient(timeout=self.timeout)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._client:
            await self._client.aclose()
    
    @abstractmethod
    async def get_keyword_rankings(
        self,
        keywords: List[str],
        target_domain: str,
        device: str = "desktop",
        location_code: str = "2840",
        language_code: str = "en"
    ) -> List[RankCheckResult]:
        """获取关键词排名"""
        pass
    
    @abstractmethod
    async def get_serp_data(
        self,
        keyword: str,
        location_code: str = "2840",
        language_code: str = "en",
        device: str = "desktop",
        num_results: int = 100
    ) -> Dict[str, Any]:
        """获取 SERP 数据"""
        pass
    
    async def _make_request(
        self,
        method: str,
        url: str,
        **kwargs
    ) -> Dict[str, Any]:
        """发送 HTTP 请求（带重试）"""
        if not self._client:
            self._client = httpx.AsyncClient(timeout=self.timeout)
        
        for attempt in range(self.max_retries):
            try:
                response = await self._client.request(method, url, **kwargs)
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    # Rate limit - 等待后重试
                    await asyncio.sleep(2 ** attempt)
                    continue
                raise
            except Exception as e:
                if attempt == self.max_retries - 1:
                    raise
                await asyncio.sleep(1)
        
        raise Exception(f"Failed after {self.max_retries} retries")


class DataForSeoClient(BaseSerpClient):
    """DataForSEO API 客户端
    
    DataForSEO 提供多种 SERP API，包括：
    - Google Keywords Data API (搜索量、趋势)
    - Google SERP API (排名追踪)
    - Domain Metrics API (域名指标)
    
    文档: https://docs.dataforseo.com/
    """
    
    BASE_URL = "https://api.dataforseo.com/v3"
    
    # 常用地理位置代码
    LOCATIONS = {
        "us": "2840",      # 美国
        "uk": "28242",     # 英国
        "cn": "2154",      # 中国
        "cn_bj": "2154",   # 北京
        "cn_sh": "2155",   # 上海
        "cn_gz": "2160",   # 广州
        "cn_sz": "2161",   # 深圳
        "jp": "2332",      # 日本
        "kr": "2356",      # 韩国
        "au": "2454",      # 澳大利亚
        "ca": "2124",      # 加拿大
        "de": "2276",      # 德国
        "fr": "2254",      # 法国
        "es": "2240",      # 西班牙
        "it": "2248",      # 意大利
        "br": "2076",      # 巴西
        "in": "2337",      # 印度
    }
    
    # 语言代码映射
    LANGUAGES = {
        "en": "English",
        "zh": "Chinese",
        "ja": "Japanese",
        "ko": "Korean",
        "es": "Spanish",
        "fr": "French",
        "de": "German",
        "pt": "Portuguese",
        "ru": "Russian",
        "ar": "Arabic",
    }
    
    async def get_keyword_rankings(
        self,
        keywords: List[str],
        target_domain: str,
        device: str = "desktop",
        location_code: str = "2840",
        language_code: str = "en"
    ) -> List[RankCheckResult]:
        """
        获取关键词排名
        
        使用 DataForSEO Google SERP API 获取关键词排名数据。
        
        Args:
            keywords: 关键词列表
            target_domain: 目标域名
            device: 设备类型 (desktop/mobile)
            location_code: 地理位置代码
            language_code: 语言代码
            
        Returns:
            排名结果列表
        """
        if not self.api_key:
            raise ValueError("DataForSEO API key is required")
        
        results = []
        
        # DataForSEO 每次最多 100 个关键词
        batch_size = 100
        for i in range(0, len(keywords), batch_size):
            batch = keywords[i:i + batch_size]
            
            try:
                batch_results = await self._get_rankings_batch(
                    batch, target_domain, device, location_code, language_code
                )
                results.extend(batch_results)
            except Exception as e:
                logger.error(f"Failed to get rankings for batch: {e}")
                # 为失败的关键词创建空结果
                for kw in batch:
                    results.append(RankCheckResult(
                        keyword=kw,
                        device=device,
                        location=location_code,
                        language=language_code,
                        position=None,
                        found_url=None,
                        page_title=None,
                        page_description=None,
                        is_new=False,
                        position_change=None,
                        serp_features=[],
                        timestamp=datetime.now()
                    ))
        
        return results
    
    async def _get_rankings_batch(
        self,
        keywords: List[str],
        target_domain: str,
        device: str,
        location_code: str,
        language_code: str
    ) -> List[RankCheckResult]:
        """批量获取排名"""
        # 构建请求
        tasks = []
        for keyword in keywords:
            task = {
                "keyword": keyword,
                "search_param": f"lt-{location_code}",
                "language_code": language_code,
                "device": device,
                "depth": 100
            }
            tasks.append(task)
        
        payload = [{
            "data": tasks
        }]
        
        # 发送请求
        url = f"{self.BASE_URL}/serp/google/organic/live/regular"
        
        response = await self._make_request(
            "POST",
            url,
            json=payload,
            headers={
                "Authorization": f"Basic {self.api_key}",
                "Content-Type": "application/json"
            }
        )
        
        results = []
        
        # 解析响应
        for item in response.get("results", []):
            tasks_result = item.get("tasks", [])
            for task_result in tasks_result:
                keyword = task_result.get("keyword", "")
                result_items = task_result.get("result", [])
                
                # 查找目标域名的排名
                position = None
                found_url = None
                page_title = None
                page_description = None
                
                for idx, result_item in enumerate(result_items, 1):
                    url_obj = result_item.get("url", {})
                    domain = url_obj.get("domain", "")
                    found_url = url_obj.get("url", "")
                    
                    if target_domain.lower() in domain.lower():
                        position = idx
                        page_title = result_item.get("title")
                        page_description = result_item.get("description")
                        break
                
                results.append(RankCheckResult(
                    keyword=keyword,
                    device=device,
                    location=location_code,
                    language=language_code,
                    position=position,
                    found_url=found_url,
                    page_title=page_title,
                    page_description=page_description,
                    is_new=False,
                    position_change=None,
                    serp_features=self._extract_serp_features(result_items),
                    timestamp=datetime.now()
                ))
        
        return results
    
    async def get_serp_data(
        self,
        keyword: str,
        location_code: str = "2840",
        language_code: str = "en",
        device: str = "desktop",
        num_results: int = 100
    ) -> Dict[str, Any]:
        """获取 SERP 数据"""
        if not self.api_key:
            raise ValueError("DataForSEO API key is required")
        
        payload = [{
            "keyword": keyword,
            "search_param": f"lt-{location_code}",
            "language_code": language_code,
            "device": device,
            "depth": num_results
        }]
        
        url = f"{self.BASE_URL}/serp/google/organic/live/regular"
        
        response = await self._make_request(
            "POST",
            url,
            json=payload,
            headers={
                "Authorization": f"Basic {self.api_key}",
                "Content-Type": "application/json"
            }
        )
        
        return response
    
    def _extract_serp_features(self, results: List[Dict]) -> List[str]:
        """提取 SERP 特色摘要"""
        features = []
        for item in results:
            item_type = item.get("type", "")
            if item_type == "featured_snippet":
                features.append("featured_snippet")
            elif item_type == "people_also_ask":
                features.append("people_also_ask")
            elif item_type == "local_pack":
                features.append("local_pack")
            elif item_type == "video":
                features.append("video")
            elif item_type == "image_pack":
                features.append("image_pack")
            elif item_type == "top_stories":
                features.append("top_stories")
            elif item_type == "shopping":
                features.append("shopping")
        
        return list(set(features))


class SerpApiClient(BaseSerpClient):
    """SerpAPI 客户端
    
    文档: https://serpapi.com/google-search-api
    """
    
    BASE_URL = "https://serpapi.com/search"
    
    async def get_keyword_rankings(
        self,
        keywords: List[str],
        target_domain: str,
        device: str = "desktop",
        location_code: str = "2840",
        language_code: str = "en"
    ) -> List[RankCheckResult]:
        """获取关键词排名"""
        if not self.api_key:
            raise ValueError("SerpAPI API key is required")
        
        results = []
        
        for keyword in keywords:
            try:
                result = await self._get_single_ranking(
                    keyword, target_domain, device, location_code, language_code
                )
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to get ranking for '{keyword}': {e}")
                results.append(RankCheckResult(
                    keyword=keyword,
                    device=device,
                    location=location_code,
                    language=language_code,
                    position=None,
                    found_url=None,
                    page_title=None,
                    page_description=None,
                    is_new=False,
                    position_change=None,
                    serp_features=[],
                    timestamp=datetime.now()
                ))
        
        return results
    
    async def _get_single_ranking(
        self,
        keyword: str,
        target_domain: str,
        device: str,
        location_code: str,
        language_code: str
    ) -> RankCheckResult:
        """获取单个关键词排名"""
        params = {
            "q": keyword,
            "api_key": self.api_key,
            "num": 100,
            "device": device if device != "both" else "desktop"
        }
        
        # SerpAPI location 格式
        if location_code.isdigit():
            params["location"] = location_code
        params["hl"] = language_code
        
        response = await self._make_request(
            "GET",
            self.BASE_URL,
            params=params
        )
        
        # 查找目标域名排名
        position = None
        found_url = None
        page_title = None
        
        organic_results = response.get("organic_results", [])
        for idx, result in enumerate(organic_results, 1):
            link = result.get("link", "")
            if target_domain.lower() in link.lower():
                position = idx
                found_url = link
                page_title = result.get("title")
                break
        
        return RankCheckResult(
            keyword=keyword,
            device=device,
            location=location_code,
            language=language_code,
            position=position,
            found_url=found_url,
            page_title=page_title,
            page_description=None,
            is_new=False,
            position_change=None,
            serp_features=[],
            timestamp=datetime.now()
        )
    
    async def get_serp_data(
        self,
        keyword: str,
        location_code: str = "2840",
        language_code: str = "en",
        device: str = "desktop",
        num_results: int = 100
    ) -> Dict[str, Any]:
        """获取 SERP 数据"""
        if not self.api_key:
            raise ValueError("SerpAPI API key is required")
        
        params = {
            "q": keyword,
            "api_key": self.api_key,
            "num": num_results,
            "device": device if device != "both" else "desktop",
            "hl": language_code
        }
        
        if location_code.isdigit():
            params["location"] = location_code
        
        return await self._make_request("GET", self.BASE_URL, params=params)


class MockSerpClient(BaseSerpClient):
    """模拟 SERP 客户端（用于测试）"""
    
    async def get_keyword_rankings(
        self,
        keywords: List[str],
        target_domain: str,
        device: str = "desktop",
        location_code: str = "2840",
        language_code: str = "en"
    ) -> List[RankCheckResult]:
        """模拟获取关键词排名"""
        import random
        
        results = []
        for keyword in keywords:
            # 70% 概率上榜
            if random.random() > 0.3:
                position = random.randint(1, 50)
                results.append(RankCheckResult(
                    keyword=keyword,
                    device=device,
                    location=location_code,
                    language=language_code,
                    position=position,
                    found_url=f"https://{target_domain}/page-{random.randint(1, 100)}",
                    page_title=f"Page about {keyword}",
                    page_description=f"Description for {keyword}",
                    is_new=random.random() > 0.8,
                    position_change=random.randint(-10, 10) if random.random() > 0.5 else None,
                    serp_features=random.sample(
                        ["featured_snippet", "people_also_ask", "local_pack"],
                        k=random.randint(0, 2)
                    ),
                    timestamp=datetime.now()
                ))
            else:
                results.append(RankCheckResult(
                    keyword=keyword,
                    device=device,
                    location=location_code,
                    language=language_code,
                    position=None,
                    found_url=None,
                    page_title=None,
                    page_description=None,
                    is_new=False,
                    position_change=None,
                    serp_features=[],
                    timestamp=datetime.now()
                ))
        
        # 模拟 API 延迟
        await asyncio.sleep(0.1 * len(keywords))
        return results
    
    async def get_serp_data(
        self,
        keyword: str,
        location_code: str = "2840",
        language_code: str = "en",
        device: str = "desktop",
        num_results: int = 100
    ) -> Dict[str, Any]:
        """模拟获取 SERP 数据"""
        return {"keyword": keyword, "results": []}


class SerpApiFactory:
    """SERP API 客户端工厂"""
    
    _clients = {
        SerpProvider.DATAFORSEO: DataForSeoClient,
        SerpProvider.SERPAPI: SerpApiClient,
        SerpProvider.CUSTOM: MockSerpClient,
    }
    
    @classmethod
    def create(
        cls,
        provider: str = "dataforseo",
        api_key: Optional[str] = None,
        **kwargs
    ) -> BaseSerpClient:
        """
        创建 SERP API 客户端
        
        Args:
            provider: 提供商名称 (dataforseo/serpapi/custom)
            api_key: API 密钥
            **kwargs: 其他参数
            
        Returns:
            SERP API 客户端实例
        """
        provider_enum = SerpProvider(provider.lower())
        client_class = cls._clients.get(provider_enum, MockSerpClient)
        return client_class(api_key=api_key, **kwargs)
    
    @classmethod
    def get_available_providers(cls) -> List[str]:
        """获取可用的提供商列表"""
        return [p.value for p in SerpProvider]


# 全局函数，方便调用
def create_serp_client(
    provider: str = None,
    api_key: str = None
) -> BaseSerpClient:
    """
    创建 SERP API 客户端的便捷函数
    
    Args:
        provider: 提供商 (默认从环境变量 SERP_PROVIDER 读取)
        api_key: API 密钥
        
    Returns:
        SERP API 客户端
    """
    provider = provider or os.getenv("SERP_PROVIDER", "dataforseo")
    api_key = api_key or os.getenv("DATAFORSEO_API_KEY") or os.getenv("SERPAPI_API_KEY")
    
    # 如果没有 API key，使用模拟客户端
    if not api_key:
        logger.warning("No SERP API key found, using mock client")
        return MockSerpClient()
    
    return SerpApiFactory.create(provider, api_key)


__all__ = [
    "SerpProvider",
    "KeywordRanking",
    "RankCheckResult",
    "BaseSerpClient",
    "DataForSeoClient",
    "SerpApiClient",
    "MockSerpClient",
    "SerpApiFactory",
    "create_serp_client",
]
