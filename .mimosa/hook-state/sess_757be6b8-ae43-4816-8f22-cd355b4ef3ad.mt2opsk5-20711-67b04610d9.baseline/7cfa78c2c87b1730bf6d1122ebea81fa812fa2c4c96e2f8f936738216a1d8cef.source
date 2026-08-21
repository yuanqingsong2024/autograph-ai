"""
图片提取工具类
从HTML内容中提取图片URL和相关信息
支持处理相对URL和绝对URL
"""
import re
import logging
from typing import List, Dict, Any, Optional
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class ImageInfo:
    """图片信息数据类"""
    
    def __init__(
        self,
        url: str,
        alt: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None
    ):
        self.url = url
        self.alt = alt
        self.width = width
        self.height = height
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'url': self.url,
            'alt': self.alt,
            'width': self.width,
            'height': self.height
        }
    
    def __eq__(self, other):
        if not isinstance(other, ImageInfo):
            return False
        return self.url == other.url
    
    def __hash__(self):
        return hash(self.url)


class ImageExtractor:
    """
    图片提取器
    
    从HTML内容中提取所有图片URL，支持：
    - 提取img标签的src属性
    - 处理相对URL和绝对URL
    - 提取alt属性作为描述
    - 提取width和height属性
    - 过滤无效图片URL
    """
    
    # 支持的图片协议
    VALID_PROTOCOLS = ('http://', 'https://', '//')
    
    # 常见的图片文件扩展名
    IMAGE_EXTENSIONS = (
        '.jpg', '.jpeg', '.png', '.gif', '.webp', 
        '.bmp', '.svg', '.ico', '.tiff', '.tif'
    )
    
    # 需要过滤的图片URL模式（如追踪像素、广告等）
    FILTER_PATTERNS = [
        r'pixel\.',
        r'tracking\.',
        r'beacon\.',
        r'analytics\.',
        r'1x1\.',
        r'spacer\.',
        r'blank\.',
        r'transparent\.',
    ]
    
    def __init__(self, base_url: Optional[str] = None):
        """
        初始化图片提取器
        
        Args:
            base_url: 基础URL，用于处理相对路径
        """
        self.base_url = base_url
        self._filter_regex = re.compile(
            '|'.join(self.FILTER_PATTERNS), 
            re.IGNORECASE
        )
    
    def extract_from_html(
        self,
        html_content: str,
        base_url: Optional[str] = None
    ) -> List[ImageInfo]:
        """
        从HTML内容中提取所有图片信息
        
        Args:
            html_content: HTML内容字符串
            base_url: 基础URL（可选，用于处理相对路径）
            
        Returns:
            ImageInfo对象列表
        """
        if not html_content:
            return []
        
        effective_base_url = base_url or self.base_url
        images: List[ImageInfo] = []
        seen_urls: set = set()
        
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # 提取所有img标签
            img_tags = soup.find_all('img')
            
            for img in img_tags:
                image_info = self._parse_img_tag(img, effective_base_url)
                if image_info and image_info.url not in seen_urls:
                    seen_urls.add(image_info.url)
                    images.append(image_info)
            
            # 也提取background-image中的图片URL
            bg_images = self._extract_background_images(soup, effective_base_url)
            for img_info in bg_images:
                if img_info.url not in seen_urls:
                    seen_urls.add(img_info.url)
                    images.append(img_info)
            
            logger.debug(f"从HTML中提取了 {len(images)} 张图片")
            
        except Exception as e:
            logger.warning(f"解析HTML提取图片失败: {str(e)}")
        
        return images
    
    def _parse_img_tag(
        self,
        img_tag,
        base_url: Optional[str]
    ) -> Optional[ImageInfo]:
        """
        解析单个img标签
        
        Args:
            img_tag: BeautifulSoup img标签对象
            base_url: 基础URL
            
        Returns:
            ImageInfo对象，如果无效则返回None
        """
        # 获取图片URL（优先使用data-src，然后是src）
        url = (
            img_tag.get('data-src') or 
            img_tag.get('data-original') or
            img_tag.get('data-lazy-src') or
            img_tag.get('src')
        )
        
        if not url:
            return None
        
        # 处理URL
        processed_url = self._process_url(url, base_url)
        if not processed_url:
            return None
        
        # 验证URL
        if not self._is_valid_image_url(processed_url):
            return None
        
        # 提取alt属性
        alt = img_tag.get('alt', '').strip() or None
        
        # 提取尺寸
        width = self._parse_dimension(img_tag.get('width'))
        height = self._parse_dimension(img_tag.get('height'))
        
        return ImageInfo(
            url=processed_url,
            alt=alt,
            width=width,
            height=height
        )
    
    def _process_url(
        self,
        url: str,
        base_url: Optional[str]
    ) -> Optional[str]:
        """
        处理图片URL，将相对URL转换为绝对URL
        
        Args:
            url: 原始URL
            base_url: 基础URL
            
        Returns:
            处理后的绝对URL，如果无效则返回None
        """
        if not url:
            return None
        
        url = url.strip()
        
        # 跳过data URI
        if url.startswith('data:'):
            return None
        
        # 跳过空白或无效URL
        if not url or url in ('#', 'javascript:void(0)', 'about:blank'):
            return None
        
        # 处理协议相对URL（以//开头）
        if url.startswith('//'):
            return 'https:' + url
        
        # 已经是绝对URL
        if url.startswith(('http://', 'https://')):
            return url
        
        # 相对URL，需要基础URL来转换
        if base_url:
            try:
                return urljoin(base_url, url)
            except Exception as e:
                logger.debug(f"URL合并失败: {url}, base: {base_url}, error: {e}")
                return None
        
        # 没有基础URL且是相对路径，无法处理
        return None
    
    def _is_valid_image_url(self, url: str) -> bool:
        """
        验证图片URL是否有效
        
        Args:
            url: 图片URL
            
        Returns:
            是否有效
        """
        if not url:
            return False
        
        # 检查协议
        if not url.startswith(('http://', 'https://')):
            return False
        
        # 检查是否是追踪像素等需要过滤的URL
        if self._filter_regex.search(url):
            return False
        
        # 解析URL
        try:
            parsed = urlparse(url)
            # 确保有主机名
            if not parsed.netloc:
                return False
        except Exception:
            return False
        
        return True
    
    def _parse_dimension(self, value: Any) -> Optional[int]:
        """
        解析尺寸值
        
        Args:
            value: 尺寸值（可能是字符串或数字）
            
        Returns:
            整数尺寸值，如果无效则返回None
        """
        if value is None:
            return None
        
        try:
            # 移除可能的单位（如px）
            if isinstance(value, str):
                value = re.sub(r'[^\d]', '', value)
            
            if value:
                return int(value)
        except (ValueError, TypeError):
            pass
        
        return None
    
    def _extract_background_images(
        self,
        soup: BeautifulSoup,
        base_url: Optional[str]
    ) -> List[ImageInfo]:
        """
        从style属性中提取background-image URL
        
        Args:
            soup: BeautifulSoup对象
            base_url: 基础URL
            
        Returns:
            ImageInfo对象列表
        """
        images: List[ImageInfo] = []
        
        # 查找所有带style属性的元素
        elements_with_style = soup.find_all(style=True)
        
        # 正则匹配background-image: url(...)
        bg_pattern = re.compile(
            r'background(?:-image)?\s*:\s*url\s*\(\s*[\'"]?([^\'"\)]+)[\'"]?\s*\)',
            re.IGNORECASE
        )
        
        for element in elements_with_style:
            style = element.get('style', '')
            matches = bg_pattern.findall(style)
            
            for url in matches:
                processed_url = self._process_url(url, base_url)
                if processed_url and self._is_valid_image_url(processed_url):
                    images.append(ImageInfo(url=processed_url))
        
        return images
    
    def extract_urls_only(
        self,
        html_content: str,
        base_url: Optional[str] = None
    ) -> List[str]:
        """
        仅提取图片URL列表（简化版本）
        
        Args:
            html_content: HTML内容
            base_url: 基础URL
            
        Returns:
            图片URL列表
        """
        images = self.extract_from_html(html_content, base_url)
        return [img.url for img in images]
    
    def extract_to_dict_list(
        self,
        html_content: str,
        base_url: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        提取图片信息并转换为字典列表
        
        Args:
            html_content: HTML内容
            base_url: 基础URL
            
        Returns:
            图片信息字典列表
        """
        images = self.extract_from_html(html_content, base_url)
        return [img.to_dict() for img in images]


# 便捷函数
def extract_images_from_html(
    html_content: str,
    base_url: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    从HTML内容中提取图片信息的便捷函数
    
    Args:
        html_content: HTML内容
        base_url: 基础URL（用于处理相对路径）
        
    Returns:
        图片信息字典列表，每个字典包含 url, alt, width, height
    """
    extractor = ImageExtractor(base_url)
    return extractor.extract_to_dict_list(html_content, base_url)


def extract_image_urls(
    html_content: str,
    base_url: Optional[str] = None
) -> List[str]:
    """
    从HTML内容中提取图片URL的便捷函数
    
    Args:
        html_content: HTML内容
        base_url: 基础URL
        
    Returns:
        图片URL列表
    """
    extractor = ImageExtractor(base_url)
    return extractor.extract_urls_only(html_content, base_url)
