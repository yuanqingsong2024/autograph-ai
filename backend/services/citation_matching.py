"""
引用匹配服务 - F8

提供标题相似度计算和 URL 规范化功能。
"""

import re
from urllib.parse import urlparse


def normalize_url(url: str) -> str:
    """
    规范化 URL：
    - 转小写 host
    - 移除 fragment
    - 移除 utm_* 参数
    - 移除尾随斜杠
    - 移除 www. 前缀
    """
    if not url:
        return ""
    
    try:
        parsed = urlparse(url)
        
        # 转小写 host
        netloc = parsed.netloc.lower()
        
        # 移除 www. 前缀
        if netloc.startswith('www.'):
            netloc = netloc[4:]
        
        # 重组 URL
        normalized = f"{parsed.scheme}://{netloc}{parsed.path}"
        
        # 移除尾随斜杠
        if normalized.endswith('/'):
            normalized = normalized[:-1]
        
        # 移除 fragment
        if '#' in normalized:
            normalized = normalized.split('#')[0]
        
        # 移除 utm_ 参数
        query = parsed.query
        if query:
            params = []
            for param in query.split('&'):
                if not param.startswith('utm_'):
                    params.append(param)
            if params:
                normalized += '?' + '&'.join(params)
        
        return normalized
    except Exception:
        return url.lower()


def get_character_bigrams(text: str) -> set:
    """获取中文字符 bigram（字符 2-gram）"""
    # 只保留中文字符和英文字母数字
    cleaned = re.sub(r'[^\u4e00-\u9fff\w]', '', text)
    
    bigrams = set()
    for i in range(len(cleaned) - 1):
        bigrams.add(cleaned[i:i+2])
    return bigrams


def title_similarity(title_a: str, title_b: str) -> float:
    """
    计算标题相似度（中文字符 bigram Jaccard）
    
    Args:
        title_a: 标题 A
        title_b: 标题 B
    
    Returns:
        0.0 ~ 1.0 的相似度分数
    """
    if not title_a or not title_b:
        return 0.0
    
    # 完全相同
    if title_a == title_b:
        return 1.0
    
    # 获取 bigram
    bigrams_a = get_character_bigrams(title_a)
    bigrams_b = get_character_bigrams(title_b)
    
    if not bigrams_a and not bigrams_b:
        return 1.0 if title_a == title_b else 0.0
    
    if not bigrams_a or not bigrams_b:
        return 0.0
    
    # Jaccard 相似度
    intersection = len(bigrams_a & bigrams_b)
    union = len(bigrams_a | bigrams_b)
    
    if union == 0:
        return 0.0
    
    return intersection / union


def match_content(content: str, target_url: str, target_title: str) -> dict:
    """
    匹配内容是否包含目标 URL 或标题
    
    Args:
        content: 检索结果内容
        target_url: 目标 URL
        target_title: 目标标题
    
    Returns:
        {
            "matched": True/False,
            "matched_by": "url" | "title_ngram" | None,
            "confidence": "high" | "low" | None,
            "snippet": 匹配片段
        }
    """
    result = {
        "matched": False,
        "matched_by": None,
        "confidence": None,
        "snippet": None
    }
    
    # 1. URL 精确匹配（高置信度）
    normalized_target = normalize_url(target_url)
    normalized_content = normalize_url(content)
    
    if normalized_target and normalized_target in normalized_content:
        result["matched"] = True
        result["matched_by"] = "url"
        result["confidence"] = "high"
        # 提取周围片段
        idx = normalized_content.find(normalized_target)
        start = max(0, idx - 50)
        end = min(len(normalized_content), idx + len(normalized_target) + 50)
        result["snippet"] = normalized_content[start:end]
        return result
    
    # 2. 标题 bigram 相似度匹配（低置信度）
    if target_title:
        # 取 content 前 200 字符作为匹配文本
        match_text = content[:200]
        similarity = title_similarity(target_title, match_text)
        
        if similarity >= 0.3:  # 阈值
            result["matched"] = True
            result["matched_by"] = "title_ngram"
            result["confidence"] = "low"
            result["snippet"] = match_text[:100]
            return result
    
    return result
