"""
内容优化服务 - 整合 SEO、可读性、情感和敏感词分析

薄壳：分析逻辑（SEO/可读性/情感/敏感词）整体委托给 autograph_content_sdk
（本仓库独立内容处理 SDK），SDK 成为这些分析器的唯一来源。

后端保留的职责：
  - 持久化：OptimizationHistoryModel 与 get_history / get_history_detail
  - 编排：optimize_content（前后分析 + AI 生成 + 写历史），需要写入
    before_seo_score / before_readability_score 等子分列以及返回 history_id，
    这些是 SDK 通用 record 不携带的后端特有信息，故编排留在后端，复用 SDK 的
    analyze_content 与 AIAdapter 两个原语。
"""
from typing import Dict, List, Optional
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Float, Text
from sqlalchemy.ext.declarative import declarative_base

from autograph_content_sdk import ContentOptimizer as SDKContentOptimizer

from services.sdk_bridge import ModelManagerAIAdapter
from core.database_config import db_manager

import logging
logger = logging.getLogger(__name__)

Base = declarative_base()


class OptimizationHistoryModel(Base):
    """优化历史数据模型"""
    __tablename__ = 'optimization_history'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    content_id = Column(Integer, nullable=True)
    original_content = Column(Text, nullable=False)
    optimized_content = Column(Text, nullable=False)
    optimization_type = Column(String(50), nullable=False)
    before_score = Column(Integer, default=0)
    before_seo_score = Column(Integer, default=0)
    before_readability_score = Column(Integer, default=0)
    after_score = Column(Integer, default=0)
    after_seo_score = Column(Integer, default=0)
    after_readability_score = Column(Integer, default=0)
    improvement_score = Column(Integer, default=0)
    model_used = Column(String(100), nullable=True)
    tokens_used = Column(Integer, default=0)
    cost = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.now)


