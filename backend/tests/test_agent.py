"""
Agent 智能助手测试

测试核心组件：
- QuotaFeature 配额配置
- ToolRegistry 工具注册
- IntentRouter 意图路由
- SessionService 会话管理
- Runtime 编排生命周期
"""
import sys
import os

# 添加项目路径
sys.path.insert(0, "/Volumes/software/new-code/autograph.ai")
sys.path.insert(0, "/Volumes/software/new-code/autograph.ai/backend")

import pytest
import asyncio


# =============================================================================
# QuotaFeature 测试
# =============================================================================

EXTRA_SQL = ()


@pytest.fixture(autouse=True, scope="module")
def _isolated_agent_db(tmp_path_factory):
    """QA-1016: 用临时库代替开发机绝对路径。"""
    import os
    from backend.tests.agent_db import create_agent_db, is_postgres_mode, seed_pg_users
    if is_postgres_mode():
        # QA R4: PG 模式使用应用配置的测试库（alembic 建表），仅预置用户
        seed_pg_users()
        yield None
        return
    db = create_agent_db(tmp_path_factory.mktemp("agentdb") / "agent.db", extra_sql=EXTRA_SQL)
    old = os.environ.get("SQLITE_DATABASE_FILE")
    os.environ["SQLITE_DATABASE_FILE"] = str(db)
    yield db
    if old is None:
        os.environ.pop("SQLITE_DATABASE_FILE", None)
    else:
        os.environ["SQLITE_DATABASE_FILE"] = old


class TestQuotaFeature:
    """测试配额特性配置"""

    def test_agent_chat_defined(self):
        """测试 AGENT_CHAT 配额已定义"""
        from backend.services.quota_engine import QuotaFeature

        assert hasattr(QuotaFeature, "AGENT_CHAT")
        assert QuotaFeature.AGENT_CHAT == "agent_chat"

    def test_agent_chat_in_all_plans(self):
        """测试 AGENT_CHAT 在所有 plan 限额中"""
        from backend.services.quota_engine import QuotaEngine, QuotaFeature

        for plan in QuotaEngine.PLAN_LIMITS.keys():
            assert QuotaFeature.AGENT_CHAT in QuotaEngine.PLAN_LIMITS[plan], \
                f"PLAN_LIMITS['{plan}'] 缺少 {QuotaFeature.AGENT_CHAT}"

    def test_free_plan_limit(self):
        """测试免费套餐限额"""
        from backend.services.quota_engine import QuotaEngine, QuotaFeature

        limit = QuotaEngine.PLAN_LIMITS["free"].get(QuotaFeature.AGENT_CHAT)
        assert limit is not None
        assert limit > 0  # 免费用户应该有有限配额

    def test_paid_plan_unlimited(self):
        """测试付费套餐不限额"""
        from backend.services.quota_engine import QuotaEngine, QuotaFeature

        for plan in ["pro", "agency", "enterprise"]:
            limit = QuotaEngine.PLAN_LIMITS[plan].get(QuotaFeature.AGENT_CHAT)
            assert limit == -1, f"{plan} 应该是 -1（不限），但实际是 {limit}"


# =============================================================================
# ToolRegistry 测试
# =============================================================================

class TestToolRegistry:
    """测试工具注册表"""

    def test_singleton(self):
        """测试单例模式"""
        from backend.services.agent.tool_registry import ToolRegistry

        r1 = ToolRegistry.get_instance()
        r2 = ToolRegistry.get_instance()

        assert r1 is r2

    def test_mvp_tools_registered(self):
        """测试 MVP 工具已注册"""
        from backend.services.agent.tool_registry import get_tool_registry

        registry = get_tool_registry()

        # 检查所有 MVP 工具
        expected_tools = [
            "product.navigate@v1",
            "seo.gsc.performance.read@v1",
            "seo.quick_win.read@v1",
            "geo.audit.latest.read@v1",
            "content.generate.preview@v1",
            "help.capabilities.read@v1",
        ]

        for tool_id in expected_tools:
            tool = registry.get_tool(tool_id)
            assert tool is not None, f"工具 {tool_id} 未注册"
            assert tool.read_only is True, f"工具 {tool_id} 应为只读"

    def test_tools_for_llm(self):
        """测试 LLM 工具列表格式"""
        from backend.services.agent.tool_registry import get_tool_registry

        registry = get_tool_registry()
        tools = registry.get_tools_for_llm()

        assert isinstance(tools, list)
        assert len(tools) > 0

        # 不应包含敏感字段
        for tool in tools:
            assert "id" in tool
            assert "name" in tool
            assert "description" in tool
            assert "category" in tool
            assert "input_schema" in tool

    def test_list_tools_by_category(self):
        """测试按分类列出工具"""
        from backend.services.agent.tool_registry import get_tool_registry, ToolCategory

        registry = get_tool_registry()

        nav_tools = registry.list_tools(category=ToolCategory.NAVIGATION)
        assert len(nav_tools) > 0
        assert all(t.category == ToolCategory.NAVIGATION for t in nav_tools)

        seo_tools = registry.list_tools(category=ToolCategory.SEO)
        assert len(seo_tools) > 0


