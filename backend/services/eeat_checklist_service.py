"""
E-E-A-T 清单服务

提供 E-E-A-T 分析和清单 CRUD 功能。
F1 E-E-A-T 真清单与 Dashboard 去假 [AG-OPT-004]
"""
import hashlib
import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

try:
    from autograph_content_sdk.analyzers.eeat_analyzer import EEATAnalyzer, get_eeat_analyzer
except ImportError:
    import sys
    from pathlib import Path
    project_root = Path(__file__).parent.parent.parent
    sdk_path = project_root / "autograph-content-sdk"
    if str(sdk_path) not in sys.path:
        sys.path.insert(0, str(sdk_path))
    from autograph_content_sdk.analyzers.eeat_analyzer import EEATAnalyzer, get_eeat_analyzer

from backend.models.db_models import GEOEEATChecklist
from backend.core.database import SessionLocal

logger = logging.getLogger(__name__)

# E-E-A-T 子项中文标签和提示
EEAT_ITEM_LABELS: Dict[str, Dict[str, str]] = {
    # Experience（经验性）
    "experience.first_person": {
        "label": "第一人称经验",
        "hint": "内容中是否包含「我/我们」等第一人称的实践经验描述"
    },
    "experience.scene_details": {
        "label": "场景细节",
        "hint": "是否包含具体的时间、地点、人物等场景细节"
    },
    "experience.result_data": {
        "label": "结果数据",
        "hint": "是否包含具体的数值、百分比或效果数据"
    },
    "experience.process_details": {
        "label": "过程细节",
        "hint": "是否包含详细的操作步骤、方法或注意事项"
    },
    # Expertise（专业性）
    "expertise.technical_terms": {
        "label": "专业术语",
        "hint": "是否适当使用领域相关的专业术语"
    },
    "expertise.definitions": {
        "label": "概念定义",
        "hint": "是否对专业概念进行了定义和解释"
    },
    "expertise.logical_reasoning": {
        "label": "逻辑推理",
        "hint": "是否使用了因果、转折、递进等逻辑连接词"
    },
    "expertise.academic_references": {
        "label": "学术引用",
        "hint": "是否引用了学术论文或研究报告"
    },
    # Authoritativeness（权威性）
    "authoritativeness.organization": {
        "label": "机构背书",
        "hint": "是否提及权威机构（政府、研究院、权威媒体等）"
    },
    "authoritativeness.expert_quotes": {
        "label": "专家引用",
        "hint": "是否引用了领域专家的观点或名言"
    },
    "authoritativeness.historical": {
        "label": "历史积累",
        "hint": "是否有更新日期标注或历史版本说明"
    },
    "authoritativeness.external_citations": {
        "label": "外部引用",
        "hint": "是否标注了数据来源和参考资料"
    },
    # Trustworthiness（可信度）
    "trustworthiness.source_transparency": {
        "label": "来源透明",
        "hint": "是否明确标注了所有数据的来源"
    },
    "trustworthiness.update_time": {
        "label": "时间标注",
        "hint": "是否标注了发布日期和更新时间"
    },
    "trustworthiness.disclosures": {
        "label": "利益声明",
        "hint": "是否存在利益相关声明或免责声明"
    },
    "trustworthiness.fact_checks": {
        "label": "事实核查",
        "hint": "是否包含数据验证或事实核查说明"
    },
    # Manual items（人工确认项）
    "manual.author_page": {
        "label": "作者介绍页",
        "hint": "作者的详细介绍页是否可访问"
    },
    "manual.about_contact": {
        "label": "关于/联系页面",
        "hint": "站点是否有「关于我们」或「联系方式」页面"
    },
    "manual.peer_review": {
        "label": "同行审校",
        "hint": "内容发布前是否经过第二人审校"
    },
    "manual.sources_open": {
        "label": "引用可访问",
        "hint": "文中引用的链接是否均可正常打开"
    },
}

# 四维维度列表
DIMENSIONS = ["experience", "expertise", "authoritativeness", "trustworthiness"]


