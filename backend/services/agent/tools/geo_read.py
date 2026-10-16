"""
GEO 只读工具
"""
import logging
import time
from typing import Dict, Any

from ..tool_registry import AgentToolSpec, AgentToolContext, ToolResult

logger = logging.getLogger(__name__)


async def handle_geo_audit_read(
    spec: AgentToolSpec,
    context: AgentToolContext,
    input_data: Dict[str, Any]
) -> ToolResult:
    """
    处理 GEO 审核报告查询

    Args:
        spec: 工具规格
        context: 执行上下文
        input_data: 输入数据

    Returns:
        工具执行结果
    """
    start_time = time.time()

    try:
        property_url = input_data.get("property_url", "")

        # 尝试查询 GEO 审核数据
        try:
            from backend.services.geo_report_service import GeoReportService

            report_service = GeoReportService(user_id=context.user_id)

            # 获取最近的审核报告
            reports = await report_service.get_recent_reports(
                property_url=property_url or None,
                limit=1
            )

            if reports:
                latest_report = reports[0]
                return ToolResult(
                    success=True,
                    data={
                        "type": "geo_audit",
                        "report_id": latest_report.get("id"),
                        "property_url": latest_report.get("property_url", ""),
                        "overall_score": latest_report.get("overall_score", 0),
                        "scores": latest_report.get("scores", {}),
                        "issues": latest_report.get("issues", [])[:5],
                        "created_at": latest_report.get("created_at"),
                        "message": f"GEO 评分: {latest_report.get('overall_score', 0)}/100"
                    },
                    execution_time_ms=int((time.time() - start_time) * 1000)
                )
        except Exception as e:
            logger.warning(f"GEO 审核报告查询失败: {e}")

        # 无数据时返回空态引导
        return ToolResult(
            success=True,
            data={
                "type": "geo_audit",
                "available": False,
                "message": "尚未生成 GEO 审核报告。请先对您的网站进行 GEO 审核，了解品牌在 AI 搜索中的表现。",
                "setup_path": "/geo/audit",
                "setup_suggestion": {
                    "label": "前往 GEO 审核",
                    "action": "navigate",
                    "path": "/geo/audit"
                }
            },
            execution_time_ms=int((time.time() - start_time) * 1000)
        )

    except Exception as e:
        logger.error(f"GEO 审核读取工具执行失败: {e}")
        return ToolResult(
            success=False,
            error=str(e),
            error_code="GEO_AUDIT_ERROR",
            execution_time_ms=int((time.time() - start_time) * 1000)
        )
