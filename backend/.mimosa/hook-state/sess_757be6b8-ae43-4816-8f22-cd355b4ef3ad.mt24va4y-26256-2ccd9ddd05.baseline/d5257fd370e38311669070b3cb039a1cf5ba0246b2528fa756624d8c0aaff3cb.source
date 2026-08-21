"""
聚合数据API适配器
负责调用聚合数据API获取微博、知乎、百度等平台的热门内容
"""
import aiohttp
import asyncio
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import logging
from datetime import datetime
import json

logger = logging.getLogger(__name__)


@dataclass
class JuheAPIError(Exception):
    """聚合数据API错误"""
    error_code: int
    message: str
    service: str


@dataclass
class CollectedItem:
    """采集的数据项"""
    id: int
    title: str
    content: str
    source: str
    source_url: str
    author: Optional[str] = None
    keywords: List[str] = None
    images: List[str] = None
    created_at: str = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        """初始化默认值"""
        if self.keywords is None:
            self.keywords = []
        if self.images is None:
            self.images = []
        if self.metadata is None:
            self.metadata = {}


class JuheAPIAdapter:
    """聚合数据API适配器"""
    
    def __init__(self, api_key: str):
        """
        初始化适配器
        
        Args:
            api_key: 聚合数据API密钥
        """
        self.api_key = api_key
        self.base_url = "http://apis.juhe.cn"
        self.session = None
        
        # API接口映射 - 使用头条新闻API作为测试端点
        self.api_endpoints = {
            "weibo": "/toutiao/index",  # 头条新闻API（用于测试连接）
            "zhihu": "/toutiao/index",  # 暂时使用头条API
            "baidu": "/toutiao/index",  # 暂时使用头条API
        }
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30)
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        if self.session:
            await self.session.close()

    async def _make_request(
        self,
        endpoint: str,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        发起API请求
        
        Args:
            endpoint: API端点
            params: 请求参数
            
        Returns:
            API响应数据
            
        Raises:
            JuheAPIError: API调用失败
        """
        # 添加API密钥
        params["key"] = self.api_key
        
        # 根据endpoint选择正确的base_url
        if endpoint == "/toutiao/index":
            url = f"http://v.juhe.cn{endpoint}"
        else:
            url = f"{self.base_url}{endpoint}"
        
        try:
            logger.info(f"调用聚合数据API: {url}")
            async with self.session.get(url, params=params) as response:
                data = await response.json()
                
                # 聚合数据API使用两种错误码格式
                # 1. error_code: 新版API
                # 2. resultcode: 旧版API (如头条新闻)
                error_code = data.get("error_code")
                result_code = data.get("resultcode")
                
                # 检查新版API的error_code
                if error_code is not None and error_code != 0:
                    error_msg = data.get("reason", "未知错误")
                    logger.error(f"聚合数据API错误 (error_code={error_code}): {error_msg}")
                    raise JuheAPIError(
                        error_code=error_code,
                        message=error_msg,
                        service="juhe"
                    )
                
                # 检查旧版API的resultcode (200表示成功)
                if result_code is not None and result_code != "200":
                    error_msg = data.get("reason", "未知错误")
                    logger.error(f"聚合数据API错误 (resultcode={result_code}): {error_msg}")
                    raise JuheAPIError(
                        error_code=int(result_code) if result_code.isdigit() else -1,
                        message=error_msg,
                        service="juhe"
                    )
                
                return data
                
        except aiohttp.ClientError as e:
            logger.error(f"网络请求失败: {str(e)}")
            raise JuheAPIError(
                error_code=-1,
                message=f"网络请求失败: {str(e)}",
                service="juhe"
            )
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败: {str(e)}")
            raise JuheAPIError(
                error_code=-1,
                message=f"响应数据格式错误: {str(e)}",
                service="juhe"
            )
    
    async def fetch_weibo_trending(self, count: int = 10) -> List[CollectedItem]:
        """
        获取微博热搜
        
        Args:
            count: 获取数量
            
        Returns:
            采集的数据列表
        """
        try:
            # 注意：这里使用头条热点API作为示例
            # 实际使用时需要根据聚合数据的具体API文档调整
            params = {
                "type": "top",  # 头条
            }
            
            data = await self._make_request(self.api_endpoints["weibo"], params)
            
            items = []
            result_data = data.get("result", {}).get("data", [])
            
            for i, item in enumerate(result_data[:count]):
                collected_item = CollectedItem(
                    id=i + 1,
                    title=item.get("title", ""),
                    content=item.get("content", item.get("title", "")),
                    source="weibo",
                    source_url=item.get("url", ""),
                    author=item.get("author_name", "微博用户"),
                    keywords=[],
                    images=[],
                    created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    metadata={
                        "category": item.get("category", ""),
                        "thumbnail": item.get("thumbnail_pic_s", ""),
                        "original_data": item
                    }
                )
                items.append(collected_item)
            
            logger.info(f"成功获取微博热搜 {len(items)} 条")
            return items
            
        except Exception as e:
            logger.error(f"获取微博热搜失败: {str(e)}")
            raise
    
    async def fetch_zhihu_trending(self, count: int = 10) -> List[CollectedItem]:
        """
        获取知乎热榜
        
        Args:
            count: 获取数量
            
        Returns:
            采集的数据列表
        """
        try:
            # 知乎热榜API参数
            params = {}
            
            data = await self._make_request(self.api_endpoints["zhihu"], params)
            
            items = []
            result_data = data.get("result", [])
            
            for i, item in enumerate(result_data[:count]):
                collected_item = CollectedItem(
                    id=i + 1,
                    title=item.get("title", ""),
                    content=item.get("excerpt", item.get("title", "")),
                    source="zhihu",
                    source_url=item.get("url", ""),
                    author=item.get("author", "知乎用户"),
                    keywords=[],
                    images=[],
                    created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    metadata={
                        "hot_value": item.get("hot_value", 0),
                        "answer_count": item.get("answer_count", 0),
                        "follower_count": item.get("follower_count", 0),
                        "original_data": item
                    }
                )
                items.append(collected_item)
            
            logger.info(f"成功获取知乎热榜 {len(items)} 条")
            return items
            
        except Exception as e:
            logger.error(f"获取知乎热榜失败: {str(e)}")
            raise

    async def fetch_baidu_trending(self, count: int = 10) -> List[CollectedItem]:
        """
        获取百度热搜
        
        Args:
            count: 获取数量
            
        Returns:
            采集的数据列表
        """
        try:
            # 百度热搜API参数
            params = {}
            
            data = await self._make_request(self.api_endpoints["baidu"], params)
            
            items = []
            result_data = data.get("result", [])
            
            for i, item in enumerate(result_data[:count]):
                collected_item = CollectedItem(
                    id=i + 1,
                    title=item.get("keyword", ""),
                    content=item.get("desc", item.get("keyword", "")),
                    source="baidu",
                    source_url=item.get("url", ""),
                    author="百度热搜",
                    keywords=[item.get("keyword", "")],
                    images=[],
                    created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    metadata={
                        "rank": item.get("rank", i + 1),
                        "search_index": item.get("search_index", 0),
                        "original_data": item
                    }
                )
                items.append(collected_item)
            
            logger.info(f"成功获取百度热搜 {len(items)} 条")
            return items
            
        except Exception as e:
            logger.error(f"获取百度热搜失败: {str(e)}")
            raise
    
    async def fetch_platform_data(
        self,
        platform: str,
        count: int = 10,
        keywords: List[str] = None
    ) -> List[CollectedItem]:
        """
        根据平台获取数据
        
        Args:
            platform: 平台名称 (weibo, zhihu, baidu)
            count: 获取数量
            keywords: 关键词列表（暂时不支持，聚合数据API通常返回固定热榜）
            
        Returns:
            采集的数据列表
        """
        if platform == "weibo":
            return await self.fetch_weibo_trending(count)
        elif platform == "zhihu":
            return await self.fetch_zhihu_trending(count)
        elif platform == "baidu":
            return await self.fetch_baidu_trending(count)
        else:
            raise ValueError(f"不支持的平台: {platform}")
    
    def _parse_response(self, response: Dict, platform: str) -> List[Dict]:
        """
        解析API响应数据
        
        Args:
            response: API响应
            platform: 平台名称
            
        Returns:
            解析后的数据列表
        """
        # 这个方法可以根据不同平台的响应格式进行定制化解析
        if platform == "weibo":
            return response.get("result", {}).get("data", [])
        elif platform == "zhihu":
            return response.get("result", [])
        elif platform == "baidu":
            return response.get("result", [])
        else:
            return []
    
    async def test_connection(self) -> bool:
        """
        测试API连接
        
        Returns:
            连接是否成功
        """
        try:
            # 尝试获取一条微博数据来测试连接
            await self.fetch_weibo_trending(1)
            return True
        except Exception as e:
            logger.error(f"聚合数据API连接测试失败: {str(e)}")
            return False
    
    def get_supported_platforms(self) -> List[str]:
        """
        获取支持的平台列表
        
        Returns:
            支持的平台列表
        """
        return list(self.api_endpoints.keys())
    
    def calculate_cost(self, call_count: int) -> float:
        """
        计算API调用成本
        
        Args:
            call_count: 调用次数
            
        Returns:
            成本（元）
        """
        # 聚合数据API通常按次收费，这里假设每次0.01元
        cost_per_call = 0.01
        return call_count * cost_per_call


# 便捷函数
async def create_juhe_adapter(api_key: str) -> JuheAPIAdapter:
    """
    创建聚合数据适配器实例
    
    Args:
        api_key: API密钥
        
    Returns:
        适配器实例
    """
    adapter = JuheAPIAdapter(api_key)
    await adapter.__aenter__()
    return adapter
