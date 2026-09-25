#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Dashboard Summary Service
Dashboard 首页聚合数据服务
"""

from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import pytz

from backend.core.database_config import db_manager
from backend.models.schemas import BaseResponse

import logging

logger = logging.getLogger(__name__)


class DashboardSummaryService:
    """Dashboard 聚合服务"""
    
    # 短 TTL 缓存（秒）
    CACHE_TTL = 60
    
    def __init__(self):
        self._cache: Dict[str, tuple] = {}  # (result, timestamp)
    
    def _get_cache_key(self, user_id: int, timezone: str, week_start: str) -> str:
        """生成缓存键"""
        return f"{user_id}:{timezone}:{week_start}"
    
    def _is_cache_valid(self, key: str) -> bool:
        """检查缓存是否有效"""
        if key not in self._cache:
            return False
        _, timestamp = self._cache[key]
        return (datetime.now() - timestamp).total_seconds() < self.CACHE_TTL
    
    def _set_cache(self, key: str, result: Dict[str, Any]):
        """设置缓存"""
        self._cache[key] = (result, datetime.now())
    
    async def get_summary(
        self,
        user_id: int,
        timezone: str = "Asia/Shanghai",
        week_start_str: Optional[str] = None,
        force_refresh: bool = False,
    ) -> Dict[str, Any]:
        """
        获取 Dashboard 聚合数据
        
        Args:
            user_id: 用户ID
            timezone: 时区
            week_start_str: 本周开始日期 (YYYY-MM-DD)
            force_refresh: 是否强制刷新（跳过缓存）
        
        Returns:
            聚合数据字典
        """
        # 生成缓存键
        week_start = week_start_str or self._get_current_week_start(timezone)
        cache_key = self._get_cache_key(user_id, timezone, week_start)
        
        # 检查缓存
        if not force_refresh and self._is_cache_valid(cache_key):
            result, _ = self._cache[cache_key]
            logger.info(f"返回缓存的 Dashboard summary (user={user_id})")
            return result
        
        # 聚合三个指标
        pending_publish = self._get_pending_publish(user_id)
        keyword_opportunities = await self._get_keyword_opportunities(
            user_id, timezone, week_start
        )
        geo_average_score = self._get_geo_average_score(user_id)
        
        # 组装结果
        result = {
            "pending_publish": pending_publish,
            "keyword_opportunities": keyword_opportunities,
            "geo_average_score": geo_average_score,
            "refreshed_at": datetime.now().isoformat(),
        }
        
        # 更新缓存
        self._set_cache(cache_key, result)
        
        return result
    
    def _get_current_week_start(self, timezone: str) -> str:
        """获取当前自然周开始日期"""
        tz = pytz.timezone(timezone)
        now = datetime.now(tz)
        # 周一为本周开始
        week_start = now - timedelta(days=now.weekday())
        return week_start.strftime("%Y-%m-%d")
    
    def _get_pending_publish(self, user_id: int) -> Dict[str, Any]:
        """
        获取待发布内容数
        
        口径：publish_records 中 status='pending' 的记录数
        """
        try:
            query = """
                SELECT COUNT(*) as cnt 
                FROM publish_records 
                WHERE user_id = ? AND status = 'pending'
            """
            result = db_manager.execute_query(query, [user_id])
            count = result[0]["cnt"] if result else 0
            
            return {
                "value": count,
                "available": True,
                "source": "publish_records",
                "definition": "status=pending",
            }
        except Exception as e:
            logger.warning(f"获取待发布数失败: {e}")
            return {
                "value": None,
                "available": False,
                "reason": "database_error",
            }
    
    async def _get_keyword_opportunities(
        self,
        user_id: int,
        timezone: str,
        week_start: str,
    ) -> Dict[str, Any]:
        """
        获取本周关键词机会数
        
        口径：本周 GSC Quick-Win 检测
        """
        try:
            # 计算本周时间范围
            tz = pytz.timezone(timezone)
            start_dt = datetime.strptime(week_start, "%Y-%m-%d").replace(tzinfo=tz)
            end_dt = start_dt + timedelta(days=7)
            
            # 检查是否有 GSC 配置
            property_url = self._get_gsc_property_url(user_id)
            if not property_url:
                return {
                    "value": None,
                    "available": False,
                    "reason": "gsc_not_configured",
                    "window": {
                        "timezone": timezone,
                        "start": start_dt.isoformat(),
                        "end": end_dt.isoformat(),
                    },
                }
            
            # 查询本周 Quick-Win 关键词
            query = """
                SELECT COUNT(DISTINCT keyword) as cnt
                FROM keyword_quick_wins
                WHERE user_id = ?
                  AND detected_date >= ?
                  AND detected_date < ?
                  AND position >= 4 AND position <= 20
            """
            result = db_manager.execute_query(
                query,
                [user_id, week_start, end_dt.strftime("%Y-%m-%d")]
            )
            count = result[0]["cnt"] if result else 0
            
            # 计算总潜在点击
            clicks_query = """
                SELECT SUM(impressions) as total_clicks
                FROM keyword_quick_wins
                WHERE user_id = ?
                  AND detected_date >= ?
                  AND detected_date < ?
                  AND position >= 4 AND position <= 20
            """
            clicks_result = db_manager.execute_query(
                clicks_query,
                [user_id, week_start, end_dt.strftime("%Y-%m-%d")]
            )
            total_clicks = clicks_result[0]["total_clicks"] if clicks_result else 0
            
            return {
                "value": count,
                "available": True,
                "source": "gsc_quick_wins",
                "window": {
                    "timezone": timezone,
                    "start": start_dt.isoformat(),
                    "end": end_dt.isoformat(),
                },
                "property": property_url,
                "total_potential_clicks": total_clicks,
            }
        except Exception as e:
            logger.warning(f"获取关键词机会失败: {e}")
            return {
                "value": None,
                "available": False,
                "reason": "database_error",
            }
    
    def _get_geo_average_score(self, user_id: int) -> Dict[str, Any]:
        """
        获取 GEO 平均分
        
        口径：最近一次完成的 WebsiteAuditReport 的 geo_score_avg
        """
        try:
            query = """
                SELECT 
                    id as report_id,
                    geo_score_avg,
                    completed_at as audit_time,
                    analyzed_pages
                FROM website_audit_reports
                WHERE user_id = ? 
                  AND status = 'completed'
                  AND geo_score_avg IS NOT NULL
                ORDER BY completed_at DESC
                LIMIT 1
            """
            result = db_manager.execute_query(query, [user_id])
            
            if not result:
                return {
                    "value": None,
                    "available": False,
                    "reason": "no_completed_audit",
                    "unit": "score",
                    "source": "website_audit_reports",
                }
            
            row = result[0]
            return {
                "value": row["geo_score_avg"],
                "available": True,
                "unit": "score",
                "source": "website_audit_reports",
                "report_id": row["report_id"],
                "audit_time": row["audit_time"],
                "analyzed_pages": row["analyzed_pages"],
            }
        except Exception as e:
            logger.warning(f"获取 GEO 平均分失败: {e}")
            return {
                "value": None,
                "available": False,
                "reason": "database_error",
                "unit": "score",
            }
    
    def _get_gsc_property_url(self, user_id: int) -> Optional[str]:
        """获取用户的 GSC property_url 配置"""
        try:
            query = """
                SELECT config_value 
                FROM user_configs 
                WHERE user_id = ? AND config_key = 'gsc_property_url'
                LIMIT 1
            """
            result = db_manager.execute_query(query, [user_id])
            if result:
                return result[0].get("config_value")
            return None
        except Exception:
            return None
