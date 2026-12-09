"""
SEO AI 聊天服务

提供对话式 SEO 数据分析能力，用户可以用自然语言查询数据。
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

try:
    from backend.services.google_search_console import GoogleSearchConsoleClient
    from backend.services.gsc_data_store import GSCDataStore
    from backend.services.quick_win_detector import QuickWinDetector
    from backend.services.traffic_alert_detector import TrafficAlertDetector
except ImportError:
    from backend.services.google_search_console import GoogleSearchConsoleClient
    from backend.services.gsc_data_store import GSCDataStore
    from backend.services.quick_win_detector import QuickWinDetector
    from backend.services.traffic_alert_detector import TrafficAlertDetector

__all__ = ["SEOChatbot", "ChatIntent", "ChatMessage"]


# =============================================================================
# 枚举和数据模型
# =============================================================================

class IntentType(Enum):
    """意图类型"""
    QUERY_DATA = "query_data"           # 查询数据
    ANALYZE_TREND = "analyze_trend"     # 分析趋势
    SUGGEST_OPTIMIZATION = "suggest_optimization"  # 获取建议
    GENERATE_REPORT = "generate_report"  # 生成报告
    GENERAL = "general"                  # 一般问题


@dataclass
class Intent:
    """解析后的意图"""
    type: IntentType
    entities: Dict[str, Any] = field(default_factory=dict)
    original_message: str = ""


@dataclass
class ChatMessage:
    """聊天消息"""
    id: str
    role: str  # user/assistant/system
    content: str
    attachments: List[Dict] = field(default_factory=list)
    created_at: str = ""


@dataclass
class ChatSession:
    """聊天会话"""
    id: str
    user_id: int
    property_url: str
    messages: List[ChatMessage] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    created_at: str = ""


# =============================================================================
# 意图识别规则（简化版）
# =============================================================================

class IntentClassifier:
    """基于规则的意图分类器"""

    # 数据查询关键词
    QUERY_PATTERNS = [
        r"多少|多少个|有几个",
        r"点击量|展示量|ctr|排名",
        r"上周|本周|本月|上月",
        r"哪些|哪个|谁",
    ]

    # 趋势分析关键词
    TREND_PATTERNS = [
        r"为什么|原因",
        r"下降了|上升了|变化",
        r"趋势|走势",
    ]

    # 优化建议关键词
    OPTIMIZE_PATTERNS = [
        r"如何|怎么|怎样",
        r"提升|提高|增长",
        r"建议|优化|改进",
        r"机会|潜力",
    ]

    # 报告生成关键词
    REPORT_PATTERNS = [
        r"报告|报表|总结",
        r"生成|制作",
        r"周报|月报|日报",
    ]

    # 时间提取模式
    TIME_PATTERNS = [
        (r"上周|本周|本周", "week"),
        (r"本月|这个月", "month"),
        (r"上月|上个月", "previous_month"),
        (r"最近(\d+)天", "days"),
    ]

    def classify(self, message: str) -> Intent:
        """分类用户消息"""
        message_lower = message.lower()

        # 优先级判断
        if any(re.search(p, message_lower) for p in self.REPORT_PATTERNS):
            return Intent(type=IntentType.GENERATE_REPORT, original_message=message)

        if any(re.search(p, message_lower) for p in self.TREND_PATTERNS):
            intent = Intent(type=IntentType.ANALYZE_TREND, original_message=message)
            intent.entities = self._extract_time(message)
            return intent

        if any(re.search(p, message_lower) for p in self.OPTIMIZE_PATTERNS):
            intent = Intent(type=IntentType.SUGGEST_OPTIMIZATION, original_message=message)
            intent.entities = self._extract_keywords(message)
            return intent

        if any(re.search(p, message_lower) for p in self.QUERY_PATTERNS):
            intent = Intent(type=IntentType.QUERY_DATA, original_message=message)
            intent.entities = self._extract_time(message)
            return intent

        return Intent(type=IntentType.GENERAL, original_message=message)

    def _extract_time(self, message: str) -> Dict[str, Any]:
        """提取时间信息"""
        entities = {}

        for pattern, time_type in self.TIME_PATTERNS:
            match = re.search(pattern, message)
            if match:
                entities['time_range'] = time_type
                if time_type == "days" and match.group(1):
                    entities['days'] = int(match.group(1))
                break

        return entities

    def _extract_keywords(self, message: str) -> Dict[str, Any]:
        """提取关键词"""
        # 简单提取引号内的词
        keywords = re.findall(r'"([^"]+)"', message)
        if keywords:
            return {'keywords': keywords}
        return {}


# =============================================================================
# SEO 聊天机器人
# =============================================================================

class SEOChatbot:
    """
    SEO 聊天机器人

    核心能力：
    1. 理解自然语言查询意图
    2. 构建数据查询
    3. 生成分析响应
    """

    def __init__(self, gsc_client: Optional[GoogleSearchConsoleClient] = None):
        self.gsc_client = gsc_client or GoogleSearchConsoleClient()
        self.classifier = IntentClassifier()
        self.quick_win_detector = QuickWinDetector(self.gsc_client)
        self.traffic_detector = TrafficAlertDetector(self.gsc_client)

    def chat(self, message: str, property_url: str) -> ChatMessage:
        """
        处理用户消息

        Args:
            message: 用户消息
            property_url: GSC 属性 URL

        Returns:
            ChatMessage: AI 回复
        """
        import uuid

        # 1. 意图分类
        intent = self.classifier.classify(message)

        # 2. 处理请求
        if intent.type == IntentType.QUERY_DATA:
            response = self._handle_query(intent, property_url)
        elif intent.type == IntentType.ANALYZE_TREND:
            response = self._handle_trend(intent, property_url)
        elif intent.type == IntentType.SUGGEST_OPTIMIZATION:
            response = self._handle_suggestion(intent, property_url)
        elif intent.type == IntentType.GENERATE_REPORT:
            response = self._handle_report(intent, property_url)
        else:
            response = self._handle_general(message)

        return ChatMessage(
            id=f"msg_{uuid.uuid4().hex[:8]}",
            role="assistant",
            content=response['content'],
            attachments=response.get('attachments', []),
            created_at=datetime.utcnow().isoformat()
        )

    def _handle_query(self, intent: Intent, property_url: str) -> Dict[str, Any]:
        """处理数据查询"""
        time_range = intent.entities.get('time_range', 'week')
        days = intent.entities.get('days', 28 if time_range == 'week' else 30)

        try:
            # 获取流量数据
            from datetime import date, timedelta

            end_date = date.today()
            start_date = end_date - timedelta(days=days)

            data = self.gsc_client.get_performance(
                site_url=property_url,
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat(),
                dimensions=['date'],
                row_limit=100
            )

            # 计算汇总
            total_clicks = 0
            total_impressions = 0

            for row in data.get('rows', []):
                total_clicks += row.get('clicks', 0)
                total_impressions += row.get('impressions', 0)

            ctr = total_clicks / total_impressions if total_impressions > 0 else 0

            # 生成回复
            time_label = {
                'week': '上周' if days == 7 else f'最近{days}天',
                'month': '本月',
                'previous_month': '上月'
            }.get(time_range, f'最近{days}天')

            content = f"""📊 {time_label}流量概览：

