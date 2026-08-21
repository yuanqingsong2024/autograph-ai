#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
排名追踪 Repository

提供排名追踪相关的数据访问操作。
"""
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import desc, func, and_, or_

try:
    from backend.repositories.base import BaseRepository
    from backend.models.rank_tracking_models import (
        RankTrackingConfig,
        TrackedKeyword,
        RankHistory,
        RankTrackingRun,
    )
except ImportError:
    from repositories.base import BaseRepository
    from models.rank_tracking_models import (
        RankTrackingConfig,
        TrackedKeyword,
        RankHistory,
        RankTrackingRun,
    )


class RankTrackingRepository:
    """
    排名追踪数据访问层
    
    提供配置、关键词、历史记录等数据访问操作。
    """
    
    def __init__(self, db: Session):
        """
        初始化 Repository
        
        Args:
            db: SQLAlchemy 会话
        """
        self.db = db
    
    # =========================================================================
    # 配置相关操作
    # =========================================================================
    
    def get_config_by_id(self, config_id: int) -> Optional[RankTrackingConfig]:
        """根据 ID 获取配置"""
        return self.db.query(RankTrackingConfig).filter(
            RankTrackingConfig.id == config_id
        ).first()
    
    def get_configs_for_user(
        self, 
        user_id: int, 
        is_active: Optional[bool] = None,
        skip: int = 0, 
        limit: int = 100
    ) -> List[RankTrackingConfig]:
        """获取用户的所有配置"""
        query = self.db.query(RankTrackingConfig).filter(
            RankTrackingConfig.user_id == user_id
        )
        
        if is_active is not None:
            query = query.filter(RankTrackingConfig.is_active == is_active)
        
        return query.order_by(
            desc(RankTrackingConfig.created_at)
        ).offset(skip).limit(limit).all()
    
    def get_active_configs_for_user(self, user_id: int) -> List[RankTrackingConfig]:
        """获取用户的所有活跃配置"""
        return self.get_configs_for_user(user_id, is_active=True)
    
    def create_config(self, **kwargs) -> RankTrackingConfig:
        """创建新配置"""
        config = RankTrackingConfig(**kwargs)
        self.db.add(config)
        self.db.commit()
        self.db.refresh(config)
        return config
    
    def update_config(
        self, 
        config_id: int, 
        **kwargs
    ) -> Optional[RankTrackingConfig]:
        """更新配置"""
        config = self.get_config_by_id(config_id)
        if config:
            for key, value in kwargs.items():
                if hasattr(config, key):
                    setattr(config, key, value)
            self.db.commit()
            self.db.refresh(config)
        return config
    
    def delete_config(self, config_id: int) -> bool:
        """删除配置"""
        config = self.get_config_by_id(config_id)
        if config:
            self.db.delete(config)
            self.db.commit()
            return True
        return False
    
    def count_user_configs(self, user_id: int) -> int:
        """统计用户的配置数量"""
        return self.db.query(RankTrackingConfig).filter(
            RankTrackingConfig.user_id == user_id
        ).count()
    
    # =========================================================================
    # 关键词相关操作
    # =========================================================================
    
    def get_keyword_by_id(self, keyword_id: int) -> Optional[TrackedKeyword]:
        """根据 ID 获取关键词"""
        return self.db.query(TrackedKeyword).filter(
            TrackedKeyword.id == keyword_id
        ).first()
    
    def get_keywords_by_config(
        self, 
        config_id: int, 
        is_active: Optional[bool] = None,
        skip: int = 0,
        limit: int = 500
    ) -> List[TrackedKeyword]:
        """获取配置的所有关键词"""
        query = self.db.query(TrackedKeyword).filter(
            TrackedKeyword.config_id == config_id
        )
        
        if is_active is not None:
            query = query.filter(TrackedKeyword.is_active == is_active)
        
        return query.order_by(TrackedKeyword.created_at).offset(skip).limit(limit).all()
    
    def add_keywords(
        self, 
        config_id: int, 
        keywords: List[str],
        tags: Optional[List[str]] = None
    ) -> Tuple[int, List[int]]:
        """
        添加关键词到配置
        
        Args:
            config_id: 配置 ID
            keywords: 关键词列表
            tags: 标签列表（可选）
            
        Returns:
            (成功添加数量, 新增关键词 ID 列表)
        """
        added_ids = []
        added_count = 0
        
        import json
        tags_json = json.dumps(tags) if tags else None
        
        for keyword in keywords:
            # 检查是否已存在
            existing = self.db.query(TrackedKeyword).filter(
                and_(
                    TrackedKeyword.config_id == config_id,
                    TrackedKeyword.keyword == keyword
                )
            ).first()
            
            if not existing:
                tracked = TrackedKeyword(
                    config_id=config_id,
                    keyword=keyword,
                    tags=tags_json,
                    is_active=True
                )
                self.db.add(tracked)
                self.db.flush()
                added_ids.append(tracked.id)
                added_count += 1
            else:
                # 更新已有关键词状态
                existing.is_active = True
                added_count += 1
        
        self.db.commit()
        return added_count, added_ids
    
    def remove_keywords(
        self, 
        config_id: int, 
        keyword_ids: List[int]
    ) -> int:
        """
        移除关键词（标记为非活跃）
        
        Args:
            config_id: 配置 ID
            keyword_ids: 要移除的关键词 ID 列表
            
        Returns:
            移除数量
        """
        count = self.db.query(TrackedKeyword).filter(
            and_(
                TrackedKeyword.config_id == config_id,
                TrackedKeyword.id.in_(keyword_ids)
            )
        ).update({"is_active": False}, synchronize_session=False)
        
        self.db.commit()
        return count
    
    def delete_keywords(self, keyword_ids: List[int]) -> int:
        """删除关键词"""
        count = self.db.query(TrackedKeyword).filter(
            TrackedKeyword.id.in_(keyword_ids)
        ).delete(synchronize_session=False)
        self.db.commit()
        return count
    
    def count_config_keywords(self, config_id: int) -> int:
        """统计配置的关键词数量"""
        return self.db.query(TrackedKeyword).filter(
            and_(
                TrackedKeyword.config_id == config_id,
                TrackedKeyword.is_active == True
            )
        ).count()
    
    def update_keyword_metrics(
        self, 
        keyword_id: int, 
        position_desktop: Optional[int] = None,
        position_mobile: Optional[int] = None,
        found_url: Optional[str] = None
    ) -> Optional[TrackedKeyword]:
        """更新关键词的排名指标"""
        keyword = self.get_keyword_by_id(keyword_id)
        if keyword:
            keyword.last_checked_at = datetime.now()
            if position_desktop is not None:
                keyword.last_position_desktop = position_desktop
            if position_mobile is not None:
                keyword.last_position_mobile = position_mobile
            if found_url:
                keyword.last_found_url = found_url
            self.db.commit()
            self.db.refresh(keyword)
        return keyword
    
    # =========================================================================
    # 排名历史记录相关操作
    # =========================================================================
    
    def get_keyword_history(
        self,
        keyword_id: int,
        device: Optional[str] = None,
        since_days: Optional[int] = None,
        limit: int = 90
    ) -> List[RankHistory]:
        """获取关键词的排名历史"""
        query = self.db.query(RankHistory).filter(
            RankHistory.keyword_id == keyword_id
        )
        
        if device:
            query = query.filter(RankHistory.device == device)
        
        if since_days:
            since_date = datetime.now() - timedelta(days=since_days)
            query = query.filter(RankHistory.checked_at >= since_date)
        
        return query.order_by(RankHistory.checked_at.desc()).limit(limit).all()
    
    def get_latest_position(
        self, 
        keyword_id: int, 
        device: str = "desktop"
    ) -> Optional[RankHistory]:
        """获取关键词最新一次排名"""
        return self.db.query(RankHistory).filter(
            and_(
                RankHistory.keyword_id == keyword_id,
                RankHistory.device == device
            )
        ).order_by(RankHistory.checked_at.desc()).first()
    
    def get_previous_position(
        self, 
        keyword_id: int, 
        device: str = "desktop",
        before_date: Optional[datetime] = None
    ) -> Optional[RankHistory]:
        """获取关键词上一次的排名"""
        query = self.db.query(RankHistory).filter(
            and_(
                RankHistory.keyword_id == keyword_id,
                RankHistory.device == device
            )
        )
        
        if before_date:
            query = query.filter(RankHistory.checked_at < before_date)
        else:
            query = query.order_by(RankHistory.checked_at.desc()).offset(1)
        
        return query.first()
    
    def save_rank_result(
        self,
        run_id: int,
        keyword_id: int,
        config_id: int,
        device: str,
        position: Optional[int],
        found_url: Optional[str] = None
    ) -> RankHistory:
        """保存单条排名结果"""
        # 计算位置特征
        is_new = False
        is_top3 = False
        is_top10 = False
        is_top20 = False
        
        if position is not None:
            is_top20 = position <= 20
            is_top10 = position <= 10
            is_top3 = position <= 3
        
        # 计算变化
        previous = self.get_previous_position(keyword_id, device)
        position_change = 0
        if previous and previous.position is not None and position is not None:
            position_change = previous.position - position  # 正数表示上升
        
        history = RankHistory(
            run_id=run_id,
            keyword_id=keyword_id,
            config_id=config_id,
            device=device,
            position=position,
            found_url=found_url,
            is_new=is_new,
            is_top3=is_top3,
            is_top10=is_top10,
            is_top20=is_top20,
            position_change=position_change
        )
        
        self.db.add(history)
        return history
    
    def save_rank_results_batch(self, results: List[RankHistory]) -> int:
        """批量保存排名结果"""
        self.db.bulk_save_objects(results)
        self.db.commit()
        return len(results)
    
    # =========================================================================
    # 执行记录相关操作
    # =========================================================================
    
    def create_run(
        self,
        config_id: int,
        user_id: int,
        total_keywords: int = 0
    ) -> RankTrackingRun:
        """创建执行记录"""
        run = RankTrackingRun(
            config_id=config_id,
            user_id=user_id,
            status="running",
            total_keywords=total_keywords
        )
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run
    
    def complete_run(
        self,
        run_id: int,
        status: str = "completed",
        top3_count: int = 0,
        top4to10_count: int = 0,
        top11to20_count: int = 0,
        not_ranking_count: int = 0,
        error_message: Optional[str] = None
    ) -> Optional[RankTrackingRun]:
        """完成执行记录"""
        run = self.db.query(RankTrackingRun).filter(
            RankTrackingRun.id == run_id
        ).first()
        
        if run:
            run.status = status
            run.completed_at = datetime.now()
            run.top3_count = top3_count
            run.top4to10_count = top4to10_count
            run.top11to20_count = top11to20_count
            run.not_ranking_count = not_ranking_count
            if error_message:
                run.error_message = error_message
            self.db.commit()
            self.db.refresh(run)
        return run
    
    def get_latest_run(self, config_id: int) -> Optional[RankTrackingRun]:
        """获取配置的最新执行记录"""
        return self.db.query(RankTrackingRun).filter(
            RankTrackingRun.config_id == config_id
        ).order_by(RankTrackingRun.started_at.desc()).first()
    
    def get_runs_by_config(
        self,
        config_id: int,
        limit: int = 30
    ) -> List[RankTrackingRun]:
        """获取配置的执行历史"""
        return self.db.query(RankTrackingRun).filter(
            RankTrackingRun.config_id == config_id
        ).order_by(
            RankTrackingRun.started_at.desc()
        ).limit(limit).all()
    
    # =========================================================================
    # 趋势和统计相关操作
    # =========================================================================
    
    def get_config_trend(
        self,
        config_id: int,
        device: str = "desktop",
        since_days: int = 30
    ) -> List[Dict[str, Any]]:
        """获取配置的排名趋势"""
        since_date = datetime.now() - timedelta(days=since_days)
        
        # 按 run 分组统计
        results = self.db.query(
            RankTrackingRun.id,
            RankTrackingRun.started_at,
            func.count(RankHistory.id).label('total'),
            func.sum(
                func.cast(RankHistory.is_top3, Integer)
            ).label('top3'),
            func.sum(
                func.cast(
                    and_(RankHistory.position > 3, RankHistory.position <= 10),
                    Integer
                )
            ).label('top4to10'),
            func.sum(
                func.cast(
                    and_(RankHistory.position > 10, RankHistory.position <= 20),
                    Integer
                )
            ).label('top11to20'),
        ).join(
            RankHistory,
            RankHistory.run_id == RankTrackingRun.id
        ).filter(
            and_(
                RankTrackingRun.config_id == config_id,
                RankHistory.device == device,
                RankTrackingRun.started_at >= since_date,
                RankTrackingRun.status == "completed"
            )
        ).group_by(
            RankTrackingRun.id,
            RankTrackingRun.started_at
        ).order_by(
            RankTrackingRun.started_at
        ).all()
        
        return [
            {
                "run_id": r.id,
                "checked_at": r.started_at.isoformat() if r.started_at else None,
                "top3": int(r.top3 or 0),
                "top4to10": int(r.top4to10 or 0),
                "top11to20": int(r.top11to20 or 0),
                "total": int(r.total or 0),
                "not_ranking": max(0, int(r.total or 0) - int(r.top3 or 0) - int(r.top4to10 or 0) - int(r.top11to20 or 0))
            }
            for r in results
        ]
    
    def get_position_matrix(
        self,
        config_id: int,
        device: str = "desktop",
        run_limit: int = 5
    ) -> List[Dict[str, Any]]:
        """获取位置矩阵（每个关键词在各次运行中的排名）"""
        # 获取最近的几次运行
        runs = self.get_runs_by_config(config_id, limit=run_limit)
        run_ids = [r.id for r in runs]
        
        if not run_ids:
            return []
        
        # 获取所有关键词
        keywords = self.get_keywords_by_config(config_id, is_active=True)
        
        matrix = []
        for keyword in keywords:
            row = {
                "keyword_id": keyword.id,
                "keyword": keyword.keyword,
                "positions": []
            }
            
            for run in runs:
                history = self.db.query(RankHistory).filter(
                    and_(
                        RankHistory.run_id == run.id,
                        RankHistory.keyword_id == keyword.id,
                        RankHistory.device == device
                    )
                ).first()
                
                row["positions"].append({
                    "run_id": run.id,
                    "checked_at": run.started_at.isoformat() if run.started_at else None,
                    "position": history.position if history else None,
                    "found_url": history.found_url if history else None
                })
            
            matrix.append(row)
        
        return matrix
    
    def get_summary_stats(self, config_id: int) -> Dict[str, Any]:
        """获取配置的综合统计"""
        # 获取最新一次运行的统计
        latest_run = self.get_latest_run(config_id)
        
        if not latest_run:
            return {
                "total_keywords": 0,
                "top3": 0,
                "top4to10": 0,
                "top11to20": 0,
                "not_ranking": 0,
                "avg_position": None,
                "last_checked": None
            }
        
        # 计算平均排名
        avg_result = self.db.query(
            func.avg(RankHistory.position)
        ).filter(
            and_(
                RankHistory.run_id == latest_run.id,
                RankHistory.position.isnot(None)
            )
        ).scalar()
        
        return {
            "total_keywords": latest_run.total_keywords,
            "top3": latest_run.top3_count,
            "top4to10": latest_run.top4to10_count,
            "top11to20": latest_run.top11to20_count,
            "not_ranking": latest_run.not_ranking_count,
            "avg_position": round(float(avg_result), 1) if avg_result else None,
            "last_checked": latest_run.completed_at.isoformat() if latest_run.completed_at else None,
            "run_status": latest_run.status
        }


# 修复 Integer 导入问题
from sqlalchemy import Integer
