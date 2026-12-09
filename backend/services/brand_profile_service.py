"""
品牌档案服务

管理用户的产品营销上下文档案（品牌档案），并组装供 AI 生成注入的 brand_context。
数据通过统一 db_manager（SQLite/PostgreSQL）存取，返回 dict 契约（与既有服务一致）。
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from backend.core.database_config import db_manager

# 版本内容字段（与 brand_profile_versions 表结构对应）
VERSION_FIELDS = (
    "one_liner",
    "what_it_does",
    "category",
    "business_model",
    "target_audience",
    "personas",
    "pain_points",
    "competitors",
    "differentiators",
    "objections",
    "customer_language",
    "brand_voice",
    "proof_points",
    "goals",
)

# 生成注入时最多携带的顾客原话条数
MAX_CUSTOMER_LANGUAGE_ITEMS = 3
# 生成注入时最多携带的差异化条目数
MAX_DIFFERENTIATOR_ITEMS = 2
# 生成注入上下文最大长度
MAX_CONTEXT_LENGTH = 1500


def _parse_json_list(value: str) -> List[str]:
    """解析 JSON 数组字段，非 JSON 或损坏时返回空列表。"""
    if not value:
        return []
    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, list) else []
    except (ValueError, TypeError):
        return []


def _parse_json_dict(value: str) -> Dict[str, Any]:
    """解析 JSON 对象字段，非 JSON 或损坏时返回空字典。"""
    if not value:
        return {}
    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, dict) else {}
    except (ValueError, TypeError):
        return {}


def _version_row_to_dict(row: Dict[str, Any]) -> Dict[str, Any]:
    """把版本行转换为对外契约字典。"""
    return {
        "version_no": row.get("version_no"),
        "change_note": row.get("change_note", ""),
        "one_liner": row.get("one_liner", ""),
        "what_it_does": row.get("what_it_does", ""),
        "category": row.get("category", ""),
        "business_model": row.get("business_model", ""),
        "target_audience": row.get("target_audience", ""),
        "personas": _parse_json_list(row.get("personas", "[]")),
        "pain_points": _parse_json_list(row.get("pain_points", "[]")),
        "competitors": _parse_json_list(row.get("competitors", "[]")),
        "differentiators": _parse_json_list(row.get("differentiators", "[]")),
        "objections": _parse_json_list(row.get("objections", "[]")),
        "customer_language": _parse_json_list(row.get("customer_language", "[]")),
        "brand_voice": _parse_json_dict(row.get("brand_voice", "{}")),
        "proof_points": _parse_json_list(row.get("proof_points", "[]")),
        "goals": _parse_json_dict(row.get("goals", "{}")),
        "created_at": row.get("created_at"),
    }


def create_profile(
    user_id: int,
    name: str,
    organization_id: Optional[int] = None,
    initial_fields: Optional[Dict[str, Any]] = None,
    change_note: str = "初始版本",
) -> Dict[str, Any]:
    """创建品牌档案（含初始版本 v1）。

    D-G3 修复：新建档案此前只会插入一个空的 v1（仅 name），前端为补内容
    不得不紧接着再 publish 一次，于是凭空多出 v2。现在允许在创建时一并写入
    初始字段，v1 即携带真实内容，前端无需二次 publish，版本从 v1 起算。

    initial_fields 仅接受 VERSION_FIELDS 白名单内的字段；非法字段忽略。
    """
    rows = db_manager.execute_query(
        "SELECT id FROM brand_profiles WHERE user_id = ? AND name = ? LIMIT 1",
        [user_id, name or ""],
    )
    if rows:
        raise KeyError(f"品牌档案已存在: name={name}")

    rows = db_manager.execute_query(
        "INSERT INTO brand_profiles (user_id, organization_id, name, status, created_at, updated_at) "
        "VALUES (?, ?, ?, 'active', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) RETURNING id",
        [user_id, organization_id, name or ""],
    )
    profile_id = int(rows[0]["id"]) if rows else 0

    # 初始版本字段：把白名单内的非空初始值并入 v1，避免「创建后再 publish → v2」。
    init = initial_fields or {}
    field_columns = [f for f in VERSION_FIELDS if f in init]
    value_cols = ", ".join(field_columns)
    value_ph = ", ".join("?" for _ in field_columns)
    values: List[Any] = []
    for f in field_columns:
        v = init[f]
        values.append(json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else str(v))

    db_manager.execute_update(
        "INSERT INTO brand_profile_versions "
        "(profile_id, version_no, change_note, one_liner, what_it_does, category, "
        " business_model, target_audience, personas, pain_points, competitors, "
        " differentiators, objections, customer_language, brand_voice, proof_points, goals, created_at"
        + (f", {value_cols}" if field_columns else "")
        + ") "
        "VALUES (?, 1, ?, '', '', '', '', '', '[]', '[]', '[]', '[]', '[]', '[]', '{}', '[]', '{}', CURRENT_TIMESTAMP"
        + (f", {value_ph}" if field_columns else "")
        + ")",
        [profile_id, change_note or "初始版本"] + values,
    )
    return get_profile(profile_id, user_id)


def list_profiles(user_id: int) -> List[Dict[str, Any]]:
    """返回用户全部档案（含当前版本号）。"""
    rows = db_manager.execute_query(
        "SELECT bp.id, bp.name, bp.status, "
        "       (SELECT MAX(bpv.version_no) FROM brand_profile_versions bpv "
        "        WHERE bpv.profile_id = bp.id) AS current_version, "
        "       bp.created_at, bp.updated_at "
        "FROM brand_profiles bp WHERE bp.user_id = ? ORDER BY bp.updated_at DESC",
        [user_id],
    )
    result = []
    for row in rows:
        result.append(
            {
                "id": row.get("id"),
                "name": row.get("name", ""),
                "status": row.get("status", "active"),
                "current_version": row.get("current_version"),
                "created_at": row.get("created_at"),
                "updated_at": row.get("updated_at"),
            }
        )
    return result


def _get_latest_version(profile_id: int) -> Optional[Dict[str, Any]]:
    """取档案最新版本行（按 version_no 降序）。"""
    rows = db_manager.execute_query(
        "SELECT * FROM brand_profile_versions WHERE profile_id = ? "
        "ORDER BY version_no DESC LIMIT 1",
        [profile_id],
    )
    return rows[0] if rows else None


def _owns_profile(profile_id: int, user_id: int) -> bool:
    """校验档案归属。"""
    rows = db_manager.execute_query(
        "SELECT id FROM brand_profiles WHERE id = ? AND user_id = ?",
        [profile_id, user_id],
    )
    return bool(rows)


def get_profile(profile_id: int, user_id: int) -> Dict[str, Any]:
    """返回档案详情（含最新版本内容）。"""
    rows = db_manager.execute_query(
        "SELECT id, name, status, created_at, updated_at FROM brand_profiles "
        "WHERE id = ? AND user_id = ?",
        [profile_id, user_id],
    )
    if not rows:
        raise KeyError(f"品牌档案不存在或无权访问: id={profile_id}")
    profile = rows[0]
    version = _get_latest_version(profile_id)
    detail = {
        "id": profile.get("id"),
        "name": profile.get("name", ""),
        "status": profile.get("status", "active"),
        "created_at": profile.get("created_at"),
        "updated_at": profile.get("updated_at"),
    }
    if version:
        detail["content"] = _version_row_to_dict(version)
    else:
        detail["content"] = None
    return detail


def list_versions(profile_id: int, user_id: int) -> List[Dict[str, Any]]:
    """返回档案全部历史版本（最新在前）。"""
    if not _owns_profile(profile_id, user_id):
        raise KeyError(f"品牌档案不存在或无权访问: id={profile_id}")
    rows = db_manager.execute_query(
        "SELECT * FROM brand_profile_versions WHERE profile_id = ? "
        "ORDER BY version_no DESC",
        [profile_id],
    )
    return [_version_row_to_dict(row) for row in rows]


def publish_version(
    profile_id: int,
    user_id: int,
    fields: Dict[str, Any],
    change_note: str,
) -> Dict[str, Any]:
    """发布新版本：递增 version_no 并插入变更日志。

    fields 仅接受 VERSION_FIELDS 白名单内的字段。
    """
    if not _owns_profile(profile_id, user_id):
        raise KeyError(f"品牌档案不存在或无权访问: id={profile_id}")

    latest = _get_latest_version(profile_id)
    next_version = (latest.get("version_no") if latest else 0) + 1

    field_columns = [field for field in VERSION_FIELDS if field in fields]
    columns = ["profile_id", "version_no", "change_note", "created_at"] + field_columns
    placeholders = ["?", "?", "?", "CURRENT_TIMESTAMP"] + ["?" for _ in field_columns]

    values: List[Any] = [profile_id, next_version, change_note or ""]
    for field in field_columns:
        value = fields[field]
        if isinstance(value, (list, dict)):
            values.append(json.dumps(value, ensure_ascii=False))
        else:
            values.append(str(value))

    db_manager.execute_update(
        f"INSERT INTO brand_profile_versions ({', '.join(columns)}) VALUES ({', '.join(placeholders)})",
        values,
    )
    db_manager.execute_update(
        "UPDATE brand_profiles SET name = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        [fields.get("name", ""), profile_id],
    )
    return get_profile(profile_id, user_id)


def archive_profile(profile_id: int, user_id: int) -> None:
    """归档（软删除）：置 status=archived。"""
    affected = db_manager.execute_update(
        "UPDATE brand_profiles SET status = 'archived', updated_at = CURRENT_TIMESTAMP "
        "WHERE id = ? AND user_id = ?",
        [profile_id, user_id],
    )
    if affected == 0:
        raise KeyError(f"品牌档案不存在或无权访问: id={profile_id}")


def get_active_customer_language(user_id: int) -> List[str]:
    """返回当前 active 档案的顾客原话列表（无档案或空时返回空列表）。"""
    rows = db_manager.execute_query(
        "SELECT bp.id FROM brand_profiles bp "
        "WHERE bp.user_id = ? AND bp.status = 'active' "
        "ORDER BY bp.updated_at DESC LIMIT 1",
        [user_id],
    )
    if not rows:
        return []
    version = _get_latest_version(int(rows[0]["id"]))
    if not version:
        return []
    return _parse_json_list(version.get("customer_language", ""))


def auto_draft_profile(profile_id: int, user_id: int, site_url: str) -> Dict[str, Any]:
    """从站点自动草拟档案内容并保存为新版本。

    流程：Jina Reader 抓取站点 → LLM 按档案结构生成 14 字段 JSON →
    publish_version 保存（change_note=auto-draft）。AI 不可用时降级为基础摘要。
    """
    import asyncio

    if not _owns_profile(profile_id, user_id):
        raise KeyError(f"品牌档案不存在或无权访问: id={profile_id}")

    profile = get_profile(profile_id, user_id)

    # 1. 抓取站点内容（异步）
    try:
        from backend.services.collectors.jina_adapter import JinaReaderAdapter

        async def _crawl():
            async with JinaReaderAdapter() as adapter:
                data = await adapter.extract_content(site_url)
                return data

        extracted = asyncio.run(_crawl())
        title = getattr(extracted, "title", "") or profile.get("name", "")
        content = getattr(extracted, "content", "") or getattr(extracted, "markdown", "") or ""
    except Exception as crawl_err:
        # 抓取失败：使用档案名作为仅存基础信息
        title = profile.get("name", "")
        content = ""
        _fallback = f"站点抓取失败: {crawl_err}"

    if not content:
        # 无内容可提炼，保存最小草稿（含抓取失败说明）
        fields = {field: "" for field in VERSION_FIELDS}
        fields["one_liner"] = title or f"品牌名：{profile.get('name', '')}"
        fields["what_it_does"] = _fallback if "_fallback" in dir() else "待补充：站点内容抓取失败"
        return publish_version(
            profile_id, user_id, fields, change_note="auto-draft（站点抓取失败）"
        )

    # 2. LLM 生成档案字段
    prompt = (
        "你是资深品牌营销顾问。请根据以下品牌站点内容，提炼品牌的营销档案。\n"
        "严格输出 JSON 对象，key 必须为："
        f"{', '.join(VERSION_FIELDS)}，"
        "其中 personas/pain_points/competitors/differentiators/objections/customer_language/proof_points 为字符串数组，"
        "brand_voice、goals 为 JSON 对象。\n\n"
        f"品牌名：{title}\n站点内容：\n{content[:4000]}"
    )

    try:
        from backend.services.content_generator import get_content_generator
        import json as _json

        async def _generate():
            generator = get_content_generator()
            return await generator.generate_text(prompt, user_id=user_id, max_tokens=2000)

        raw = asyncio.run(_generate())
        text = raw.get("content", "") if isinstance(raw, dict) else str(raw)

        # 提取 JSON（兼容被 markdown 包裹的情况）
        text = text.strip()
        if text.startswith("```"):
            text = text.strip("`")
            if text.startswith("json"):
                text = text[4:]
        start, end = text.find("{"), text.rfind("}")
        parsed = _json.loads(text[start : end + 1]) if start >= 0 and end > start else {}

        fields = {f: parsed.get(f, "") for f in VERSION_FIELDS if f in parsed}
        # 数组/对象字段保持为 JSON 字符串（publish_version 会序列化）
        return publish_version(profile_id, user_id, fields, change_note="auto-draft")
    except Exception as llm_err:
        # AI 不可用：降级保存基础摘要
        fields = {field: "" for field in VERSION_FIELDS}
        fields["one_liner"] = title or f"品牌名：{profile.get('name', '')}"
        fields["what_it_does"] = content[:500]
        fields["target_audience"] = "待补充（AI 提炼不可用）"
        return publish_version(
            profile_id, user_id, fields, change_note=f"auto-draft（AI 降级: {llm_err}）"
        )


def get_active_context(user_id: int) -> str:
    """组装当前用户的品牌上下文注入串；无档案时返回空字符串。"""
    rows = db_manager.execute_query(
        "SELECT bp.id, bp.name FROM brand_profiles bp "
        "WHERE bp.user_id = ? AND bp.status = 'active' "
        "ORDER BY bp.updated_at DESC LIMIT 1",
        [user_id],
    )
    if not rows:
        return ""
    profile_id = int(rows[0]["id"])
    version = _get_latest_version(profile_id)
    if not version:
        return ""

    parts: List[str] = []
    one_liner = (version.get("one_liner") or "").strip()
    if one_liner:
        parts.append(f"- 一句话定位：{one_liner}")
    audience = (version.get("target_audience") or "").strip()
    if audience:
        parts.append(f"- 目标受众：{audience}")
    differentiators = _parse_json_list(version.get("differentiators") or "")
    if differentiators:
        parts.append(f"- 核心差异化：{'；'.join(differentiators[:MAX_DIFFERENTIATOR_ITEMS])}")
    customer_language = _parse_json_list(version.get("customer_language") or "")
    if customer_language:
        quoted = "；".join(
            f"「{item}」" for item in customer_language[:MAX_CUSTOMER_LANGUAGE_ITEMS]
        )
        parts.append(f"- 顾客原话（可直接引用）：{quoted}")
    objections = _parse_json_list(version.get("objections") or "")
    if objections:
        parts.append(f"- 常见异议：{'；'.join(objections[:2])}")

    if not parts:
        return ""
    context = "\n".join(parts)
    if len(context) > MAX_CONTEXT_LENGTH:
        context = context[:MAX_CONTEXT_LENGTH]
    return f"【品牌上下文】\n{context}"
