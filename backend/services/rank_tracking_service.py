#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
排名追踪服务

提供关键词排名追踪的核心业务逻辑。
"""
import asyncio
import logging
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
import json

import httpx

try:
    from backend.core.database import get_db
    from backend.repositories.rank_tracking_repository import RankTrackingRepository
    from backend.services.seo_quota import SEOQuotaService
    from backend.services.event_tracker_service import EventTrackerService
    from backend.services.serp_api_client import create_serp_client, SerpProvider
    from backend.models.event_models import EventNames
except ImportError:
    from backend.core.database import get_db
    from repositories.rank_tracking_repository import RankTrackingRepository
    from backend.services.seo_quota import SEOQuotaService
    from backend.services.event_tracker_service import EventTrackerService
    from backend.services.serp_api_client import create_serp_client, SerpProvider
    from models.event_models import EventNames

logger = logging.getLogger(__name__)


# SERP 位置名称映射
DEVICE_LABELS = {
    "desktop": "桌面端",
    "mobile": "移动端",
    "both": "桌面+移动"
}

# API 配置
DEFAULT_TIMEOUT = 30
MAX_CONCURRENT_REQUESTS = 5


class RankTrackingService:
    """
    排名追踪服务
    
    提供关键词排名追踪的核心业务逻辑，包括：
    - 配置管理
    - 排名检查
    - 趋势分析
    - 成本估算
    """
    
    def __init__(
        self,
        timeout: int = DEFAULT_TIMEOUT,
        max_concurrent: int = MAX_CONCURRENT_REQUESTS
    ):
        """
        初始化服务
        
        Args:
            timeout: 请求超时时间（秒）
            max_concurrent: 最大并发请求数
        """
        self.timeout = timeout
        self.max_concurrent = max_concurrent
        self._quota_service = SEOQuotaService()
    
    def _get_repository(self) -> RankTrackingRepository:
        """获取 Repository 实例"""
        db = next(get_db())
        return RankTrackingRepository(db)
    
    # =========================================================================
    # 配置管理
    # =========================================================================
    
    def get_configs(self, user_id: int, is_active: Optional[bool] = None) -> List[Dict[str, Any]]:
        """
        获取用户的排名追踪配置列表
        
        Args:
            user_id: 用户 ID
            is_active: 是否只返回活跃配置
            
        Returns:
            配置列表
        """
        repo = self._get_repository()
        
        configs = repo.get_configs_for_user(user_id, is_active=is_active)
        
        result = []
        for config in configs:
            # 获取关键词统计
            keyword_count = repo.count_config_keywords(config.id)
            latest_run = repo.get_latest_run(config.id)
            summary = repo.get_summary_stats(config.id)
            
            result.append({
                "id": config.id,
                "name": config.name,
                "domain": config.domain,
                "location_code": config.location_code,
                "location_name": config.location_name,
                "language_code": config.language_code,
                "devices": config.devices,
                "schedule_interval": config.schedule_interval,
                "is_active": config.is_active,
                "keyword_count": keyword_count,
                "last_run_at": config.last_run_at.isoformat() if config.last_run_at else None,
                "next_run_at": config.next_run_at.isoformat() if config.next_run_at else None,
                "latest_run": {
                    "id": latest_run.id if latest_run else None,
                    "status": latest_run.status if latest_run else None,
                    "completed_at": latest_run.completed_at.isoformat() if latest_run and latest_run.completed_at else None
                } if latest_run else None,
                "summary": summary,
                "created_at": config.created_at.isoformat() if config.created_at else None
            })
        
        return result
    
    def get_config_detail(self, config_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        """
        获取配置详情
        
        Args:
            config_id: 配置 ID
            user_id: 用户 ID（用于权限校验）
            
        Returns:
            配置详情或 None
        """
        repo = self._get_repository()
        config = repo.get_config_by_id(config_id)
        
        if not config or config.user_id != user_id:
            return None
        
        # 获取关键词列表
        keywords = repo.get_keywords_by_config(config_id, is_active=True)
        
        return {
            "id": config.id,
            "name": config.name,
            "domain": config.domain,
            "location_code": config.location_code,
            "location_name": config.location_name,
            "language_code": config.language_code,
            "devices": config.devices,
            "serp_depth": config.serp_depth,
            "schedule_interval": config.schedule_interval,
            "is_active": config.is_active,
            "notes": config.notes,
            "keywords": [
                {
                    "id": kw.id,
                    "keyword": kw.keyword,
                    "tags": json.loads(kw.tags) if kw.tags else [],
                    "last_position_desktop": kw.last_position_desktop,
                    "last_position_mobile": kw.last_position_mobile,
                    "last_checked_at": kw.last_checked_at.isoformat() if kw.last_checked_at else None,
                    "estimated_volume": kw.estimated_volume
                }
                for kw in keywords
            ],
            "created_at": config.created_at.isoformat() if config.created_at else None,
            "updated_at": config.updated_at.isoformat() if config.updated_at else None
        }
    
    def create_config(
        self,
        user_id: int,
        domain: str,
        location_code: Optional[str] = None,
        location_name: Optional[str] = None,
        language_code: str = "en",
        devices: str = "both",
        serp_depth: int = 100,
        schedule_interval: str = "weekly",
        name: Optional[str] = None,
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        创建排名追踪配置
        
        Args:
            user_id: 用户 ID
            domain: 追踪域名
            location_code: 地理位置代码
            location_name: 地理位置名称
            language_code: 语言代码
            devices: 设备类型
            serp_depth: SERP 深度
            schedule_interval: 调度间隔
            name: 配置名称
            notes: 备注
            
        Returns:
            创建的配置信息
        """
        repo = self._get_repository()
        
        # 计算下次运行时间
        next_run = self._calculate_next_run(schedule_interval)
        
        config = repo.create_config(
            user_id=user_id,
            domain=domain,
            location_code=location_code,
            location_name=location_name,
            language_code=language_code,
            devices=devices,
            serp_depth=serp_depth,
            schedule_interval=schedule_interval,
            name=name or f"{domain} 排名追踪",
            notes=notes,
            is_active=True,
            next_run_at=next_run
        )
        
        # 记录事件
        EventTrackerService.track_rank_tracking(
            user_id=user_id,
            event_name=EventNames.RANK_TRACKING_CONFIG_CREATE,
            config_id=config.id,
            properties={
                "domain": domain,
                "devices": devices,
                "schedule": schedule_interval,
            }
        )
        
        return {
            "id": config.id,
            "domain": config.domain,
            "message": "配置创建成功"
        }
    
    def update_config(
        self,
        config_id: int,
        user_id: int,
        **updates
    ) -> Optional[Dict[str, Any]]:
        """
        更新配置
        
        Args:
            config_id: 配置 ID
            user_id: 用户 ID
            **updates: 要更新的字段
            
        Returns:
            更新后的配置信息
        """
        repo = self._get_repository()
        config = repo.get_config_by_id(config_id)
        
        if not config or config.user_id != user_id:
            return None
        
        # 如果更新了调度间隔，重新计算下次运行时间
        if "schedule_interval" in updates:
            updates["next_run_at"] = self._calculate_next_run(updates["schedule_interval"])
        
        updated = repo.update_config(config_id, **updates)
        
        # 记录事件
        EventTrackerService.track_rank_tracking(
            user_id=user_id,
            event_name=EventNames.RANK_TRACKING_CONFIG_UPDATE,
            config_id=config_id,
            properties={"updates": list(updates.keys())}
        )
        
        return {
            "id": updated.id,
            "message": "配置更新成功"
        } if updated else None
    
    def delete_config(self, config_id: int, user_id: int) -> bool:
        """
        删除配置
        
        Args:
            config_id: 配置 ID
            user_id: 用户 ID
            
        Returns:
            是否删除成功
        """
        repo = self._get_repository()
        config = repo.get_config_by_id(config_id)
        
        if not config or config.user_id != user_id:
            return False
        
        # 记录事件（在删除之前）
        EventTrackerService.track_rank_tracking(
            user_id=user_id,
            event_name=EventNames.RANK_TRACKING_CONFIG_DELETE,
            config_id=config_id,
            properties={"domain": config.domain}
        )
        
        return repo.delete_config(config_id)
    
    # =========================================================================
    # 关键词管理
    # =========================================================================
    
    def add_keywords(
        self,
        config_id: int,
        user_id: int,
        keywords: List[str],
        tags: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        添加追踪关键词
        
        Args:
            config_id: 配置 ID
            user_id: 用户 ID
            keywords: 关键词列表
            tags: 标签列表
            
        Returns:
            添加结果
        """
        repo = self._get_repository()
        config = repo.get_config_by_id(config_id)
        
        if not config or config.user_id != user_id:
            return {"success": False, "error": "配置不存在或无权限"}
        
        added_count, added_ids = repo.add_keywords(config_id, keywords, tags)
        
        # 记录事件
        EventTrackerService.track_rank_tracking(
            user_id=user_id,
            event_name=EventNames.RANK_TRACKING_KEYWORDS_ADD,
            config_id=config_id,
            keywords_count=added_count,
            properties={
                "added_count": added_count,
                "tags": tags,
            }
        )
        
        return {
            "success": True,
            "added": added_count,
            "added_ids": added_ids
        }
    
    def remove_keywords(
        self,
        config_id: int,
        user_id: int,
        keyword_ids: List[int]
    ) -> Dict[str, Any]:
        """
        移除追踪关键词
        
        Args:
            config_id: 配置 ID
            user_id: 用户 ID
            keyword_ids: 要移除的关键词 ID 列表
            
        Returns:
            移除结果
        """
        repo = self._get_repository()
        config = repo.get_config_by_id(config_id)
        
        if not config or config.user_id != user_id:
            return {"success": False, "error": "配置不存在或无权限"}
        
        removed_count = repo.remove_keywords(config_id, keyword_ids)
        
        # 记录事件
        EventTrackerService.track_rank_tracking(
            user_id=user_id,
            event_name=EventNames.RANK_TRACKING_KEYWORDS_REMOVE,
            config_id=config_id,
            properties={
                "removed_count": removed_count,
            }
        )
        
        return {
            "success": True,
            "removed": removed_count
        }
    
    def update_keyword_tags(
        self,
        keyword_id: int,
        user_id: int,
        tags: List[str]
    ) -> Dict[str, Any]:
        """
        更新关键词标签
        
        Args:
            keyword_id: 关键词 ID
            user_id: 用户 ID
            tags: 新标签列表
            
        Returns:
            更新结果
        """
        repo = self._get_repository()
        keyword = repo.get_keyword_by_id(keyword_id)
        
        if not keyword:
            return {"success": False, "error": "关键词不存在"}
        
        config = repo.get_config_by_id(keyword.config_id)
        if not config or config.user_id != user_id:
            return {"success": False, "error": "无权限"}
        
        keyword.tags = json.dumps(tags)
        repo.db.commit()
        
        return {"success": True}
    
    # =========================================================================
    # 排名检查
    # =========================================================================
    
    def trigger_check(
        self,
        config_id: int,
        user_id: int,
        keyword_ids: Optional[List[int]] = None
    ) -> Dict[str, Any]:
        """
        触发排名检查
        
        Args:
            config_id: 配置 ID
            user_id: 用户 ID
            keyword_ids: 要检查的关键词 ID 列表（None 表示全部）
            
        Returns:
            检查结果
        """
        repo = self._get_repository()
        config = repo.get_config_by_id(config_id)
        
        if not config or config.user_id != user_id:
            return {"success": False, "error": "配置不存在或无权限"}
        
        # 获取要检查的关键词
        if keyword_ids:
            keywords = [repo.get_keyword_by_id(kid) for kid in keyword_ids]
            keywords = [k for k in keywords if k]
        else:
            keywords = repo.get_keywords_by_config(config_id, is_active=True)
        
        if not keywords:
            return {"success": False, "error": "没有可检查的关键词"}
        
        # 创建执行记录
        run = repo.create_run(
            config_id=config_id,
            user_id=user_id,
            total_keywords=len(keywords)
        )
        
        # 记录事件
        EventTrackerService.track_rank_tracking(
            user_id=user_id,
            event_name=EventNames.RANK_TRACKING_CHECK_TRIGGER,
            config_id=config_id,
            keywords_count=len(keywords),
            properties={
                "run_id": run.id,
                "domain": config.domain,
            }
        )
        
        # 更新配置状态
        repo.update_config(config_id, last_run_at=datetime.now())
        
        # 执行检查
        try:
            result = asyncio.run(self._execute_rank_check(
                repo, config, keywords, run
            ))
            
            return {
                "success": True,
                "run_id": run.id,
                "total_keywords": len(keywords),
                "result": result
            }
        except Exception as e:
            logger.error(f"排名检查执行失败: {e}")
            repo.complete_run(run.id, status="failed", error_message=str(e))
            return {"success": False, "error": str(e)}
    
    async def _execute_rank_check(
        self,
        repo: RankTrackingRepository,
        config,
        keywords: List,
        run
    ) -> Dict[str, Any]:
        """执行排名检查的异步任务"""
        results = {
            "desktop": {"checked": 0, "found": 0},
            "mobile": {"checked": 0, "found": 0}
        }
        
        # 确定要检查的设备
        devices = ["desktop", "mobile"] if config.devices == "both" else [config.devices]
        
        for device in devices:
            # 并发检查关键词
            semaphore = asyncio.Semaphore(self.max_concurrent)
            
            async def check_keyword(keyword):
                async with semaphore:
                    return await self._check_keyword_rank(
                        keyword, config, device
                    )
            
            tasks = [check_keyword(kw) for kw in keywords]
            keyword_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 处理结果
            for keyword, result in zip(keywords, keyword_results):
                if isinstance(result, Exception):
                    logger.warning(f"关键词 {keyword.keyword} 检查失败: {result}")
                    continue
                
                # 保存结果
                position = result.get("position")
                found_url = result.get("found_url")
                
                repo.save_rank_result(
                    run_id=run.id,
                    keyword_id=keyword.id,
                    config_id=config.id,
                    device=device,
                    position=position,
                    found_url=found_url
                )
                
                # 更新关键词指标
                if device == "desktop":
                    repo.update_keyword_metrics(
                        keyword.id,
                        position_desktop=position,
                        found_url=found_url
                    )
                else:
                    repo.update_keyword_metrics(
                        keyword.id,
                        position_mobile=position,
                        found_url=found_url
                    )
                
                results[device]["checked"] += 1
                if position:
                    results[device]["found"] += 1
        
        # 统计结果
        top3 = repo.db.query(RankHistory).filter(
            RankHistory.run_id == run.id,
            RankHistory.is_top3 == True
        ).count()
        
        top4to10 = repo.db.query(RankHistory).filter(
            RankHistory.run_id == run.id,
            RankHistory.device == "desktop",
            RankHistory.is_top3 == False,
            RankHistory.is_top10 == True
        ).count()
        
        top11to20 = repo.db.query(RankHistory).filter(
            RankHistory.run_id == run.id,
            RankHistory.device == "desktop",
            RankHistory.is_top3 == False,
            RankHistory.is_top10 == False,
            RankHistory.is_top20 == True
        ).count()

        not_ranking = len(keywords) * len(devices) - top3 - top4to10 - top11to20

        # 完成执行记录
        repo.complete_run(
            run.id,
            status="completed",
            top3_count=top3,
            top4to10_count=top4to10,
            top11to20_count=top11to20,
            not_ranking_count=not_ranking
        )

        # 记录完成事件
        EventTrackerService.track_rank_tracking(
            user_id=user_id,
            event_name=EventNames.RANK_TRACKING_CHECK_COMPLETE,
            config_id=config_id,
            keywords_count=len(keywords),
            properties={
                "run_id": run.id,
                "top3": top3,
                "top4to10": top4to10,
                "top11to20": top11to20,
                "not_ranking": not_ranking,
            }
        )

        # 更新下次运行时间
        repo.update_config(
            config.id,
            next_run_at=self._calculate_next_run(config.schedule_interval)
        )
        
        return results
    
    async def _check_keyword_rank(
        self,
        keyword,
        config,
        device: str
    ) -> Dict[str, Any]:
        """
        检查单个关键词的排名
        
        Args:
            keyword: TrackedKeyword 实例
            config: RankTrackingConfig 实例
            device: 设备类型
            
        Returns:
            排名结果
        """
        try:
            # 调用排名 API（这里使用模拟数据，实际应该调用真实 API）
            result = await self._fetch_serp_position(
                keyword.keyword,
                config.domain,
                device=device,
                location=config.location_code,
                language=config.language_code,
                depth=config.serp_depth or 100
            )
            return result
        except Exception as e:
            logger.warning(f"检查关键词 {keyword.keyword} 失败: {e}")
            return {"position": None, "found_url": None}
    
    async def _fetch_serp_position(
        self,
        keyword: str,
        target_domain: str,
        device: str = "desktop",
        location: Optional[str] = None,
        language: str = "en",
        depth: int = 100
    ) -> Dict[str, Any]:
        """
        获取 SERP 排名
        
        使用真实的 SERP API（DataForSEO/SerpAPI）或模拟数据。
        优先使用真实 API，失败时回退到模拟数据。
        
        Args:
            keyword: 关键词
            target_domain: 目标域名
            device: 设备类型
            location: 地理位置代码
            language: 语言
            depth: 检查深度
            
        Returns:
            排名结果
        """
        # 检查是否使用真实 API
        serp_provider = os.getenv("SERP_PROVIDER", "mock")
        api_key = os.getenv("DATAFORSEO_API_KEY") or os.getenv("SERPAPI_API_KEY")
        
        if serp_provider != "mock" and api_key:
            try:
                return await self._fetch_from_real_api(
                    keyword, target_domain, device, location, language
                )
            except Exception as e:
                logger.warning(f"真实 API 调用失败，回退到模拟数据: {e}")
                return await self._fetch_mock_data(keyword, target_domain, depth)
        else:
            # 使用模拟数据
            return await self._fetch_mock_data(keyword, target_domain, depth)
    
    async def _fetch_from_real_api(
        self,
        keyword: str,
        target_domain: str,
        device: str,
        location: Optional[str],
        language: str
    ) -> Dict[str, Any]:
        """
        从真实 SERP API 获取排名数据
        
        支持 DataForSEO 和 SerpAPI。
        
        Args:
            keyword: 关键词
            target_domain: 目标域名
            device: 设备类型
            location: 地理位置代码
            language: 语言代码
            
        Returns:
            排名结果
        """
        serp_provider = os.getenv("SERP_PROVIDER", "dataforseo")
        api_key = os.getenv("DATAFORSEO_API_KEY") or os.getenv("SERPAPI_API_KEY")
        
        async with create_serp_client(provider=serp_provider, api_key=api_key) as client:
            location_code = location or "2840"  # 默认美国
            
            # 获取排名数据
            results = await client.get_keyword_rankings(
                keywords=[keyword],
                target_domain=target_domain,
                device=device,
                location_code=location_code,
                language_code=language
            )
            
            if results and len(results) > 0:
                result = results[0]
                return {
                    "position": result.position,
                    "found_url": result.found_url,
                    "serp_features": result.serp_features,
                    "page_title": result.page_title,
                    "page_description": result.page_description
                }
            
            return {
                "position": None,
                "found_url": None,
                "serp_features": []
            }
    
    async def _fetch_mock_data(
        self,
        keyword: str,
        target_domain: str,
        depth: int = 100
    ) -> Dict[str, Any]:
        """
        获取模拟排名数据（用于测试或演示）
        
        Args:
            keyword: 关键词
            target_domain: 目标域名
            depth: 检查深度
            
        Returns:
            模拟排名结果
        """
        import random
        
        # 模拟 API 调用延迟
        await asyncio.sleep(0.1)
        
        # 随机生成排名（70%概率上榜）
        if random.random() > 0.3:
            position = random.randint(1, depth)
            return {
                "position": position,
                "found_url": f"https://{target_domain}/page-{position}",
                "serp_features": random.sample(
                    ["featured_snippet", "people_also_ask", "local_pack"],
                    k=random.randint(0, 2)
                )
            }
        else:
            return {
                "position": None,
                "found_url": None,
                "serp_features": []
            }
    
    # =========================================================================
    # 趋势和结果
    # =========================================================================
    
    def get_latest_results(
        self,
        config_id: int,
        user_id: int,
        device: str = "desktop"
    ) -> Dict[str, Any]:
        """
        获取最新排名结果
        
        Args:
            config_id: 配置 ID
            user_id: 用户 ID
            device: 设备类型
            
        Returns:
            最新结果
        """
        repo = self._get_repository()
        config = repo.get_config_by_id(config_id)
        
        if not config or config.user_id != user_id:
            return {"success": False, "error": "配置不存在或无权限"}
        
        # 获取最新运行
        latest_run = repo.get_latest_run(config_id)
        if not latest_run:
            return {"success": False, "error": "暂无排名数据"}
        
        # 获取所有关键词的最新排名
        keywords = repo.get_keywords_by_config(config_id, is_active=True)
        positions = []
        
        for keyword in keywords:
            history = repo.get_latest_position(keyword.id, device)
            if history:
                positions.append({
                    "keyword_id": keyword.id,
                    "keyword": keyword.keyword,
                    "position": history.position,
                    "position_change": history.position_change,
                    "found_url": history.found_url,
                    "is_new": history.is_new,
                    "is_top3": history.is_top3,
                    "is_top10": history.is_top10,
                    "is_top20": history.is_top20,
                    "checked_at": history.checked_at.isoformat() if history.checked_at else None
                })
        
        # 获取汇总统计
        summary = repo.get_summary_stats(config_id)
        
        return {
            "success": True,
            "run_id": latest_run.id,
            "run_status": latest_run.status,
            "completed_at": latest_run.completed_at.isoformat() if latest_run.completed_at else None,
            "device": device,
            "positions": positions,
            "summary": summary
        }
    
    def get_trend_data(
        self,
        config_id: int,
        user_id: int,
        device: str = "desktop",
        since_days: int = 30
    ) -> Dict[str, Any]:
        """
        获取排名趋势数据
        
        Args:
            config_id: 配置 ID
            user_id: 用户 ID
            device: 设备类型
            since_days: 历史天数
            
        Returns:
            趋势数据
        """
        repo = self._get_repository()
        config = repo.get_config_by_id(config_id)
        
        if not config or config.user_id != user_id:
            return {"success": False, "error": "配置不存在或无权限"}
        
        trend = repo.get_config_trend(config_id, device, since_days)
        
        return {
            "success": True,
            "config_id": config_id,
            "domain": config.domain,
            "device": device,
            "since_days": since_days,
            "trend": trend
        }
    
    def get_position_matrix(
        self,
        config_id: int,
        user_id: int,
        device: str = "desktop",
        run_limit: int = 5
    ) -> Dict[str, Any]:
        """
        获取位置矩阵
        
        Args:
            config_id: 配置 ID
            user_id: 用户 ID
            device: 设备类型
            run_limit: 最多显示的运行次数
            
        Returns:
            位置矩阵
        """
        repo = self._get_repository()
        config = repo.get_config_by_id(config_id)
        
        if not config or config.user_id != user_id:
            return {"success": False, "error": "配置不存在或无权限"}
        
        matrix = repo.get_position_matrix(config_id, device, run_limit)
        
        return {
            "success": True,
            "config_id": config_id,
            "domain": config.domain,
            "device": device,
            "runs_count": run_limit,
            "matrix": matrix
        }
    
    def get_keyword_history(
        self,
        keyword_id: int,
        user_id: int,
        device: str = "desktop",
        since_days: int = 90
    ) -> Dict[str, Any]:
        """
        获取关键词排名历史
        
        Args:
            keyword_id: 关键词 ID
            user_id: 用户 ID
            device: 设备类型
            since_days: 历史天数
            
        Returns:
            历史数据
        """
        repo = self._get_repository()
        keyword = repo.get_keyword_by_id(keyword_id)
        
        if not keyword:
            return {"success": False, "error": "关键词不存在"}
        
        config = repo.get_config_by_id(keyword.config_id)
        if not config or config.user_id != user_id:
            return {"success": False, "error": "无权限"}
        
        history = repo.get_keyword_history(keyword.id, device, since_days)
        
        return {
            "success": True,
            "keyword_id": keyword_id,
            "keyword": keyword.keyword,
            "device": device,
            "history": [
                {
                    "position": h.position,
                    "position_change": h.position_change,
                    "found_url": h.found_url,
                    "is_top3": h.is_top3,
                    "is_top10": h.is_top10,
                    "is_top20": h.is_top20,
                    "checked_at": h.checked_at.isoformat() if h.checked_at else None
                }
                for h in history
            ]
        }
    
    # =========================================================================
    # 成本估算
    # =========================================================================
    
    def estimate_cost(
        self,
        config_id: int,
        user_id: int
    ) -> Dict[str, Any]:
        """
        预估排名检查成本
        
        Args:
            config_id: 配置 ID
            user_id: 用户 ID
            
        Returns:
            成本预估
        """
        repo = self._get_repository()
        config = repo.get_config_by_id(config_id)
        
        if not config or config.user_id != user_id:
            return {"success": False, "error": "配置不存在或无权限"}
        
        keyword_count = repo.count_config_keywords(config_id)
        
        # 计算设备数
        device_count = 2 if config.devices == "both" else 1
        
        # 调用配额服务估算
        cost = self._quota_service.estimate_rank_check_cost(
            keyword_count=keyword_count,
            devices=device_count,
            serp_depth=config.serp_depth or 100
        )
        
        return {
            "success": True,
            "config_id": config_id,
            "keyword_count": keyword_count,
            "devices": config.devices,
            "device_count": device_count,
            "serp_depth": config.serp_depth or 100,
            "estimated_cost": cost
        }
    
    # =========================================================================
    # 辅助方法
    # =========================================================================
    
    def _calculate_next_run(self, schedule_interval: str) -> datetime:
        """计算下次运行时间"""
        now = datetime.now()
        
        if schedule_interval == "daily":
            return now + timedelta(days=1)
        elif schedule_interval == "weekly":
            return now + timedelta(weeks=1)
        elif schedule_interval == "monthly":
            return now + timedelta(days=30)
        else:
            return now + timedelta(weeks=1)


# 修复导入
from backend.models.rank_tracking_models import RankHistory
