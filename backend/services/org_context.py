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

    优先从 OrganizationMember 查询（多组织按 joined_at 最早，与 get_user_org_by_db
    及迁移回填同源），若无则查 User.organization_id。
    返回 None 表示用户无组织（个人用户）。
    """
    try:
        from backend.core.database import SessionLocal
        from backend.models.organization_models import OrganizationMember
        from backend.models.db_models import User

        db = SessionLocal()
        try:
            # 优先查 OrganizationMember（多组织按 joined_at 最早 —— 决策 27 修订：
            # 与 get_user_org_by_db / 迁移回填同源，避免两条路径选到不同 org）
            member = (
                db.query(OrganizationMember)
                .filter(OrganizationMember.user_id == user_id)
                .order_by(OrganizationMember.joined_at.asc())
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

            # 决策 25：归属链不可解（OrganizationMember 与 users.organization_id 均无归属）
            # → WARNING + 结构化字段（禁静默 return None）
            logger.warning(
                "组织归属不可解 user_id=%s reason=ambiguous_org（OrganizationMember 与 users.organization_id 均无归属）",
                user_id,
            )
            return None
        finally:
            db.close()
    except Exception as e:
        logger.warning(
            "组织归属解析失败 user_id=%s reason=org_resolve_error error=%s",
            user_id, e,
        )
        return None


def get_user_org_by_db(db, user_id: int) -> Optional[dict]:
    """组织解析（接受外部 session/db_manager 的变体）—— PM 决策 23 唯一权威口径。

    与 get_user_org 同源（OrganizationMember 优先，回落 Organization_id），
    供 resource_quota 等内部调用方使用，避免重复开 SessionLocal。
    **双兼容**（P1b §11 陷阱修复）：
    - db_manager（有 execute_query）→ SQL 写法
    - SQLAlchemy Session（无 execute_query）→ ORM 写法（seo_keywords 等路由）
    多组织按 joined_at ASC 取最早（与迁移回填同源）；返回真实 plan（不再硬编码 free，
    一并查 organizations.plan；P1b T4 方案二）。
    返回 None 表示用户无组织（个人用户）。
    """
    try:
        # SQLAlchemy Session：直接走 ORM（与 get_user_org 同逻辑）
        if not hasattr(db, "execute_query"):
            from backend.models.organization_models import OrganizationMember, Organization
            from backend.models.db_models import User

            member = (
                db.query(OrganizationMember)
                .filter(OrganizationMember.user_id == user_id)
                .order_by(OrganizationMember.joined_at.asc())
                .first()
            )
            if member and member.organization_id:
                org = db.query(Organization).filter(Organization.id == member.organization_id).first()
                return {
                    "id": int(member.organization_id),
                    "plan": getattr(org, "plan", "free") or "free",
                }
            user = db.query(User).filter(User.id == user_id).first()
            org_id = getattr(user, "organization_id", None) if user else None
            if org_id:
                org = db.query(Organization).filter(Organization.id == org_id).first()
                return {"id": int(org_id), "plan": getattr(org, "plan", "free") or "free"}
            # 决策 25：归属链不可解（Session 分支）
            logger.warning(
                "组织归属不可解 user_id=%s reason=ambiguous_org（Session 分支：OrganizationMember 与 users.organization_id 均无归属）",
                user_id,
            )
            return None

        # db_manager：SQL 写法（OrganizationMember 优先 + ORDER BY，回落 users）
        member_rows = db.execute_query(
            "SELECT m.organization_id, o.plan FROM organization_members m "
            "LEFT JOIN organizations o ON o.id = m.organization_id "
            "WHERE m.user_id = ? ORDER BY m.joined_at ASC LIMIT 1",
            [user_id],
        )
        if member_rows and member_rows[0].get("organization_id"):
            return {
                "id": int(member_rows[0]["organization_id"]),
                "plan": member_rows[0].get("plan") or "free",
            }

        rows = db.execute_query(
            "SELECT u.organization_id, o.plan FROM users u "
            "LEFT JOIN organizations o ON o.id = u.organization_id "
            "WHERE u.id = ?",
            [user_id],
        )
        if rows and rows[0].get("organization_id"):
            return {
                "id": int(rows[0]["organization_id"]),
                "plan": rows[0].get("plan") or "free",
            }

        # 决策 25：归属链不可解（db_manager 分支）
        logger.warning(
            "组织归属不可解 user_id=%s reason=ambiguous_org（db_manager 分支：OrganizationMember 与 users.organization_id 均无归属）",
            user_id,
        )
        return None
    except Exception as e:
        # 归属解析失败（PM 决策 25：WARNING + 结构化字段，不打扰终端用户）
        # 分流：
        #   · no such table（测试最小库/未迁移）→ 显式容错，返回 None（无组织语义）
        #   · 其他真失败 → 上抛（可定位，禁止静默降级）
        logger.warning(
            "组织归属解析失败 user_id=%s reason=org_resolve_error error=%s",
            user_id, e,
        )
        if "no such table" in str(e).lower():
            return None
        raise


def get_user_org_by_session(db, user_id: int) -> Optional[dict]:
    """组织解析（SQLAlchemy Session 兼容变体）—— P1b §3.1（关键词维度）。

    ⚠️ seo_keywords 等路由的 db 是 SQLAlchemy Session（.query 接口），**没有**
    execute_query 方法（§11 静默失败陷阱：直接调 get_user_org_by_db 会恒返回
    None → organization_id 恒 NULL → 组织级关键词额度彻底失效）。

    与 get_user_org_by_db **共用同一段 SQL 逻辑**（OrganizationMember 优先 +
    ORDER BY joined_at ASC，回落 users.organization_id），仅查询写法不同。
    只返回 dict（与 get_user_org 同 shape）；套餐判定另走 resource_quota.get_org_plan。

    ⚠️ 解析失败**必须抛错或 ERROR 级日志**（禁止静默降级 None —— 否则额度失效
    无感知）。仅表不存在且调用方显式容错的最小库场景才返回 None。
    """
    try:
        from backend.models.organization_models import OrganizationMember, Organization
        from backend.models.db_models import User

        member = (
            db.query(OrganizationMember)
            .filter(OrganizationMember.user_id == user_id)
            .order_by(OrganizationMember.joined_at.asc())
            .first()
        )
        if member and member.organization_id:
            org = db.query(Organization).filter(Organization.id == member.organization_id).first()
            return {"id": int(member.organization_id), "plan": getattr(org, "plan", "free") or "free"}

        user = db.query(User).filter(User.id == user_id).first()
        org_id = getattr(user, "organization_id", None) if user else None
        if org_id:
            org = db.query(Organization).filter(Organization.id == org_id).first()
            return {"id": int(org_id), "plan": getattr(org, "plan", "free") or "free"}

        # 决策 25：归属链不可解（Session 兼容分支）
        logger.warning(
            "组织归属不可解 user_id=%s reason=ambiguous_org（Session 兼容分支：OrganizationMember 与 users.organization_id 均无归属）",
            user_id,
        )
        return None
    except Exception as e:
        # 表不存在（最小库：:memory: 仅建 SavedKeyword，或无 org 表）→ 返回 None
        # （P0 既有语义：无组织用户按 user_id 回落）。这是显式容错场景，
        # 其余异常视为真失败 → ERROR + raise（禁静默降级）。
        if "no such table" in str(e).lower():
            return None
        logger.exception("get_user_org_by_session 组织解析失败: %s", e)
        raise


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
    PM 决策 27 结论 3 / 决策 23（唯一权威入口）：组织解析统一走
    org_context.get_user_org_by_db（db_manager 形态，与 P1a 各调用方同源）。
    """
    from backend.core.database_config import db_manager
    org_info = get_user_org_by_db(db_manager, user_id)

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
