"""Autograph.ai Skills 系统 - 渐进式上下文加载框架。"""

from .loader import SkillLoader
from .registry import SkillRegistry
from .types import (
    Skill,
    SkillMetadata,
    SkillReference,
    SkillExecutionResult,
    LoadLevel,
)
from .skill_workflow_executor import SkillWorkflowExecutor, get_skill_executor
from .dynamic_skill_manager import (
    DynamicSkillManager,
    DynamicSkill,
    get_dynamic_skill_manager,
)
from .token_tracker import (
    TokenTracker,
    TokenRecord,
    TokenStatistics,
    get_token_tracker,
)
from .content_compressor import (
    ContentCompressor,
    ContentType,
    CompressionResult,
    SmartCompressor,
)
from .multi_agent_orchestrator import (
    MultiAgentOrchestrator,
    AgentTask,
    TaskResult,
    CollaborationResult,
    ExecutionMode,
    TaskStatus,
    MessageBus,
    ResultAggregator,
    get_orchestrator,
)

__all__ = [
    # 核心
    "SkillLoader",
    "SkillRegistry",
    "SkillWorkflowExecutor",
    "get_skill_executor",
    # 类型
    "Skill",
    "SkillMetadata",
    "SkillReference",
    "SkillExecutionResult",
    "LoadLevel",
    # 动态加载
    "DynamicSkillManager",
    "DynamicSkill",
    "get_dynamic_skill_manager",
    # Token 追踪
    "TokenTracker",
    "TokenRecord",
    "TokenStatistics",
    "get_token_tracker",
    # 压缩器
    "ContentCompressor",
    "ContentType",
    "CompressionResult",
    "SmartCompressor",
    # Multi-Agent
    "MultiAgentOrchestrator",
    "AgentTask",
    "TaskResult",
    "CollaborationResult",
    "ExecutionMode",
    "TaskStatus",
    "MessageBus",
    "ResultAggregator",
    "get_orchestrator",
]
