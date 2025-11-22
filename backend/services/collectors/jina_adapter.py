"""
Jina Reader AI智能采集适配器
使用Jina Reader API进行智能网页内容提取
"""
import aiohttp
import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class JinaReaderError(Exception):
    """Jina Reader API错误"""
    error_code: int
    message: str
    url: str


@dataclass
class ExtractedContent:
    """提取的内容数据"""
    title: str
    content: str
    markdown: str
    url: str
    images: List[str]
    links: List[str]
    metadata: Dict[str, Any]
    extracted_at: str


class JinaReaderAdapter:
    """Jina Reader AI智能采集适配器"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        初始化适配器
        
        Args:
            api_key: Jina Reader API密钥（可选，免费版不需要）
        """
        self.api_key = api_key
        self.base_url = "https://r.jina.ai"
        self.session = None
        
    async def __aenter__(self):
        """异步上下文管理器入口"""
        headers = {
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (compatible; AIPublishingBot/1.0)"
        }
        
        # 如果有API Key，添加到headers
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        
        self.session = aiohttp.ClientSession(
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=60)
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        if self.session:
            await self.session.close()

    async def extract_content(
        self,
        url: str,
        return_format: str = "markdown"
    ) -> ExtractedContent:
        """
        从URL提取内容
        
        Args:
            url: 目标URL
            return_format: 返回格式 (markdown, html, text)
            
        Returns:
            提取的内容数据
            
        Raises:
            JinaReaderError: 提取失败
        """
        try:
            # Jina Reader的URL格式: https://r.jina.ai/{target_url}
            jina_url = f"{self.base_url}/{url}"
            
            logger.info(f"使用Jina Reader提取内容: {url}")
            
            params = {}
            if return_format:
                params["format"] = return_format
            
            async with self.session.get(jina_url, params=params) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"Jina Reader API错误: {error_text}")
                    raise JinaReaderError(
                        error_code=response.status,
                        message=f"API请求失败: {error_text}",
                        url=url
                    )
                
                # Jina Reader返回的是Markdown格式的文本
                markdown_content = await response.text()
                
                # 解析Markdown内容
                parsed_data = self._parse_markdown(markdown_content)
                
                # 提取图片URL
                images = self._extract_images(markdown_content)
                
                # 提取链接
                links = self._extract_links(markdown_content)
                
                extracted = ExtractedContent(
                    title=parsed_data.get("title", ""),
                    content=parsed_data.get("content", ""),
                    markdown=markdown_content,
                    url=url,
                    images=images,
                    links=links,
                    metadata={
                        "word_count": len(parsed_data.get("content", "")),
                        "image_count": len(images),
                        "link_count": len(links),
                        "has_code": "```" in markdown_content,
                    },
                    extracted_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                )
                
                logger.info(f"成功提取内容: {url}, 字数: {extracted.metadata['word_count']}")
                return extracted
                
        except aiohttp.ClientError as e:
            logger.error(f"网络请求失败: {str(e)}")
            raise JinaReaderError(
                error_code=-1,
                message=f"网络请求失败: {str(e)}",
                url=url
            )
        except Exception as e:
            logger.error(f"内容提取失败: {str(e)}")
            raise JinaReaderError(
                error_code=-1,
                message=f"内容提取失败: {str(e)}",
                url=url
            )
    
    def _parse_markdown(self, markdown: str) -> Dict[str, Any]:
        """
        解析Markdown内容
        
        Args:
            markdown: Markdown文本
            
        Returns:
            解析后的数据
        """
        lines = markdown.split("\n")
        title = ""
        content_lines = []
        
        # 提取标题（第一个# 标题）
        for line in lines:
            if line.startswith("# ") and not title:
                title = line[2:].strip()
            else:
                content_lines.append(line)
        
        # 如果没有找到标题，使用第一行非空内容
        if not title and content_lines:
            for line in content_lines:
                if line.strip():
                    title = line.strip()[:100]  # 限制标题长度
                    break
        
        content = "\n".join(content_lines).strip()
        
        return {
            "title": title,
            "content": content
        }
    
    def _extract_images(self, markdown: str) -> List[str]:
        """
        从Markdown中提取图片URL
        
        Args:
            markdown: Markdown文本
            
        Returns:
            图片URL列表
        """
        # Markdown图片格式: ![alt](url)
        image_pattern = r'!\[.*?\]\((.*?)\)'
        images = re.findall(image_pattern, markdown)
        
        # 过滤有效的URL
        valid_images = []
        for img in images:
            if img.startswith(("http://", "https://")):
                valid_images.append(img)
        
        return valid_images
    
    def _extract_links(self, markdown: str) -> List[str]:
        """
        从Markdown中提取链接
        
        Args:
            markdown: Markdown文本
            
        Returns:
            链接URL列表
        """
        # Markdown链接格式: [text](url)
        link_pattern = r'\[.*?\]\((.*?)\)'
        links = re.findall(link_pattern, markdown)
        
        # 过滤有效的URL（排除图片）
        valid_links = []
        for link in links:
            if link.startswith(("http://", "https://")) and not any(
                link.endswith(ext) for ext in [".jpg", ".jpeg", ".png", ".gif", ".webp"]
            ):
                valid_links.append(link)
        
        return valid_links

    async def extract_batch(
        self,
        urls: List[str],
        return_format: str = "markdown"
    ) -> List[ExtractedContent]:
        """
        批量提取多个URL的内容
        
        Args:
            urls: URL列表
            return_format: 返回格式
            
        Returns:
            提取的内容列表
        """
        results = []
        for url in urls:
            try:
                content = await self.extract_content(url, return_format)
                results.append(content)
            except JinaReaderError as e:
                logger.warning(f"跳过失败的URL: {url}, 错误: {e.message}")
                continue
        
        return results
    
    def convert_to_collected_item(
        self,
        extracted: ExtractedContent,
        source: str = "custom"
    ) -> Dict[str, Any]:
        """
        将提取的内容转换为标准的CollectedItem格式
        
        Args:
            extracted: 提取的内容
            source: 来源标识
            
        Returns:
            标准格式的数据字典
        """
        return {
            "id": hash(extracted.url) % 1000000,  # 简单的ID生成
            "title": extracted.title,
            "content": extracted.content,
            "source": source,
            "source_url": extracted.url,
            "author": None,
            "keywords": [],
            "images": extracted.images,
            "created_at": extracted.extracted_at,
            "metadata": {
                **extracted.metadata,
                "markdown": extracted.markdown,
                "links": extracted.links,
                "extraction_method": "jina_reader"
            }
        }
    
    async def test_connection(self) -> bool:
        """
        测试Jina Reader连接
        
        Returns:
            连接是否成功
        """
        try:
            # 使用一个简单的URL测试
            test_url = "https://example.com"
            jina_url = f"{self.base_url}/{test_url}"
            
            async with self.session.get(jina_url) as response:
                # 200: 成功
                if response.status == 200:
                    return True
                # 402: 余额不足，但API密钥有效
                elif response.status == 402:
                    logger.warning("Jina Reader账户余额不足，但API密钥有效")
                    return True  # 密钥有效，只是余额不足
                # 401: 认证失败
                elif response.status == 401:
                    logger.error("Jina Reader API密钥无效")
                    return False
                # 其他错误
                else:
                    error_text = await response.text()
                    logger.error(f"Jina Reader测试失败: {response.status} - {error_text}")
                    return False
                    
        except Exception as e:
            logger.error(f"Jina Reader连接测试失败: {str(e)}")
            return False
    
    def validate_url(self, url: str) -> bool:
        """
        验证URL格式
        
        Args:
            url: 待验证的URL
            
        Returns:
            是否有效
        """
        url_pattern = re.compile(
            r'^https?://'  # http:// or https://
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain
            r'localhost|'  # localhost
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # IP
            r'(?::\d+)?'  # optional port
            r'(?:/?|[/?]\S+)$', re.IGNORECASE
        )
        return url_pattern.match(url) is not None
    
    def estimate_cost(self, url_count: int) -> float:
        """
        估算API调用成本
        
        Args:
            url_count: URL数量
            
        Returns:
            估算成本（元）
        """
        # Jina Reader免费版有限制，付费版按次收费
        # 这里假设免费版，成本为0
        if not self.api_key:
            return 0.0
        
        # 付费版假设每次0.005元
        cost_per_call = 0.005
        return url_count * cost_per_call
    
    def get_supported_formats(self) -> List[str]:
        """
        获取支持的返回格式
        
        Returns:
            格式列表
        """
        return ["markdown", "html", "text"]


# 便捷函数
async def create_jina_adapter(api_key: Optional[str] = None) -> JinaReaderAdapter:
    """
    创建Jina Reader适配器实例
    
    Args:
        api_key: API密钥（可选）
        
    Returns:
        适配器实例
    """
    adapter = JinaReaderAdapter(api_key)
    await adapter.__aenter__()
    return adapter
