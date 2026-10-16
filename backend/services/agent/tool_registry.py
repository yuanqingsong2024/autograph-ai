"""
ToolRegistry - 工具注册与查找

白名单工具元数据注册表，不接受运行时动态注册。
"""
from __future__ import annotations

import logging
from typing import Dict, List, Optional, Callable, Any, Protocol
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class ToolCategory(str, Enum):
    """工具分类"""
    NAVIGATION = "navigation"
    SEO = "seo"
    GEO = "geo"
    CONTENT = "content"
    CITATION = "citation"
    SCHEMA = "schema"
    HELP = "help"


class RiskLevel(str, Enum):
    """风险等级"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ConfirmationType(str, Enum):
    """确认类型"""
    NEVER = "never"      # 从不需确认（只读工具）
    ON_WRITE = "on_write"  # 写入时确认
    ALWAYS = "always"    # 始终确认


@dataclass
class AgentToolSpec:
    """工具规格定义"""
    id: str                      # 工具唯一标识，如 "seo.gsc.performance.read@v1"
    name: str                    # 工具名称
    description: str             # 工具描述
    category: ToolCategory       # 分类
    read_only: bool = True       # 是否只读
    risk_level: RiskLevel = RiskLevel.LOW  # 风险等级
    input_schema: Dict[str, Any] = field(default_factory=dict)   # 输入 schema
    output_schema: Dict[str, Any] = field(default_factory=dict)  # 输出 schema
    required_scopes: List[str] = field(default_factory=list)     # 需要的权限范围
    quota_feature: Optional[str] = None   # 配额特性
    timeout_ms: int = 30000      # 超时毫秒
    idempotency_required: bool = True     # 是否需要幂等
    confirmation: ConfirmationType = ConfirmationType.NEVER  # 确认类型


@dataclass
class AgentToolContext:
    """工具执行上下文"""
    user_id: int
    organization_id: Optional[int] = None
    session_id: str = ""
    route_path: Optional[str] = None
    request_id: str = ""
    confirmed: bool = False
    timezone: str = "Asia/Shanghai"


@dataclass
class ToolResult:
    """工具执行结果"""
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    error_code: Optional[str] = None
    execution_time_ms: int = 0


class ToolHandler(Protocol):
    """工具处理器协议"""
    async def __call__(self, spec: AgentToolSpec, context: AgentToolContext, input_data: Dict[str, Any]) -> ToolResult:
        ...


class ToolRegistry:
    """工具注册表"""

    _instance: Optional["ToolRegistry"] = None

    def __init__(self):
        self._tools: Dict[str, AgentToolSpec] = {}
        self._handlers: Dict[str, ToolHandler] = {}
        self._initialized = False

    @classmethod
    def get_instance(cls) -> "ToolRegistry":
        """获取单例"""
        if cls._instance is None:
            cls._instance = ToolRegistry()
        return cls._instance

    def register_tool(self, spec: AgentToolSpec, handler: ToolHandler) -> None:
        """
        注册工具

        Args:
            spec: 工具规格
            handler: 工具处理器
        """
        if spec.id in self._tools:
            logger.warning(f"工具 {spec.id} 已存在，将被覆盖")

        self._tools[spec.id] = spec
        self._handlers[spec.id] = handler
        logger.info(f"注册工具: {spec.id} ({spec.name})")

    def get_tool(self, tool_id: str) -> Optional[AgentToolSpec]:
        """获取工具规格"""
        return self._tools.get(tool_id)

    def get_handler(self, tool_id: str) -> Optional[ToolHandler]:
        """获取工具处理器"""
        return self._handlers.get(tool_id)

    def list_tools(
        self,
        category: Optional[ToolCategory] = None,
        read_only: Optional[bool] = None,
    ) -> List[AgentToolSpec]:
        """
        列出工具

        Args:
            category: 按分类过滤
            read_only: 按只读过滤

        Returns:
            工具规格列表
        """
        tools = list(self._tools.values())

        if category is not None:
            tools = [t for t in tools if t.category == category]

        if read_only is not None:
            tools = [t for t in tools if t.read_only == read_only]

        return tools

    def get_tools_for_llm(self) -> List[Dict[str, Any]]:
        """
        获取供 LLM 使用工具列表

        只返回描述和 schema，不返回内部路径、SQL 或凭据。
        """
        return [
            {
                "id": tool.id,
                "name": tool.name,
                "description": tool.description,
                "category": tool.category.value,
                "input_schema": tool.input_schema,
            }
            for tool in self._tools.values()
        ]

    def initialize_mvp_tools(self) -> None:
        """初始化 MVP 工具集"""
        from .tools.navigation import handle_navigate
        from .tools.seo_read import handle_seo_gsc_read, handle_seo_quick_win_read
        from .tools.geo_read import handle_geo_audit_read
        from .tools.content_preview import handle_content_preview
        from .tools.help import handle_capabilities_read

        # 产品导航工具
        self.register_tool(
            AgentToolSpec(
                id="product.navigate@v1",
                name="产品导航",
                description="将用户意图映射到产品路由，生成导航建议",
                category=ToolCategory.NAVIGATION,
                read_only=True,
                risk_level=RiskLevel.LOW,
                input_schema={
                    "type": "object",
                    "properties": {
                        "target": {"type": "string", "description": "目标页面或功能"}
                    },
                    "required": ["target"]
                },
            ),
            handle_navigate
        )

        # GSC 性能读取工具
        self.register_tool(
            AgentToolSpec(
                id="seo.gsc.performance.read@v1",
                name="GSC 性能查询",
                description="读取用户的 Google Search Console 性能数据（点击、曝光、排名）",
                category=ToolCategory.SEO,
                read_only=True,
                risk_level=RiskLevel.LOW,
                input_schema={
                    "type": "object",
                    "properties": {
                        "property_url": {"type": "string", "description": "GSC 属性 URL"},
                        "time_range": {"type": "string", "description": "时间范围：7d, 28d, 90d"},
                        "dimensions": {"type": "array", "description": "维度：query, page, country"}
                    }
                },
            ),
            handle_seo_gsc_read
        )

        # Quick-Win 读取工具
        self.register_tool(
            AgentToolSpec(
                id="seo.quick_win.read@v1",
                name="Quick-Win 分析",
                description="读取用户配置的关键词的快速优化机会",
                category=ToolCategory.SEO,
                read_only=True,
                risk_level=RiskLevel.LOW,
                input_schema={
                    "type": "object",
                    "properties": {
                        "property_url": {"type": "string", "description": "GSC 属性 URL"}
                    }
                },
            ),
            handle_seo_quick_win_read
        )

        # GEO 审核读取工具
        self.register_tool(
            AgentToolSpec(
                id="geo.audit.latest.read@v1",
                name="GEO 审核报告",
                description="读取用户最近的 GEO 审核报告和评分",
                category=ToolCategory.GEO,
                read_only=True,
                risk_level=RiskLevel.LOW,
                input_schema={
                    "type": "object",
                    "properties": {
                        "property_url": {"type": "string", "description": "网站 URL"}
                    }
                },
            ),
            handle_geo_audit_read
        )

        # 内容预览工具
        self.register_tool(
            AgentToolSpec(
                id="content.generate.preview@v1",
                name="内容预览生成",
                description="通过 AI 模型生成临时内容预览，不保存到数据库",
                category=ToolCategory.CONTENT,
                read_only=True,
                risk_level=RiskLevel.MEDIUM,
                input_schema={
                    "type": "object",
                    "properties": {
                        "topic": {"type": "string", "description": "内容主题"},
                        "platform": {"type": "string", "description": "目标平台"},
                        "style": {"type": "string", "description": "写作风格"},
                        "word_count": {"type": "integer", "description": "目标字数"}
                    },
                    "required": ["topic"]
                },
            ),
            handle_content_preview
        )

        # 能力读取工具
        self.register_tool(
            AgentToolSpec(
                id="help.capabilities.read@v1",
                name="功能能力查询",
                description="返回 Agent 可用的能力和配置引导",
                category=ToolCategory.HELP,
                read_only=True,
                risk_level=RiskLevel.LOW,
                input_schema={
                    "type": "object",
                    "properties": {}
                },
            ),
            handle_capabilities_read
        )

        # P1 写工具
        from .tools.write import (
            handle_save_draft,
            handle_start_tracking,
            handle_publish_disabled,
        )

        self.register_tool(
            AgentToolSpec(
                id="content.save_draft@v1",
                name="保存内容草稿",
                description="将生成的内容保存为草稿（不发布）",
                category=ToolCategory.CONTENT,
                read_only=False,
                risk_level=RiskLevel.MEDIUM,
                confirmation=ConfirmationType.ON_WRITE,
                idempotency_required=True,
                input_schema={
                    "type": "object",
                    "properties": {
                        "title": {"type": "string", "description": "草稿标题"},
                        "content": {"type": "string", "description": "正文"},
                        "platform": {"type": "string", "description": "目标平台"},
                        "content_type": {"type": "string", "description": "内容类型"},
                        "brand_id": {"type": "integer", "description": "品牌档案 ID"},
                    },
                    "required": ["title", "content"],
                },
            ),
            handle_save_draft,
        )

        self.register_tool(
            AgentToolSpec(
                id="citation.start_tracking@v1",
                name="创建引用追踪",
                description="为品牌/URL/关键词创建 AI 引用追踪",
                category=ToolCategory.CITATION,
                read_only=False,
                risk_level=RiskLevel.HIGH,
                confirmation=ConfirmationType.ON_WRITE,
                idempotency_required=True,
                input_schema={
                    "type": "object",
                    "properties": {
                        "target_name": {"type": "string", "description": "品牌或目标名"},
                        "target_url": {"type": "string", "description": "目标 URL"},
                        "keywords": {"type": "array", "description": "关键词列表"},
                        "brand_id": {"type": "integer", "description": "品牌档案 ID"},
                        "platforms": {"type": "array", "description": "AI 平台列表"},
                        "schedule": {"type": "string", "description": "扫描计划"},
                    },
                },
            ),
            handle_start_tracking,
        )

        self.register_tool(
            AgentToolSpec(
                id="content.publish@v1",
                name="发布内容",
                description="发布内容到外部平台（默认关闭，fail-closed）",
                category=ToolCategory.CONTENT,
                read_only=False,
                risk_level=RiskLevel.CRITICAL,
                confirmation=ConfirmationType.ALWAYS,
                idempotency_required=True,
                input_schema={
                    "type": "object",
                    "properties": {
                        "draft_id": {"type": "integer", "description": "草稿 ID"},
                        "platform": {"type": "string", "description": "发布平台"},
                    },
                    "required": ["draft_id"],
                },
            ),
            handle_publish_disabled,
        )

        self._initialized = True
        logger.info(f"MVP 工具初始化完成，共 {len(self._tools)} 个工具")


def get_tool_registry() -> ToolRegistry:
    """获取工具注册表单例"""
    registry = ToolRegistry.get_instance()
    if not registry._initialized:
        registry.initialize_mvp_tools()
    return registry
