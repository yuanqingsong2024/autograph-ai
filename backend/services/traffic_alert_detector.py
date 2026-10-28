"""
流量波动预警服务

自动检测网站流量异常波动（环比/同比），识别潜在问题或机会。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, date
from typing import Any, Dict, List, Optional

try:
    from backend.services.google_search_console import GoogleSearchConsoleClient
except ImportError:
    from backend.services.google_search_console import GoogleSearchConsoleClient

__all__ = ["TrafficAlertDetector", "TrafficAlert", "AlertType", "AlertSeverity"]


# =============================================================================
# 枚举
# =============================================================================

class AlertType:
    """告警类型"""
    SURGE = "surge"           # 流量暴涨
    DROP = "drop"             # 流量骤降
    TREND_CHANGE = "trend_change"  # 趋势变化


class AlertSeverity:
    """告警严重程度"""
    INFO = "info"             # 信息
    WARNING = "warning"        # 警告
    CRITICAL = "critical"     # 严重


# =============================================================================
# 数据模型
# =============================================================================

@dataclass
class ChangeDetails:
    """变化详情"""
    current: float
    previous: float
    absolute_change: float
    percent_change: float
    trend: str  # up/down/stable


@dataclass
class AlertMetric:
    """告警指标"""
    name: str
    current: float
    previous: float
    change: float
    change_absolute: float


@dataclass
class AlertAction:
    """建议操作"""
    type: str  # investigate/optimize/wait
    description: str
    priority: str  # low/medium/high


@dataclass
class TrafficAlert:
    """流量告警"""
    id: str
    type: str  # surge/drop/trend_change
    severity: str  # info/warning/critical

    property_url: str

    metric: AlertMetric

    # 上下文
    period: str  # "2026-W36" 或 "2026-08"
    compared_period: str

    possible_causes: List[str] = field(default_factory=list)
    recommended_actions: List[AlertAction] = field(default_factory=list)

    status: str = "active"  # active/acknowledged/resolved
    created_at: str = ""
    resolved_at: Optional[str] = None


@dataclass
class TopMover:
    """流量变化最大的项目"""
    type: str  # query/page
    name: str
    url: Optional[str] = None

    current_value: int = 0
    previous_value: int = 0
    change_percent: float = 0
    change_absolute: int = 0


@dataclass
class TrafficTrendResult:
    """流量趋势分析结果"""
    property_url: str

    current_period: Dict[str, Any]
    previous_period: Dict[str, Any]

    changes: Dict[str, ChangeDetails] = field(default_factory=dict)

    top_movers: Dict[str, List[TopMover]] = field(default_factory=dict)

    alert: Optional[TrafficAlert] = None

    analyzed_at: str = ""


# =============================================================================
# 常量
# =============================================================================

# 告警阈值
THRESHOLDS = {
    'critical': -20,   # 下降超过 20%
    'warning': -10,     # 下降超过 10%
    'info': 10,        # 上升超过 10%
    'surge': 50,       # 上升超过 50%
}

# 最小样本量
MIN_IMPRESSIONS = 100


# =============================================================================
# 流量异常检测器
# =============================================================================

class TrafficAlertDetector:
    """
    流量异常检测器

    检测逻辑：
    1. 环比检测：本周 vs 上周
    2. 同比检测：本月 vs 去年同月
    3. 趋势检测：连续多周同向变化
    4. 异常阈值：变化超过阈值触发告警
    """

    def __init__(
        self,
        gsc_client: Optional[GoogleSearchConsoleClient] = None
    ):
        self.gsc_client = gsc_client or GoogleSearchConsoleClient()

    def detect(
        self,
        property_url: str,
        days: int = 28,
        compare_type: str = "week_over_week"
    ) -> List[TrafficAlert]:
        """
        检测流量异常

        Args:
            property_url: GSC 属性 URL
            days: 分析天数
            compare_type: 对比类型 (week_over_week/month_over_month/year_over_year)

        Returns:
            List[TrafficAlert]: 告警列表
        """
        alerts = []

        # 获取当前周期数据
        current_data = self._get_period_data(property_url, days)
        if not current_data:
            return alerts

        # 计算对比周期
        comp_start, comp_end = self._get_comparison_period(
            date.today(),
            days,
            compare_type
        )

        # 获取对比数据
        previous_data = self._get_period_data(
            property_url,
            days,
            comp_start,
            comp_end
        )

        if not previous_data:
            return alerts

        # 1. 整体流量检测
        overall_alert = self._check_overall_traffic(
            property_url,
            current_data,
            previous_data,
            compare_type
        )
        if overall_alert:
            alerts.append(overall_alert)

        # 2. 关键词级别检测
        keyword_alerts = self._check_keyword_anomalies(
            property_url,
            current_data,
            previous_data
        )
        alerts.extend(keyword_alerts)

        return alerts

    def analyze_trend(
        self,
        property_url: str,
        period: str = "week",
        compare: str = "previous"
    ) -> TrafficTrendResult:
        """
        分析流量趋势

        Args:
            property_url: GSC 属性 URL
            period: 周期 (week/month/quarter)
            compare: 对比基准 (previous/year_ago)

        Returns:
            TrafficTrendResult: 趋势分析结果
        """
        days_map = {"week": 7, "month": 30, "quarter": 90}
        days = days_map.get(period, 30)

        # 获取当前周期数据
        current_data = self._get_period_data(property_url, days)
        if not current_data:
            return TrafficTrendResult(
                property_url=property_url,
                current_period={},
                previous_period={},
                changes={},
                top_movers={},
                analyzed_at=datetime.utcnow().isoformat()
            )

        # 获取对比数据
        if compare == "year_ago":
            comp_start = date.today() - timedelta(days=365)
            comp_end = comp_start + timedelta(days=days)
        else:
            comp_start, comp_end = self._get_comparison_period(
                date.today(),
                days,
                "week_over_week"
            )

        previous_data = self._get_period_data(
            property_url,
            days,
            comp_start,
            comp_end
        )

        # 计算变化
        changes = self._calculate_changes(
            current_data,
            previous_data
        )

        # 获取 TOP 变化项
        top_movers = self._get_top_movers(
            property_url,
            days,
            comp_start,
            comp_end
        )

        # 生成告警
        alert = self._check_overall_traffic(
            property_url,
            current_data,
            previous_data,
            compare
        )

        return TrafficTrendResult(
            property_url=property_url,
            current_period=current_data,
            previous_period=previous_data or {},
            changes=changes,
            top_movers=top_movers,
            alert=alert,
            analyzed_at=datetime.utcnow().isoformat()
        )

    def _get_period_data(
        self,
        property_url: str,
        days: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> Dict[str, Any]:
        """获取周期数据"""
        if start_date is None:
            end_date = date.today()
            start_date = end_date - timedelta(days=days)

        try:
            data = self.gsc_client.get_performance(
                site_url=property_url,
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat(),
                dimensions=['date'],
                row_limit=1000
            )

            # 计算汇总
            total_clicks = 0
            total_impressions = 0
            positions = []

            for row in data.get('rows', []):
                total_clicks += row.get('clicks', 0)
                total_impressions += row.get('impressions', 0)
                pos = row.get('position', 0)
                if pos > 0:
                    positions.append(pos)

            avg_position = sum(positions) / len(positions) if positions else 0

            return {
                'startDate': start_date.isoformat(),
                'endDate': end_date.isoformat(),
                'clicks': total_clicks,
                'impressions': total_impressions,
                'ctr': total_clicks / total_impressions if total_impressions > 0 else 0,
                'avgPosition': avg_position,
                'rawData': data.get('rows', [])
            }

        except Exception:
            return {}

    def _get_comparison_period(
        self,
        current_date: date,
        days: int,
        compare_type: str
    ) -> tuple[date, date]:
        """计算对比周期"""
        if compare_type == "year_over_year":
            comp_end = current_date - timedelta(days=365)
        elif compare_type == "month_over_month":
            comp_end = current_date - timedelta(days=30)
        else:  # week_over_week
            comp_end = current_date - timedelta(days=7)

        comp_start = comp_end - timedelta(days=days)
        return comp_start, comp_end

    def _check_overall_traffic(
        self,
        property_url: str,
        current: Dict[str, Any],
        previous: Dict[str, Any],
        compare_type: str
    ) -> Optional[TrafficAlert]:
        """检测整体流量异常"""
        if not previous:
            return None

        change = self._calculate_change(
            current.get('clicks', 0),
            previous.get('clicks', 0)
        )

        # 超过阈值
        if change <= THRESHOLDS['critical']:
            return self._create_alert(
                alert_type=AlertType.DROP,
                severity=AlertSeverity.CRITICAL,
                property_url=property_url,
                current=current,
                previous=previous,
                change=change,
                metric_name='clicks',
                compare_type=compare_type
            )
        elif change <= THRESHOLDS['warning']:
            return self._create_alert(
                alert_type=AlertType.DROP,
                severity=AlertSeverity.WARNING,
                property_url=property_url,
                current=current,
                previous=previous,
                change=change,
                metric_name='clicks',
                compare_type=compare_type
            )
        elif change >= THRESHOLDS['surge']:
            return self._create_alert(
                alert_type=AlertType.SURGE,
                severity=AlertSeverity.INFO,
                property_url=property_url,
                current=current,
                previous=previous,
                change=change,
                metric_name='clicks',
                compare_type=compare_type
            )

        return None

    def _check_keyword_anomalies(
        self,
        property_url: str,
        current: Dict[str, Any],
        previous: Dict[str, Any]
    ) -> List[TrafficAlert]:
        """检测关键词级别异常"""
        alerts = []

        # 获取关键词数据
        try:
            current_kw = self._get_keyword_data(property_url, current.get('startDate'), current.get('endDate'))
            previous_kw = self._get_keyword_data(property_url, previous.get('startDate'), previous.get('endDate'))
        except Exception:
            return alerts

        # 构建关键词映射
        prev_map = {row['keyword']: row for row in previous_kw}

        for curr_row in current_kw:
            keyword = curr_row['keyword']
            prev_row = prev_map.get(keyword)

            if not prev_row:
                continue

            position_change = curr_row['position'] - prev_row['position']

            # 位置骤降超过 5 位
            if position_change <= -5:
                alerts.append(TrafficAlert(
                    id=self._generate_id(),
                    type=AlertType.DROP,
                    severity=AlertSeverity.WARNING,
                    property_url=property_url,
                    metric=AlertMetric(
                        name='position',
                        current=curr_row['position'],
                        previous=prev_row['position'],
                        change=position_change,
                        change_absolute=0
                    ),
                    period=current.get('endDate', ''),
                    compared_period=previous.get('endDate', ''),
                    possible_causes=[
                        '竞争对手内容升级',
                        '网站技术问题导致爬虫访问受限',
                        '内容质量下降',
                        '算法更新影响'
                    ],
                    recommended_actions=[
                        AlertAction(
                            type='investigate',
                            description=f'检查 "{keyword}" 排名前 3 的竞争对手是否有新动作',
                            priority='high'
                        ),
                        AlertAction(
                            type='optimize',
                            description='审查该页面的内容质量，更新数据和统计',
                            priority='medium'
                        )
                    ],
                    created_at=datetime.utcnow().isoformat()
                ))

        return alerts

    def _get_keyword_data(
        self,
        property_url: str,
        start_date: str,
        end_date: str
    ) -> List[Dict]:
        """获取关键词数据"""
        try:
            data = self.gsc_client.get_performance(
                site_url=property_url,
                start_date=start_date,
                end_date=end_date,
                dimensions=['query'],
                row_limit=5000
            )

            return [
                {
                    'keyword': row.get('keys', [''])[0],
                    'clicks': row.get('clicks', 0),
                    'impressions': row.get('impressions', 0),
                    'position': row.get('position', 0),
                    'ctr': row.get('ctr', 0)
                }
                for row in data.get('rows', [])
                if row.get('impressions', 0) >= MIN_IMPRESSIONS
            ]

        except Exception:
            return []

    def _calculate_change(self, current: float, previous: float) -> float:
        """计算变化百分比"""
        if previous == 0:
            return 100 if current > 0 else 0
        return ((current - previous) / previous) * 100

    def _calculate_changes(
        self,
        current: Dict[str, Any],
        previous: Dict[str, Any]
    ) -> Dict[str, ChangeDetails]:
        """计算各项指标的变化"""
        changes = {}

        for metric in ['clicks', 'impressions', 'ctr', 'avgPosition']:
            curr_val = current.get(metric, 0)
            prev_val = previous.get(metric, 0)

            pct_change = self._calculate_change(curr_val, prev_val)

            changes[metric] = ChangeDetails(
                current=curr_val,
                previous=prev_val,
                absolute_change=curr_val - prev_val,
                percent_change=pct_change,
                trend='up' if pct_change > 0 else ('down' if pct_change < 0 else 'stable')
            )

        return changes

    def _get_top_movers(
        self,
        property_url: str,
        days: int,
        comp_start: date,
        comp_end: date
    ) -> Dict[str, List[TopMover]]:
        """获取流量变化最大的项目"""
        current_data = self._get_keyword_data(
            property_url,
            (date.today() - timedelta(days=days)).isoformat(),
            date.today().isoformat()
        )

        previous_data = self._get_keyword_data(
            property_url,
            comp_start.isoformat(),
            comp_end.isoformat()
        )

        # 构建对比映射
        prev_map = {row['keyword']: row for row in previous_data}

        # 计算变化
        movers = []
        for curr in current_data:
            keyword = curr['keyword']
            prev = prev_map.get(keyword)

            if prev:
                change = self._calculate_change(curr['clicks'], prev['clicks'])
                movers.append(TopMover(
                    type='query',
                    name=keyword,
                    current_value=curr['clicks'],
                    previous_value=prev['clicks'],
                    change_percent=change,
                    change_absolute=curr['clicks'] - prev['clicks']
                ))

        # 排序
        gaining = sorted(movers, key=lambda x: x.change_percent, reverse=True)[:10]
        losing = sorted(movers, key=lambda x: x.change_percent)[:10]

        return {
            'gaining': gaining,
            'losing': losing
        }

    def _create_alert(
        self,
        alert_type: str,
        severity: str,
        property_url: str,
        current: Dict[str, Any],
        previous: Dict[str, Any],
        change: float,
        metric_name: str,
        compare_type: str
    ) -> TrafficAlert:
        """创建告警"""
        causes = []

        if change < 0:
            if abs(change) > 20:
                causes.append('可能受算法更新影响')
            causes.append('检查是否有技术问题')
            causes.append('审查竞争对手动向')

        return TrafficAlert(
            id=self._generate_id(),
            type=alert_type,
            severity=severity,
            property_url=property_url,
            metric=AlertMetric(
                name=metric_name,
                current=current.get('clicks', 0),
                previous=previous.get('clicks', 0),
                change=change,
                change_absolute=current.get('clicks', 0) - previous.get('clicks', 0)
            ),
            period=current.get('endDate', ''),
            compared_period=previous.get('endDate', ''),
            possible_causes=causes,
            recommended_actions=[
                AlertAction(
                    type='investigate',
                    description='检查具体哪些关键词/页面在变化',
                    priority='high' if severity == AlertSeverity.CRITICAL else 'medium'
                )
            ],
            created_at=datetime.utcnow().isoformat()
        )

    def _generate_id(self) -> str:
        """生成告警 ID"""
        import uuid
        return f"alert_{uuid.uuid4().hex[:8]}"


# =============================================================================
# 便捷函数
# =============================================================================

def alert_to_dict(alert: TrafficAlert) -> Dict[str, Any]:
    """将 TrafficAlert 转换为字典格式"""
    return {
        'id': alert.id,
        'type': alert.type,
        'severity': alert.severity,
        'property': alert.property_url,
        'metric': {
            'name': alert.metric.name,
            'current': alert.metric.current,
            'previous': alert.metric.previous,
            'change': round(alert.metric.change, 1),
            'changeAbsolute': alert.metric.change_absolute
        },
        'period': alert.period,
        'comparedPeriod': alert.compared_period,
        'possibleCauses': alert.possible_causes,
        'recommendedActions': [
            {
                'type': a.type,
                'description': a.description,
                'priority': a.priority
            }
            for a in alert.recommended_actions
        ],
        'status': alert.status,
        'createdAt': alert.created_at,
        'resolvedAt': alert.resolved_at
    }


def trend_result_to_dict(result: TrafficTrendResult) -> Dict[str, Any]:
    """将 TrafficTrendResult 转换为字典格式"""
    return {
        'property': result.property_url,
        'currentPeriod': result.current_period,
        'previousPeriod': result.previous_period,
        'changes': {
            k: {
                'current': v.current,
                'previous': v.previous,
                'absoluteChange': v.absolute_change,
                'percentChange': round(v.percent_change, 1),
                'trend': v.trend
            }
            for k, v in result.changes.items()
        },
        'topMovers': {
            k: [
                {
                    'type': m.type,
                    'name': m.name,
                    'url': m.url,
                    'currentValue': m.current_value,
                    'previousValue': m.previous_value,
                    'changePercent': round(m.change_percent, 1),
                    'changeAbsolute': m.change_absolute
                }
                for m in movers
            ]
            for k, movers in result.top_movers.items()
        },
        'alert': alert_to_dict(result.alert) if result.alert else None,
        'analyzedAt': result.analyzed_at
    }
