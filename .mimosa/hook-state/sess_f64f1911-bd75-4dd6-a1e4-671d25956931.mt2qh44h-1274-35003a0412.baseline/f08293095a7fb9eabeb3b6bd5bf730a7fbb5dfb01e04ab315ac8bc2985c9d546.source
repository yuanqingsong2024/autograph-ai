"""
爬虫告警通知模块
提供失败率告警、响应时间告警和多种通知渠道支持
"""
import logging
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import json

logger = logging.getLogger(__name__)


class AlertLevel(Enum):
    """告警级别"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AlertType(Enum):
    """告警类型"""
    HIGH_FAILURE_RATE = "high_failure_rate"
    SLOW_RESPONSE = "slow_response"
    CONSECUTIVE_FAILURES = "consecutive_failures"
    ANOMALY_DETECTED = "anomaly_detected"
    SERVICE_UNAVAILABLE = "service_unavailable"


@dataclass
class Alert:
    """告警信息"""
    alert_id: str
    platform: str
    alert_type: AlertType
    alert_level: AlertLevel
    title: str
    message: str
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    resolved: bool = False
    resolved_at: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'alert_id': self.alert_id,
            'platform': self.platform,
            'alert_type': self.alert_type.value,
            'alert_level': self.alert_level.value,
            'title': self.title,
            'message': self.message,
            'details': self.details,
            'timestamp': self.timestamp,
            'resolved': self.resolved,
            'resolved_at': self.resolved_at
        }
    
    def to_json(self) -> str:
        """转换为JSON字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)


class AlertRule:
    """告警规则"""
    
    def __init__(
        self,
        rule_id: str,
        alert_type: AlertType,
        alert_level: AlertLevel,
        condition: Callable[[Dict[str, Any]], bool],
        title_template: str,
        message_template: str,
        cooldown_minutes: int = 30
    ):
        """
        初始化告警规则
        
        Args:
            rule_id: 规则ID
            alert_type: 告警类型
            alert_level: 告警级别
            condition: 触发条件（函数）
            title_template: 标题模板
            message_template: 消息模板
            cooldown_minutes: 冷却时间（分钟）
        """
        self.rule_id = rule_id
        self.alert_type = alert_type
        self.alert_level = alert_level
        self.condition = condition
        self.title_template = title_template
        self.message_template = message_template
        self.cooldown_minutes = cooldown_minutes
        self.last_triggered: Optional[datetime] = None
    
    def check(self, metrics: Dict[str, Any]) -> bool:
        """
        检查是否触发告警
        
        Args:
            metrics: 监控指标
        
        Returns:
            bool: 是否触发告警
        """
        # 检查冷却时间
        if self.last_triggered:
            elapsed = datetime.now() - self.last_triggered
            if elapsed < timedelta(minutes=self.cooldown_minutes):
                return False
        
        # 检查触发条件
        if self.condition(metrics):
            self.last_triggered = datetime.now()
            return True
        
        return False
    
    def create_alert(self, platform: str, metrics: Dict[str, Any]) -> Alert:
        """
        创建告警
        
        Args:
            platform: 平台名称
            metrics: 监控指标
        
        Returns:
            Alert: 告警对象
        """
        alert_id = f"{platform}_{self.rule_id}_{int(datetime.now().timestamp())}"
        
        title = self.title_template.format(platform=platform, **metrics)
        message = self.message_template.format(platform=platform, **metrics)
        
        return Alert(
            alert_id=alert_id,
            platform=platform,
            alert_type=self.alert_type,
            alert_level=self.alert_level,
            title=title,
            message=message,
            details=metrics
        )


