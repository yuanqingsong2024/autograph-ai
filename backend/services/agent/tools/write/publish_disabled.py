"""
content.publish@v1 关闭路径（架构 7.3）

flag 默认关闭，关闭时：
- 不创建可执行确认项
- 不调用任何 Publisher
- 返回 AGENT_ACTION_DISABLED + 引导"保存草稿/手动发布"
- 即使客户端伪造确认请求，也必须在确认 API 执行前再次拒绝
"""
import logging
import time
from typing import Dict, Any

from ...tool_registry import AgentToolSpec, AgentToolContext, ToolResult

logger = logging.getLogger(__name__)


async def handle_publish_disabled(
    spec: AgentToolSpec,
    context: AgentToolContext,
    input_data: Dict[str, Any]
) -> ToolResult:
    """
    content.publish 关闭路径处理器

    无论 flag 状态如何，handler 都先检查 flag（fail-closed）。
    """
    from ...feature_flags import FeatureFlag
    from ...error_codes import AgentErrorCode

    start_time = time.time()

    # flag 检查（fail-closed）
    if not FeatureFlag.publish_enabled():
        return ToolResult(
            success=False,
            error="发布功能当前未启用（默认关闭），请使用「保存草稿」或手动到内容库发布",
            error_code=AgentErrorCode.ACTION_DISABLED,
            execution_time_ms=int((time.time() - start_time) * 1000)
        )

    # 理论上 flag 开启后才会执行到这里，但当前不实现真实发布逻辑
    # flag 开启前必须另行完成角色权限、平台授权、发布摘要、二次文本确认和部分成功重试方案
    return ToolResult(
        success=False,
        error="发布功能尚未完成实现（flag 开启需要安全评审）",
        error_code=AgentErrorCode.ACTION_FAILED,
        execution_time_ms=int((time.time() - start_time) * 1000)
    )
