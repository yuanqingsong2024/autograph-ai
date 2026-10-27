"""
用户组织上下文解析模块

提供统一的方式获取当前用户的组织信息和套餐信息。
B9 修复：从 get_current_user 不返回 org_id/plan，改为在此统一解析。
"""
import logging
from typing import Optional, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class QuotaSubject:
    """配额主体标识"""
    key: str          # "org:{id}" 或 "user:{id}"
    plan: str         # "free" / "pro" / "agency" / "enterprise"
    org_id: Optional[int] = None
    user_id: Optional[int] = None


def get_user_org(user_id: int) -> Optional[dict]:
    """
    获取用户所属的组织信息。

    优先从 OrganizationMember 查询，若无则查 User.organization_id。
    返回 None 表示用户无组织（个人用户）。
    """
    try:
        from backend.core.database import SessionLocal
        from backend.models.organization_models import OrganizationMember
        from backend.models.db_models import User

        db = SessionLocal()
        try:
            # 优先查 OrganizationMember
            member = (
                db.query(OrganizationMember)
                .filter(OrganizationMember.user_id == user_id)
                .first()
            )
            if member and member.organization_id:
                # 获取组织详情（含 plan）
                from backend.models.organization_models import Organization
                org = db.query(Organization).filter(Organization.id == member.organization_id).first()
                if org:
                    return {
                        "id": org.id,
                        "name": getattr(org, "name", None),
                        "plan": getattr(org, "plan", "free") or "free",
                    }
                return {"id": member.organization_id, "plan": "free"}

            # 查 User.organization_id
            user = db.query(User).filter(User.id == user_id).first()
            org_id = getattr(user, "organization_id", None) if user else None
            if org_id:
                from backend.models.organization_models import Organization
                org = db.query(Organization).filter(Organization.id == org_id).first()
                if org:
                    return {
                        "id": org.id,
                        "name": getattr(org, "name", None),
                        "plan": getattr(org, "plan", "free") or "free",
                    }
                return {"id": org_id, "plan": "free"}

            return None
        finally:
            db.close()
    except Exception as e:
        logger.warning(f"获取用户组织信息失败: {e}")
        return None


def get_user_org_by_db(db, user_id: int) -> Optional[dict]:
    """组织解析（接受外部 session/db_manager 的变体）—— PM 决策 23 唯一权威口径。

    与 get_user_org 同源（OrganizationMember 优先，回落 User.organization_id）
    供 resource_quota 等内部调用方使用，避免重复开 SessionLocal。
    db 需提供 execute_query(sql, params) -> list[dict] 接口（兼容 db_manager）。
    返回 None 表示用户无组织（个人用户）。
    """
    try:
        # 优先查 organization_members（邀请即建行；多组织按 joined_at 最早，
        # 与迁移回填口径一致）
        member_rows = db.execute_query(
            "SELECT organization_id FROM organization_members "
            "WHERE user_id = ? ORDER BY joined_at ASC LIMIT 1",
            [user_id],
        )
        if member_rows and member_rows[0].get("organization_id"):
            return {"id": int(member_rows[0]["organization_id"]), "plan": "free"}

        # 回落 User.organization_id（弱引用，可能过期/置 NULL）
        rows = db.execute_query(
            "SELECT organization_id FROM users WHERE id = ?", [user_id]
        )
        if rows and rows[0].get("organization_id"):
            return {"id": int(rows[0]["organization_id"]), "plan": "free"}

        return None
    except Exception as e:
        # 表不存在（测试最小库）/ 查询失败 → 留 None（无组织语义，不猜测）
        logger.warning(f"get_user_org_by_db 查询失败: {e}")
        return None


def _normalize_plan(plan: Optional[str]) -> str:
    """
    历史 plan id → 新口径 id 的读取侧兼容映射（PM 决策 4/8b）。

    存量数据库中 Organization.plan 可能仍为旧值（personal/team），
    配额判定时若原样传给 QuotaEngine 会命中未知 plan → 限额 0（等于禁用）。
    此处统一归一化：
      - personal → pro、team → agency
      - 未知/空/None → free（降级但不沉默：打 warning 便于发现脏数据）
      - 大小写/空白变体：先小写+strip 再映射（P1 定案）
    """
    if not plan:
        return "free"
    key = str(plan).strip().lower()
    legacy_pairs = [
        ("personal", "pro"),
        ("team", "agency"),
    ]
    mapped = dict(legacy_pairs).get(key, key)
    # 未知 plan（既非新四档也非旧值）→ 按 free 降级 + 告警（PM 决策 8b）
    if mapped not in ("free", "pro", "agency", "enterprise"):
        logger.warning(
            "未知 plan %r 归一化为 free（来源可能是存量脏数据，需排查）", plan
        )
        return "free"
    return mapped


def resolve_quota_subject(user_id: int, current_user: Optional[dict] = None) -> QuotaSubject:
    """
    解析配额主体（subject）。

    规则：
    - 有 org → key="org:{id}"，plan 取 org.plan（经兼容映射归一化）
    - 无 org → key="user:{id}"，plan="free"

    B9 修复：不再落到 org_id=1 共享桶。
    """
    org_info = get_user_org(user_id)

    if org_info and org_info.get("id"):
        return QuotaSubject(
            key=f"org:{org_info['id']}",
            plan=_normalize_plan(org_info.get("plan", "free")),
            org_id=org_info["id"],
            user_id=user_id,
        )

    # 无组织：个人用户，按 user_id 隔离
    return QuotaSubject(
        key=f"user:{user_id}",
        plan="free",
        org_id=None,
        user_id=user_id,
    )
