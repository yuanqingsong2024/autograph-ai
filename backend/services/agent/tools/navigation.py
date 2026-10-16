"""
产品导航工具

将用户意图映射到产品路由。
"""
import logging
import time
from typing import Dict, Any

from ..tool_registry import AgentToolSpec, AgentToolContext, ToolResult

logger = logging.getLogger(__name__)

# 产品路由映射表
NAVIGATION_TARGETS = {
    # 仪表盘
    "dashboard": {"path": "/dashboard", "name": "仪表盘", "description": "查看数据概览和最近活动"},
    "首页": {"path": "/dashboard", "name": "仪表盘", "description": "查看数据概览和最近活动"},

    # 内容创作
    "creation": {"path": "/content/creation", "name": "内容创作", "description": "创建和编辑内容"},
    "创作": {"path": "/content/creation", "name": "内容创作", "description": "创建和编辑内容"},
    "写文章": {"path": "/content/creation", "name": "内容创作", "description": "创建和编辑内容"},
    "写内容": {"path": "/content/creation", "name": "内容创作", "description": "创建和编辑内容"},

    # 内容库
    "content": {"path": "/content", "name": "内容库", "description": "管理已创建的内容"},
    "内容库": {"path": "/content", "name": "内容库", "description": "管理已创建的内容"},

    # SEO
    "seo": {"path": "/seo", "name": "SEO 分析", "description": "查看 SEO 数据和优化建议"},
    "关键词": {"path": "/seo/keywords", "name": "关键词研究", "description": "关键词分析和追踪"},
    "流量": {"path": "/seo/dashboard", "name": "SEO 仪表盘", "description": "查看流量数据"},

    # GEO
    "geo": {"path": "/geo", "name": "GEO 增长", "description": "GEO 优化和品牌增长"},
    "geo增长": {"path": "/geo", "name": "GEO 增长", "description": "GEO 优化和品牌增长"},
    "品牌": {"path": "/geo/brands", "name": "品牌管理", "description": "管理品牌档案"},
    "引用": {"path": "/geo/citations", "name": "引用追踪", "description": "追踪品牌被引用情况"},
    "引用追踪": {"path": "/geo/citations", "name": "引用追踪", "description": "追踪品牌被引用情况"},

    # 审核
    "audit": {"path": "/geo/audit", "name": "网站审核", "description": "GEO 网站质量审核"},
    "审核": {"path": "/geo/audit", "name": "网站审核", "description": "GEO 网站质量审核"},

    # 设置
    "settings": {"path": "/settings", "name": "设置", "description": "配置账户和 API 设置"},
    "设置": {"path": "/settings", "name": "设置", "description": "配置账户和 API 设置"},
    "api": {"path": "/settings/api", "name": "API 设置", "description": "配置 AI 模型和 API"},

    # AI 模型
    "models": {"path": "/settings/models", "name": "AI 模型", "description": "配置 AI 模型"},
    "模型": {"path": "/settings/models", "name": "AI 模型", "description": "配置 AI 模型"},
}


async def handle_navigate(
    spec: AgentToolSpec,
    context: AgentToolContext,
    input_data: Dict[str, Any]
) -> ToolResult:
    """
    处理导航请求

    Args:
        spec: 工具规格
        context: 执行上下文
        input_data: 输入数据

    Returns:
        工具执行结果
    """
    start_time = time.time()

    try:
        target = input_data.get("target", "")

        if not target:
            return ToolResult(
                success=False,
                error="缺少目标参数",
                error_code="MISSING_TARGET",
                execution_time_ms=int((time.time() - start_time) * 1000)
            )

        # 标准化目标
        target_lower = target.lower().strip()

        # 查找匹配的路由
        matched_route = None
        for key, route in NAVIGATION_TARGETS.items():
            if key.lower() in target_lower or target_lower in key.lower():
                matched_route = route
                break

        # 如果没找到，返回建议菜单
        if not matched_route:
            suggestions = [
                {"id": "nav_dashboard", "label": "仪表盘", "path": "/dashboard"},
                {"id": "nav_creation", "label": "内容创作", "path": "/content/creation"},
                {"id": "nav_seo", "label": "SEO 分析", "path": "/seo"},
                {"id": "nav_geo", "label": "GEO 增长", "path": "/geo"},
                {"id": "nav_settings", "label": "设置", "path": "/settings"},
            ]

            return ToolResult(
                success=True,
                data={
                    "type": "navigation_suggestions",
                    "message": f"未找到「{target}」对应的功能页面，以下是可用功能：",
                    "suggestions": suggestions
                },
                execution_time_ms=int((time.time() - start_time) * 1000)
            )

        return ToolResult(
            success=True,
            data={
                "type": "navigation",
                "path": matched_route["path"],
                "name": matched_route["name"],
                "description": matched_route["description"],
                "message": f"好的，正在打开「{matched_route['name']}」"
            },
            execution_time_ms=int((time.time() - start_time) * 1000)
        )

    except Exception as e:
        logger.error(f"导航工具执行失败: {e}")
        return ToolResult(
            success=False,
            error=str(e),
            error_code="NAVIGATE_ERROR",
            execution_time_ms=int((time.time() - start_time) * 1000)
        )