class AlertNotifier:
    """告警通知器"""
    
    def __init__(self, platform: str):
        """
        初始化告警通知器
        
        Args:
            platform: 平台名称
        """
        self.platform = platform
        self.rules: List[AlertRule] = []
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_history: List[Alert] = []
        self.notification_handlers: List[Callable] = []
        
        # 初始化默认规则
        self._init_default_rules()
    
    def _init_default_rules(self):
        """初始化默认告警规则"""
        # 规则1: 高失败率告警
        self.add_rule(AlertRule(
            rule_id="high_failure_rate",
            alert_type=AlertType.HIGH_FAILURE_RATE,
            alert_level=AlertLevel.ERROR,
            condition=lambda m: m.get('success_rate', 100) < 50.0,
            title_template="{platform} 爬虫失败率过高",
            message_template=(
                "{platform} 爬虫失败率达到 {failure_rate:.2f}%，"
                "成功率仅为 {success_rate:.2f}%。"
                "请立即检查爬虫状态和目标网站可用性。"
            ),
            cooldown_minutes=30
        ))
        
        # 规则2: 响应时间过长告警
        self.add_rule(AlertRule(
            rule_id="slow_response",
            alert_type=AlertType.SLOW_RESPONSE,
            alert_level=AlertLevel.WARNING,
            condition=lambda m: m.get('average_response_time', 0) > 10.0,
            title_template="{platform} 爬虫响应时间过长",
            message_template=(
                "{platform} 爬虫平均响应时间达到 {average_response_time:.2f}秒，"
                "超过正常阈值。可能存在网络延迟或目标网站性能问题。"
            ),
            cooldown_minutes=60
        ))
        
        # 规则3: 连续失败告警
        self.add_rule(AlertRule(
            rule_id="consecutive_failures",
            alert_type=AlertType.CONSECUTIVE_FAILURES,
            alert_level=AlertLevel.CRITICAL,
            condition=lambda m: m.get('consecutive_failures', 0) >= 5,
            title_template="{platform} 爬虫连续失败",
            message_template=(
                "{platform} 爬虫已连续失败 {consecutive_failures} 次，"
                "可能遇到反爬虫机制或目标网站维护。"
                "建议暂停爬虫并检查问题。"
            ),
            cooldown_minutes=15
        ))
        
        # 规则4: 异常检测告警
        self.add_rule(AlertRule(
            rule_id="anomaly_detected",
            alert_type=AlertType.ANOMALY_DETECTED,
            alert_level=AlertLevel.WARNING,
            condition=lambda m: m.get('anomaly_detected', False),
            title_template="{platform} 爬虫检测到异常",
            message_template=(
                "{platform} 爬虫检测到异常行为，"
                "最近成功率为 {recent_success_rate:.2f}%。"
                "请关注爬虫运行状态。"
            ),
            cooldown_minutes=30
        ))
        
        # 规则5: 服务不可用告警
        self.add_rule(AlertRule(
            rule_id="service_unavailable",
            alert_type=AlertType.SERVICE_UNAVAILABLE,
            alert_level=AlertLevel.CRITICAL,
            condition=lambda m: (
                m.get('success_rate', 100) == 0 and
                m.get('total_requests', 0) >= 3
            ),
            title_template="{platform} 爬虫服务不可用",
            message_template=(
                "{platform} 爬虫完全无法访问目标网站，"
                "已尝试 {total_requests} 次请求全部失败。"
                "请立即检查网络连接和目标网站状态。"
            ),
            cooldown_minutes=10
        ))
    
    def add_rule(self, rule: AlertRule):
        """
        添加告警规则
        
        Args:
            rule: 告警规则
        """
        self.rules.append(rule)
        logger.debug(f"{self.platform} 添加告警规则: {rule.rule_id}")
    
    def add_notification_handler(self, handler: Callable):
        """
        添加通知处理器
        
        Args:
            handler: 通知处理器函数
        """
        self.notification_handlers.append(handler)
        logger.debug(f"{self.platform} 添加通知处理器")
    
    async def check_and_notify(self, metrics: Dict[str, Any]):
        """
        检查告警规则并发送通知
        
        Args:
            metrics: 监控指标
        """
        for rule in self.rules:
            if rule.check(metrics):
                alert = rule.create_alert(self.platform, metrics)
                await self._send_alert(alert)
    
    async def _send_alert(self, alert: Alert):
        """
        发送告警
        
        Args:
            alert: 告警对象
        """
        # 记录告警
        self.active_alerts[alert.alert_id] = alert
        self.alert_history.append(alert)
        
        # 记录日志
        log_level = {
            AlertLevel.INFO: logging.INFO,
            AlertLevel.WARNING: logging.WARNING,
            AlertLevel.ERROR: logging.ERROR,
            AlertLevel.CRITICAL: logging.CRITICAL
        }.get(alert.alert_level, logging.WARNING)
        
        logger.log(
            log_level,
            f"[告警] {alert.title}: {alert.message}"
        )
        
        # 调用通知处理器
        for handler in self.notification_handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(alert)
                else:
                    handler(alert)
            except Exception as e:
                logger.error(f"通知处理器执行失败: {str(e)}", exc_info=True)
    
    def resolve_alert(self, alert_id: str):
        """
        解决告警
        
        Args:
            alert_id: 告警ID
        """
        if alert_id in self.active_alerts:
            alert = self.active_alerts[alert_id]
            alert.resolved = True
            alert.resolved_at = datetime.now().isoformat()
            del self.active_alerts[alert_id]
            
            logger.info(f"告警已解决: {alert.title}")
    
    def get_active_alerts(self) -> List[Alert]:
        """
        获取活跃的告警
        
        Returns:
            List[Alert]: 活跃告警列表
        """
        return list(self.active_alerts.values())
    
    def get_alert_history(
        self,
        limit: int = 100,
        alert_level: Optional[AlertLevel] = None
    ) -> List[Alert]:
        """
        获取告警历史
        
        Args:
            limit: 返回数量限制
            alert_level: 过滤告警级别
        
        Returns:
            List[Alert]: 告警历史列表
        """
        history = self.alert_history
        
        if alert_level:
            history = [a for a in history if a.alert_level == alert_level]
        
        return history[-limit:]
    
    def clear_history(self):
        """清空告警历史"""
        self.alert_history.clear()
        logger.info(f"{self.platform} 告警历史已清空")