def compute_content_hash(content: str) -> str:
    """计算正文 SHA256 哈希（已迁移到 backend/utils/content_hash.py）"""
    from backend.utils.content_hash import compute_content_hash as unified_hash
    return unified_hash(content)


def get_db():
    """获取数据库会话"""
    db = SessionLocal()
    try:
        return db
    finally:
        pass  # 调用方负责关闭


class EEATChecklistService:
    """E-E-A-T 清单服务"""

    def __init__(self, db: Session):
        self.db = db
        self.analyzer = get_eeat_analyzer()

    def analyze(
        self,
        content: str,
        title: Optional[str] = None,
        url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        分析内容的 E-E-A-T

        Args:
            content: 正文内容（必填）
            title: 可选标题
            url: 可选 URL
            metadata: 可选元数据

        Returns:
            分析结果，包含 items 列表
        """
        # 构建 metadata
        full_metadata = metadata or {}
        if url:
            full_metadata["url"] = url

        # 调用 SDK 分析
        result = self.analyzer.analyze(content, full_metadata)

        # 构建 items 列表
        items = self.build_items(result)

        # 返回完整结构
        return {
            "engine": "rule_based",
            "engine_version": "sdk.eeat_analyzer",
            "overall_score": result.get("overall_score", 0),
            "grade": result.get("grade", "F"),
            "summary": result.get("summary", ""),
            "dimensions": {
                dim: {
                    "score": result.get(dim, {}).get("score", 0),
                    "level": result.get(dim, {}).get("level", "unknown"),
                    "evidence": result.get(dim, {}).get("evidence", [])[:5],  # 最多5条证据
                    "suggestions": result.get(dim, {}).get("suggestions", []),
                }
                for dim in DIMENSIONS
            },
            "items": items,
            "threshold": EEATAnalyzer.MIN_SCORE_THRESHOLD,
            "disclaimer": "规则检测结果，不代表 Google 实际评估",
        }

    def build_items(self, result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        从分析结果构建清单项列表

        生成 16 条自动检测项 + 4 条人工确认项
        """
        items = []

        # 遍历四维 × breakdown 键生成自动项
        for dim in DIMENSIONS:
            dim_result = result.get(dim, {})
            breakdown = dim_result.get("breakdown", {})

            for key, info in breakdown.items():
                sub_score = info.get("score", 0) if isinstance(info, dict) else 0
                item_key = f"{dim}.{key}"

                # 判断自动状态
                if sub_score >= EEATAnalyzer.MIN_SCORE_THRESHOLD:
                    auto_status = "pass"
                elif sub_score > 0:
                    auto_status = "fail"
                else:
                    auto_status = "unknown"

                # 获取标签和提示
                label_info = EEAT_ITEM_LABELS.get(item_key, {})
                label = label_info.get("label", key)
                hint = label_info.get("hint", "")

                items.append({
                    "key": item_key,
                    "dimension": dim,
                    "label": label,
                    "kind": "auto",
                    "sub_score": sub_score,
                    "auto_status": auto_status,
                    "hint": hint,
                })

        # 添加4条人工确认项
        for item_key in ["manual.author_page", "manual.about_contact", "manual.peer_review", "manual.sources_open"]:
            label_info = EEAT_ITEM_LABELS.get(item_key, {})
            label = label_info.get("label", item_key.split(".")[1])
            hint = label_info.get("hint", "")
            dimension = "authoritativeness" if item_key != "manual.peer_review" else "trustworthiness"

            items.append({
                "key": item_key,
                "dimension": dimension,
                "label": label,
                "kind": "manual",
                "sub_score": None,
                "auto_status": "unknown",
                "hint": hint,
            })

        return items

    def merge_states(
        self,
        old_states: Dict[str, Any],
        new_items: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        合并旧状态与新检测结果

        保留人工 done/na 状态，自动项状态重新计算
        """
        merged = {}

        for item in new_items:
            key = item["key"]
            kind = item["kind"]

            if kind == "manual" and key in old_states:
                # 人工项：保留旧状态
                merged[key] = old_states[key]
            elif key in old_states:
                # 已存在的 key：保留人工状态
                old_state = old_states[key]
                if old_state.get("state") in ("done", "na"):
                    merged[key] = old_state
                # 否则丢弃，重新计算

        return merged

    # -------------------------------------------------------------------------
    # CRUD 操作
    # -------------------------------------------------------------------------

    def create(
        self,
        user_id: int,
        content: str,
        title: Optional[str] = None,
        url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        source: str = "manual",
        content_id: Optional[int] = None,
    ) -> GEOEEATChecklist:
        """创建清单：先服务端重跑分析，再保存"""
        # 服务端重新计算（不接受前端传来的分数）
        analysis = self.analyze(content, title, url, metadata)

        # 构建 item_states（初始全为 todo）
        item_states = {}
        for item in analysis["items"]:
            item_states[item["key"]] = {
                "state": "todo",
                "note": "",
                "updated_at": datetime.now().isoformat(),
            }

        # 计算完成度
        total_items = len(analysis["items"])

        # 创建数据库记录
        checklist = GEOEEATChecklist(
            user_id=user_id,
            title=title,
            url=url,
            content=content,
            content_hash=compute_content_hash(content),
            metadata_json=json.dumps(metadata or {}),
            source=source,
            content_id=content_id,
            analysis_json=json.dumps(analysis),
            overall_score=analysis["overall_score"],
            experience_score=analysis["dimensions"]["experience"]["score"],
            expertise_score=analysis["dimensions"]["expertise"]["score"],
            authoritativeness_score=analysis["dimensions"]["authoritativeness"]["score"],
            trustworthiness_score=analysis["dimensions"]["trustworthiness"]["score"],
            item_states_json=json.dumps(item_states),
            done_count=0,
            total_items=total_items,
            analyzed_at=datetime.now(),
        )

        self.db.add(checklist)
        self.db.commit()
        self.db.refresh(checklist)

        return checklist

    def list_checklists(
        self,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        q: Optional[str] = None,
    ) -> Dict[str, Any]:
        """列出用户的清单"""
        query = self.db.query(GEOEEATChecklist).filter(
            GEOEEATChecklist.user_id == user_id
        )

        if q:
            query = query.filter(
                GEOEEATChecklist.title.ilike(f"%{q}%")
            )

        total = query.count()
        items = query.order_by(GEOEEATChecklist.updated_at.desc()).offset(
            (page - 1) * page_size
        ).limit(page_size).all()

        return {
            "total": total,
            "items": [self._to_dict(item, include_content=False) for item in items],
        }

    def get_checklist(self, checklist_id: int, user_id: int) -> Optional[GEOEEATChecklist]:
        """获取单个清单（仅本人）"""
        return self.db.query(GEOEEATChecklist).filter(
            GEOEEATChecklist.id == checklist_id,
            GEOEEATChecklist.user_id == user_id,
        ).first()

    def update_checklist(
        self,
        checklist_id: int,
        user_id: int,
        title: Optional[str] = None,
        item_states: Optional[Dict[str, Any]] = None,
        notes: Optional[str] = None,
    ) -> Optional[GEOEEATChecklist]:
        """更新清单的标题、勾选状态、备注"""
        checklist = self.get_checklist(checklist_id, user_id)
        if not checklist:
            return None

        if title is not None:
            checklist.title = title

        if item_states is not None:
            checklist.item_states_json = json.dumps(item_states)
            # 重新计算完成度
            done_count = sum(
                1 for s in item_states.values()
                if isinstance(s, dict) and s.get("state") in ("done", "na")
            )
            checklist.done_count = done_count

        checklist.updated_at = datetime.now()
        self.db.commit()
        self.db.refresh(checklist)

        return checklist

    def reanalyze(
        self,
        checklist_id: int,
        user_id: int,
        content: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Optional[GEOEEATChecklist]:
        """
        重新分析：保留人工勾选状态，重新计算自动项状态

        如果传入 content/metadata 则用新值，否则用已有的
        """
        checklist = self.get_checklist(checklist_id, user_id)
        if not checklist:
            return None

        # 决定内容和元数据
        new_content = content if content is not None else checklist.content
        new_metadata = metadata if metadata is not None else json.loads(checklist.metadata_json or "{}")

        # 获取旧状态
        old_states = json.loads(checklist.item_states_json or "{}")

        # 服务端重新分析
        analysis = self.analyze(new_content, checklist.title, checklist.url, new_metadata)

        # 合并状态：保留人工 done/na
        new_items = analysis["items"]
        merged_states = self.merge_states(old_states, new_items)

        # 更新记录
        checklist.content = new_content
        checklist.content_hash = compute_content_hash(new_content)
        if metadata is not None:
            checklist.metadata_json = json.dumps(metadata)
        checklist.analysis_json = json.dumps(analysis)
        checklist.overall_score = analysis["overall_score"]
        checklist.experience_score = analysis["dimensions"]["experience"]["score"]
        checklist.expertise_score = analysis["dimensions"]["expertise"]["score"]
        checklist.authoritativeness_score = analysis["dimensions"]["authoritativeness"]["score"]
        checklist.trustworthiness_score = analysis["dimensions"]["trustworthiness"]["score"]
        checklist.item_states_json = json.dumps(merged_states)
        checklist.total_items = len(new_items)
        checklist.done_count = sum(
            1 for s in merged_states.values()
            if isinstance(s, dict) and s.get("state") in ("done", "na")
        )
        checklist.analyzed_at = datetime.now()
        checklist.updated_at = datetime.now()

        self.db.commit()
        self.db.refresh(checklist)

        return checklist

    def delete_checklist(self, checklist_id: int, user_id: int) -> bool:
        """删除清单（硬删）"""
        checklist = self.get_checklist(checklist_id, user_id)
        if not checklist:
            return False

        self.db.delete(checklist)
        self.db.commit()
        return True

    def get_summary(self, user_id: int) -> Dict[str, Any]:
        """获取 Dashboard 摘要：最近检测均值"""
        checklists = self.db.query(GEOEEATChecklist).filter(
            GEOEEATChecklist.user_id == user_id,
        ).order_by(GEOEEATChecklist.analyzed_at.desc()).limit(10).all()

        if not checklists:
            return {
                "sample_count": 0,
                "avg": None,
                "latest_updated_at": None,
            }

        # 计算均值
        n = len(checklists)
        avg = {
            "experience": sum(c.experience_score or 0 for c in checklists) // n,
            "expertise": sum(c.expertise_score or 0 for c in checklists) // n,
            "authoritativeness": sum(c.authoritativeness_score or 0 for c in checklists) // n,
            "trustworthiness": sum(c.trustworthiness_score or 0 for c in checklists) // n,
        }

        latest = max(c.updated_at for c in checklists)

        return {
            "sample_count": n,
            "avg": avg,
            "latest_updated_at": latest.isoformat() if latest else None,
        }

    def _to_dict(
        self,
        checklist: GEOEEATChecklist,
        include_content: bool = False,
    ) -> Dict[str, Any]:
        """转换为字典"""
        data = {
            "id": checklist.id,
            "user_id": checklist.user_id,
            "title": checklist.title,
            "url": checklist.url,
            "source": checklist.source,
            "content_id": checklist.content_id,
            "overall_score": checklist.overall_score,
            "experience_score": checklist.experience_score,
            "expertise_score": checklist.expertise_score,
            "authoritativeness_score": checklist.authoritativeness_score,
            "trustworthiness_score": checklist.trustworthiness_score,
            "done_count": checklist.done_count,
            "total_items": checklist.total_items,
            "analyzed_at": checklist.analyzed_at.isoformat() if checklist.analyzed_at else None,
            "created_at": checklist.created_at.isoformat() if checklist.created_at else None,
            "updated_at": checklist.updated_at.isoformat() if checklist.updated_at else None,
        }

        if include_content:
            data["content"] = checklist.content
            data["metadata"] = json.loads(checklist.metadata_json or "{}")
            data["item_states"] = json.loads(checklist.item_states_json or "{}")

        return data
