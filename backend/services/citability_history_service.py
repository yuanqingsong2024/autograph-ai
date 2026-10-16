"""
GEO Citability 评分历史服务

F5 Citability 复测对比 [AG-OPT-001]
提供评分历史记录、对比计算等功能。
"""
import json
import re
import hashlib
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple
from urllib.parse import urlparse

from sqlalchemy.orm import Session
from sqlalchemy import desc, and_

try:
    from backend.models.db_models import GeoCitabilityRun
except ImportError:
    from models.db_models import GeoCitabilityRun

logger = logging.getLogger(__name__)

# 每用户每 URL/label 最多保留的历史记录数
MAX_RUNS_PER_URL = 50

# 五维维度键名映射
DIMENSION_KEYS = [
    'answerBlock',
    'selfContainment',
    'Structure',
    'statistics',
    'authority'
]


def normalize_url(url: str) -> str:
    """
    标准化 URL：
    - 转小写 host
    - 移除 fragment
    - 移除 utm_* 参数
    - 移除尾随斜杠
    """
    if not url:
        return ""

    try:
        parsed = urlparse(url)
        # 转小写 host
        netloc = parsed.netloc.lower()
        # 移除 utm_* query 参数
        if parsed.query:
            params = []
            for param in parsed.query.split('&'):
                if param and not param.startswith('utm_'):
                    params.append(param)
            query = '&'.join(params)
        else:
            query = ''
        # 移除尾随斜杠 path
        path = parsed.path.rstrip('/') or '/'

        normalized = f"{parsed.scheme}://{netloc}{path}"
        if query:
            normalized += f"?{query}"
        return normalized
    except Exception:
        return url.lower()


def compute_content_hash(content: str) -> str:
    """
    计算内容哈希（用于正文模式去重）
    只对规范化后的内容计算
    """
    # 移除多余空白
    normalized = ' '.join(content.split())
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()


def get_scorer_version() -> str:
    """
    获取评分器版本
    尝试从 SDK 包版本读取，否则返回占位符
    """
    try:
        from autograph_content_sdk import __version__
        return __version__
    except Exception:
        return "1.0.0"  # 占位符



class CitabilityHistoryError(RuntimeError):
    """评分历史写入失败。"""

