"""
AI使用统计和成本追踪服务
"""
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from sqlalchemy import Column, Integer, String, DateTime, Float, Text, func
from sqlalchemy.ext.declarative import declarative_base

from backend.core.database_config import db_manager

import logging
logger = logging.getLogger(__name__)

Base = declarative_base()


class UsageRecordModel(Base):
    """使用记录数据模型"""
    __tablename__ = 'ai_usage_records'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    provider = Column(String(50), nullable=False, index=True)
    model = Column(String(100), nullable=False)
    request_type = Column(String(50), nullable=False)  # generate, chat, optimize等
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    cost = Column(Float, default=0.0)  # 成本（人民币）
    duration_ms = Column(Integer, default=0)  # 请求耗时（毫秒）
    status = Column(String(20), default='success')  # success, error
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.now, index=True)


class QuotaModel(Base):
    """配额管理数据模型"""
    __tablename__ = 'ai_quotas'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, unique=True, index=True)
    daily_limit = Column(Integer, default=10000)  # 每日token限制
    monthly_limit = Column(Integer, default=300000)  # 每月token限制
    daily_cost_limit = Column(Float, default=10.0)  # 每日成本限制（元）
    monthly_cost_limit = Column(Float, default=300.0)  # 每月成本限制（元）
    alert_threshold = Column(Float, default=0.8)  # 预警阈值（80%）
    is_active = Column(Integer, default=1)  # 是否启用配额限制
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class UsageTracker:
    """使用统计追踪器"""
    
    def __init__(self):
        self.db_manager = db_manager
        self._ensure_tables_exist()
    
    def _ensure_tables_exist(self):
        """确保数据表存在"""
        try:
            Base.metadata.create_all(self.db_manager.engine)
        except Exception as e:
            logger.error(f"创建使用统计表失败: {str(e)}")
    
    async def record_usage(
        self,
        user_id: int,
        provider: str,
        model: str,
        request_type: str,
        prompt_tokens: int,
        completion_tokens: int,
        cost: float,
        duration_ms: int = 0,
        status: str = 'success',
        error_message: Optional[str] = None
    ) -> Dict:
        """
        记录使用情况
        
        Args:
            user_id: 用户ID
            provider: 提供商
            model: 模型名称
            request_type: 请求类型
            prompt_tokens: 输入token数
            completion_tokens: 输出token数
            cost: 成本
            duration_ms: 耗时
            status: 状态
            error_message: 错误信息
            
        Returns:
            记录信息
        """
        total_tokens = prompt_tokens + completion_tokens
        
        with self.db_manager.get_session() as session:
            record = UsageRecordModel(
                user_id=user_id,
                provider=provider,
                model=model,
                request_type=request_type,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                cost=cost,
                duration_ms=duration_ms,
                status=status,
                error_message=error_message
            )
            session.add(record)
            session.commit()
            
            return {
                'id': record.id,
                'total_tokens': total_tokens,
                'cost': cost,
                'created_at': record.created_at.isoformat()
            }
    
    async def get_user_stats(
        self,
        user_id: int,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict:
        """
        获取用户统计信息
        
        Args:
            user_id: 用户ID
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            统计信息
        """
        if not start_date:
            start_date = datetime.now() - timedelta(days=30)
        if not end_date:
            end_date = datetime.now()
        
        with self.db_manager.get_session() as session:
            # 总体统计
            total_stats = session.query(
                func.count(UsageRecordModel.id).label('total_requests'),
                func.sum(UsageRecordModel.total_tokens).label('total_tokens'),
                func.sum(UsageRecordModel.cost).label('total_cost'),
                func.avg(UsageRecordModel.duration_ms).label('avg_duration')
            ).filter(
                UsageRecordModel.user_id == user_id,
                UsageRecordModel.created_at >= start_date,
                UsageRecordModel.created_at <= end_date,
                UsageRecordModel.status == 'success'
            ).first()
            
            # 按提供商统计
            provider_stats = session.query(
                UsageRecordModel.provider,
                func.count(UsageRecordModel.id).label('requests'),
                func.sum(UsageRecordModel.total_tokens).label('tokens'),
                func.sum(UsageRecordModel.cost).label('cost')
            ).filter(
                UsageRecordModel.user_id == user_id,
                UsageRecordModel.created_at >= start_date,
                UsageRecordModel.created_at <= end_date,
                UsageRecordModel.status == 'success'
            ).group_by(UsageRecordModel.provider).all()
            
            # 按模型统计
            model_stats = session.query(
                UsageRecordModel.model,
                func.count(UsageRecordModel.id).label('requests'),
                func.sum(UsageRecordModel.total_tokens).label('tokens'),
                func.sum(UsageRecordModel.cost).label('cost')
            ).filter(
                UsageRecordModel.user_id == user_id,
                UsageRecordModel.created_at >= start_date,
                UsageRecordModel.created_at <= end_date,
                UsageRecordModel.status == 'success'
            ).group_by(UsageRecordModel.model).all()
            
            # 每日统计
            daily_stats = session.query(
                func.date(UsageRecordModel.created_at).label('date'),
                func.count(UsageRecordModel.id).label('requests'),
                func.sum(UsageRecordModel.total_tokens).label('tokens'),
                func.sum(UsageRecordModel.cost).label('cost')
            ).filter(
                UsageRecordModel.user_id == user_id,
                UsageRecordModel.created_at >= start_date,
                UsageRecordModel.created_at <= end_date,
                UsageRecordModel.status == 'success'
            ).group_by(func.date(UsageRecordModel.created_at)).all()
            
            return {
                'total': {
                    'requests': total_stats.total_requests or 0,
                    'tokens': int(total_stats.total_tokens or 0),
                    'cost': float(total_stats.total_cost or 0),
                    'avg_duration_ms': int(total_stats.avg_duration or 0)
                },
                'by_provider': [
                    {
                        'provider': stat.provider,
                        'requests': stat.requests,
                        'tokens': int(stat.tokens),
                        'cost': float(stat.cost)
                    }
                    for stat in provider_stats
                ],
                'by_model': [
                    {
                        'model': stat.model,
                        'requests': stat.requests,
                        'tokens': int(stat.tokens),
                        'cost': float(stat.cost)
                    }
                    for stat in model_stats
                ],
                'daily': [
                    {
                        'date': stat.date if isinstance(stat.date, str) else stat.date.isoformat(),
                        'requests': stat.requests,
                        'tokens': int(stat.tokens),
                        'cost': float(stat.cost)
                    }
                    for stat in daily_stats
                ],
                'period': {
                    'start': start_date.isoformat(),
                    'end': end_date.isoformat()
                }
            }
    
    async def check_quota(self, user_id: int) -> Dict:
        """
        检查用户配额
        
        Args:
            user_id: 用户ID
            
        Returns:
            配额检查结果
        """
        with self.db_manager.get_session() as session:
            # 获取配额设置
            quota = session.query(QuotaModel).filter(
                QuotaModel.user_id == user_id
            ).first()
            
            if not quota or not quota.is_active:
                return {
                    'quota_enabled': False,
                    'within_limit': True
                }
            
            # 今日使用量
            today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            today_usage = session.query(
                func.sum(UsageRecordModel.total_tokens).label('tokens'),
                func.sum(UsageRecordModel.cost).label('cost')
            ).filter(
                UsageRecordModel.user_id == user_id,
                UsageRecordModel.created_at >= today_start,
                UsageRecordModel.status == 'success'
            ).first()
            
            # 本月使用量
            month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            month_usage = session.query(
                func.sum(UsageRecordModel.total_tokens).label('tokens'),
                func.sum(UsageRecordModel.cost).label('cost')
            ).filter(
                UsageRecordModel.user_id == user_id,
                UsageRecordModel.created_at >= month_start,
                UsageRecordModel.status == 'success'
            ).first()
            
            today_tokens = int(today_usage.tokens or 0)
            today_cost = float(today_usage.cost or 0)
            month_tokens = int(month_usage.tokens or 0)
            month_cost = float(month_usage.cost or 0)
            
            # 检查是否超限
            daily_token_exceeded = today_tokens >= quota.daily_limit
            daily_cost_exceeded = today_cost >= quota.daily_cost_limit
            monthly_token_exceeded = month_tokens >= quota.monthly_limit
            monthly_cost_exceeded = month_cost >= quota.monthly_cost_limit
            
            # 检查是否接近限制
            daily_token_warning = today_tokens >= quota.daily_limit * quota.alert_threshold
            daily_cost_warning = today_cost >= quota.daily_cost_limit * quota.alert_threshold
            monthly_token_warning = month_tokens >= quota.monthly_limit * quota.alert_threshold
            monthly_cost_warning = month_cost >= quota.monthly_cost_limit * quota.alert_threshold
            
            return {
                'quota_enabled': True,
                'within_limit': not (daily_token_exceeded or daily_cost_exceeded or 
                                   monthly_token_exceeded or monthly_cost_exceeded),
                'daily': {
                    'tokens': {
                        'used': today_tokens,
                        'limit': quota.daily_limit,
                        'percentage': (today_tokens / quota.daily_limit * 100) if quota.daily_limit > 0 else 0,
                        'exceeded': daily_token_exceeded,
                        'warning': daily_token_warning
                    },
                    'cost': {
                        'used': today_cost,
                        'limit': quota.daily_cost_limit,
                        'percentage': (today_cost / quota.daily_cost_limit * 100) if quota.daily_cost_limit > 0 else 0,
                        'exceeded': daily_cost_exceeded,
                        'warning': daily_cost_warning
                    }
                },
                'monthly': {
                    'tokens': {
                        'used': month_tokens,
                        'limit': quota.monthly_limit,
                        'percentage': (month_tokens / quota.monthly_limit * 100) if quota.monthly_limit > 0 else 0,
                        'exceeded': monthly_token_exceeded,
                        'warning': monthly_token_warning
                    },
                    'cost': {
                        'used': month_cost,
                        'limit': quota.monthly_cost_limit,
                        'percentage': (month_cost / quota.monthly_cost_limit * 100) if quota.monthly_cost_limit > 0 else 0,
                        'exceeded': monthly_cost_exceeded,
                        'warning': monthly_cost_warning
                    }
                }
            }
    
    async def set_quota(
        self,
        user_id: int,
        daily_limit: Optional[int] = None,
        monthly_limit: Optional[int] = None,
        daily_cost_limit: Optional[float] = None,
        monthly_cost_limit: Optional[float] = None,
        alert_threshold: Optional[float] = None,
        is_active: Optional[bool] = None
    ) -> Dict:
        """
        设置用户配额
        
        Args:
            user_id: 用户ID
            daily_limit: 每日token限制
            monthly_limit: 每月token限制
            daily_cost_limit: 每日成本限制
            monthly_cost_limit: 每月成本限制
            alert_threshold: 预警阈值
            is_active: 是否启用
            
        Returns:
            配额设置
        """
        with self.db_manager.get_session() as session:
            quota = session.query(QuotaModel).filter(
                QuotaModel.user_id == user_id
            ).first()
            
            if not quota:
                quota = QuotaModel(user_id=user_id)
                session.add(quota)
            
            if daily_limit is not None:
                quota.daily_limit = daily_limit
            if monthly_limit is not None:
                quota.monthly_limit = monthly_limit
            if daily_cost_limit is not None:
                quota.daily_cost_limit = daily_cost_limit
            if monthly_cost_limit is not None:
                quota.monthly_cost_limit = monthly_cost_limit
            if alert_threshold is not None:
                quota.alert_threshold = alert_threshold
            if is_active is not None:
                quota.is_active = 1 if is_active else 0
            
            quota.updated_at = datetime.now()
            session.commit()
            
            return {
                'user_id': quota.user_id,
                'daily_limit': quota.daily_limit,
                'monthly_limit': quota.monthly_limit,
                'daily_cost_limit': quota.daily_cost_limit,
                'monthly_cost_limit': quota.monthly_cost_limit,
                'alert_threshold': quota.alert_threshold,
                'is_active': bool(quota.is_active)
            }


# 全局实例
_usage_tracker: Optional[UsageTracker] = None


def get_usage_tracker() -> UsageTracker:
    """获取全局使用统计追踪器实例"""
    global _usage_tracker
    
    if _usage_tracker is None:
        _usage_tracker = UsageTracker()
    
    return _usage_tracker
