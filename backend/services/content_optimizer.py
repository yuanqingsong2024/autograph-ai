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

from autograph_content_sdk import ContentOptimizer as SDKContentOptimizer

from backend.services.sdk_bridge import ModelManagerAIAdapter
from backend.core.database_config import db_manager

import logging
from backend.models.db_models import Base, OptimizationHistoryModel

logger = logging.getLogger(__name__)

class ContentOptimizer:
    """内容优化服务（SDK 薄壳）"""

    def __init__(self):
        # SDK 的 ContentOptimizer 拥有全部分析器（SEO/可读性/情感/敏感词），
        # analyze_content 即综合分析入口，作为分析能力的唯一来源。
        # ai_adapter 仅 optimize 流程使用，此处注入以备复用。
        self._adapter = ModelManagerAIAdapter()
        self._sdk = SDKContentOptimizer(ai_adapter=self._adapter)
        self.db_manager = db_manager

    async def analyze_content(
        self,
        content: str,
        title: str = "",
        keywords: List[str] = None
    ) -> Dict:
        """
        综合分析内容（不调用 AI，纯本地计算）

        委托给 SDK，返回结构在此前基础上补两项（B-S3-①）：
        - ``suggestions``：**可读文案字符串列表**（页面直接展示，不再输出原始 JSON 串）
        - ``suggestions_detail``：结构化字段（type / priority / message / action）
        """
        result = await self._sdk.analyze_content(
            content=content,
            title=title or "",
            keywords=keywords or []
        )
        return self._normalize_analysis(result)

    @staticmethod
    def _suggestion_to_text(item) -> str:
        """把一条结构化建议渲染成一句可读文案（B-S3-①）"""
        if isinstance(item, str):
            return item.strip()
        if not isinstance(item, dict):
            return str(item).strip()
        message = str(item.get("message") or "").strip()
        action = str(item.get("action") or "").strip()
        if message and action and action not in message:
            return f"{message}（{action}）"
        return message or action

    def _normalize_analysis(self, result: Dict) -> Dict:
        """统一分析响应口径：建议文案化 + 评分口径说明（B-S3-① / B-S3-④）"""
        payload = dict(result or {})
        raw = payload.get("suggestions") or []
        detail = [
            item if isinstance(item, dict) else {"message": str(item)}
            for item in raw
        ]
        payload["suggestions_detail"] = detail
        payload["suggestions"] = [
            text for text in (self._suggestion_to_text(item) for item in detail) if text
        ]
        payload.setdefault("scoring", {})
        if not payload.get("score_note"):
            payload["score_note"] = (
                "综合分与 SEO 分口径不同：综合分衡量内容整体质量（SEO + 可读性 + 敏感词），"
                "SEO 分衡量搜索引擎优化度（标题 / 关键词 / 篇幅 / 结构 / 可读性）。"
            )
        return payload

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

    async def count_history(self, user_id: int) -> int:
        """历史记录总数（真实 COUNT(*)，不受分页 limit 截断 —— B-S1 第三处口径）"""
        with self.db_manager.get_session() as session:
            return int(
                session.query(OptimizationHistoryModel).filter(
                    OptimizationHistoryModel.user_id == user_id
                ).count()
            )

    async def history_stats(self, user_id: int) -> Dict:
        """历史记录统计：total / today / month（与配额计数器同源对账）"""
        now = datetime.now()
        day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        month_start = day_start.replace(day=1)

        with self.db_manager.get_session() as session:
            base = session.query(OptimizationHistoryModel).filter(
                OptimizationHistoryModel.user_id == user_id
            )
            total = int(base.count())
            today = int(base.filter(
                OptimizationHistoryModel.created_at >= day_start
            ).count())
            month = int(base.filter(
                OptimizationHistoryModel.created_at >= month_start
            ).count())

        return {"total": total, "today": today, "month": month}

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
