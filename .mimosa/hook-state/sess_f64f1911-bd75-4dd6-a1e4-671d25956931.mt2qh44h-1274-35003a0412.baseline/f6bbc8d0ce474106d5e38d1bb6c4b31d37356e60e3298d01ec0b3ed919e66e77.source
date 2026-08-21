"""
爬虫健康度监控模块
提供爬虫成功率、响应时间统计和异常检测功能
"""
import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from collections import deque
import statistics
import json
import asyncio

logger = logging.getLogger(__name__)


@dataclass
class HealthMetrics:
    """健康度指标"""
    platform: str
    total_requests: int = 0
    success_count: int = 0
    failure_count: int = 0
    total_response_time: float = 0.0
    last_success_time: Optional[str] = None
    last_failure_time: Optional[str] = None
    last_error: Optional[str] = None
    
    @property
    def success_rate(self) -> float:
        """成功率（百分比）"""
        if self.total_requests == 0:
            return 0.0
        return (self.success_count / self.total_requests) * 100
    
    @property
    def failure_rate(self) -> float:
        """失败率（百分比）"""
        return 100.0 - self.success_rate
    
    @property
    def average_response_time(self) -> float:
        """平均响应时间（秒）"""
        if self.success_count == 0:
            return 0.0
        return self.total_response_time / self.success_count
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        data = asdict(self)
        data['success_rate'] = round(self.success_rate, 2)
        data['failure_rate'] = round(self.failure_rate, 2)
        data['average_response_time'] = round(self.average_response_time, 3)
        return data


@dataclass
class HealthStatus:
    """健康状态"""
    platform: str
    status: str  # healthy, degraded, unhealthy
    metrics: HealthMetrics
    issues: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'platform': self.platform,
            'status': self.status,
            'metrics': self.metrics.to_dict(),
            'issues': self.issues,
            'recommendations': self.recommendations,
            'timestamp': self.timestamp
        }


