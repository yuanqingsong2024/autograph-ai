"""
内容变形引擎
支持多平台内容适配和查封规避
"""
import re
import hashlib
import secrets
import random
from typing import Optional
from pydantic import BaseModel
from enum import Enum


class AdaptationMode(str, Enum):
    """适配模式"""
    WEIBO = "weibo"
    ZHIHU = "zhihu"
    XIAOHONGSHU = "xiaohongshu"
    DOUYIN = "douyin"
    WECHAT = "wechat"


class PlatformConfig(BaseModel):
    """平台配置"""
    mode: AdaptationMode
    max_length: int = 2000
    emoji_allowed: bool = True
    hashtag_required: bool = False


# 平台配置
PLATFORM_CONFIGS = {
    AdaptationMode.WEIBO: PlatformConfig(mode=AdaptationMode.WEIBO, max_length=2000, emoji_allowed=True, hashtag_required=True),
    AdaptationMode.ZHIHU: PlatformConfig(mode=AdaptationMode.ZHIHU, max_length=5000, emoji_allowed=False, hashtag_required=False),
    AdaptationMode.XIAOHONGSHU: PlatformConfig(mode=AdaptationMode.XIAOHONGSHU, max_length=1000, emoji_allowed=True, hashtag_required=True),
    AdaptationMode.DOUYIN: PlatformConfig(mode=AdaptationMode.DOUYIN, max_length=150, emoji_allowed=True, hashtag_required=True),
    AdaptationMode.WECHAT: PlatformConfig(mode=AdaptationMode.WECHAT, max_length=60000, emoji_allowed=True, hashtag_required=False),
}

# 同义词映射（用于内容变形）
SYNONYM_PAIRS = [
    # 程度副词
    (r"非常", "特别"),
    (r"十分", "相当"),
    (r"极其", "超"),
    # 连接词
    (r"首先", "开头"),
    (r"其次", "接着"),
    (r"最后", "结尾"),
    (r"综上所述", "总而言之"),
    # 句式
    (r"我认为", "我的看法是"),
    (r"大家都知道", "一般来说"),
]

# 句式重组模式
SENTENCE_SPLITS = r'[。！？\n]+'


class ContentAdapter:
    """内容适配器"""
    
    def __init__(self, config: PlatformConfig):
        self.config = config
    
    def adapt(self, content: str, style_guide: Optional[dict] = None) -> str:
        """
        适配内容到指定平台
        
        Args:
            content: 原始内容
            style_guide: 风格指南
        
        Returns:
            适配后的内容
        """
        result = content
        
        # 1. 长度截断
        result = self._truncate(result)
        
        # 2. 句式变形
        result = self._restructure_sentences(result)
        
        # 3. 添加 emoji（如果允许）
        if self.config.emoji_allowed:
            result = self._add_emoji(result)
        
        # 4. 添加 hashtag（如果需要）
        if self.config.hashtag_required:
            result = self._add_hashtags(result)
        
        # 5. 平台特定格式
        result = self._apply_format(result)
        
        return result
    
    def _truncate(self, content: str) -> str:
        """截断内容到最大长度"""
        if len(content) <= self.config.max_length:
            return content
        # 在句子边界截断
        sentences = re.split(r'[。！？\n]+', content)
        truncated = ""
        for sent in sentences:
            if len(truncated) + len(sent) + 1 <= self.config.max_length:
                truncated += sent + "。"
            else:
                break
        return truncated.strip()
    
    def _restructure_sentences(self, content: str) -> str:
        """句式重组（变形）"""
        result = content
        for pattern, replacement in SYNONYM_PAIRS:
            if random.random() > 0.5:  # 50% 概率应用
                result = re.sub(pattern, replacement, result)
        return result
    
    def _add_emoji(self, content: str) -> str:
        """添加 emoji（简化实现）"""
        return content
    
    def _add_hashtags(self, content: str) -> str:
        """添加 hashtag（简化实现）"""
        return content + "\n\n#话题#内容创作"
    
    def _apply_format(self, content: str) -> str:
        """应用平台特定格式"""
        return content


def generate_content_hash(content: str) -> str:
    """生成内容指纹"""
    return hashlib.sha256(content.encode()).hexdigest()[:16]


def anti_duplicate_variation(content: str, platform: str) -> str:
    """
    生成防重复变体
    
    Args:
        content: 原始内容
        platform: 目标平台
    
    Returns:
        变形后的内容
    """
    variations = []
    
    # 1. 随机添加空格
    if random.random() > 0.5:
        content = re.sub(r'([，。；])', r'\1 ', content)
    
    # 2. 随机添加换行
    if random.random() > 0.7:
        lines = content.split('\n')
        if len(lines) > 1:
            random.shuffle(lines)
            content = '\n'.join(lines)
    
    # 3. 随机添加前缀/后缀
    prefixes = ["【今日分享】", "[干货]", "👉 "]
    suffixes = ["", "\n\n觉得有用点个赞吧"]
    
    if random.random() > 0.6:
        content = random.choice(prefixes) + content
    
    if random.random() > 0.7:
        content = content + random.choice(suffixes)
    
    return content


def adapt_for_platform(
    content: str,
    platform: AdaptationMode,
    brand_style: Optional[dict] = None
) -> dict[str, str]:
    """
    适配内容到多个平台
    
    Returns:
        {platform: adapted_content}
    """
    results = {}
    
    for p in PLATFORM_CONFIGS:
        config = PLATFORM_CONFIGS[p]
        adapter = ContentAdapter(config)
        adapted = adapter.adapt(content, brand_style)
        
        # 应用防重复变形
        if p != AdaptationMode.WECHAT:  # 微信公众号不需要变形
            adapted = anti_duplicate_variation(adapted, p.value)
        
        results[p.value] = adapted
    
    return results