class CitabilityHistoryService:
    """Citability 评分历史服务"""

    def __init__(self, db: Session, user_id: int):
        self.db = db
        self.user_id = user_id

    def normalize_url(self, url: str) -> str:
        """标准化 URL"""
        return normalize_url(url)

    def compute_content_hash(self, content: str) -> str:
        """计算内容哈希"""
        return compute_content_hash(content)

    def record_run(
        self,
        input_type: str,
        url: Optional[str],
        label: Optional[str],
        score: float,
        grade: str,
        breakdown: Dict[str, Any],
        suggestions: List[Dict[str, Any]],
        word_count: int,
        content: Optional[str] = None,
        source: str = "citability_page"
    ) -> Optional[int]:
        """
        记录一次评分运行

        Returns:
            新记录的 ID

        Raises:
            CitabilityHistoryError: 写库失败（QA R5 BUG-029：不再静默返回 None）
        """
        try:
            url_normalized = normalize_url(url) if url else None
            content_hash = compute_content_hash(content) if content else None
            excerpt = content[:200] if content and len(content) > 200 else content

            # 提取五维分数
            breakdown_json = json.dumps(breakdown, ensure_ascii=False)
            answer_block_score = breakdown.get('answerBlock', {}).get('score')
            self_containment_score = breakdown.get('selfContainment', {}).get('score')
            structure_score = breakdown.get('structure', {}).get('score')
            statistics_score = breakdown.get('statistics', {}).get('score')
            authority_score = breakdown.get('authority', {}).get('score')

            run = GeoCitabilityRun(
                user_id=self.user_id,
                input_type=input_type,
                url=url,
                url_normalized=url_normalized,
                label=label,
                content_hash=content_hash,
                excerpt=excerpt,
                score=score,
                grade=grade,
                breakdown_json=breakdown_json,
                answer_block_score=answer_block_score,
                self_containment_score=self_containment_score,
                structure_score=structure_score,
                statistics_score=statistics_score,
                authority_score=authority_score,
                suggestions_json=json.dumps(suggestions, ensure_ascii=False),
                word_count=word_count,
                scorer_version=get_scorer_version(),
                source=source,
                analyzed_at=datetime.utcnow()
            )

            self.db.add(run)
            self.db.flush()  # 获取 ID

            # 清理超过上限的旧记录
            self._cleanup_old_runs(input_type, url_normalized, label)

            self.db.commit()
            return run.id

        except Exception as e:
            logger.error(f"记录评分历史失败: {e}")
            self.db.rollback()
            raise CitabilityHistoryError(f"记录评分历史失败: {e}") from e

    def _cleanup_old_runs(
        self,
        input_type: str,
        url_normalized: Optional[str],
        label: Optional[str]
    ):
        """清理超过上限的旧记录"""
        try:
            if input_type == 'url' and url_normalized:
                # 清理同一 URL 的旧记录
                old_runs = (
                    self.db.query(GeoCitabilityRun)
                    .filter(
                        GeoCitabilityRun.user_id == self.user_id,
                        GeoCitabilityRun.url_normalized == url_normalized
                    )
                    .order_by(desc(GeoCitabilityRun.analyzed_at))
                    .all()
                )
                if len(old_runs) > MAX_RUNS_PER_URL:
                    for run in old_runs[MAX_RUNS_PER_URL:]:
                        self.db.delete(run)
            elif input_type == 'text' and label:
                # 清理同一 label 的旧记录
                old_runs = (
                    self.db.query(GeoCitabilityRun)
                    .filter(
                        GeoCitabilityRun.user_id == self.user_id,
                        GeoCitabilityRun.label == label
                    )
                    .order_by(desc(GeoCitabilityRun.analyzed_at))
                    .all()
                )
                if len(old_runs) > MAX_RUNS_PER_URL:
                    for run in old_runs[MAX_RUNS_PER_URL:]:
                        self.db.delete(run)
        except Exception as e:
            logger.warning(f"清理旧记录失败: {e}")

    def get_previous_run(
        self,
        input_type: str,
        url_normalized: Optional[str] = None,
        label: Optional[str] = None,
        exclude_id: Optional[int] = None
    ) -> Optional[GeoCitabilityRun]:
        """获取最近一次评分记录（排除当前）"""
        try:
            query = (
                self.db.query(GeoCitabilityRun)
                .filter(GeoCitabilityRun.user_id == self.user_id)
            )

            if input_type == 'url' and url_normalized:
                query = query.filter(GeoCitabilityRun.url_normalized == url_normalized)
            elif input_type == 'text' and label:
                query = query.filter(GeoCitabilityRun.label == label)
            else:
                return None

            if exclude_id:
                query = query.filter(GeoCitabilityRun.id != exclude_id)

            return query.order_by(desc(GeoCitabilityRun.analyzed_at)).first()
        except Exception as e:
            logger.warning(f"获取上次记录失败: {e}")
            return None

    def list_runs(
        self,
        url: Optional[str] = None,
        label: Optional[str] = None,
        content_hash: Optional[str] = None,
        limit: int = 20
    ) -> Tuple[List[Dict[str, Any]], int]:
        """
        获取评分历史列表

        Returns:
            (items, total)
        """
        try:
            query = (
                self.db.query(GeoCitabilityRun)
                .filter(GeoCitabilityRun.user_id == self.user_id)
            )

            if url:
                url_norm = normalize_url(url)
                query = query.filter(GeoCitabilityRun.url_normalized == url_norm)
            elif label:
                query = query.filter(GeoCitabilityRun.label == label)
            elif content_hash:
                query = query.filter(GeoCitabilityRun.content_hash == content_hash)
            # QA-1016 BUG-006: 不带过滤条件时列出当前用户的全部记录（此前直接返回空）

            total = query.count()
            runs = (
                query
                .order_by(desc(GeoCitabilityRun.analyzed_at))
                .limit(limit)
                .all()
            )

            items = []
            for run in runs:
                breakdown = json.loads(run.breakdown_json) if run.breakdown_json else {}
                suggestions = json.loads(run.suggestions_json) if run.suggestions_json else []

                items.append({
                    "id": run.id,
                    "input_type": run.input_type,
                    "url": run.url,
                    "label": run.label,
                    "score": run.score,
                    "grade": run.grade,
                    "dimensions": {
                        "answerBlock": run.answer_block_score,
                        "selfContainment": run.self_containment_score,
                        "structure": run.structure_score,
                        "statistics": run.statistics_score,
                        "authority": run.authority_score
                    },
                    "suggestion_titles": [s.get('title', '') for s in suggestions if s.get('title')],
                    "word_count": run.word_count,
                    "analyzed_at": run.analyzed_at.isoformat() if run.analyzed_at else None
                })

            return items, total

        except Exception as e:
            logger.warning(f"获取历史列表失败: {e}")
            return [], 0

    def get_run(self, run_id: int) -> Optional[GeoCitabilityRun]:
        """获取单条记录"""
        try:
            return (
                self.db.query(GeoCitabilityRun)
                .filter(
                    GeoCitabilityRun.id == run_id,
                    GeoCitabilityRun.user_id == self.user_id
                )
                .first()
            )
        except Exception:
            return None

    def delete_run(self, run_id: int) -> bool:
        """删除记录"""
        try:
            run = self.get_run(run_id)
            if run:
                self.db.delete(run)
                self.db.commit()
                return True
            return False
        except Exception as e:
            logger.warning(f"删除记录失败: {e}")
            self.db.rollback()
            return False

    @staticmethod
    def compare(base_run: Dict[str, Any], target_run: Dict[str, Any]) -> Dict[str, Any]:
        """
        计算两次评分的对比结果

        Returns:
            对比结果字典
        """
        score_delta = round(target_run['score'] - base_run['score'], 1)

        dimension_delta = {}
        dimensions = ['answerBlock', 'selfContainment', 'structure', 'statistics', 'authority']
        for dim in dimensions:
            base_score = base_run.get('dimensions', {}).get(dim)
            target_score = target_run.get('dimensions', {}).get(dim)
            if base_score is not None and target_score is not None:
                dimension_delta[dim] = {
                    "base": base_score,
                    "target": target_score,
                    "delta": round(target_score - base_score, 1)
                }
            else:
                dimension_delta[dim] = {
                    "base": base_score,
                    "target": target_score,
                    "delta": None
                }

        # 计算建议变化
        base_titles = set(base_run.get('suggestion_titles', []))
        target_titles = set(target_run.get('suggestion_titles', []))

        resolved = list(base_titles - target_titles)
        new = list(target_titles - base_titles)
        remaining = list(target_titles & base_titles)

        # 检查版本是否一致
        comparable = base_run.get('scorer_version') == target_run.get('scorer_version')
        notes = []
        if not comparable:
            notes.append("评分规则版本不同，变化可能来自规则调整")

        return {
            "base": {
                "id": base_run['id'],
                "score": base_run['score'],
                "analyzed_at": base_run.get('analyzed_at')
            },
            "target": {
                "id": target_run['id'],
                "score": target_run['score'],
                "analyzed_at": target_run.get('analyzed_at')
            },
            "delta": {
                "score": score_delta,
                "dimensions": dimension_delta
            },
            "suggestions": {
                "resolved": resolved,
                "new": new,
                "remaining": remaining
            },
            "comparable": comparable,
            "notes": notes
        }

    def compute_compare(
        self,
        base_run_id: int,
        target_run_id: int
    ) -> Optional[Dict[str, Any]]:
        """
        计算两条记录的对比

        Raises:
            ValueError: 记录不存在或不属于当前用户
            ValueError: 两条记录不可比较
        """
        base_run = self.get_run(base_run_id)
        target_run = self.get_run(target_run_id)

        if not base_run or not target_run:
            raise ValueError("RUN_NOT_FOUND")

        # 验证可比较性
        if base_run.input_type != target_run.input_type:
            raise ValueError("RUN_NOT_COMPARABLE")
        if base_run.input_type == 'url':
            if base_run.url_normalized != target_run.url_normalized:
                raise ValueError("RUN_NOT_COMPARABLE")
        elif base_run.input_type == 'text':
            if base_run.label != target_run.label:
                raise ValueError("RUN_NOT_COMPARABLE")

        # 转换为字典
        base_dict = self._run_to_dict(base_run)
        target_dict = self._run_to_dict(target_run)

        return self.compare(base_dict, target_dict)

    def _run_to_dict(self, run: GeoCitabilityRun) -> Dict[str, Any]:
        """将 Run 记录转换为字典"""
        suggestions = json.loads(run.suggestions_json) if run.suggestions_json else []

        return {
            "id": run.id,
            "score": run.score,
            "grade": run.grade,
            "dimensions": {
                "answerBlock": run.answer_block_score,
                "selfContainment": run.self_containment_score,
                "structure": run.structure_score,
                "statistics": run.statistics_score,
                "authority": run.authority_score
            },
            "suggestion_titles": [s.get('title', '') for s in suggestions if s.get('title')],
            "word_count": run.word_count,
            "scorer_version": run.scorer_version,
            "analyzed_at": run.analyzed_at.isoformat() if run.analyzed_at else None
        }
