"""
内容格式适配器

将内容自动适配到不同平台的格式要求。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class PlatformLimit:
    title_max: int = 64
    content_max: int = 999999
    image_max: int = 9
    require_image: bool = False
    format_type: str = "html"


@dataclass
class AdaptedContent:
    title: str
    content: str
    summary: Optional[str] = None
    tags: list[str] = None
    image_urls: list[str] = None


class ContentAdapter:
    """
    内容格式适配器
    
    将同一内容适配到不同平台的格式要求。
    """
    
    # 各平台限制配置
    platform_limits: dict[str, PlatformLimit] = {
        "wechat": PlatformLimit(
            title_max=64,
            content_max=999999,
            format_type="html"
        ),
        "weibo": PlatformLimit(
            title_max=200,  # 微博标题实际上用于 alt
            content_max=2000,
            image_max=9,
            format_type="text"
        ),
        "xiaohongshu": PlatformLimit(
            title_max=20,
            content_max=1000,
            image_max=9,
            format_type="markdown"
        ),
        "toutiao": PlatformLimit(
            title_max=30,
            content_max=999999,
            require_image=True,
            format_type="html"
        ),
    }
    
    def __init__(self):
        self._platform_configs = {}
    
    def adapt(
        self,
        content: dict[str, Any],
        platform: str,
        config: dict[str, Any] = None
    ) -> dict[str, Any]:
        """
        适配内容到指定平台
        
        Args:
            content: 原始内容 {title, content, summary, tags}
            platform: 目标平台
            config: 平台配置
            
        Returns:
            适配后的内容
        """
        limit = self.platform_limits.get(platform, PlatformLimit())
        
        # 标题适配
        title = self._adapt_title(
            content.get("title", ""),
            limit.title_max,
            platform
        )
        
        # 内容适配
        adapted_content = self._adapt_content(
            content.get("content", ""),
            limit,
            platform
        )
        
        # 摘要生成
        summary = self._generate_summary(
            content.get("content", ""),
            content.get("summary"),
            platform
        )
        
        # 标签处理
        tags = self._process_tags(content.get("tags", []), platform)
        
        return {
            "title": title,
            "content": adapted_content,
            "summary": summary,
            "tags": tags,
            "image_urls": content.get("image_urls", [])
        }
    
    def _adapt_title(self, title: str, max_length: int, platform: str) -> str:
        """适配标题长度"""
        if not title:
            return ""
        
        # 微信/头条需要简短标题
        if platform in ("wechat", "toutiao"):
            if len(title) > max_length:
                # 截断并添加省略号
                return title[:max_length-3].strip() + "..."
            return title
        
        # 微博/小红书可能需要更长或更短的标题
        if platform == "xiaohongshu":
            # 小红书标题建议20字以内但不是强制的
            if len(title) > 20:
                return title[:17].strip() + "..."
            return title
        
        return title
    
    def _adapt_content(
        self,
        content: str,
        limit: PlatformLimit,
        platform: str
    ) -> str:
        """适配内容"""
        if not content:
            return ""
        
        # 统一处理 HTML 标签
        plain = self._strip_html(content) if limit.format_type == "text" else content
        
        # 截断超长内容
        if len(plain) > limit.content_max:
            plain = plain[:limit.content_max-3].strip() + "..."
        
        # 平台特定处理
        if platform == "weibo":
            plain = self._adapt_for_weibo(plain)
        elif platform == "xiaohongshu":
            plain = self._adapt_for_xiaohongshu(plain)
        elif platform == "toutiao":
            plain = self._adapt_for_toutiao(plain, limit)
        
        return plain
    
    def _generate_summary(
        self,
        content: str,
        existing_summary: Optional[str],
        platform: str
    ) -> Optional[str]:
        """生成摘要"""
        if existing_summary:
            return existing_summary[:120] if len(existing_summary) > 120 else existing_summary
        
        # 从内容中提取摘要
        plain = self._strip_html(content)
        
        if platform == "wechat":
            # 微信使用前120字作为摘要
            return plain[:120].strip() if len(plain) > 120 else plain.strip()
        
        if platform == "toutiao":
            # 头条需要AI摘要
            return self._generate_ai_summary(plain, max_length=80)
        
        if platform == "xiaohongshu":
            # 小红书用话题标签替代摘要
            return None
        
        return plain[:100].strip() if len(plain) > 100 else plain.strip()
    
    def _process_tags(self, tags: list[str], platform: str) -> list[str]:
        """处理标签"""
        if not tags:
            return []
        
        # 微博/小红书需要 #话题# 格式
        if platform in ("weibo", "xiaohongshu"):
            return [f"#{tag}#" if not tag.startswith("#") else tag for tag in tags[:5]]
        
        return tags[:10]
    
    def _strip_html(self, content: str) -> str:
        """去除 HTML 标签"""
        # 移除 script 和 style 标签
        content = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL | re.IGNORECASE)
        content = re.sub(r'<style[^>]*>.*?</style>', '', content, flags=re.DOTALL | re.IGNORECASE)
        # 移除 HTML 标签
        content = re.sub(r'<[^>]+>', '', content)
        # 清理空白
        content = re.sub(r'\s+', ' ', content).strip()
        return content
    
    def _adapt_for_weibo(self, content: str) -> str:
        """微博格式适配"""
        # 添加换行增强可读性
        lines = content.split('.')
        return '。'.join(lines) if '.' in content else content
    
    def _adapt_for_xiaohongshu(self, content: str) -> str:
        """小红书格式适配"""
        # 添加 emoji 和换行
        lines = content.split('\n')
        if len(lines) > 1:
            # 添加一点格式
            return '\n\n'.join(lines)
        return content
    
    def _adapt_for_toutiao(self, content: str, limit: PlatformLimit) -> str:
        """头条格式适配"""
        # 确保有足够的正文内容
        if len(content) < 100:
            return content + "\n\n" + "本文由 Autograph.ai 生成"
        return content
    
    def _generate_ai_summary(self, content: str, max_length: int = 80) -> str:
        """生成 AI 摘要（简化版本）"""
        # 取第一段或前几句话
        sentences = content.split('。')
        summary = sentences[0] if sentences else content
        
        # 清理
        summary = self._strip_html(summary)
        
        if len(summary) > max_length:
            summary = summary[:max_length-3] + "..."
        
        return summary.strip()
    
    def get_platform_info(self, platform: str) -> dict[str, Any]:
        """获取平台信息"""
        limits = self.platform_limits.get(platform, PlatformLimit())
        
        info = {
            "platform": platform,
            "title_max": limits.title_max,
            "content_max": limits.content_max,
            "image_max": limits.image_max,
            "require_image": limits.require_image,
            "format_type": limits.format_type,
        }
        
        return info
    
    def validate_content(
        self,
        content: dict[str, Any],
        platform: str
    ) -> dict[str, Any]:
        """
        验证内容是否符合平台要求
        
        Returns:
            {valid: bool, errors: list[str], warnings: list[str]}
        """
        errors = []
        warnings = []
        
        limit = self.platform_limits.get(platform, PlatformLimit())
        
        # 标题检查
        title = content.get("title", "")
        if not title:
            errors.append("标题不能为空")
        elif len(title) > limit.title_max:
            errors.append(f"标题超过{limit.title_max}字限制")
        
        # 内容检查
        plain_content = self._strip_html(content.get("content", ""))
        if not plain_content:
            errors.append("内容不能为空")
        elif len(plain_content) > limit.content_max:
            errors.append(f"内容超过{limit.content_max}字限制")
        
        # 图片检查
        images = content.get("image_urls", [])
        if limit.require_image and not images:
            warnings.append("该平台建议添加图片")
        if len(images) > limit.image_max:
            warnings.append(f"图片超过{limit.image_max}张限制")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
