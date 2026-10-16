"""
功能能力查询工具

返回 Agent 可用的能力和配置引导。
"""
import logging
import time
from typing import Dict, Any

from ..tool_registry import AgentToolSpec, AgentToolContext, ToolResult

logger = logging.getLogger(__name__)


# Agent 能力列表
AGENT_CAPABILITIES = [
    {
        "id": "product.navigate",
        "name": "产品导航",
        "description": "快速打开产品的各个功能页面",
        "examples": ["帮我打开 SEO 分析", "去设置页面", "我想看看内容库"],
        "icon": "compass"
    },
    {
        "id": "seo.query",
        "name": "SEO 数据查询",
        "description": "查询 Google Search Console 数据，了解网站流量和排名",
        "examples": ["本周流量多少？", "哪些关键词排名下降了？", "最近 SEO 表现如何"],
        "icon": "chart-line"
    },
    {
        "id": "seo.quick_win",
        "name": "Quick-Win 优化建议",
        "description": "获取快速优化的机会建议",
        "examples": ["有什么 SEO 优化建议？", "哪些关键词可以快速提升？"],
        "icon": "lightning"
    },
    {
        "id": "geo.audit",
        "name": "GEO 审核报告",
        "description": "查看品牌在 AI 搜索中的表现评分",
        "examples": ["我的 GEO 评分是多少？", "最近的审核报告怎么样？"],
        "icon": "badge-check"
    },
    {
        "id": "content.create_preview",
        "name": "内容创作预览",
        "description": "AI 生成内容草稿预览（不保存）",
        "examples": ["帮我写一篇关于 AI 的文章", "生成一个产品介绍"],
        "icon": "file-text"
    },
]

# 配置缺口检查
CONFIG_CHECKS = [
    {
        "id": "ai_model",
        "name": "AI 模型配置",
        "check": "检查是否已配置 AI 模型",
        "path": "/settings/models",
        "required": True
    },
    {
        "id": "gsc",
        "name": "Google Search Console",
        "check": "检查是否已绑定 GSC",
        "path": "/settings/seo",
        "required": False
    },
    {
        "id": "brand",
        "name": "品牌档案",
        "check": "检查是否已创建品牌档案",
        "path": "/geo/brands",
        "required": False
    },
]


async def handle_capabilities_read(
    spec: AgentToolSpec,
    context: AgentToolContext,
    input_data: Dict[str, Any]
) -> ToolResult:
    """
    处理能力查询

    Args:
        spec: 工具规格
        context: 执行上下文
        input_data: 输入数据

    Returns:
        工具执行结果
    """
    start_time = time.time()

    try:
        # 检查用户配置状态
        missing_configs = []

        # 检查 AI 模型
        try:
            from backend.services.ai_model_manager import AIModelManager
            model_manager = AIModelManager()
            await model_manager.initialize()
            if not model_manager.adapters:
                missing_configs.append({
                    "id": "ai_model",
                    "name": "AI 模型配置",
                    "path": "/settings/models",
                    "message": "尚未配置 AI 模型，Agent 无法生成内容"
                })
        except Exception:
            missing_configs.append({
                "id": "ai_model",
                "name": "AI 模型配置",
                "path": "/settings/models",
                "message": "AI 模型初始化失败，请检查配置"
            })

        # 检查 GSC
        try:
            from backend.models.db_models import UserConfig
            from backend.core.database import get_db

            async for db in get_db():
                result = await db.execute(
                    "SELECT config_value FROM user_config WHERE user_id = ? AND config_key = 'gsc_property_url'",
                    (context.user_id,)
                )
                row = result.fetchone()
                if not row:
                    missing_configs.append({
                        "id": "gsc",
                        "name": "Google Search Console",
                        "path": "/settings/seo",
                        "message": "尚未绑定 GSC，无法查询 SEO 数据"
                    })
                break
        except Exception:
            pass  # 配置检查失败不阻塞

        # 组装响应
        return ToolResult(
            success=True,
            data={
                "type": "capabilities",
                "capabilities": AGENT_CAPABILITIES,
                "usage_tips": [
                    "• 直接告诉我您想做什么，我会帮您导航到相应功能",
                    "• 询问 SEO 数据前，请先确保已绑定 Google Search Console",
                    "• 内容生成结果仅供预览，如需保存请使用「保存草稿」功能",
                ],
                "missing_configs": missing_configs,
                "message": f"我可以帮助您完成以下任务：\n" +
                          "\n".join([f"• **{c['name']}**：{c['description']}" for c in AGENT_CAPABILITIES[:3]]) +
                          ("\n\n⚠️ 部分功能需要配置才能使用" if missing_configs else "")
            },
            execution_time_ms=int((time.time() - start_time) * 1000)
        )

    except Exception as e:
        logger.error(f"能力查询工具执行失败: {e}")
        return ToolResult(
            success=False,
            error=str(e),
            error_code="CAPABILITIES_ERROR",
            execution_time_ms=int((time.time() - start_time) * 1000)
        )