• 点击量：{total_clicks:,}
• 展示量：{total_impressions:,}
• 平均 CTR：{ctr * 100:.2f}%

"""

            # 添加建议
            if total_clicks < 100:
                content += """
💡 建议：点击量偏低，建议检查：
• 关键词排名是否下降
• 标题和描述是否需要优化
• 是否有技术问题影响收录"""

            return {'content': content}

        except Exception as e:
            return {'content': f"获取数据失败: {str(e)}"}

    def _handle_trend(self, intent: Intent, property_url: str) -> Dict[str, Any]:
        """处理趋势分析"""
        try:
            # 使用流量检测器分析趋势
            result = self.traffic_detector.analyze_trend(
                property_url=property_url,
                period='week',
                compare='previous'
            )

            changes = result.changes
            clicks_change = changes.get('clicks', {})
            trend = clicks_change.get('trend', 'stable')
            change_pct = clicks_change.get('percent_change', 0)

            if trend == 'up':
                content = f"""📈 流量趋势分析：

好消息！本周点击量相比上周上升了 {change_pct:.1f}%

这是积极信号，说明：
• 最近的优化措施有效
• 内容质量有所提升
• 继续保持当前策略"""
            elif trend == 'down':
                content = f"""📉 流量趋势分析：

本周点击量相比上周下降了 {abs(change_pct):.1f}%

可能原因：
• 关键词排名下降
• 竞争对手有动作
• 内容新鲜度下降
• 季节性因素

💡 建议：查看具体哪些关键词在下降，优先优化 Quick-Win 机会"""
            else:
                content = """📊 流量趋势分析：

本周流量基本持平，变化不大。

继续保持当前策略，同时关注：
• 是否有新出现的 Quick-Win 机会
• 内容更新频率"""

            # 添加图表数据
            attachments = []
            if changes:
                attachments.append({
                    'type': 'chart',
                    'data': {
                        'type': 'comparison',
                        'metrics': [
                            {
                                'name': '点击',
                                'current': changes.get('clicks', {}).get('current', 0),
                                'previous': changes.get('clicks', {}).get('previous', 0),
                                'change': change_pct
                            }
                        ]
                    }
                })

            return {'content': content, 'attachments': attachments}

        except Exception as e:
            return {'content': f"分析失败: {str(e)}"}

    def _handle_suggestion(self, intent: Intent, property_url: str) -> Dict[str, Any]:
        """处理优化建议请求"""
        try:
            # 获取 Quick-Win 机会
            result = self.quick_win_detector.analyze(
                property_url=property_url,
                days=90,
                limit=10
            )

            if not result.opportunities:
                return {
                    'content': """🔍 优化建议：