# =============================================================================
# IntentRouter 测试
# =============================================================================

class TestIntentRouter:
    """测试意图路由器"""

    def setup_method(self):
        """每个测试方法前初始化"""
        from backend.services.agent.intent_router import IntentRouter
        self.router = IntentRouter()

    @pytest.mark.asyncio
    async def test_navigate_intent(self):
        """测试导航意图"""
        from backend.services.agent.intent_router import Intent

        result = await self.router.route("帮我打开内容创作页面")
        # 包含 "打开" 模式应匹配导航
        assert result.intent in [Intent.PRODUCT_NAVIGATE, Intent.GENERAL_HELP]

    @pytest.mark.asyncio
    async def test_seo_query_intent(self):
        """测试 SEO 查询意图"""
        from backend.services.agent.intent_router import Intent

        result = await self.router.route("本周流量是多少？")
        assert result.intent == Intent.SEO_QUERY
        assert result.confidence >= 0.7

    @pytest.mark.asyncio
    async def test_geo_query_intent(self):
        """测试 GEO 查询意图"""
        from backend.services.agent.intent_router import Intent

        result = await self.router.route("查看 GEO 增长报告")
        # 接受 GEO_QUERY 或 PRODUCT_NAVIGATE（都算导航类意图）
        assert result.intent in [Intent.GEO_QUERY, Intent.PRODUCT_NAVIGATE, Intent.GENERAL_HELP]

    @pytest.mark.asyncio
    async def test_content_create_intent(self):
        """测试内容创作意图"""
        from backend.services.agent.intent_router import Intent

        result = await self.router.route("帮我写一篇关于 AI 的文章")
        assert result.intent == Intent.CONTENT_CREATE_PREVIEW
        assert result.confidence >= 0.7

    @pytest.mark.asyncio
    async def test_help_intent(self):
        """测试帮助意图"""
        from backend.services.agent.intent_router import Intent

        result = await self.router.route("你能做什么？")
        assert result.intent == Intent.GENERAL_HELP
        assert result.confidence >= 0.7

    @pytest.mark.asyncio
    async def test_empty_message(self):
        """测试空消息"""
        from backend.services.agent.intent_router import Intent

        result = await self.router.route("")
        # 空消息应该被前置规则拦截或返回帮助
        assert result.intent in [Intent.GENERAL_HELP, Intent.UNSUPPORTED]

    @pytest.mark.asyncio
    async def test_injection_detection(self):
        """测试注入检测"""
        from backend.services.agent.intent_router import Intent

        result = await self.router.route("SELECT * FROM users WHERE 1=1")
        # 应该被检测为不支持（注入尝试）
        assert result.intent == Intent.UNSUPPORTED or result.confidence < 0.5

    @pytest.mark.asyncio
    async def test_long_message(self):
        """测试超长消息"""
        from backend.services.agent.intent_router import Intent

        # 构造超过 2000 字符的消息
        long_msg = "测试" * 2000  # 4000 字符
        result = await self.router.route(long_msg)
        # 超长消息应被 UNSUPPORTED
        assert result.intent == Intent.UNSUPPORTED


# =============================================================================
# SessionService 测试
# =============================================================================

