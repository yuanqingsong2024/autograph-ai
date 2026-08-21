"""
数据质量检查模块
验证采集数据的完整性、准确性和格式规范
"""
import re
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import logging
from html import unescape
import hashlib

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """验证结果"""
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    fixed_data: Optional[Dict[str, Any]] = None


class DataValidator:
    """数据验证器"""
    
    def __init__(self):
        """初始化验证器"""
        # HTML标签正则
        self.html_tag_pattern = re.compile(r'<[^>]+>')
        
        # URL正则
        self.url_pattern = re.compile(
            r'https?://(?:www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.'
            r'[a-zA-Z0-9()]{1,6}\b(?:[-a-zA-Z0-9()@:%_\+.~#?&/=]*)'
        )
        
        # 重复内容缓存（用于检测重复）
        self.content_hashes = set()
    
    def validate_item(
        self,
        item: Dict[str, Any],
        auto_fix: bool = True
    ) -> ValidationResult:
        """
        验证单个数据项
        
        Args:
            item: 数据项
            auto_fix: 是否自动修复
            
        Returns:
            验证结果
        """
        errors = []
        warnings = []
        fixed_data = item.copy() if auto_fix else None
        
        # 1. 验证必填字段
        required_fields = ["title", "content", "source"]
        for field in required_fields:
            if not item.get(field):
                errors.append(f"缺少必填字段: {field}")
        
        # 2. 验证字段长度
        if item.get("title"):
            if len(item["title"]) > 500:
                warnings.append("标题过长（>500字符）")
                if auto_fix:
                    fixed_data["title"] = item["title"][:500]
        
        if item.get("content"):
            if len(item["content"]) < 10:
                warnings.append("内容过短（<10字符）")
            elif len(item["content"]) > 50000:
                warnings.append("内容过长（>50000字符）")
                if auto_fix:
                    fixed_data["content"] = item["content"][:50000]
        
        # 3. 清理HTML标签
        if auto_fix and item.get("content"):
            cleaned_content = self.clean_html(item["content"])
            if cleaned_content != item["content"]:
                fixed_data["content"] = cleaned_content
                warnings.append("已清理HTML标签")
        
        if auto_fix and item.get("title"):
            cleaned_title = self.clean_html(item["title"])
            if cleaned_title != item["title"]:
                fixed_data["title"] = cleaned_title
        
        # 4. 验证URL格式
        if item.get("source_url"):
            if not self.validate_url(item["source_url"]):
                warnings.append("无效的URL格式")
                if auto_fix:
                    fixed_data["source_url"] = ""
        
        # 5. 验证图片URL
        if item.get("images"):
            valid_images = []
            for img_url in item["images"]:
                if self.validate_url(img_url):
                    valid_images.append(img_url)
                else:
                    warnings.append(f"无效的图片URL: {img_url[:50]}")
            
            if auto_fix and len(valid_images) != len(item["images"]):
                fixed_data["images"] = valid_images
        
        # 6. 检测重复内容
        if item.get("content"):
            content_hash = self._hash_content(item["content"])
            if content_hash in self.content_hashes:
                warnings.append("检测到重复内容")
            else:
                self.content_hashes.add(content_hash)
        
        # 7. 验证关键词
        if item.get("keywords"):
            if not isinstance(item["keywords"], list):
                errors.append("关键词必须是列表类型")
                if auto_fix:
                    fixed_data["keywords"] = []
            elif len(item["keywords"]) > 20:
                warnings.append("关键词过多（>20个）")
                if auto_fix:
                    fixed_data["keywords"] = item["keywords"][:20]
        
        is_valid = len(errors) == 0
        
        return ValidationResult(
            is_valid=is_valid,
            errors=errors,
            warnings=warnings,
            fixed_data=fixed_data if auto_fix else None
        )
    
    def validate_batch(
        self,
        items: List[Dict[str, Any]],
        auto_fix: bool = True
    ) -> List[ValidationResult]:
        """
        批量验证数据
        
        Args:
            items: 数据项列表
            auto_fix: 是否自动修复
            
        Returns:
            验证结果列表
        """
        results = []
        for item in items:
            result = self.validate_item(item, auto_fix)
            results.append(result)
        
        return results
    
    def clean_html(self, text: str) -> str:
        """
        清理HTML标签
        
        Args:
            text: 原始文本
            
        Returns:
            清理后的文本
        """
        if not text:
            return ""
        
        # 解码HTML实体
        text = unescape(text)
        
        # 移除HTML标签
        text = self.html_tag_pattern.sub('', text)
        
        # 移除多余空白
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        return text

    def validate_url(self, url: str) -> bool:
        """
        验证URL格式
        
        Args:
            url: URL字符串
            
        Returns:
            是否有效
        """
        if not url:
            return False
        
        return bool(self.url_pattern.match(url))
    
    def _hash_content(self, content: str) -> str:
        """
        计算内容哈希值（用于重复检测）
        
        Args:
            content: 内容文本
            
        Returns:
            哈希值
        """
        # 标准化内容（移除空白、转小写）
        normalized = re.sub(r'\s+', '', content.lower())
        
        # 计算MD5哈希
        return hashlib.md5(normalized.encode()).hexdigest()
    
    def check_duplicate(
        self,
        item: Dict[str, Any],
        existing_items: List[Dict[str, Any]],
        threshold: float = 0.9
    ) -> bool:
        """
        检查是否与现有数据重复
        
        Args:
            item: 待检查的数据项
            existing_items: 现有数据列表
            threshold: 相似度阈值
            
        Returns:
            是否重复
        """
        if not item.get("content"):
            return False
        
        item_hash = self._hash_content(item["content"])
        
        for existing in existing_items:
            if not existing.get("content"):
                continue
            
            existing_hash = self._hash_content(existing["content"])
            
            # 简单的哈希比较
            if item_hash == existing_hash:
                return True
            
            # 可以添加更复杂的相似度计算
            # similarity = self._calculate_similarity(item["content"], existing["content"])
            # if similarity >= threshold:
            #     return True
        
        return False
    
    def sanitize_text(self, text: str, max_length: Optional[int] = None) -> str:
        """
        清理和标准化文本
        
        Args:
            text: 原始文本
            max_length: 最大长度
            
        Returns:
            清理后的文本
        """
        if not text:
            return ""
        
        # 清理HTML
        text = self.clean_html(text)
        
        # 移除特殊字符
        text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)
        
        # 限制长度
        if max_length and len(text) > max_length:
            text = text[:max_length]
        
        return text.strip()
    
    def validate_metadata(self, metadata: Dict[str, Any]) -> ValidationResult:
        """
        验证元数据
        
        Args:
            metadata: 元数据字典
            
        Returns:
            验证结果
        """
        errors = []
        warnings = []
        
        # 检查元数据大小
        import sys
        metadata_size = sys.getsizeof(str(metadata))
        if metadata_size > 10000:  # 10KB
            warnings.append(f"元数据过大: {metadata_size} bytes")
        
        # 检查嵌套深度
        max_depth = self._get_dict_depth(metadata)
        if max_depth > 5:
            warnings.append(f"元数据嵌套过深: {max_depth} 层")
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings
        )
    
    def _get_dict_depth(self, d: Dict, level: int = 0) -> int:
        """
        获取字典嵌套深度
        
        Args:
            d: 字典
            level: 当前层级
            
        Returns:
            最大深度
        """
        if not isinstance(d, dict) or not d:
            return level
        
        return max(self._get_dict_depth(v, level + 1) for v in d.values())
    
    def get_quality_score(self, item: Dict[str, Any]) -> float:
        """
        计算数据质量分数
        
        Args:
            item: 数据项
            
        Returns:
            质量分数 (0-100)
        """
        score = 100.0
        
        # 必填字段完整性 (40分)
        required_fields = ["title", "content", "source", "source_url"]
        filled_count = sum(1 for field in required_fields if item.get(field))
        score -= (len(required_fields) - filled_count) * 10
        
        # 内容长度合理性 (20分)
        if item.get("content"):
            content_len = len(item["content"])
            if content_len < 50:
                score -= 20
            elif content_len < 100:
                score -= 10
        else:
            score -= 20
        
        # 标题质量 (15分)
        if item.get("title"):
            title_len = len(item["title"])
            if title_len < 5:
                score -= 15
            elif title_len < 10:
                score -= 10
            elif title_len > 200:
                score -= 5
        else:
            score -= 15
        
        # 元数据丰富度 (15分)
        optional_fields = ["author", "keywords", "images", "created_at"]
        filled_optional = sum(1 for field in optional_fields if item.get(field))
        score -= (len(optional_fields) - filled_optional) * 3.75
        
        # HTML清洁度 (10分)
        if item.get("content"):
            if '<' in item["content"] or '>' in item["content"]:
                score -= 10
        
        return max(0.0, min(100.0, score))
    
    def reset_duplicate_cache(self):
        """重置重复内容缓存"""
        self.content_hashes.clear()
        logger.info("重复内容缓存已清空")
    
    def get_validation_summary(
        self,
        results: List[ValidationResult]
    ) -> Dict[str, Any]:
        """
        获取验证结果摘要
        
        Args:
            results: 验证结果列表
            
        Returns:
            摘要信息
        """
        total = len(results)
        valid_count = sum(1 for r in results if r.is_valid)
        error_count = sum(len(r.errors) for r in results)
        warning_count = sum(len(r.warnings) for r in results)
        
        return {
            "total": total,
            "valid": valid_count,
            "invalid": total - valid_count,
            "error_count": error_count,
            "warning_count": warning_count,
            "valid_rate": round(valid_count / total * 100, 2) if total > 0 else 0
        }


# 便捷函数
def create_validator() -> DataValidator:
    """
    创建数据验证器实例
    
    Returns:
        验证器实例
    """
    return DataValidator()
