"""
SEO 只读工具
"""
import logging
import time
from typing import Dict, Any, Optional

from ..tool_registry import AgentToolSpec, AgentToolContext, ToolResult

logger = logging.getLogger(__name__)


async def handle_seo_gsc_read(
    spec: AgentToolSpec,
    context: AgentToolContext,
    input_data: Dict[str, Any]
) -> ToolResult:
    """
    处理 GSC 性能查询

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
        time_range = input_data.get("time_range", "28d")
        dimensions = input_data.get("dimensions", ["query"])

        # 尝试查询 GSC 数据
        try:
            from backend.services.google_search_console import GoogleSearchConsoleService

            gsc_service = GoogleSearchConsoleService(user_id=context.user_id)

            # 获取性能数据
            data = await gsc_service.get_performance_data(
                property_url=property_url or None,
                days=int(time_range.replace("d", "")) if time_range.endswith("d") else 28
            )

            if data:
                return ToolResult(
                    success=True,
                    data={
                        "type": "seo_performance",
                        "time_range": time_range,
                        "summary": {
                            "clicks": data.get("total_clicks", 0),
                            "impressions": data.get("total_impressions", 0),
                            "ctr": data.get("average_ctr", 0),
                            "position": data.get("average_position", 0),
                        },
                        "top_queries": data.get("top_queries", [])[:10],
                        "message": f"在最近 {time_range} 内，您的网站共获得 {data.get('total_clicks', 0)} 次点击，{data.get('total_impressions', 0)} 次曝光。"
                    },
                    execution_time_ms=int((time.time() - start_time) * 1000)
                )
        except Exception as e:
            logger.warning(f"GSC 数据查询失败: {e}")

        # 无数据时返回空态引导
        return ToolResult(
            success=True,
            data={
                "type": "seo_performance",
                "available": False,
                "message": "尚未配置 Google Search Console 数据。请前往「设置 > SEO 配置」绑定您的 GSC 属性，即可查看 SEO 性能数据。",
                "setup_path": "/settings/seo",
                "setup_suggestion": {
                    "label": "前往 SEO 设置",
                    "action": "navigate",
                    "path": "/settings/seo"
                }
            },
            execution_time_ms=int((time.time() - start_time) * 1000)
        )

    except Exception as e:
        logger.error(f"GSC 读取工具执行失败: {e}")
        return ToolResult(
            success=False,
            error=str(e),
            error_code="GSC_READ_ERROR",
            execution_time_ms=int((time.time() - start_time) * 1000)
        )


async def handle_seo_quick_win_read(
    spec: AgentToolSpec,
    context: AgentToolContext,
    input_data: Dict[str, Any]
) -> ToolResult:
    """
    处理 Quick-Win 分析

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

        # 尝试查询 Quick-Win 数据
        try:
            from backend.services.quick_win_detector import QuickWinDetector

            detector = QuickWinDetector(user_id=context.user_id)
            quick_wins = await detector.detect(
                property_url=property_url or None,
                limit=5
            )

            if quick_wins:
                return ToolResult(
                    success=True,
                    data={
                        "type": "seo_quick_wins",
                        "opportunities": [
                            {
                                "keyword": w.get("keyword", ""),
                                "current_position": w.get("current_position", 0),
                                "potential_position": w.get("potential_position", 0),
                                "action": w.get("suggestion", ""),
                            }
                            for w in quick_wins
                        ],
                        "message": f"发现 {len(quick_wins)} 个快速优化机会！"
                    },
                    execution_time_ms=int((time.time() - start_time) * 1000)
                )
        except Exception as e:
            logger.warning(f"Quick-Win 检测失败: {e}")

        # 无数据时返回空态引导
        return ToolResult(
            success=True,
            data={
                "type": "seo_quick_wins",
                "available": False,
                "message": "尚未配置关键词追踪数据。请先在「关键词研究」中添加您要追踪的关键词。",
                "setup_path": "/seo/keywords",
                "setup_suggestion": {
                    "label": "前往关键词研究",
                    "action": "navigate",
                    "path": "/seo/keywords"
                }
            },
            execution_time_ms=int((time.time() - start_time) * 1000)
        )

    except Exception as e:
        logger.error(f"Quick-Win 读取工具执行失败: {e}")
        return ToolResult(
            success=False,
            error=str(e),
            error_code="QUICK_WIN_ERROR",
            execution_time_ms=int((time.time() - start_time) * 1000)
        )
