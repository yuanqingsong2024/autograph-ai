"""
content.save_draft@v1 - 保存内容草稿

REQ-P1-001
- 风险等级: medium
- 确认类型: on_write
- 副作用: 写入 generated_contents 表（BUG-040 统一表），状态=draft，不触发发布
- 越权保护: 仅当前 user_id 名下创建；brand_id 必须属于当前用户
"""
from backend.core import compat_db
import logging
import time
import uuid
from typing import Dict, Any, Optional
from datetime import datetime

from ...tool_registry import AgentToolSpec, AgentToolContext, ToolResult

logger = logging.getLogger(__name__)


async def handle_save_draft(
    spec: AgentToolSpec,
    context: AgentToolContext,
    input_data: Dict[str, Any]
) -> ToolResult:
    """
    保存内容草稿

    Args:
        spec: 工具规格
        context: 执行上下文
        input_data: 输入参数

    Returns:
        工具执行结果
    """
    start_time = time.time()

    try:
        title = (input_data.get("title") or "").strip()
        content = (input_data.get("content") or "").strip()
        content_type = input_data.get("content_type", "article")
        platform = input_data.get("platform", "wechat")
        brand_id = input_data.get("brand_id")
        source_data_ids = input_data.get("source_data_ids", [])

        # 参数校验
        if not title:
            return ToolResult(
                success=False,
                error="标题不能为空",
                error_code="MISSING_TITLE",
                execution_time_ms=int((time.time() - start_time) * 1000)
            )

        if not content:
            return ToolResult(
                success=False,
                error="内容不能为空",
                error_code="MISSING_CONTENT",
                execution_time_ms=int((time.time() - start_time) * 1000)
            )

        # 字数统计
        word_count = len(content)

        # 插入数据库
        conn = compat_db.connect(compat_db.resolve_db_path())  # QA R4 BUG-024
        cursor = conn.cursor()

        try:
            # 校验 brand_id 归属（如果提供）
            if brand_id is not None:
                cursor.execute(
                    "SELECT id FROM brand_profiles WHERE id = ? AND user_id = ?",
                    (brand_id, context.user_id)
                )
                if not cursor.fetchone():
                    return ToolResult(
                        success=False,
                        error="品牌档案不存在或不属于当前用户",
                        error_code="BRAND_NOT_FOUND",
                        execution_time_ms=int((time.time() - start_time) * 1000)
                    )

            # 创建草稿
            now = datetime.now()
            tags = "[]"
            source_ids_str = ",".join(str(x) for x in source_data_ids) if source_data_ids else None

            # P1a 决策 18：新数据落组织归属（无组织/无 users 表（测试最小库）→ 留 NULL，不猜测）
            _org_id = None
            try:
                cursor.execute(
                    "SELECT organization_id FROM users WHERE id = ?",
                    (context.user_id,),
                )
                _row = cursor.fetchone()
                _org_id = _row[0] if _row and _row[0] is not None else None
            except Exception:
                _org_id = None

            cursor.execute("""
                INSERT INTO generated_contents (
                    user_id, organization_id, title, content, summary, tags, platform,
                    content_type, style, status, source_data_ids, word_count,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                context.user_id,
                _org_id,
                title,
                content,
                content[:200] if len(content) > 200 else content,
                tags,
                platform,
                content_type,
                "default",
                "draft",
                source_ids_str,
                word_count,
                now,
                now,
            ))

            draft_id = cursor.lastrowid
            conn.commit()

            return ToolResult(
                success=True,
                data={
                    "type": "draft_saved",
                    "draft_id": draft_id,
                    "title": title,
                    "platform": platform,
                    "content_type": content_type,
                    "word_count": word_count,
                    "status": "draft",
                    "message": f"已为您保存草稿「{title}」，共 {word_count} 字。",
                    "suggestions": [
                        {"id": "view_draft", "label": "查看草稿", "action": "navigate", "payload": {"path": f"/content/edit/{draft_id}"}},
                        {"id": "pre_publish_check", "label": "发布前检查", "action": "send_message", "payload": {"content": f"帮我对草稿 {draft_id} 做发布前检查"}},
                    ]
                },
                execution_time_ms=int((time.time() - start_time) * 1000)
            )

        finally:
            conn.close()

    except Exception as e:
        logger.error(f"保存草稿失败: {e}")
        return ToolResult(
            success=False,
            error=str(e),
            error_code="SAVE_DRAFT_ERROR",
            execution_time_ms=int((time.time() - start_time) * 1000)
        )