目前未发现明显的 Quick-Win 机会。

建议：
• 继续生产高质量内容
• 关注竞争对手的关键词策略
• 定期更新已有内容

📝 如需深入分析，可以提供更具体的优化目标"""
                }

            # 展示 Top 机会
            top = result.opportunities[:3]
            opportunities_text = '\n'.join(
                f"• {o.keyword}（当前第 {o.current_position} 位，潜在 +{o.potential_clicks} 点击）"
                for o in top
            )

            content = f"""🎯 Quick-Win 优化机会：

{opportunities_text}

💡 优先处理这些关键词，只需小幅优化即可获得显著效果。"""

            attachments = [{
                'type': 'table',
                'data': {
                    'headers': ['关键词', '当前位置', '潜在增长'],
                    'rows': [
                        [o.keyword, f"第 {o.current_position} 位", f"+{o.potential_clicks} 点击"]
                        for o in top
                    ]
                }
            }]

            return {'content': content, 'attachments': attachments}

        except Exception as e:
            return {'content': f"获取建议失败: {str(e)}"}

    def _handle_report(self, intent: Intent, property_url: str) -> Dict[str, Any]:
        """处理报告生成请求"""
        try:
            # 获取本周和上周数据
            from datetime import date, timedelta

            end_date = date.today()
            week_ago = end_date - timedelta(days=7)
            month_ago = end_date - timedelta(days=30)

            # 本周数据
            week_data = self.gsc_client.get_performance(
                site_url=property_url,
                start_date=week_ago.isoformat(),
                end_date=end_date.isoformat(),
                dimensions=['date'],
                row_limit=100
            )

            # 上周数据
            prev_week_start = week_ago - timedelta(days=7)
            prev_week_data = self.gsc_client.get_performance(
                site_url=property_url,
                start_date=prev_week_start.isoformat(),
                end_date=week_ago.isoformat(),
                dimensions=['date'],
                row_limit=100
            )

            # 计算本周汇总
            week_clicks = sum(r.get('clicks', 0) for r in week_data.get('rows', []))
            week_impressions = sum(r.get('impressions', 0) for r in week_data.get('rows', []))

            # 计算上周汇总
            prev_clicks = sum(r.get('clicks', 0) for r in prev_week_data.get('rows', []))
            prev_impressions = sum(r.get('impressions', 0) for r in prev_week_data.get('rows', []))

            # 计算变化
            clicks_change = ((week_clicks - prev_clicks) / prev_clicks * 100) if prev_clicks > 0 else 0

            content = f"""📋 SEO 周报

**报告周期**：{week_ago.isoformat()} ~ {end_date.isoformat()}

**核心指标**：
| 指标 | 本周 | 上周 | 变化 |
|------|------|------|------|
| 点击量 | {week_clicks:,} | {prev_clicks:,} | {clicks_change:+.1f}% |
| 展示量 | {week_impressions:,} | {prev_impressions:,} | - |

**总结**：
{'📈 流量上升' if clicks_change > 0 else '📉 流量下降' if clicks_change < 0 else '➡️ 流量持平'}

**建议**：
• 关注表现最好的关键词
• 优化 Quick-Win 机会
• 定期更新内容"""

            return {'content': content}

        except Exception as e:
            return {'content': f"生成报告失败: {str(e)}"}

    def _handle_general(self, message: str) -> Dict[str, Any]:
        """处理一般问题"""
        # 常见问题库
        qa_pairs = [
            (r"你好|嗨|hi|hello", "你好！我是你的 SEO 助手。我可以帮你分析流量数据、识别优化机会、生成报告等。有什么我可以帮你的？"),
            (r"你能做什么|帮助|help", """我可以帮你：

📊 **数据分析**
• 查询流量、点击量、展示量
• 分析趋势变化
• 对比不同周期

🎯 **优化建议**
• 识别 Quick-Win 机会
• 分析关键词排名
• 建议优化方向

📋 **报告生成**
• 生成周报、月报
• 追踪进度"""),
            (r"谢谢|感谢", "不客气！有问题随时问我。"),
        ]

        message_lower = message.lower()
        for patterns, response in qa_pairs:
            if any(re.search(p, message_lower) for p in patterns):
                return {'content': response}

        return {
            'content': """我理解你的问题，但目前我的能力有限。

我可以帮你：
• 分析流量趋势
• 识别 Quick-Win 关键词机会
• 生成简单报告

试试这样问我：
• "本周流量是多少？"
• "有什么优化建议？"
• "生成本周报告"""
        }


# =============================================================================
# 便捷函数
# =============================================================================

def message_to_dict(msg: ChatMessage) -> Dict[str, Any]:
    """将 ChatMessage 转换为字典"""
    return {
        'id': msg.id,
        'role': msg.role,
        'content': msg.content,
        'attachments': msg.attachments,
        'createdAt': msg.created_at
    }
