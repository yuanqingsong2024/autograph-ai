"""
监控模块
提供API调用监控、成本监控和性能监控功能
"""

import logging
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from collections import defaultdict
import asyncio
from functools import wraps
import os

logger = logging.getLogger(__name__)


@dataclass
class APICallMetrics:
    """API调用指标"""
    service_name: str
    endpoint: str
    success_count: int = 0
    failure_count: int = 0
    total_duration: float = 0.0
    total_cost: float = 0.0
    last_call_time: Optional[datetime] = None
    error_messages: List[str] = field(default_factory=list)
    
    @property
    def total_calls(self) -> int:
        return self.success_count + self.failure_count
    
    @property
    def success_rate(self) -> float:
        if self.total_calls == 0:
            return 0.0
        return (self.success_count / self.total_calls) * 100
    
    @property
    def average_duration(self) -> float:
        if self.total_calls == 0:
            return 0.0
        return self.total_duration / self.total_calls
    
    @property
    def average_cost(self) -> float:
        if self.total_calls == 0:
            return 0.0
        return self.total_cost / self.total_calls


@dataclass
class CostAlert:
    """成本告警"""
    alert_type: str  # "threshold", "daily_limit", "monthly_limit"
    message: str
    current_cost: float
    threshold: float
    timestamp: datetime = field(default_factory=datetime.now)