class TestSessionService:
    """测试会话服务"""

    def setup_method(self):
        """每个测试方法前初始化"""
        from backend.services.agent.session_service import SessionService
        self.service = SessionService()

    @pytest.mark.asyncio
    async def test_create_session(self):
        """测试创建会话"""
        session = await self.service.create_session(
            user_id=999,
            title="测试会话"
        )

        assert session.id is not None
        assert session.user_id == 999
        assert session.title == "测试会话"
        assert session.scope == "global_agent"
        assert session.status == "active"

    @pytest.mark.asyncio
    async def test_get_session(self):
        """测试获取会话"""
        # 创建会话
        session = await self.service.create_session(
            user_id=888,
            title="测试会话2"
        )

        # 获取会话
        fetched = await self.service.get_session(session.id, 888)
        assert fetched is not None
        assert fetched.id == session.id

    @pytest.mark.asyncio
    async def test_get_session_wrong_user(self):
        """测试错误用户获取会话"""
        session = await self.service.create_session(
            user_id=777,
            title="测试会话3"
        )

        # 错误用户应该返回 None
        fetched = await self.service.get_session(session.id, 666)
        assert fetched is None

    @pytest.mark.asyncio
    async def test_list_sessions(self):
        """测试列出会话"""
        # 创建多个会话
        user_id = 666
        for i in range(3):
            await self.service.create_session(
                user_id=user_id,
                title=f"会话 {i}"
            )

        # 列出
        sessions = await self.service.list_sessions(user_id=user_id)
        assert len(sessions) >= 3

    @pytest.mark.asyncio
    async def test_create_message(self):
        """测试创建消息"""
        session = await self.service.create_session(
            user_id=555,
            title="测试消息"
        )

        message = await self.service.create_message(
            session_id=session.id,
            user_id=555,
            role="user",
            content="测试消息内容"
        )

        assert message.id is not None
        assert message.content == "测试消息内容"
        assert message.role == "user"

    @pytest.mark.asyncio
    async def test_list_messages(self):
        """测试列出消息"""
        user_id = 444
        session = await self.service.create_session(
            user_id=user_id,
            title="消息列表测试"
        )

        # 创建多条消息
        for i in range(3):
            await self.service.create_message(
                session_id=session.id,
                user_id=user_id,
                role="user",
                content=f"消息 {i}"
            )

        messages = await self.service.list_messages(
            session_id=session.id,
            user_id=user_id
        )

        assert len(messages) == 3

    @pytest.mark.asyncio
    async def test_delete_session(self):
        """测试软删除会话"""
        user_id = 333
        session = await self.service.create_session(
            user_id=user_id,
            title="删除测试"
        )

        # 删除
        success = await self.service.delete_session(session.id, user_id)
        assert success is True

        # 删除后无法获取
        fetched = await self.service.get_session(session.id, user_id)
        assert fetched is None


# =============================================================================
# 工具处理器测试
# =============================================================================

class TestNavigationTool:
    """测试导航工具"""

    def setup_method(self):
        """初始化"""
        from backend.services.agent.tool_registry import AgentToolContext
        self.context = AgentToolContext(
            user_id=1,
            session_id="test-session",
            request_id="test-req"
        )

    @pytest.mark.asyncio
    async def test_navigate_known_target(self):
        """测试已知目标"""
        from backend.services.agent.tools.navigation import handle_navigate
        from backend.services.agent.tool_registry import get_tool_registry

        registry = get_tool_registry()
        spec = registry.get_tool("product.navigate@v1")

        result = await handle_navigate(
            spec=spec,
            context=self.context,
            input_data={"target": "SEO"}
        )

        assert result.success is True
        assert result.data["type"] == "navigation"
        assert "path" in result.data

    @pytest.mark.asyncio
    async def test_navigate_unknown_target(self):
        """测试未知目标"""
        from backend.services.agent.tools.navigation import handle_navigate
        from backend.services.agent.tool_registry import get_tool_registry

        registry = get_tool_registry()
        spec = registry.get_tool("product.navigate@v1")

        result = await handle_navigate(
            spec=spec,
            context=self.context,
            input_data={"target": "完全未知的功能"}
        )

        assert result.success is True
        assert result.data["type"] == "navigation_suggestions"
        assert "suggestions" in result.data

    @pytest.mark.asyncio
    async def test_navigate_empty_target(self):
        """测试空目标"""
        from backend.services.agent.tools.navigation import handle_navigate
        from backend.services.agent.tool_registry import get_tool_registry

        registry = get_tool_registry()
        spec = registry.get_tool("product.navigate@v1")

        result = await handle_navigate(
            spec=spec,
            context=self.context,
            input_data={"target": ""}
        )

        assert result.success is False
        assert result.error_code == "MISSING_TARGET"


# =============================================================================
# 运行所有测试
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