class HealthMonitor:
    """爬虫健康度监控器"""
    
    # 健康度阈值配置
    HEALTHY_SUCCESS_RATE = 80.0  # 成功率 >= 80% 为健康
    DEGRADED_SUCCESS_RATE = 50.0  # 成功率 >= 50% 为降级
    MAX_RESPONSE_TIME = 10.0  # 最大响应时间（秒）
    WARNING_RESPONSE_TIME = 5.0  # 警告响应时间（秒）
    
    def __init__(self, platform: str, window_size: int = 100):
        """
        初始化健康度监控器
        
        Args:
            platform: 平台名称
            window_size: 滑动窗口大小（记录最近N次请求）
        """
        self.platform = platform
        self.window_size = window_size
        
        # 全局指标
        self.metrics = HealthMetrics(platform=platform)
        
        # 滑动窗口（记录最近的请求结果）
        self._recent_requests: deque = deque(maxlen=window_size)
        
        # 响应时间历史（用于计算统计信息）
        self._response_times: deque = deque(maxlen=window_size)
        
        # 异常检测
        self._consecutive_failures = 0
        self._anomaly_detected = False
        
        # 告警通知器（延迟导入避免循环依赖）
        self._alert_notifier = None
    
    def record_success(self, response_time: float):
        """
        记录成功请求
        
        Args:
            response_time: 响应时间（秒）
        """
        self.metrics.total_requests += 1
        self.metrics.success_count += 1
        self.metrics.total_response_time += response_time
        self.metrics.last_success_time = datetime.now().isoformat()
        
        # 更新滑动窗口
        self._recent_requests.append({
            'success': True,
            'response_time': response_time,
            'timestamp': datetime.now().isoformat()
        })
        self._response_times.append(response_time)
        
        # 重置连续失败计数
        self._consecutive_failures = 0
        
        # 检查并发送告警
        asyncio.create_task(self._check_alerts())
        
        logger.debug(
            f"{self.platform} 记录成功请求: "
            f"响应时间={response_time:.2f}s, "
            f"成功率={self.metrics.success_rate:.2f}%"
        )
    
    def record_failure(self, error: str):
        """
        记录失败请求
        
        Args:
            error: 错误信息
        """
        self.metrics.total_requests += 1
        self.metrics.failure_count += 1
        self.metrics.last_failure_time = datetime.now().isoformat()
        self.metrics.last_error = error
        
        # 更新滑动窗口
        self._recent_requests.append({
            'success': False,
            'error': error,
            'timestamp': datetime.now().isoformat()
        })
        
        # 增加连续失败计数
        self._consecutive_failures += 1
        
        # 检测异常
        if self._consecutive_failures >= 3:
            self._anomaly_detected = True
            logger.warning(
                f"{self.platform} 检测到异常: 连续失败 {self._consecutive_failures} 次"
            )
        
        # 检查并发送告警
        asyncio.create_task(self._check_alerts())
        
        logger.debug(
            f"{self.platform} 记录失败请求: "
            f"错误={error}, "
            f"成功率={self.metrics.success_rate:.2f}%"
        )
    
    def get_health_status(self) -> HealthStatus:
        """
        获取健康状态
        
        Returns:
            HealthStatus: 健康状态对象
        """
        issues = []
        recommendations = []
        
        # 检查成功率
        success_rate = self.metrics.success_rate
        if success_rate < self.DEGRADED_SUCCESS_RATE:
            issues.append(f"成功率过低: {success_rate:.2f}%")
            recommendations.append("检查网络连接和目标网站状态")
            recommendations.append("考虑增加重试次数或延长超时时间")
            status = "unhealthy"
        elif success_rate < self.HEALTHY_SUCCESS_RATE:
            issues.append(f"成功率偏低: {success_rate:.2f}%")
            recommendations.append("监控错误日志，分析失败原因")
            status = "degraded"
        else:
            status = "healthy"
        
        # 检查响应时间
        avg_response_time = self.metrics.average_response_time
        if avg_response_time > self.MAX_RESPONSE_TIME:
            issues.append(f"响应时间过长: {avg_response_time:.2f}秒")
            recommendations.append("检查网络延迟")
            recommendations.append("考虑使用代理或CDN")
            if status == "healthy":
                status = "degraded"
        elif avg_response_time > self.WARNING_RESPONSE_TIME:
            issues.append(f"响应时间偏长: {avg_response_time:.2f}秒")
            recommendations.append("监控响应时间趋势")
        
        # 检查连续失败
        if self._consecutive_failures >= 5:
            issues.append(f"连续失败 {self._consecutive_failures} 次")
            recommendations.append("立即检查爬虫状态")
            recommendations.append("可能遇到反爬虫或网站维护")
            status = "unhealthy"
        elif self._consecutive_failures >= 3:
            issues.append(f"连续失败 {self._consecutive_failures} 次")
            recommendations.append("关注失败趋势")
            if status == "healthy":
                status = "degraded"
        
        # 检查最近请求
        if len(self._recent_requests) >= 10:
            recent_success_rate = self._calculate_recent_success_rate()
            if recent_success_rate < 50.0:
                issues.append(f"最近成功率急剧下降: {recent_success_rate:.2f}%")
                recommendations.append("可能遇到临时性问题")
                if status == "healthy":
                    status = "degraded"
        
        # 检查响应时间波动
        if len(self._response_times) >= 10:
            response_time_std = self._calculate_response_time_std()
            if response_time_std > 2.0:
                issues.append(f"响应时间波动较大: 标准差={response_time_std:.2f}秒")
                recommendations.append("网络状况不稳定")
        
        return HealthStatus(
            platform=self.platform,
            status=status,
            metrics=self.metrics,
            issues=issues,
            recommendations=recommendations
        )
    
    def _calculate_recent_success_rate(self) -> float:
        """计算最近的成功率"""
        if not self._recent_requests:
            return 0.0
        
        success_count = sum(1 for req in self._recent_requests if req['success'])
        return (success_count / len(self._recent_requests)) * 100
    
    def _calculate_response_time_std(self) -> float:
        """计算响应时间标准差"""
        if len(self._response_times) < 2:
            return 0.0
        
        try:
            return statistics.stdev(self._response_times)
        except statistics.StatisticsError:
            return 0.0
    
    def get_response_time_percentiles(self) -> Dict[str, float]:
        """
        获取响应时间百分位数
        
        Returns:
            Dict: 包含 p50, p90, p95, p99 的字典
        """
        if not self._response_times:
            return {'p50': 0.0, 'p90': 0.0, 'p95': 0.0, 'p99': 0.0}
        
        sorted_times = sorted(self._response_times)
        n = len(sorted_times)
        
        def percentile(p):
            k = (n - 1) * p / 100
            f = int(k)
            c = f + 1
            if c >= n:
                return sorted_times[-1]
            return sorted_times[f] + (k - f) * (sorted_times[c] - sorted_times[f])
        
        return {
            'p50': round(percentile(50), 3),
            'p90': round(percentile(90), 3),
            'p95': round(percentile(95), 3),
            'p99': round(percentile(99), 3)
        }
    
    def is_anomaly_detected(self) -> bool:
        """
        检测是否有异常
        
        Returns:
            bool: 是否检测到异常
        """
        return self._anomaly_detected
    
    def reset_anomaly_flag(self):
        """重置异常标志"""
        self._anomaly_detected = False
    
    def reset_metrics(self):
        """重置所有指标"""
        self.metrics = HealthMetrics(platform=self.platform)
        self._recent_requests.clear()
        self._response_times.clear()
        self._consecutive_failures = 0
        self._anomaly_detected = False
        logger.info(f"{self.platform} 健康度指标已重置")
    
    def get_summary(self) -> Dict[str, Any]:
        """
        获取监控摘要
        
        Returns:
            Dict: 监控摘要信息
        """
        health_status = self.get_health_status()
        percentiles = self.get_response_time_percentiles()
        
        return {
            'platform': self.platform,
            'health_status': health_status.to_dict(),
            'response_time_percentiles': percentiles,
            'consecutive_failures': self._consecutive_failures,
            'anomaly_detected': self._anomaly_detected,
            'window_size': len(self._recent_requests),
            'recent_success_rate': round(self._calculate_recent_success_rate(), 2)
        }
    
    async def _check_alerts(self):
        """检查并发送告警"""
        try:
            # 延迟导入避免循环依赖
            if self._alert_notifier is None:
                from .alert_notifier import get_alert_notifier
                self._alert_notifier = get_alert_notifier(self.platform)
            
            # 准备监控指标
            metrics = {
                'success_rate': self.metrics.success_rate,
                'failure_rate': self.metrics.failure_rate,
                'average_response_time': self.metrics.average_response_time,
                'consecutive_failures': self._consecutive_failures,
                'anomaly_detected': self._anomaly_detected,
                'total_requests': self.metrics.total_requests,
                'recent_success_rate': self._calculate_recent_success_rate()
            }
            
            # 检查并发送告警
            await self._alert_notifier.check_and_notify(metrics)
            
        except Exception as e:
            logger.error(f"检查告警失败: {str(e)}", exc_info=True)