class AlertNotifierManager:
    """告警通知管理器"""
    
    def __init__(self):
        """初始化告警通知管理器"""
        self._notifiers: Dict[str, AlertNotifier] = {}
        self._global_handlers: List[Callable] = []
    
    def get_notifier(self, platform: str) -> AlertNotifier:
        """
        获取平台的告警通知器
        
        Args:
            platform: 平台名称
        
        Returns:
            AlertNotifier: 告警通知器
        """
        if platform not in self._notifiers:
            notifier = AlertNotifier(platform)
            
            # 添加全局处理器
            for handler in self._global_handlers:
                notifier.add_notification_handler(handler)
            
            self._notifiers[platform] = notifier
        
        return self._notifiers[platform]
    
    def add_global_handler(self, handler: Callable):
        """
        添加全局通知处理器
        
        Args:
            handler: 通知处理器函数
        """
        self._global_handlers.append(handler)
        
        # 为已存在的通知器添加处理器
        for notifier in self._notifiers.values():
            notifier.add_notification_handler(handler)
        
        logger.info("添加全局通知处理器")
    
    def get_all_active_alerts(self) -> Dict[str, List[Alert]]:
        """
        获取所有平台的活跃告警
        
        Returns:
            Dict: 平台名称到活跃告警列表的映射
        """
        return {
            platform: notifier.get_active_alerts()
            for platform, notifier in self._notifiers.items()
        }
    
    async def check_all_platforms(self, metrics_dict: Dict[str, Dict[str, Any]]):
        """
        检查所有平台的告警
        
        Args:
            metrics_dict: 平台名称到监控指标的映射
        """
        tasks = []
        for platform, metrics in metrics_dict.items():
            notifier = self.get_notifier(platform)
            tasks.append(notifier.check_and_notify(metrics))
        
        await asyncio.gather(*tasks, return_exceptions=True)


# 全局告警通知管理器实例
_alert_notifier_manager = AlertNotifierManager()


def get_alert_notifier(platform: str) -> AlertNotifier:
    """
    获取平台的告警通知器（全局单例）
    
    Args:
        platform: 平台名称
    
    Returns:
        AlertNotifier: 告警通知器
    """
    return _alert_notifier_manager.get_notifier(platform)


def get_alert_notifier_manager() -> AlertNotifierManager:
    """
    获取告警通知管理器（全局单例）
    
    Returns:
        AlertNotifierManager: 告警通知管理器
    """
    return _alert_notifier_manager


# 内置通知处理器

def console_notification_handler(alert: Alert):
    """控制台通知处理器"""
    logger.info(f"\n{'='*60}")
    logger.info(f"[{alert.alert_level.value.upper()}] {alert.title}")
    logger.info(f"平台: {alert.platform}")
    logger.info(f"时间: {alert.timestamp}")
    logger.info(f"消息: {alert.message}")
    logger.info(f"{'='*60}\n")


async def log_notification_handler(alert: Alert):
    """日志通知处理器"""
    log_level = {
        AlertLevel.INFO: logging.INFO,
        AlertLevel.WARNING: logging.WARNING,
        AlertLevel.ERROR: logging.ERROR,
        AlertLevel.CRITICAL: logging.CRITICAL
    }.get(alert.alert_level, logging.WARNING)
    
    logger.log(
        log_level,
        f"告警通知 - {alert.title}: {alert.message}",
        extra={"alert": alert.to_dict()}
    )


# 注册默认的控制台通知处理器
_alert_notifier_manager.add_global_handler(console_notification_handler)
