"""
Agent 智能助手服务

模块结构：
- runtime.py: Agent 请求编排生命周期
- intent_router.py: 规则 + LLM 意图路由
- policy_engine.py: 权限、风险、确认策略
- tool_registry.py: 工具注册与查找
- tool_executor.py: 超时、幂等、审计
- response_composer.py: 统一消息 DTO
- session_service.py: 会话和消息仓储
- tools/: 工具实现
"""
from .runtime import AgentRuntime, AgentRequest, AgentResponse
from .intent_router import IntentRouter
from .tool_registry import ToolRegistry, get_tool_registry
from .session_service import SessionService

__all__ = [
    "AgentRuntime",
    "AgentRequest",
    "AgentResponse",
    "IntentRouter",
    "ToolRegistry",
    "get_tool_registry",
    "SessionService",
]
