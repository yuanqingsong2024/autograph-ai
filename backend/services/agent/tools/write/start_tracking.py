"""
citation.start_tracking@v1 - 创建引用追踪

REQ-P1-002
- 风险等级: high
- 确认类型: on_write
- 副作用: 创建 citation_tracks 记录；可能触发首次外部检索扫描
- 越权保护: track 归属当前 user_id；brand_id 校验归属
"""
from backend.core.db_path import get_sqlite_db_path
import logging
import sqlite3
import time
from typing import Dict, Any
from datetime import datetime

from ...tool_registry import AgentToolSpec, AgentToolContext, ToolResult

logger = logging.getLogger(__name__)


# 默认支持的 AI 平台（与 citation_tracker_service.AI_PLATFORMS 对齐）
DEFAULT_PLATFORMS = [
    "chatgpt", "perplexity", "claude", "gemini", "qwen", "wenxin", "doubao", "hunyuan"
]


async def handle_start_tracking(
    spec: AgentToolSpec,
    context: AgentToolContext,
    input_data: Dict[str, Any]
) -> ToolResult:
    """
    创建引用追踪

    Args:
        spec: 工具规格
        context: 执行上下文
        input_data: 输入参数

    Returns:
        工具执行结果
    """
    start_time = time.time()

    try:
        target_name = (input_data.get("target_name") or "").strip()
        target_url = (input_data.get("target_url") or "").strip()
        keywords = input_data.get("keywords", [])
        brand_id = input_data.get("brand_id")
        platforms = input_data.get("platforms") or ["chatgpt", "perplexity"]
        schedule = input_data.get("schedule", "default")

        # 参数校验：目标可解析（品牌名/URL/关键词至少一项）
        if not target_name and not target_url and not keywords:
            return ToolResult(
                success=False,
                error="需要提供品牌名、目标 URL 或关键词至少一项",
                error_code="MISSING_TARGET",
                execution_time_ms=int((time.time() - start_time) * 1000)
            )

        # 默认使用品牌名作为 content_title
        content_title = target_name or f"追踪: {target_url[:50]}"
        content_url = target_url or None
        keywords_str = ",".join(keywords) if keywords else (target_name or "")

        # 校验 platform 列表
        invalid_platforms = [p for p in platforms if p not in DEFAULT_PLATFORMS]
        if invalid_platforms:
            return ToolResult(
                success=False,
                error=f"不支持的平台: {', '.join(invalid_platforms)}。支持: {', '.join(DEFAULT_PLATFORMS)}",
                error_code="UNSUPPORTED_PLATFORM",
                execution_time_ms=int((time.time() - start_time) * 1000)
            )

        # 校验 brand_id 归属（如果提供）
        db_path = get_sqlite_db_path()
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        try:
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

            # 检查外部检索服务可用性
            import os
            jina_api_key = os.getenv("JINA_API_KEY")
            external_service_available = bool(jina_api_key)

            now = datetime.now()
            track_ids = []

            # 为每个平台创建追踪记录
            for platform in platforms:
                cursor.execute("""
                    INSERT INTO citation_tracks (
                        user_id, content_url, content_title, content_hash,
                        tracking_keywords, platform, platform_name,
                        citation_status, citation_count, verification_status,
                        is_active, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    context.user_id,
                    content_url,
                    content_title,
                    None,  # content_hash
                    keywords_str,
                    platform,
                    platform.title(),  # platform_name
                    "pending",  # citation_status
                    0,  # citation_count（NOT NULL，原生 SQL 不走 ORM 默认值）
                    "unverified",  # verification_status（NOT NULL）
                    True,  # is_active
                    now,
                ))
                # QA-1016: notes/updated_at 不在 CitationTrack 模型与迁移中（仅部分旧库有），不再写入
                track_id = cursor.lastrowid
                track_ids.append(track_id)

            conn.commit()

            message = f"已为「{content_title}」创建 {len(track_ids)} 个引用追踪"
            if not external_service_available:
                message += "\n\n⚠️ 注意：外部检索服务（Jina API）未配置，首次扫描将无法执行。"

            result_data = {
                "type": "tracking_created",
                "target_name": target_name,
                "target_url": target_url,
                "platforms": platforms,
                "track_ids": track_ids,
                "message": message,
                "external_service_available": external_service_available,
                "suggestions": [
                    {"id": "view_tracking", "label": "查看追踪", "action": "navigate", "payload": {"path": "/geo/citations"}},
                ]
            }

            if not external_service_available:
                result_data["setup_suggestion"] = {
                    "label": "配置 Jina API",
                    "action": "navigate",
                    "path": "/settings/api"
                }

            return ToolResult(
                success=True,
                data=result_data,
                execution_time_ms=int((time.time() - start_time) * 1000)
            )

        finally:
            conn.close()

    except Exception as e:
        logger.error(f"创建引用追踪失败: {e}")
        return ToolResult(
            success=False,
            error=str(e),
            error_code="START_TRACKING_ERROR",
            execution_time_ms=int((time.time() - start_time) * 1000)
        )
