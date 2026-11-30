"""
功能能力查询工具

返回 Agent 可用的能力和配置引导。
"""
import logging
import os
import time
from typing import Dict, Any, Optional

from ..tool_registry import AgentToolSpec, AgentToolContext, ToolResult

logger = logging.getLogger(__name__)

# GSC 绑定状态判定使用的配置键（user_configs 表中按 user_id 存的属性配置）
GSC_PROPERTY_CONFIG_KEY = "gsc_property_url"


def _read_gsc_property_config(user_id: int) -> Optional[str]:
    """读取用户的 GSC 属性配置值（未配置返回 None）。

    AUTH-DEFECTS-01 / D-2 · B-1 + B-2：
    历史实现有两个独立失效点，任一即致死 ——
      1. `async for db in get_db()` 迭代**同步** generator（`backend/core/database.py`
         的 `get_db` 是普通 `def` + `yield`）⇒ TypeError；
      2. 把「裸字符串 + ?」直接交给 SQLAlchemy 2.0 的 `Session.execute`
         ⇒ ArgumentError（要求 `text()`），且 PG 里裸 `?` 是 JSONB 存在操作符，
         即便包上 `text()` 也不会被当作绑定参数。
    现在统一走项目自己的**方言安全路径** `db_manager.execute_query`
    （内部 `qmark_params.convert_qmarks()`，SQLite/PG 同一份 SQL 语义一致）。

    表名：`user_configs`（复数）—— 这是配置 API 真正读写的那张表
    （`backend/routers/config_modules/generic.py`）；`user_config`（单数）只由 ORM
    模型声明创建，运行时无任何写入方，读它恒为空 ⇒ 会把「已绑定」误判成未绑定。
    """
    from backend.core.database_config import db_manager

    rows = db_manager.execute_query(
        "SELECT config_value FROM user_configs "
        "WHERE user_id = ? AND config_key = ? LIMIT 1",
        [user_id, GSC_PROPERTY_CONFIG_KEY],
    )
    if not rows:
        return None
    value = rows[0].get("config_value")
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def _has_gsc_token_file(user_id: int) -> bool:
    """用户是否已有 GSC OAuth 授权落盘（= 已完成绑定）。

    与 `/api/v1/gsc/status` 的口径一致（`get_gsc_client_safe` 亦以 token 文件存在为准）。
    路径查询用 `gsc_token_file_path`（纯函数、不建目录）：本检查是**只读**判定，
    不应因为读状态而产生任何写入（含 mkdir）。
    """
    from backend.services.google_search_console import gsc_token_file_path

    return os.path.exists(gsc_token_file_path(user_id))


def _is_gsc_bound(user_id: int) -> bool:
    """判定「GSC 是否已绑定」（AUTH-DEFECTS-01 / D-2 · B-4）。

    两个来源任一成立即视为已绑定：
      1. `user_configs` 中存在非空的 GSC 属性配置（显式配置过的属性 URL）；
      2. per-user GSC OAuth token 文件存在（授权完成，权威信号）。
    只读操作，不写任何用户数据。
    """
    if _read_gsc_property_config(user_id):
        return True
    return _has_gsc_token_file(user_id)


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
            if not _is_gsc_bound(context.user_id):
                missing_configs.append({
                    "id": "gsc",
                    "name": "Google Search Console",
                    "path": "/settings/seo",
                    "message": "尚未绑定 GSC，无法查询 SEO 数据"
                })
        except Exception as exc:
            # AUTH-DEFECTS-01 / D-2 · B-3：⛔ 不再 `except Exception: pass` 静默吞掉异常。
            # 只记录**脱敏**上下文（异常类型名）：异常消息可能内嵌 SQL 文本/DSN/凭据，
            # 一律不写进日志。
            logger.warning(
                "GSC 绑定状态检查失败，本次按未绑定处理（异常类型：%s）",
                type(exc).__name__,
            )
            missing_configs.append({
                "id": "gsc",
                "name": "Google Search Console",
                "path": "/settings/seo",
                "message": "尚未绑定 GSC，无法查询 SEO 数据"
            })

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
