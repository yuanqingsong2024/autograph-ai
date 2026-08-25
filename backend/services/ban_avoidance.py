"""
平台查封规避策略服务
检测和规避平台风控，提高内容存活率
"""
import re
import hashlib
import random
import secrets
from typing import Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum


class RiskLevel(str, Enum):
    """风险等级"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class PlatformType(str, Enum):
    """平台类型"""
    WEIBO = "weibo"
    ZHIHU = "zhihu"
    XIAOHONGSHU = "xiaohongshu"
    DOUYIN = "douyin"
    WECHAT = "wechat"


@dataclass
class RiskCheck:
    """风险检测结果"""
    risk_level: RiskLevel
    score: int  # 0-100
    issues: list[str] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)


@dataclass
class AvoidanceStrategy:
    """规避策略"""
    strategy_type: str
    description: str
    effectiveness: int  # 0-100 有效程度
    implementation: str


class BanAvoidanceService:
    """查封规避服务"""
    
    # 敏感词模式库
    SENSITIVE_PATTERNS = [
        # 营销推广类
        r"关注.*?领取",
        r"私信.*?获取",
        r"加微信",
        r"扫码.*?联系",
        r"点击.*?链接",
        r"点击下方",
        r"复制.*?淘口令",
        # 诱导互动类
        r"点赞.*?关注",
        r"关注.*?点赞",
        r"一键三连",
        # 敏感内容类
        r"投资.*?理财",
        r"赚钱.*?方法",
        r"日赚.*?元",
    ]
    
    # AI 检测模式
    AI_PATTERNS = [
        r"首先.*?其次.*?最后",
        r"综上所述",
        r"值得注意的是",
        r"从.*?角度来看",
        r"第一.*?第二.*?第三",
    ]
    
    # 重复内容阈值
    DUPLICATE_THRESHOLD = 0.7  # 相似度阈值
    
    def __init__(self):
        self.platform_limits = {
            PlatformType.WEIBO: {
                "daily_limit": 10,
                "hourly_limit": 2,
                "min_interval_minutes": 30,
            },
            PlatformType.ZHIHU: {
                "daily_limit": 5,
                "hourly_limit": 1,
                "min_interval_minutes": 60,
            },
            PlatformType.XIAOHONGSHU: {
                "daily_limit": 6,
                "hourly_limit": 2,
                "min_interval_minutes": 30,
            },
            PlatformType.DOUYIN: {
                "daily_limit": 5,
                "hourly_limit": 1,
                "min_interval_minutes": 60,
            },
            PlatformType.WECHAT: {
                "daily_limit": 3,
                "hourly_limit": 1,
                "min_interval_minutes": 120,
            },
        }
    
    def check_risk(self, content: str, platform: PlatformType) -> RiskCheck:
        """
        检测内容风险
        
        Args:
            content: 内容文本
            platform: 目标平台
        
        Returns:
            RiskCheck: 风险检测结果
        """
        issues = []
        suggestions = []
        score = 0
        
        # 1. 敏感词检测
        sensitive_matches = self._check_sensitive_words(content)
        if sensitive_matches:
            score += len(sensitive_matches) * 15
            issues.extend([f"检测到敏感词: {m}" for m in sensitive_matches])
            suggestions.append("移除或替换敏感营销词汇")
        
        # 2. AI 生成痕迹检测
        ai_score = self._check_ai_patterns(content)
        if ai_score > 30:
            score += ai_score // 2
            issues.append(f"AI 生成痕迹分数: {ai_score}")
            suggestions.append("增加人工润色，降低 AI 生成痕迹")
        
        # 3. 内容重复度检测
        duplicate_score = self._check_duplicate(content)
        if duplicate_score > self.DUPLICATE_THRESHOLD:
            score += 20
            issues.append(f"内容相似度较高: {duplicate_score:.0%}")
            suggestions.append("增加内容独特性，避免重复")
        
        # 4. 链接和外部引用检测
        link_count = len(re.findall(r'https?://|www\.', content))
        if link_count > 3:
            score += 15
            issues.append(f"外部链接过多: {link_count} 个")
            suggestions.append("减少外部链接数量，避免诱导点击")
        
        # 5. 特殊符号检测
        emoji_count = len(re.findall(r'[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF]', content))
        if emoji_count > 10:
            score += 10
            issues.append(f"Emoji 使用过多: {emoji_count} 个")
            suggestions.append("适当减少 Emoji 使用")
        
        # 确定风险等级
        if score >= 70:
            risk_level = RiskLevel.CRITICAL
        elif score >= 50:
            risk_level = RiskLevel.HIGH
        elif score >= 30:
            risk_level = RiskLevel.MEDIUM
        else:
            risk_level = RiskLevel.LOW
        
        return RiskCheck(
            risk_level=risk_level,
            score=min(100, score),
            issues=issues,
            suggestions=suggestions
        )
    
    def _check_sensitive_words(self, content: str) -> list[str]:
        """检测敏感词"""
        matches = []
        for pattern in self.SENSITIVE_PATTERNS:
            if re.search(pattern, content):
                matches.append(pattern)
        return matches
    
    def _check_ai_patterns(self, content: str) -> int:
        """检测 AI 生成痕迹"""
        score = 0
        for pattern in self.AI_PATTERNS:
            if re.search(pattern, content):
                score += 20
        return min(100, score)
    
    def _check_duplicate(self, content: str) -> float:
        """检测内容重复度（简化实现）"""
        # 简化：检测连续重复的句子
        sentences = re.split(r'[。！？\n]+', content)
        if len(sentences) < 2:
            return 0.0
        
        # 检测相似句子
        duplicate_count = 0
        for i, s1 in enumerate(sentences):
            for s2 in sentences[i+1:]:
                if s1.strip() == s2.strip() and len(s1.strip()) > 10:
                    duplicate_count += 1
        
        return duplicate_count / max(1, len(sentences))
    
    def apply_avoidance(self, content: str, platform: PlatformType) -> tuple[str, list[str]]:
        """
        应用规避策略
        
        Args:
            content: 原始内容
            platform: 目标平台
        
        Returns:
            (修改后内容, 应用的策略列表)
        """
        modified = content
        applied_strategies = []
        
        # 1. 敏感词替换
        sensitive_words = {
            r"关注": "互动",
            r"领取": "获取",
            r"私信": "留言",
            r"加微信": "关注公众号",
            r"扫码": "长按",
        }
        for old, new in sensitive_words.items():
            if old in modified:
                modified = modified.replace(old, new)
                applied_strategies.append(f"替换敏感词: {old} -> {new}")
        
        # 2. 分散链接
        links = re.findall(r'https?://\S+', modified)
        if len(links) > 2:
            # 将链接分散到不同位置
            for i, link in enumerate(links[2:]):
                modified = modified.replace(link, f"\n（第{i+1}个链接已省略）\n", 1)
            applied_strategies.append("分散外部链接")
        
        # 3. 减少连续相同字符
        modified = re.sub(r'(.)\1{3,}', r'\1\1', modified)
        
        # 4. 添加自然断句
        if '。' not in modified and '！' not in modified and '？' not in modified:
            # 在合适位置添加标点
            sentences = modified.split('\n')
            modified = '。'.join(sentences[:5])  # 简化实现
            applied_strategies.append("添加自然断句")
        
        return modified, applied_strategies
    
    def get_posting_schedule(
        self,
        platform: PlatformType,
        count: int,
        start_time: Optional[datetime] = None
    ) -> list[datetime]:
        """
        生成安全的发布排期
        
        Args:
            platform: 目标平台
            count: 发布数量
            start_time: 开始时间
        
        Returns:
            发布时间列表
        """
        if start_time is None:
            start_time = datetime.now()
        
        limits = self.platform_limits.get(platform, {})
        min_interval = limits.get("min_interval_minutes", 60)
        hourly_limit = limits.get("hourly_limit", 2)
        
        schedule = []
        current_time = start_time
        hours_seen = {}
        
        for i in range(count):
            # 检查是否超过每小时限制
            hour_key = current_time.strftime("%Y-%m-%d %H")
            if hours_seen.get(hour_key, 0) >= hourly_limit:
                # 跳过到下一个小时
                current_time = current_time.replace(
                    minute=0, second=0, microsecond=0
                ) + timedelta(hours=1)
                hours_seen.clear()
            
            schedule.append(current_time)
            hours_seen[hour_key] = hours_seen.get(hour_key, 0) + 1
            
            # 添加间隔
            # 使用 secrets 模块生成安全的伪随机间隔
            interval_minutes = min_interval + secrets.randbelow(30)  # 添加 0-30 分钟随机延迟
            current_time = current_time + timedelta(minutes=interval_minutes)
        
        return schedule
    
    def generate_content_fingerprint(self, content: str) -> str:
        """生成内容指纹"""
        # 标准化内容
        normalized = re.sub(r'\s+', '', content.lower())
        return hashlib.sha256(normalized.encode()).hexdigest()[:16]


# 全局实例
_ban_avoidance_service: Optional[BanAvoidanceService] = None


def get_ban_avoidance_service() -> BanAvoidanceService:
    """获取查封规避服务实例"""
    global _ban_avoidance_service
    if _ban_avoidance_service is None:
        _ban_avoidance_service = BanAvoidanceService()
    return _ban_avoidance_service
