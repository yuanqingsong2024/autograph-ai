"""
Dify智能体适配器
使用Dify平台的AI智能体优化采集内容
"""
import aiohttp
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import logging
from datetime import datetime
import json

logger = logging.getLogger(__name__)


@dataclass
class DifyAPIError(Exception):
    """Dify API错误"""
    error_code: int
    message: str
    task: str


@dataclass
class OptimizedContent:
    """优化后的内容"""
    original_content: str
    keywords: List[str]
    summary: str
    sentiment: Optional[str]
    topics: List[str]
    metadata: Dict[str, Any]
    optimized_at: str


class DifyAgentAdapter:
    """Dify智能体适配器"""
    
    def __init__(self, api_key: str, agent_id: Optional[str] = None):
        """
        初始化适配器
        
        Args:
            api_key: Dify API密钥
            agent_id: 智能体ID（可选）
        """
        self.api_key = api_key
        self.agent_id = agent_id
        self.base_url = "https://api.dify.ai/v1"
        self.session = None
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        self.session = aiohttp.ClientSession(
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=60)
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        if self.session:
            await self.session.close()

    async def _call_completion(
        self,
        prompt: str,
        user: str = "default_user"
    ) -> str:
        """
        调用Dify completion API
        
        Args:
            prompt: 提示词
            user: 用户标识
            
        Returns:
            AI响应文本
            
        Raises:
            DifyAPIError: API调用失败
        """
        url = f"{self.base_url}/completion-messages"
        
        payload = {
            "inputs": {},
            "query": prompt,
            "response_mode": "blocking",
            "user": user
        }
        
        try:
            logger.info(f"调用Dify API: {url}")
            async with self.session.post(url, json=payload) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"Dify API错误: {error_text}")
                    raise DifyAPIError(
                        error_code=response.status,
                        message=f"API请求失败: {error_text}",
                        task="completion"
                    )
                
                data = await response.json()
                return data.get("answer", "")
                
        except aiohttp.ClientError as e:
            logger.error(f"网络请求失败: {str(e)}")
            raise DifyAPIError(
                error_code=-1,
                message=f"网络请求失败: {str(e)}",
                task="completion"
            )
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败: {str(e)}")
            raise DifyAPIError(
                error_code=-1,
                message=f"响应数据格式错误: {str(e)}",
                task="completion"
            )
    
    async def optimize_content(
        self,
        content: str,
        task: str = "extract_keywords_and_summary"
    ) -> OptimizedContent:
        """
        优化内容
        
        Args:
            content: 原始内容
            task: 任务类型
            
        Returns:
            优化后的内容
        """
        try:
            # 构建提示词
            if task == "extract_keywords_and_summary":
                prompt = f"""请分析以下内容，提取关键词和生成摘要：

内容：
{content[:2000]}  # 限制长度避免超出token限制

请以JSON格式返回：
{{
    "keywords": ["关键词1", "关键词2", ...],
    "summary": "内容摘要",
    "topics": ["主题1", "主题2", ...],
    "sentiment": "positive/neutral/negative"
}}
"""
            else:
                prompt = content
            
            # 调用API
            response_text = await self._call_completion(prompt)
            
            # 解析响应
            try:
                # 尝试解析JSON
                result = json.loads(response_text)
                keywords = result.get("keywords", [])
                summary = result.get("summary", "")
                topics = result.get("topics", [])
                sentiment = result.get("sentiment", "neutral")
            except json.JSONDecodeError:
                # 如果不是JSON，使用简单解析
                keywords = self._extract_keywords_from_text(response_text)
                summary = response_text[:200]
                topics = []
                sentiment = "neutral"
            
            optimized = OptimizedContent(
                original_content=content,
                keywords=keywords,
                summary=summary,
                sentiment=sentiment,
                topics=topics,
                metadata={
                    "task": task,
                    "response_length": len(response_text),
                    "content_length": len(content)
                },
                optimized_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
            
            logger.info(f"内容优化完成，提取关键词: {len(keywords)} 个")
            return optimized
            
        except Exception as e:
            logger.error(f"内容优化失败: {str(e)}")
            raise
    
    async def extract_keywords(
        self,
        content: str,
        max_keywords: int = 10
    ) -> List[str]:
        """
        提取关键词
        
        Args:
            content: 内容文本
            max_keywords: 最大关键词数量
            
        Returns:
            关键词列表
        """
        try:
            prompt = f"""请从以下内容中提取{max_keywords}个最重要的关键词，用逗号分隔：

{content[:1500]}

关键词："""
            
            response = await self._call_completion(prompt)
            
            # 解析关键词
            keywords = [kw.strip() for kw in response.split(",")]
            keywords = [kw for kw in keywords if kw][:max_keywords]
            
            logger.info(f"提取关键词: {keywords}")
            return keywords
            
        except Exception as e:
            logger.error(f"关键词提取失败: {str(e)}")
            return []
    
    async def generate_summary(
        self,
        content: str,
        max_length: int = 200
    ) -> str:
        """
        生成摘要
        
        Args:
            content: 内容文本
            max_length: 最大摘要长度
            
        Returns:
            摘要文本
        """
        try:
            prompt = f"""请为以下内容生成一个{max_length}字以内的摘要：

{content[:2000]}

摘要："""
            
            summary = await self._call_completion(prompt)
            summary = summary.strip()[:max_length]
            
            logger.info(f"生成摘要: {len(summary)} 字")
            return summary
            
        except Exception as e:
            logger.error(f"摘要生成失败: {str(e)}")
            return content[:max_length]

    async def detect_sentiment(self, content: str) -> str:
        """
        检测情感倾向
        
        Args:
            content: 内容文本
            
        Returns:
            情感标签 (positive/neutral/negative)
        """
        try:
            prompt = f"""请分析以下内容的情感倾向，只返回：positive（积极）、neutral（中性）或negative（消极）

内容：
{content[:1000]}

情感："""
            
            sentiment = await self._call_completion(prompt)
            sentiment = sentiment.strip().lower()
            
            # 标准化情感标签
            if "positive" in sentiment or "积极" in sentiment:
                return "positive"
            elif "negative" in sentiment or "消极" in sentiment:
                return "negative"
            else:
                return "neutral"
                
        except Exception as e:
            logger.error(f"情感检测失败: {str(e)}")
            return "neutral"
    
    async def detect_sensitive_content(self, content: str) -> Dict[str, Any]:
        """
        检测敏感内容
        
        Args:
            content: 内容文本
            
        Returns:
            检测结果
        """
        try:
            prompt = f"""请检测以下内容是否包含敏感信息（政治、暴力、色情等），返回JSON格式：

内容：
{content[:1000]}

返回格式：
{{
    "is_sensitive": true/false,
    "categories": ["类别1", "类别2"],
    "confidence": 0.0-1.0
}}
"""
            
            response = await self._call_completion(prompt)
            
            try:
                result = json.loads(response)
                return {
                    "is_sensitive": result.get("is_sensitive", False),
                    "categories": result.get("categories", []),
                    "confidence": result.get("confidence", 0.0)
                }
            except json.JSONDecodeError:
                return {
                    "is_sensitive": False,
                    "categories": [],
                    "confidence": 0.0
                }
                
        except Exception as e:
            logger.error(f"敏感内容检测失败: {str(e)}")
            return {
                "is_sensitive": False,
                "categories": [],
                "confidence": 0.0
            }
    
    def _extract_keywords_from_text(self, text: str) -> List[str]:
        """
        从文本中简单提取关键词（备用方法）
        
        Args:
            text: 文本内容
            
        Returns:
            关键词列表
        """
        # 简单的关键词提取：按逗号、顿号、分号分割
        keywords = []
        for sep in [",", "，", "、", ";", "；"]:
            if sep in text:
                keywords = [kw.strip() for kw in text.split(sep)]
                break
        
        # 过滤空值和过长的词
        keywords = [kw for kw in keywords if kw and len(kw) < 20]
        return keywords[:10]
    
    async def batch_optimize(
        self,
        contents: List[str]
    ) -> List[OptimizedContent]:
        """
        批量优化内容
        
        Args:
            contents: 内容列表
            
        Returns:
            优化结果列表
        """
        results = []
        for content in contents:
            try:
                optimized = await self.optimize_content(content)
                results.append(optimized)
            except Exception as e:
                logger.warning(f"批量优化失败，跳过: {str(e)}")
                # 创建一个默认的优化结果
                results.append(OptimizedContent(
                    original_content=content,
                    keywords=[],
                    summary=content[:200],
                    sentiment="neutral",
                    topics=[],
                    metadata={"error": str(e)},
                    optimized_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                ))
        
        return results
    
    async def test_connection(self) -> bool:
        """
        测试Dify API连接
        
        Returns:
            连接是否成功
        """
        try:
            # 使用简单的测试提示
            await self._call_completion("测试连接")
            return True
        except Exception as e:
            logger.error(f"Dify API连接测试失败: {str(e)}")
            return False
    
    def estimate_cost(self, content_count: int, avg_length: int = 500) -> float:
        """
        估算API调用成本
        
        Args:
            content_count: 内容数量
            avg_length: 平均内容长度
            
        Returns:
            估算成本（元）
        """
        # Dify按token收费，这里简化计算
        # 假设每1000 tokens约0.01元
        tokens_per_content = avg_length / 2  # 粗略估算
        total_tokens = content_count * tokens_per_content
        cost = (total_tokens / 1000) * 0.01
        return round(cost, 4)
    
    def get_supported_tasks(self) -> List[str]:
        """
        获取支持的任务类型
        
        Returns:
            任务类型列表
        """
        return [
            "extract_keywords_and_summary",
            "extract_keywords",
            "generate_summary",
            "detect_sentiment",
            "detect_sensitive_content"
        ]


# 便捷函数
async def create_dify_adapter(
    api_key: str,
    agent_id: Optional[str] = None
) -> DifyAgentAdapter:
    """
    创建Dify适配器实例
    
    Args:
        api_key: API密钥
        agent_id: 智能体ID（可选）
        
    Returns:
        适配器实例
    """
    adapter = DifyAgentAdapter(api_key, agent_id)
    await adapter.__aenter__()
    return adapter