class ContentOptimizer:
    """内容优化服务（SDK 薄壳）"""

    def __init__(self):
        # SDK 的 ContentOptimizer 拥有全部分析器（SEO/可读性/情感/敏感词），
        # analyze_content 即综合分析入口，作为分析能力的唯一来源。
        # ai_adapter 仅 optimize 流程使用，此处注入以备复用。
        self._adapter = ModelManagerAIAdapter()
        self._sdk = SDKContentOptimizer(ai_adapter=self._adapter)
        self.db_manager = db_manager
        self._ensure_table_exists()

    def _ensure_table_exists(self):
        """确保数据表存在"""
        try:
            Base.metadata.create_all(self.db_manager.engine)
        except Exception as e:
            logger.error(f"创建优化历史表失败: {str(e)}")

    async def analyze_content(
        self,
        content: str,
        title: str = "",
        keywords: List[str] = None
    ) -> Dict:
        """
        综合分析内容（不调用 AI，纯本地计算）

        委托给 SDK，返回结构与此前完全一致：
        overall_score / overall_grade / seo / readability / sentiment /
        sensitive / suggestions / summary
        """
        return await self._sdk.analyze_content(
            content=content,
            title=title or "",
            keywords=keywords or []
        )

    async def optimize_content(
        self,
        content: str,
        optimization_type: str = 'comprehensive',
        user_id: int = 1,
        save_history: bool = True
    ) -> Dict:
        """
        使用 AI 优化内容

        Args:
            content: 原始内容
            optimization_type: 优化类型（seo, readability, comprehensive）
            user_id: 用户ID
            save_history: 是否保存历史记录

        Returns:
            优化后的内容和说明
        """
        # 优化前分析
        before_analysis = await self.analyze_content(content)

        # 构建优化提示词
        if optimization_type == 'seo':
            prompt = f"请优化以下内容的SEO效果，保持原意但提高搜索引擎友好度：\n\n{content}"
        elif optimization_type == 'readability':
            prompt = f"请优化以下内容的可读性，使其更易理解：\n\n{content}"
        else:
            prompt = f"请全面优化以下内容，提高SEO效果和可读性：\n\n{content}"

        try:
            result = await self._adapter.generate_text(
                prompt=prompt,
                max_tokens=2000,
                temperature=0.7
            )

            optimized_content = result['content']

            # 优化后分析
            after_analysis = await self.analyze_content(optimized_content)

            # 计算改进分数
            improvement = after_analysis['overall_score'] - before_analysis['overall_score']

            # 保存历史记录
            if save_history:
                history_id = await self._save_history(
                    user_id=user_id,
                    original_content=content,
                    optimized_content=optimized_content,
                    optimization_type=optimization_type,
                    before_analysis=before_analysis,
                    after_analysis=after_analysis,
                    improvement=improvement,
                    model_used=result.get('model', 'unknown'),
                    tokens_used=result['tokens_used'],
                    cost=result.get('cost', 0.0)
                )
            else:
                history_id = None

            return {
                'success': True,
                'optimized_content': optimized_content,
                'original_content': content,
                'optimization_type': optimization_type,
                'tokens_used': result['tokens_used'],
                'model_used': result.get('model', 'unknown'),
                'cost': result.get('cost', 0.0),
                'before_score': before_analysis['overall_score'],
                'after_score': after_analysis['overall_score'],
                'improvement': improvement,
                'history_id': history_id
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'original_content': content
            }

    async def _save_history(
        self,
        user_id: int,
        original_content: str,
        optimized_content: str,
        optimization_type: str,
        before_analysis: Dict,
        after_analysis: Dict,
        improvement: int,
        model_used: str,
        tokens_used: int,
        cost: float
    ) -> int:
        """保存优化历史"""
        with self.db_manager.get_session() as session:
            history = OptimizationHistoryModel(
                user_id=user_id,
                original_content=original_content,
                optimized_content=optimized_content,
                optimization_type=optimization_type,
                before_score=before_analysis['overall_score'],
                before_seo_score=before_analysis['seo']['score'],
                before_readability_score=before_analysis['readability']['score'],
                after_score=after_analysis['overall_score'],
                after_seo_score=after_analysis['seo']['score'],
                after_readability_score=after_analysis['readability']['score'],
                improvement_score=improvement,
                model_used=model_used,
                tokens_used=tokens_used,
                cost=cost
            )
            session.add(history)
            session.commit()
            return history.id

    async def get_history(
        self,
        user_id: int,
        limit: int = 20,
        offset: int = 0
    ) -> List[Dict]:
        """获取优化历史记录"""
        with self.db_manager.get_session() as session:
            histories = session.query(OptimizationHistoryModel).filter(
                OptimizationHistoryModel.user_id == user_id
            ).order_by(
                OptimizationHistoryModel.created_at.desc()
            ).limit(limit).offset(offset).all()

            return [
                {
                    'id': h.id,
                    'optimization_type': h.optimization_type,
                    'before_score': h.before_score,
                    'after_score': h.after_score,
                    'improvement': h.improvement_score,
                    'model_used': h.model_used,
                    'tokens_used': h.tokens_used,
                    'cost': h.cost,
                    'created_at': h.created_at.isoformat()
                }
                for h in histories
            ]

    async def get_history_detail(
        self,
        user_id: int,
        history_id: int
    ) -> Optional[Dict]:
        """获取优化历史详情"""
        with self.db_manager.get_session() as session:
            history = session.query(OptimizationHistoryModel).filter(
                OptimizationHistoryModel.id == history_id,
                OptimizationHistoryModel.user_id == user_id
            ).first()

            if not history:
                return None

            return {
                'id': history.id,
                'original_content': history.original_content,
                'optimized_content': history.optimized_content,
                'optimization_type': history.optimization_type,
                'before_score': history.before_score,
                'before_seo_score': history.before_seo_score,
                'before_readability_score': history.before_readability_score,
                'after_score': history.after_score,
                'after_seo_score': history.after_seo_score,
                'after_readability_score': history.after_readability_score,
                'improvement': history.improvement_score,
                'model_used': history.model_used,
                'tokens_used': history.tokens_used,
                'cost': history.cost,
                'created_at': history.created_at.isoformat()
            }
    async def delete_history(
        self,
        user_id: int,
        history_id: int
    ) -> bool:
        """删除指定历史记录（仅允许删除当前用户自己的记录）"""
        with self.db_manager.get_session() as session:
            history = session.query(OptimizationHistoryModel).filter(
                OptimizationHistoryModel.id == history_id,
                OptimizationHistoryModel.user_id == user_id
            ).first()

            if not history:
                return False

            session.delete(history)
            session.commit()
            return True


# 全局实例
_content_optimizer: Optional[ContentOptimizer] = None


def get_content_optimizer() -> ContentOptimizer:
    """获取全局内容优化器实例"""
    global _content_optimizer

    if _content_optimizer is None:
        _content_optimizer = ContentOptimizer()

    return _content_optimizer