class HealthMonitorManager:
    """健康度监控管理器"""
    
    def __init__(self):
        """初始化健康度监控管理器"""
        self._monitors: Dict[str, HealthMonitor] = {}
    
    def get_monitor(self, platform: str) -> HealthMonitor:
        """
        获取平台的健康度监控器
        
        Args:
            platform: 平台名称
        
        Returns:
            HealthMonitor: 健康度监控器
        """
        if platform not in self._monitors:
            self._monitors[platform] = HealthMonitor(platform)
        
        return self._monitors[platform]
    
    def get_all_health_status(self) -> Dict[str, HealthStatus]:
        """
        获取所有平台的健康状态
        
        Returns:
            Dict: 平台名称到健康状态的映射
        """
        return {
            platform: monitor.get_health_status()
            for platform, monitor in self._monitors.items()
        }
    
    def get_all_summaries(self) -> Dict[str, Dict[str, Any]]:
        """
        获取所有平台的监控摘要
        
        Returns:
            Dict: 平台名称到监控摘要的映射
        """
        return {
            platform: monitor.get_summary()
            for platform, monitor in self._monitors.items()
        }
    
    def get_unhealthy_platforms(self) -> List[str]:
        """
        获取不健康的平台列表
        
        Returns:
            List: 不健康的平台名称列表
        """
        unhealthy = []
        for platform, monitor in self._monitors.items():
            status = monitor.get_health_status()
            if status.status == "unhealthy":
                unhealthy.append(platform)
        
        return unhealthy
    
    def get_degraded_platforms(self) -> List[str]:
        """
        获取降级的平台列表
        
        Returns:
            List: 降级的平台名称列表
        """
        degraded = []
        for platform, monitor in self._monitors.items():
            status = monitor.get_health_status()
            if status.status == "degraded":
                degraded.append(platform)
        
        return degraded
    
    def reset_all_metrics(self):
        """重置所有平台的指标"""
        for monitor in self._monitors.values():
            monitor.reset_metrics()
        
        logger.info("所有平台的健康度指标已重置")


# 全局健康度监控管理器实例
_health_monitor_manager = HealthMonitorManager()


def get_health_monitor(platform: str) -> HealthMonitor:
    """
    获取平台的健康度监控器（全局单例）
    
    Args:
        platform: 平台名称
    
    Returns:
        HealthMonitor: 健康度监控器
    """
    return _health_monitor_manager.get_monitor(platform)


def get_health_monitor_manager() -> HealthMonitorManager:
    """
    获取健康度监控管理器（全局单例）
    
    Returns:
        HealthMonitorManager: 健康度监控管理器
    """
    return _health_monitor_manager
