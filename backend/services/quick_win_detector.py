"""
Quick-Win 关键词检测服务

识别排名在 4-20 位、有展示量但未进入首页的关键词，
这些是"快速见效"的机会——只需小幅优化即可获得显著点击增长。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

try:
    from backend.services.google_search_console import GoogleSearchConsoleClient
except ImportError:
    from backend.services.google_search_console import GoogleSearchConsoleClient

__all__ = ["QuickWinDetector", "QuickWinResult"]


# =============================================================================
# 数据模型
# =============================================================================

@dataclass
class KeywordOpportunity:
    """关键词机会"""
    keyword: str
    current_position: float
    impressions: int
    ctr: float
    potential_clicks: int
    difficulty: str  # easy/medium/hard
    suggested_action: str
    related_url: Optional[str] = None
    related_title: Optional[str] = None


@dataclass
class QuickWinSummary:
    """Quick-Win 汇总"""
    total_keywords: int
    quick_win_count: int
    total_potential_clicks: int
    average_position: float


@dataclass
class QuickWinResult:
    """Quick-Win 分析结果"""
    property_url: str
    period_days: int

    summary: QuickWinSummary

    opportunities: List[KeywordOpportunity] = field(default_factory=list)

    generated_at: str = ""


# =============================================================================
# 常量
# =============================================================================

# 阈值配置
MIN_POSITION = 4
MAX_POSITION = 20
MIN_IMPRESSIONS = 100  # 最低月展示量
TOP_POSITION_THRESHOLD = 10  # 进入首页需要的位置


# =============================================================================
# Quick-Win 检测器
# =============================================================================

class QuickWinDetector:
    """
    Quick-Win 关键词检测器

    定义：排名 4-20 位 + 月展示量 > 阈值 + 有优化空间
    """

    def __init__(
        self,
        gsc_client: Optional[GoogleSearchConsoleClient] = None
    ):
        self.gsc_client = gsc_client or GoogleSearchConsoleClient()

    def analyze(
        self,
        property_url: str,
        days: int = 90,
        limit: int = 50,
        min_impressions: int = MIN_IMPRESSIONS
    ) -> QuickWinResult:
        """
        分析 Quick-Win 机会

        Args:
            property_url: GSC 属性 URL
            days: 分析天数
            limit: 返回数量上限
            min_impressions: 最低展示量阈值

        Returns:
            QuickWinResult: 分析结果
        """
        from datetime import date

        # 计算日期范围
        end_date = date.today()
        start_date = end_date - timedelta(days=days)

        # 获取 GSC 数据
        try:
            data = self.gsc_client.get_performance(
                site_url=property_url,
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat(),
                dimensions=['query'],
                row_limit=5000
            )
        except Exception as e:
            # 如果获取失败，返回空结果
            return QuickWinResult(
                property_url=property_url,
                period_days=days,
                summary=QuickWinSummary(
                    total_keywords=0,
                    quick_win_count=0,
                    total_potential_clicks=0,
                    average_position=0
                ),
                opportunities=[],
                generated_at=datetime.utcnow().isoformat()
            )

        # 分析每个关键词
        opportunities = []
        total_keywords = 0

        for row in data.get('rows', []):
            total_keywords += 1

            # 提取数据
            keyword = row.get('keys', [''])[0] if row.get('keys') else ''
            position = row.get('position', 0)
            clicks = row.get('clicks', 0)
            impressions = row.get('impressions', 0)
            ctr = row.get('ctr', 0)

            # 过滤条件检查
            if not self._is_quick_win(position, impressions, min_impressions):
                continue

            # 计算潜在点击
            potential = self._calculate_potential_clicks(
                position=position,
                impressions=impressions,
                current_ctr=ctr
            )

            # 评估难度
            difficulty = self._estimate_difficulty(position)

            # 生成建议
            action = self._suggest_action(position)

            opportunities.append(KeywordOpportunity(
                keyword=keyword,
                current_position=position,
                impressions=impressions,
                ctr=round(ctr * 100, 2) if ctr else 0,  # 转换为百分比
                potential_clicks=int(potential),
                difficulty=difficulty,
                suggested_action=action
            ))

        # 按潜在点击量排序
        opportunities.sort(key=lambda x: x.potential_clicks, reverse=True)

        # 限制数量
        opportunities = opportunities[:limit]

        # 计算汇总
        summary = QuickWinSummary(
            total_keywords=total_keywords,
            quick_win_count=len(opportunities),
            total_potential_clicks=sum(o.potential_clicks for o in opportunities),
            average_position=sum(o.current_position for o in opportunities) / len(opportunities) if opportunities else 0
        )

        return QuickWinResult(
            property_url=property_url,
            period_days=days,
            summary=summary,
            opportunities=opportunities,
            generated_at=datetime.utcnow().isoformat()
        )

    def _is_quick_win(
        self,
        position: float,
        impressions: int,
        min_impressions: int
    ) -> bool:
        """判断是否是 Quick-Win 机会"""
        # 位置在 4-20
        if not (MIN_POSITION <= position <= MAX_POSITION):
            return False

        # 展示量足够
        if impressions < min_impressions:
            return False

        return True

    def _calculate_potential_clicks(
        self,
        position: float,
        impressions: int,
        current_ctr: float
    ) -> float:
        """
        计算潜在点击增量

        逻辑：
        1. 如果进入首页（1-3名），CTR 会显著提升
        2. 4-10 名 CTR 约 2-5%
        3. 1-3 名 CTR 约 15-25%
        """
        current_ctr = current_ctr or 0.02  # 默认 CTR

        # 估算首页 CTR（基于位置）
        if position <= 3:
            target_ctr = current_ctr  # 已经很好
        elif position <= 10:
            target_ctr = 0.05  # 首页底部
        else:
            target_ctr = 0.03  # 首页边缘

        # 计算增量
        current_clicks = impressions * current_ctr
        target_clicks = impressions * target_ctr

        return max(0, target_clicks - current_clicks)

    def _estimate_difficulty(self, position: float) -> str:
        """
        评估优化难度

        基于当前位置评估：
        - 位置越接近首页越容易
        """
        if position <= 6:
            return 'easy'
        elif position <= 12:
            return 'medium'
        else:
            return 'hard'

    def _suggest_action(self, position: float) -> str:
        """生成优化建议"""
        if position >= 15:
            return '需要大幅内容升级：扩展主题深度，添加更多数据支撑'
        elif position >= 10:
            return '优化 meta 描述和标题以提高 CTR'
        elif position >= 7:
            return '添加相关长尾关键词，覆盖更多搜索意图'
        else:
            return '小幅优化：改善内容结构，更新统计数据'

    def get_keyword_details(
        self,
        property_url: str,
        keyword: str,
        days: int = 90
    ) -> Dict[str, Any]:
        """
        获取单个关键词的详细分析

        Args:
            property_url: GSC 属性 URL
            keyword: 关键词
            days: 分析天数

        Returns:
            关键词详情
        """
        from datetime import date

        end_date = date.today()
        start_date = end_date - timedelta(days=days)

        try:
            # 获取当前数据
            data = self.gsc_client.get_performance(
                site_url=property_url,
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat(),
                dimensions=['query'],
                row_limit=1000
            )

            # 查找关键词
            for row in data.get('rows', []):
                if row.get('keys', [''])[0] == keyword:
                    return {
                        'keyword': keyword,
                        'position': row.get('position', 0),
                        'clicks': row.get('clicks', 0),
                        'impressions': row.get('impressions', 0),
                        'ctr': round(row.get('ctr', 0) * 100, 2),
                        'suggested_action': self._suggest_action(row.get('position', 0))
                    }

        except Exception:
            pass

        return {
            'keyword': keyword,
            'position': None,
            'clicks': 0,
            'impressions': 0,
            'ctr': 0,
            'suggested_action': '未找到相关数据'
        }


# =============================================================================
# 便捷函数
# =============================================================================

def quick_win_summary_to_dict(result: QuickWinResult) -> Dict[str, Any]:
    """将 QuickWinResult 转换为字典格式"""
    return {
        'property': result.property_url,
        'periodDays': result.period_days,
        'summary': {
            'totalKeywords': result.summary.total_keywords,
            'quickWinCount': result.summary.quick_win_count,
            'totalPotentialClicks': result.summary.total_potential_clicks,
            'averagePosition': round(result.summary.average_position, 1)
        },
        'opportunities': [
            {
                'keyword': o.keyword,
                'position': round(o.current_position, 1),
                'impressions': o.impressions,
                'ctr': o.ctr,
                'potentialClicks': o.potential_clicks,
                'difficulty': o.difficulty,
                'suggestedAction': o.suggested_action,
                'relatedUrl': o.related_url,
                'relatedTitle': o.related_title
            }
            for o in result.opportunities
        ],
        'generatedAt': result.generated_at
    }
