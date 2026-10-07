"""
GEO Brief 服务

提供 GEO Brief 的 CRUD 和 Markdown 渲染功能。
F2 GEO Brief 持久化与编辑 [AG-OPT-003]
"""
import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from backend.models.db_models import GeoBrief
from backend.models.schemas import BaseResponse

try:
    from backend.services.question_clusters import CLUSTERS, classify_question
except ImportError:
    from question_clusters import CLUSTERS, classify_question

logger = logging.getLogger(__name__)


# 允许的目标平台
ALLOWED_PLATFORMS = {"wechat", "weibo", "xiaohongshu", "toutiao"}


class GeoBriefService:
    """GEO Brief 服务"""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        user_id: int,
        title: str,
        seed_keyword: str,
        questions: List[Dict[str, Any]],
        target_platform: Optional[str] = None,
        guidelines: Optional[List[str]] = None,
        notes: Optional[str] = None,
        question_source_meta: Optional[Dict[str, Any]] = None,
    ) -> GeoBrief:
        """
        创建 Brief。

        Args:
            user_id: 用户 ID
            title: Brief 标题
            seed_keyword: 种子关键词
            questions: 问题列表
            target_platform: 目标平台
            guidelines: 内容指南
            notes: 备注
            question_source_meta: 问题来源元数据

        Returns:
            创建的 GeoBrief 对象
        """
        if target_platform and target_platform not in ALLOWED_PLATFORMS:
            raise ValueError(f"不支持的目标平台: {target_platform}")

        brief = GeoBrief(
            user_id=user_id,
            title=title,
            seed_keyword=seed_keyword,
            target_platform=target_platform,
            questions_json=json.dumps(questions, ensure_ascii=False),
            guidelines_json=json.dumps(guidelines or [], ensure_ascii=False),
            notes=notes,
            question_source_meta_json=json.dumps(question_source_meta, ensure_ascii=False) if question_source_meta else None,
        )
        self.db.add(brief)
        self.db.commit()
        self.db.refresh(brief)
        return brief

    def list(
        self,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        q: Optional[str] = None,
        status: Optional[str] = None,
    ) -> tuple[List[GeoBrief], int]:
        """
        列出用户的 Brief。

        Args:
            user_id: 用户 ID
            page: 页码（从 1 开始）
            page_size: 每页数量
            q: 搜索关键词
            status: 状态过滤

        Returns:
            (列表, 总数)
        """
        query = self.db.query(GeoBrief).filter(GeoBrief.user_id == user_id)

        if q:
            query = query.filter(GeoBrief.title.contains(q) | GeoBrief.seed_keyword.contains(q))
        if status:
            query = query.filter(GeoBrief.status == status)

        total = query.count()
        briefs = (
            query
            .order_by(GeoBrief.updated_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return briefs, total

    def get(self, brief_id: int, user_id: int) -> Optional[GeoBrief]:
        """
        获取单个 Brief。

        Args:
            brief_id: Brief ID
            user_id: 用户 ID（用于权限校验）

        Returns:
            GeoBrief 或 None
        """
        return self.db.query(GeoBrief).filter(
            GeoBrief.id == brief_id,
            GeoBrief.user_id == user_id
        ).first()

    def update(
        self,
        brief_id: int,
        user_id: int,
        if_updated_at: Optional[str] = None,
        **kwargs
    ) -> Optional[GeoBrief]:
        """
        更新 Brief。

        Args:
            brief_id: Brief ID
            user_id: 用户 ID
            if_updated_at: 乐观锁时间戳
            **kwargs: 要更新的字段

        Returns:
            更新后的 GeoBrief 或 None
        """
        brief = self.get(brief_id, user_id)
        if not brief:
            return None

        # 乐观锁检查
        if if_updated_at:
            try:
                if_updated_at_dt = datetime.fromisoformat(if_updated_at)
                if brief.updated_at and brief.updated_at > if_updated_at_dt:
                    raise ValueError("BRIEF_CONFLICT")
            except ValueError as e:
                if str(e) == "BRIEF_CONFLICT":
                    raise
                # 解析失败，忽略乐观锁检查

        # 校验目标平台
        if "target_platform" in kwargs and kwargs["target_platform"] and kwargs["target_platform"] not in ALLOWED_PLATFORMS:
            raise ValueError(f"不支持的目标平台: {kwargs['target_platform']}")

        # 更新字段
        allowed_fields = {
            "title", "seed_keyword", "target_platform", "status",
            "questions", "guidelines", "notes"
        }
        for key, value in kwargs.items():
            if key in allowed_fields and value is not None:
                if key == "questions":
                    setattr(brief, "questions_json", json.dumps(value, ensure_ascii=False))
                elif key == "guidelines":
                    setattr(brief, "guidelines_json", json.dumps(value, ensure_ascii=False))
                elif key == "target_platform" and value == "":
                    # 空字符串设为 None
                    setattr(brief, key, None)
                else:
                    setattr(brief, key, value)

        self.db.commit()
        self.db.refresh(brief)
        return brief

    def delete(self, brief_id: int, user_id: int) -> bool:
        """
        删除 Brief。

        Args:
            brief_id: Brief ID
            user_id: 用户 ID

        Returns:
            是否成功删除
        """
        brief = self.get(brief_id, user_id)
        if not brief:
            return False
        self.db.delete(brief)
        self.db.commit()
        return True

    def render_markdown(self, brief: GeoBrief) -> str:
        """
        渲染 Brief 为 Markdown 格式。

        Args:
            brief: Brief 对象

        Returns:
            Markdown 字符串
        """
        questions = json.loads(brief.questions_json) if brief.questions_json else []
        guidelines = json.loads(brief.guidelines_json) if brief.guidelines_json else []

        lines = [
            f"# {brief.title}",
            "",
            "## 目标关键词",
            brief.seed_keyword,
            "",
            "## 用户问题",
        ]

        if questions:
            # F10: 按簇分组（检查是否有任何问题有 cluster 字段）
            has_cluster = any("cluster" in q for q in questions)

            if has_cluster:
                # 按簇分节输出
                from collections import defaultdict
                clusters: Dict[str, List[Dict]] = defaultdict(list)

                for q in questions:
                    cluster = q.get("cluster", "other")
                    clusters[cluster].append(q)

                # 按簇顺序输出
                for cluster_id in ["howto", "definition", "comparison", "reason", "cost", "level", "other"]:
                    qs = sorted(clusters.get(cluster_id, []), key=lambda x: x.get("order", 0))
                    if not qs:
                        continue

                    cluster_label = CLUSTERS.get(cluster_id, {}).get("label", "其他")
                    lines.append(f"\n### {cluster_label}")
                    for q in qs:
                        source = q.get("source", "")
                        source_note = ""
                        if source == "ai_inferred":
                            source_note = " *(AI 推测·未验证)*"
                        lines.append(f"- {q.get('text', '')}{source_note}")
                        if q.get("notes"):
                            lines.append(f"  要点：{q['notes']}")
            else:
                # 保持原有输出（向后兼容）
                for i, q in enumerate(sorted(questions, key=lambda x: x.get("order", 0))):
                    lines.append(f"{i + 1}. {q.get('text', '')}")
                    if q.get("notes"):
                        lines.append(f"   要点：{q['notes']}")
        else:
            lines.append("(暂无问题)")

        lines.append("")
        lines.append("## 内容建议")

        if guidelines:
            for g in guidelines:
                lines.append(f"- {g}")
        else:
            lines.append("- 开头使用 Answer Block 格式回答核心问题")
            lines.append("- 包含数据和统计信息（注明来源）")
            lines.append("- 添加 FAQ Section 覆盖相关问题")

        if brief.notes:
            lines.append("")
            lines.append("## 备注")
            lines.append(brief.notes)

        return "\n".join(lines)

    def build_generation_seed(self, brief: GeoBrief) -> Dict[str, Any]:
        """
        构建创作中心生成所需的 Seed。

        Args:
            brief: Brief 对象

        Returns:
            Generation Seed 字典
        """
        questions = json.loads(brief.questions_json) if brief.questions_json else []

        # 去掉标题中的 " · GEO Brief" 后缀
        suggested_title = brief.title
        if suggested_title.endswith("· GEO Brief"):
            suggested_title = suggested_title.replace("· GEO Brief", "").strip()

        # 摘要取第一个问题
        summary = ""
        if questions:
            sorted_qs = sorted(questions, key=lambda x: x.get("order", 0))
            if sorted_qs:
                summary = sorted_qs[0].get("text", "")

        # 渲染 Markdown 作为 additional requirements
        markdown = self.render_markdown(brief)
        # 限制 4000 字符
        if len(markdown) > 4000:
            markdown = markdown[:4000] + "\n\n...(内容已截断)"

        return {
            "suggestedTitle": suggested_title,
            "summary": summary,
            "keywords": [brief.seed_keyword],
            "geoSuggestions": [q.get("text", "") for q in questions if q.get("text")],
            "additionalRequirements": markdown,
            "briefId": brief.id,
            "sourceTopic": {
                "type": "geo_brief",
                "id": brief.id,
                "title": brief.title,
            }
        }
