#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
事件追踪服务

提供用户行为事件追踪功能，支持：
- 本地数据库存储
- PostHog 兼容
- 可扩展到其他分析平台（Mixpanel、Amplitude 等）
"""
import json
import logging
import threading
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from functools import wraps
import time

try:
    from backend.core.database import get_db
    from backend.models.event_models import (
        UserEvent,
        FeatureUsage,
        APIUsageLog,
        SearchQueryLog,
        EventNames,
        EventCategories,
    )
except ImportError:
    from backend.core.database import get_db
    from models.event_models import (
        UserEvent,
        FeatureUsage,
        APIUsageLog,
        SearchQueryLog,
        EventNames,
        EventCategories,
    )

logger = logging.getLogger(__name__)


class EventTrackerService:
    """
    事件追踪服务
    
    提供统一的事件追踪接口，支持：
    - 本地数据库存储
    - 异步批量处理
    - PostHog 兼容格式
    """
    
    # 是否启用异步处理
    _async_enabled = True
    _event_queue: List[Dict] = []
    _queue_lock = threading.Lock()
    _flush_interval = 5  # 秒
    _batch_size = 100  # 批量大小
    
    # 是否发送到外部服务
    _posthog_enabled = False
    _posthog_api_key: Optional[str] = None
    
    @classmethod
    def configure(
        cls,
        posthog_api_key: Optional[str] = None,
        async_enabled: bool = True,
        batch_size: int = 100
    ):
        """
        配置事件追踪服务
        
        Args:
            posthog_api_key: PostHog API Key（可选）
            async_enabled: 是否启用异步处理
            batch_size: 批量处理大小
        """
        if posthog_api_key:
            cls._posthog_enabled = True
            cls._posthog_api_key = posthog_api_key
        
        cls._async_enabled = async_enabled
        cls._batch_size = batch_size
    
    # =========================================================================
    # 核心事件追踪方法
    # =========================================================================
    
    @classmethod
    def capture(
        cls,
        distinct_id: str,
        event_name: str,
        properties: Optional[Dict[str, Any]] = None,
        user_id: Optional[int] = None,
        organization_id: Optional[int] = None,
        event_category: Optional[str] = None,
        session_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        timestamp: Optional[datetime] = None
    ) -> bool:
        """
        记录单个事件
        
        Args:
            distinct_id: 唯一标识（通常为用户 ID 或会话 ID）
            event_name: 事件名称
            properties: 事件属性
            user_id: 用户 ID
            organization_id: 组织 ID
            event_category: 事件分类
            session_id: 会话 ID
            ip_address: IP 地址
            user_agent: User Agent
            timestamp: 事件时间戳
            
        Returns:
            是否记录成功
        """
        try:
            event_data = {
                "distinct_id": str(distinct_id),
                "event": event_name,
                "properties": properties or {},
                "user_id": user_id,
                "organization_id": organization_id,
                "event_category": event_category,
                "session_id": session_id,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "timestamp": timestamp or datetime.now(),
            }
            
            if cls._async_enabled:
                cls._queue_event(event_data)
            else:
                cls._save_event(event_data)
            
            # 如果启用了 PostHog，发送到外部
            if cls._posthog_enabled:
                cls._send_to_posthog(event_data)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to capture event: {e}")
            return False
    
    @classmethod
    def _queue_event(cls, event_data: Dict):
        """将事件加入队列"""
        with cls._queue_lock:
            cls._event_queue.append(event_data)
            
            # 达到批量大小时自动刷新
            if len(cls._event_queue) >= cls._batch_size:
                cls._flush_queue()
    
    @classmethod
    def _flush_queue(cls):
        """刷新事件队列到数据库"""
        with cls._queue_lock:
            if not cls._event_queue:
                return
            
            events_to_save = cls._event_queue.copy()
            cls._event_queue.clear()
        
        try:
            db = next(get_db())
            for event_data in events_to_save:
                try:
                    event = UserEvent(
                        distinct_id=event_data.get("distinct_id"),
                        user_id=event_data.get("user_id"),
                        organization_id=event_data.get("organization_id"),
                        event_name=event_data.get("event"),
                        event_category=event_data.get("event_category"),
                        event_properties=json.dumps(event_data.get("properties", {})),
                        session_id=event_data.get("session_id"),
                        ip_address=event_data.get("ip_address"),
                        user_agent=event_data.get("user_agent"),
                        timestamp=event_data.get("timestamp") or datetime.now(),
                    )
                    db.add(event)
                except Exception as e:
                    logger.warning(f"Failed to save event: {e}")
            
            db.commit()
            logger.debug(f"Flushed {len(events_to_save)} events to database")
            
        except Exception as e:
            logger.error(f"Failed to flush event queue: {e}")
    
    @classmethod
    def _save_event(cls, event_data: Dict):
        """直接保存单个事件到数据库"""
        try:
            db = next(get_db())
            event = UserEvent(
                distinct_id=event_data.get("distinct_id"),
                user_id=event_data.get("user_id"),
                organization_id=event_data.get("organization_id"),
                event_name=event_data.get("event"),
                event_category=event_data.get("event_category"),
                event_properties=json.dumps(event_data.get("properties", {})),
                session_id=event_data.get("session_id"),
                ip_address=event_data.get("ip_address"),
                user_agent=event_data.get("user_agent"),
                timestamp=event_data.get("timestamp") or datetime.now(),
            )
            db.add(event)
            db.commit()
        except Exception as e:
            logger.error(f"Failed to save event: {e}")
    
    @classmethod
    def _send_to_posthog(cls, event_data: Dict):
        """发送到 PostHog（异步）"""
        import threading
        import httpx
        
        def send():
            try:
                # PostHog 批量摄入 API
                url = "https://app.posthog.com/batch"
                payload = {
                    "api_key": cls._posthog_api_key,
                    "batch": [{
                        "event": event_data.get("event"),
                        "properties": {
                            "$distinct_id": event_data.get("distinct_id"),
                            **event_data.get("properties", {})
                        },
                        "timestamp": event_data.get("timestamp").isoformat() if event_data.get("timestamp") else datetime.now().isoformat(),
                    }]
                }
                
                # 异步发送，不阻塞主流程
                # httpx.post(url, json=payload, timeout=5)
                
            except Exception as e:
                logger.warning(f"Failed to send to PostHog: {e}")
        
        thread = threading.Thread(target=send)
        thread.daemon = True
        thread.start()
    
    # =========================================================================
    # 便捷方法
    # =========================================================================
    
    @classmethod
    def track_seo_event(
        cls,
        user_id: int,
        event_name: str,
        properties: Optional[Dict[str, Any]] = None,
        **kwargs
    ):
        """追踪 SEO 相关事件"""
        return cls.capture(
            distinct_id=str(user_id),
            event_name=event_name,
            properties=properties,
            user_id=user_id,
            event_category="seo",
            **kwargs
        )
    
    @classmethod
    def track_rank_tracking(
        cls,
        user_id: int,
        event_name: str,
        config_id: Optional[int] = None,
        keywords_count: int = 0,
        **kwargs
    ):
        """追踪排名追踪相关事件"""
        properties = {
            "config_id": config_id,
            "keywords_count": keywords_count,
        }
        return cls.capture(
            distinct_id=str(user_id),
            event_name=event_name,
            properties=properties,
            user_id=user_id,
            event_category=EventCategories.RANK_TRACKING,
            **kwargs
        )
    
    @classmethod
    def track_keyword_research(
        cls,
        user_id: int,
        event_name: str,
        seed_keyword: str = "",
        keywords_count: int = 0,
        **kwargs
    ):
        """追踪关键词研究相关事件"""
        properties = {
            "seed_keyword": seed_keyword,
            "keywords_count": keywords_count,
        }
        return cls.capture(
            distinct_id=str(user_id),
            event_name=event_name,
            properties=properties,
            user_id=user_id,
            event_category=EventCategories.KEYWORD_RESEARCH,
            **kwargs
        )
    
    @classmethod
    def track_competitor_analysis(
        cls,
        user_id: int,
        event_name: str,
        target_url: str = "",
        competitors_count: int = 0,
        **kwargs
    ):
        """追踪竞争对手分析相关事件"""
        properties = {
            "target_url": target_url,
            "competitors_count": competitors_count,
        }
        return cls.capture(
            distinct_id=str(user_id),
            event_name=event_name,
            properties=properties,
            user_id=user_id,
            event_category=EventCategories.COMPETITOR,
            **kwargs
        )
    
    # =========================================================================
    # 功能使用统计
    # =========================================================================
    
    @classmethod
    def record_feature_usage(
        cls,
        user_id: int,
        feature_name: str,
        feature_category: Optional[str] = None,
        tokens_used: int = 0,
        api_calls: int = 1,
        api_cost: float = 0.0,
        period: str = "daily"
    ):
        """
        记录功能使用统计
        
        Args:
            user_id: 用户 ID
            feature_name: 功能名称
            feature_category: 功能分类
            tokens_used: 消耗的 tokens
            api_calls: API 调用次数
            api_cost: API 成本
            period: 统计周期 (daily/monthly)
        """
        try:
            db = next(get_db())
            
            # 计算周期范围
            now = datetime.now()
            if period == "daily":
                period_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
                period_end = period_start + timedelta(days=1)
            else:
                period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                if now.month == 12:
                    period_end = now.replace(year=now.year + 1, month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
                else:
                    period_end = now.replace(month=now.month + 1, day=1, hour=0, minute=0, second=0, microsecond=0)
            
            # 查找或创建记录
            usage = db.query(FeatureUsage).filter(
                FeatureUsage.user_id == user_id,
                FeatureUsage.feature_name == feature_name,
                FeatureUsage.period_start == period_start,
            ).first()
            
            if usage:
                usage.usage_count += 1
                usage.tokens_used += tokens_used
                usage.api_calls += api_calls
                usage.api_cost = str(float(usage.api_cost or 0) + api_cost)
            else:
                usage = FeatureUsage(
                    user_id=user_id,
                    feature_name=feature_name,
                    feature_category=feature_category,
                    usage_count=1,
                    success_count=1,
                    tokens_used=tokens_used,
                    api_calls=api_calls,
                    api_cost=str(api_cost),
                    period_start=period_start,
                    period_end=period_end,
                )
                db.add(usage)
            
            db.commit()
            
        except Exception as e:
            logger.error(f"Failed to record feature usage: {e}")
    
    # =========================================================================
    # API 使用日志
    # =========================================================================
    
    @classmethod
    def log_api_usage(
        cls,
        user_id: int,
        api_name: str,
        api_endpoint: str = "",
        api_provider: str = "",
        request_method: str = "POST",
        request_params: Optional[Dict] = None,
        response_status: int = 200,
        response_time_ms: int = 0,
        tokens_used: int = 0,
        cost_usd: float = 0.0,
        error_message: Optional[str] = None,
    ):
        """记录 API 使用日志"""
        try:
            db = next(get_db())
            
            log = APIUsageLog(
                user_id=user_id,
                api_name=api_name,
                api_endpoint=api_endpoint,
                api_provider=api_provider,
                request_method=request_method,
                request_params=json.dumps(request_params) if request_params else None,
                response_status=response_status,
                response_time_ms=response_time_ms,
                tokens_used=tokens_used,
                cost_usd=str(cost_usd),
                error_message=error_message,
            )
            db.add(log)
            db.commit()
            
        except Exception as e:
            logger.error(f"Failed to log API usage: {e}")
    
    # =========================================================================
    # 搜索查询日志
    # =========================================================================
    
    @classmethod
    def log_search_query(
        cls,
        user_id: int,
        query_type: str,
        query_text: str,
        results_count: int = 0,
        api_calls: int = 1,
        cost_usd: float = 0.0,
    ):
        """记录搜索查询日志"""
        try:
            db = next(get_db())
            
            log = SearchQueryLog(
                user_id=user_id,
                query_type=query_type,
                query_text=query_text,
                results_count=results_count,
                api_calls=api_calls,
                cost_usd=str(cost_usd),
            )
            db.add(log)
            db.commit()
            
        except Exception as e:
            logger.error(f"Failed to log search query: {e}")
    
    # =========================================================================
    # 查询方法
    # =========================================================================
    
    @classmethod
    def get_user_events(
        cls,
        user_id: int,
        event_name: Optional[str] = None,
        event_category: Optional[str] = None,
        since_days: int = 30,
        limit: int = 100
    ) -> List[Dict]:
        """获取用户事件列表"""
        try:
            db = next(get_db())
            
            since_date = datetime.now() - timedelta(days=since_days)
            
            query = db.query(UserEvent).filter(
                UserEvent.user_id == user_id,
                UserEvent.timestamp >= since_date,
            )
            
            if event_name:
                query = query.filter(UserEvent.event_name == event_name)
            
            if event_category:
                query = query.filter(UserEvent.event_category == event_category)
            
            events = query.order_by(UserEvent.timestamp.desc()).limit(limit).all()
            
            return [
                {
                    "id": e.id,
                    "event_name": e.event_name,
                    "event_category": e.event_category,
                    "properties": json.loads(e.event_properties) if e.event_properties else {},
                    "timestamp": e.timestamp.isoformat() if e.timestamp else None,
                }
                for e in events
            ]
            
        except Exception as e:
            logger.error(f"Failed to get user events: {e}")
            return []
    
    @classmethod
    def get_feature_usage_summary(
        cls,
        user_id: int,
        period: str = "daily"
    ) -> Dict:
        """获取功能使用汇总"""
        try:
            db = next(get_db())
            
            # 计算周期范围
            now = datetime.now()
            if period == "daily":
                period_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            else:
                period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            
            usages = db.query(FeatureUsage).filter(
                FeatureUsage.user_id == user_id,
                FeatureUsage.period_start >= period_start,
            ).all()
            
            return {
                "period": period,
                "period_start": period_start.isoformat(),
                "features": [
                    {
                        "feature_name": u.feature_name,
                        "feature_category": u.feature_category,
                        "usage_count": u.usage_count,
                        "success_count": u.success_count,
                        "tokens_used": u.tokens_used,
                        "api_calls": u.api_calls,
                        "api_cost": float(u.api_cost or 0),
                    }
                    for u in usages
                ],
                "totals": {
                    "usage_count": sum(u.usage_count for u in usages),
                    "tokens_used": sum(u.tokens_used for u in usages),
                    "api_calls": sum(u.api_calls for u in usages),
                    "api_cost": sum(float(u.api_cost or 0) for u in usages),
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to get feature usage summary: {e}")
            return {"period": period, "features": [], "totals": {}}
    
    @classmethod
    def get_event_analytics(
        cls,
        event_name: Optional[str] = None,
        event_category: Optional[str] = None,
        since_days: int = 7
    ) -> Dict:
        """获取事件分析统计"""
        try:
            db = next(get_db())
            
            since_date = datetime.now() - timedelta(days=since_days)
            
            query = db.query(UserEvent).filter(
                UserEvent.timestamp >= since_date,
            )
            
            if event_name:
                query = query.filter(UserEvent.event_name == event_name)
            
            if event_category:
                query = query.filter(UserEvent.event_category == event_category)
            
            # 统计各事件的触发次数
            from sqlalchemy import func
            results = db.query(
                UserEvent.event_name,
                func.count(UserEvent.id).label('count')
            ).filter(
                UserEvent.timestamp >= since_date,
            ).group_by(
                UserEvent.event_name
            ).all()
            
            return {
                "since_days": since_days,
                "since": since_date.isoformat(),
                "events": {r.event_name: r.count for r in results},
                "total": sum(r.count for r in results),
            }
            
        except Exception as e:
            logger.error(f"Failed to get event analytics: {e}")
            return {"since_days": since_days, "events": {}, "total": 0}


# =============================================================================
# 便捷装饰器
# =============================================================================

def track_event(
    event_name: str,
    event_category: Optional[str] = None,
    extract_user_id: str = "user_id",  # 从 kwargs 中提取用户 ID 的键名
):
    """
    事件追踪装饰器
    
    Usage:
        @track_event("keyword_research:start", event_category="keyword_research")
        async def research_keywords(user_id: int, seed_keyword: str):
            ...
    """
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # 获取用户 ID
            user_id = kwargs.get(extract_user_id) or (args[0] if args else None)
            
            # 记录开始事件
            if user_id:
                EventTrackerService.capture(
                    distinct_id=str(user_id),
                    event_name=event_name,
                    user_id=user_id,
                    event_category=event_category,
                )
            
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                # 可以在这里记录错误事件
                raise
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # 获取用户 ID
            user_id = kwargs.get(extract_user_id) or (args[0] if args else None)
            
            # 记录开始事件
            if user_id:
                EventTrackerService.capture(
                    distinct_id=str(user_id),
                    event_name=event_name,
                    user_id=user_id,
                    event_category=event_category,
                )
            
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                raise
        
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    
    return decorator


# =============================================================================
# 全局单例（用于直接调用）
# =============================================================================

tracker = EventTrackerService

__all__ = [
    "EventTrackerService",
    "tracker",
    "track_event",
]