class MonitoringService:
    """监控服务"""
    
    def __init__(self):
        self.metrics: Dict[str, APICallMetrics] = {}
        self.daily_costs: Dict[str, float] = defaultdict(float)
        self.monthly_costs: Dict[str, float] = defaultdict(float)
        self.alerts: List[CostAlert] = []
        
        # 从环境变量读取配置
        self.max_monthly_cost = float(os.getenv("MAX_MONTHLY_COST", "500.0"))
        self.cost_alert_threshold = float(os.getenv("COST_ALERT_THRESHOLD", "80.0"))
        self.max_daily_collections = int(os.getenv("MAX_DAILY_COLLECTIONS", "5000"))
        
        self.enable_monitoring = os.getenv("ENABLE_PERFORMANCE_MONITORING", "true").lower() == "true"
        self.enable_cost_monitoring = os.getenv("ENABLE_COST_MONITORING", "true").lower() == "true"
        
        logger.info(f"监控服务已初始化 - 月度预算: ¥{self.max_monthly_cost}, 告警阈值: {self.cost_alert_threshold}%")
    
    def _get_metric_key(self, service_name: str, endpoint: str) -> str:
        """生成指标键"""
        return f"{service_name}:{endpoint}"
    
    def record_api_call(
        self,
        service_name: str,
        endpoint: str,
        success: bool,
        duration: float,
        cost: float = 0.0,
        error_message: Optional[str] = None
    ) -> None:
        """
        记录API调用
        
        Args:
            service_name: 服务名称（如 "juhe", "jina", "dify"）
            endpoint: 端点名称
            success: 是否成功
            duration: 调用耗时（秒）
            cost: 调用成本（元）
            error_message: 错误信息（如果失败）
        """
        if not self.enable_monitoring:
            return
        
        key = self._get_metric_key(service_name, endpoint)
        
        if key not in self.metrics:
            self.metrics[key] = APICallMetrics(
                service_name=service_name,
                endpoint=endpoint
            )
        
        metric = self.metrics[key]
        
        if success:
            metric.success_count += 1
        else:
            metric.failure_count += 1
            if error_message and len(metric.error_messages) < 10:
                metric.error_messages.append(error_message)
        
        metric.total_duration += duration
        metric.total_cost += cost
        metric.last_call_time = datetime.now()
        
        # 记录成本
        if self.enable_cost_monitoring and cost > 0:
            today = datetime.now().strftime("%Y-%m-%d")
            month = datetime.now().strftime("%Y-%m")
            
            self.daily_costs[today] += cost
            self.monthly_costs[month] += cost
            
            # 检查成本告警
            self._check_cost_alerts(month, cost)
        
        # 记录日志
        status = "成功" if success else "失败"
        logger.info(
            f"API调用 - 服务: {service_name}, 端点: {endpoint}, "
            f"状态: {status}, 耗时: {duration:.2f}s, 成本: ¥{cost:.4f}"
        )
    
    def _check_cost_alerts(self, month: str, new_cost: float) -> None:
        """检查成本告警"""
        current_monthly_cost = self.monthly_costs[month]
        threshold_cost = self.max_monthly_cost * (self.cost_alert_threshold / 100)
        
        # 检查是否超过告警阈值
        if current_monthly_cost >= threshold_cost and (current_monthly_cost - new_cost) < threshold_cost:
            alert = CostAlert(
                alert_type="threshold",
                message=f"月度成本已达到告警阈值 {self.cost_alert_threshold}%",
                current_cost=current_monthly_cost,
                threshold=threshold_cost
            )
            self.alerts.append(alert)
            logger.warning(
                f"成本告警: {alert.message} - 当前: ¥{current_monthly_cost:.2f}, "
                f"阈值: ¥{threshold_cost:.2f}, 预算: ¥{self.max_monthly_cost:.2f}"
            )
            
            # 发送告警通知
            asyncio.create_task(self._send_alert_notification(alert))
        
        # 检查是否超过月度预算
        if current_monthly_cost >= self.max_monthly_cost and (current_monthly_cost - new_cost) < self.max_monthly_cost:
            alert = CostAlert(
                alert_type="monthly_limit",
                message="月度成本已超过预算",
                current_cost=current_monthly_cost,
                threshold=self.max_monthly_cost
            )
            self.alerts.append(alert)
            logger.critical(
                f"成本告警: {alert.message} - 当前: ¥{current_monthly_cost:.2f}, "
                f"预算: ¥{self.max_monthly_cost:.2f}"
            )
            
            # 发送告警通知
            asyncio.create_task(self._send_alert_notification(alert))
    
    async def _send_alert_notification(self, alert: CostAlert) -> None:
        """发送告警通知"""
        try:
            # 邮件告警
            if os.getenv("ALERT_EMAIL_ENABLED", "false").lower() == "true":
                await self._send_email_alert(alert)
            
            # Webhook告警
            if os.getenv("ALERT_WEBHOOK_ENABLED", "false").lower() == "true":
                await self._send_webhook_alert(alert)
        
        except Exception as e:
            logger.error(f"发送告警通知失败: {str(e)}")
    
    async def _send_email_alert(self, alert: CostAlert) -> None:
        """发送邮件告警"""
        # TODO: 实现邮件发送逻辑
        logger.info(f"邮件告警: {alert.message}")
    
    async def _send_webhook_alert(self, alert: CostAlert) -> None:
        """发送Webhook告警"""
        import aiohttp
        
        webhook_url = os.getenv("ALERT_WEBHOOK_URL")
        if not webhook_url:
            return
        
        payload = {
            "type": alert.alert_type,
            "message": alert.message,
            "current_cost": alert.current_cost,
            "threshold": alert.threshold,
            "timestamp": alert.timestamp.isoformat()
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(webhook_url, json=payload, timeout=5) as response:
                    if response.status == 200:
                        logger.info(f"Webhook告警发送成功: {alert.message}")
                    else:
                        logger.warning(f"Webhook告警发送失败: HTTP {response.status}")
        except Exception as e:
            logger.error(f"Webhook告警发送异常: {str(e)}")
    
    def get_metrics(self, service_name: Optional[str] = None) -> Dict[str, Any]:
        """
        获取监控指标
        
        Args:
            service_name: 服务名称（可选，不指定则返回所有）
        
        Returns:
            监控指标字典
        """
        filtered_metrics = {}
        
        for key, metric in self.metrics.items():
            if service_name is None or metric.service_name == service_name:
                filtered_metrics[key] = {
                    "service_name": metric.service_name,
                    "endpoint": metric.endpoint,
                    "total_calls": metric.total_calls,
                    "success_count": metric.success_count,
                    "failure_count": metric.failure_count,
                    "success_rate": round(metric.success_rate, 2),
                    "average_duration": round(metric.average_duration, 3),
                    "total_cost": round(metric.total_cost, 4),
                    "average_cost": round(metric.average_cost, 4),
                    "last_call_time": metric.last_call_time.isoformat() if metric.last_call_time else None,
                    "recent_errors": metric.error_messages[-5:]  # 最近5个错误
                }
        
        return filtered_metrics
    
    def get_cost_summary(self, period: str = "month") -> Dict[str, Any]:
        """
        获取成本摘要
        
        Args:
            period: 时间周期（"day" 或 "month"）
        
        Returns:
            成本摘要字典
        """
        if period == "day":
            today = datetime.now().strftime("%Y-%m-%d")
            return {
                "period": "daily",
                "date": today,
                "total_cost": round(self.daily_costs.get(today, 0.0), 2),
                "limit": self.max_daily_collections,
                "percentage": 0.0  # 日度没有预算百分比
            }
        else:
            month = datetime.now().strftime("%Y-%m")
            current_cost = self.monthly_costs.get(month, 0.0)
            return {
                "period": "monthly",
                "month": month,
                "total_cost": round(current_cost, 2),
                "budget": self.max_monthly_cost,
                "percentage": round((current_cost / self.max_monthly_cost) * 100, 2) if self.max_monthly_cost > 0 else 0.0,
                "remaining": round(self.max_monthly_cost - current_cost, 2)
            }
    
    def get_alerts(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        获取最近的告警
        
        Args:
            limit: 返回数量限制
        
        Returns:
            告警列表
        """
        recent_alerts = self.alerts[-limit:]
        return [
            {
                "type": alert.alert_type,
                "message": alert.message,
                "current_cost": round(alert.current_cost, 2),
                "threshold": round(alert.threshold, 2),
                "timestamp": alert.timestamp.isoformat()
            }
            for alert in recent_alerts
        ]
    
    def reset_daily_metrics(self) -> None:
        """重置每日指标（由定时任务调用）"""
        today = datetime.now().strftime("%Y-%m-%d")
        logger.info(f"重置每日指标 - 日期: {today}")
        # 保留历史数据，只是不再累加到今天
    
    def reset_monthly_metrics(self) -> None:
        """重置每月指标（由定时任务调用）"""
        month = datetime.now().strftime("%Y-%m")
        logger.info(f"重置每月指标 - 月份: {month}")
        # 保留历史数据，只是不再累加到本月


# 全局监控服务实例
_monitoring_service: Optional[MonitoringService] = None


def get_monitoring_service() -> MonitoringService:
    """获取全局监控服务实例"""
    global _monitoring_service
    if _monitoring_service is None:
        _monitoring_service = MonitoringService()
    return _monitoring_service


# 装饰器：监控API调用
def monitor_api_call(service_name: str, endpoint: str, cost_per_call: float = 0.0):
    """
    装饰器：监控API调用
    
    Args:
        service_name: 服务名称
        endpoint: 端点名称
        cost_per_call: 每次调用成本
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            monitoring = get_monitoring_service()
            start_time = time.time()
            success = False
            error_message = None
            
            try:
                result = await func(*args, **kwargs)
                success = True
                return result
            except Exception as e:
                error_message = str(e)
                raise
            finally:
                duration = time.time() - start_time
                monitoring.record_api_call(
                    service_name=service_name,
                    endpoint=endpoint,
                    success=success,
                    duration=duration,
                    cost=cost_per_call,
                    error_message=error_message
                )
        
        return wrapper
    return decorator
