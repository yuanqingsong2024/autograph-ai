"""
Agent P1 测试

测试：
- FeatureFlag 开关
- IdempotencyCache 幂等键
- ConfirmationService 状态机
- 写工具 (save_draft, start_tracking)
- 二次确认 API
"""
import sys
import os
import time
import sqlite3
import uuid as uuidlib
from datetime import datetime, timedelta

sys.path.insert(0, "/Volumes/software/new-code/autograph.ai")
sys.path.insert(0, "/Volumes/software/new-code/autograph.ai/backend")

import pytest


# =============================================================================
# FeatureFlag 测试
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


class TestFeatureFlag:
    """测试功能开关"""

    def setup_method(self):
        """每个测试前清空缓存"""
        from backend.services.agent.feature_flags import FeatureFlag
        FeatureFlag.reset_cache()

    def test_actions_enabled_default(self):
        """测试 actions 默认关闭"""
        from backend.services.agent.feature_flags import FeatureFlag
        assert FeatureFlag.actions_enabled() is False

    def test_publish_enabled_default(self):
        """测试 publish 默认关闭"""
        from backend.services.agent.feature_flags import FeatureFlag
        assert FeatureFlag.publish_enabled() is False

    def test_save_draft_flag(self):
        """测试保存草稿开关"""
        from backend.services.agent.feature_flags import FeatureFlag
        assert FeatureFlag.save_draft_enabled() is False

    def test_citation_tracking_flag(self):
        """测试引用追踪开关"""
        from backend.services.agent.feature_flags import FeatureFlag
        assert FeatureFlag.citation_tracking_enabled() is False

    def test_confirmation_ttl_default(self):
        """测试确认 token 默认 TTL"""
        from backend.services.agent.feature_flags import FeatureFlag
        assert FeatureFlag.confirmation_ttl_seconds() == 300

    def test_max_actions_default(self):
        """测试单日上限默认 50"""
        from backend.services.agent.feature_flags import FeatureFlag
        assert FeatureFlag.max_actions_per_user_per_day() == 50

    def test_publish_requires_actions_enabled(self):
        """测试 publish 必须 actions 也开启"""
        from backend.services.agent.feature_flags import FeatureFlag
        # 即使单独设置 publish=true，没有 actions 也应该是 False
        os.environ["AGENT_CONTENT_PUBLISH_ENABLED"] = "true"
        FeatureFlag.reset_cache()
        assert FeatureFlag.publish_enabled() is False
        del os.environ["AGENT_CONTENT_PUBLISH_ENABLED"]


# =============================================================================
# IdempotencyCache 测试
# =============================================================================

class TestIdempotencyCache:
    """测试幂等键缓存"""

    def setup_method(self):
        from backend.services.agent.idempotency import get_idempotency_cache
        get_idempotency_cache().clear()

    def test_hash_key(self):
        """测试哈希键生成"""
        from backend.services.agent.idempotency import IdempotencyCache as IdempCache
        h1 = IdempCache.hash_key(1, "tool_a", "key1")
        h2 = IdempCache.hash_key(1, "tool_a", "key1")
        h3 = IdempCache.hash_key(1, "tool_a", "key2")
        h4 = IdempCache.hash_key(2, "tool_a", "key1")

        assert h1 == h2
        assert h1 != h3  # 不同 key
        assert h1 != h4  # 不同 user

    def test_set_and_get(self):
        """测试设置和获取"""
        from backend.services.agent.idempotency import get_idempotency_cache, IdempotencyCache as IdempCache
        cache = get_idempotency_cache()
        h = IdempCache.hash_key(1, "tool", "k1")

        assert cache.get(h) is None
        cache.set(h, {"result": "ok"}, user_id=1, tool_id="tool", confirmation_id="c1")
        cached = cache.get(h, user_id=1, tool_id="tool", confirmation_id="c1")
        assert cached is not None
        # cached 是 dict，包含 result, status, created_at
        assert cached["result"] == {"result": "ok"}
        assert cached["status"] == "success"

    def test_exists(self):
        """测试存在性检查"""
        from backend.services.agent.idempotency import get_idempotency_cache, IdempotencyCache as IdempCache
        cache = get_idempotency_cache()
        h = IdempCache.hash_key(1, "tool", "k1")

        assert cache.exists(h, user_id=1, tool_id="tool", confirmation_id="c1") is False
        cache.set(h, {"r": 1}, user_id=1, tool_id="tool", confirmation_id="c1")
        assert cache.exists(h, user_id=1, tool_id="tool", confirmation_id="c1") is True

    def test_clear(self):
        """测试清空"""
        from backend.services.agent.idempotency import get_idempotency_cache, IdempotencyCache as IdempCache
        cache = get_idempotency_cache()
        h = IdempCache.hash_key(1, "tool", "k1")
        cache.set(h, {"r": 1}, user_id=1, tool_id="tool", confirmation_id="c1")
        cache.clear()
        assert cache.get(h) is None

    def test_stats(self):
        """测试统计"""
        from backend.services.agent.idempotency import get_idempotency_cache, IdempotencyCache as IdempCache
        cache = get_idempotency_cache()
        h1 = IdempCache.hash_key(1, "tool", "k1")
        h2 = IdempCache.hash_key(1, "tool", "k2")
        cache.set(h1, {"r": 1}, user_id=1, tool_id="tool", confirmation_id="c1")
        cache.set(h2, {"r": 2}, user_id=1, tool_id="tool", confirmation_id="c2")
        stats = cache.stats()
        assert stats["total"] == 2
        assert stats["active"] == 2

    # =====================================================================
    # 跨键复用防护（Bug 修复）
    # =====================================================================

    def test_cross_confirmation_same_key_rejected(self):
        """跨 confirmation 同名键必须拒绝（修复 Bug）"""
        from backend.services.agent.idempotency import get_idempotency_cache, IdempotencyCache as IdempCache
        cache = get_idempotency_cache()

        same_key = "key-cross-conf"

        # 第一次：confirmation A 写入
        h_a = IdempCache.hash_key(1, "content.save_draft@v1", same_key)
        cache.set(h_a, {"r": "A"}, user_id=1, tool_id="content.save_draft@v1", confirmation_id="conf-a")

        # 第二次：confirmation B 用相同 key 查询 → 应被拒绝（返回 None）
        h_b = IdempCache.hash_key(1, "content.save_draft@v1", same_key)
        cached = cache.get(
            h_b,
            user_id=1,
            tool_id="content.save_draft@v1",
            confirmation_id="conf-b",
        )
        assert cached is None, "跨 confirmation 同名键必须被拒绝"

    def test_cross_user_same_key_rejected(self):
        """跨用户同名键必须拒绝"""
        from backend.services.agent.idempotency import get_idempotency_cache, IdempotencyCache as IdempCache
        cache = get_idempotency_cache()

        same_key = "key-cross-user"

        # 用户 1 写入
        h_1 = IdempCache.hash_key(1, "content.save_draft@v1", same_key)
        cache.set(h_1, {"r": "u1"}, user_id=1, tool_id="content.save_draft@v1", confirmation_id="conf-x")

        # 用户 2 用相同 key 查询
        h_2 = IdempCache.hash_key(2, "content.save_draft@v1", same_key)
        cached = cache.get(
            h_2,
            user_id=2,
            tool_id="content.save_draft@v1",
            confirmation_id="conf-x",
        )
        assert cached is None, "跨用户同名键必须被拒绝"

    def test_cross_tool_same_key_rejected(self):
        """跨工具同名键必须拒绝"""
        from backend.services.agent.idempotency import get_idempotency_cache, IdempotencyCache as IdempCache
        cache = get_idempotency_cache()

        same_key = "key-cross-tool"

        # 工具 A 写入
        h_a = IdempCache.hash_key(1, "content.save_draft@v1", same_key)
        cache.set(h_a, {"r": "draft"}, user_id=1, tool_id="content.save_draft@v1", confirmation_id="conf-y")

        # 工具 B 用相同 key 查询
        h_b = IdempCache.hash_key(1, "citation.start_tracking@v1", same_key)
        cached = cache.get(
            h_b,
            user_id=1,
            tool_id="citation.start_tracking@v1",
            confirmation_id="conf-y",
        )
        assert cached is None, "跨工具同名键必须被拒绝"

    def test_same_key_same_context_replay_allowed(self):
        """同名键在相同 context 下应允许重放（正常幂等）"""
        from backend.services.agent.idempotency import get_idempotency_cache, IdempotencyCache as IdempCache
        cache = get_idempotency_cache()

        same_key = "key-normal-replay"
        user_id = 1
        tool_id = "content.save_draft@v1"
        confirmation_id = "conf-same"

        # 第一次写入
        h = IdempCache.hash_key(user_id, tool_id, same_key)
        cache.set(h, {"r": "first"}, user_id=user_id, tool_id=tool_id, confirmation_id=confirmation_id)

        # 相同 context 重放
        cached = cache.get(
            h,
            user_id=user_id,
            tool_id=tool_id,
            confirmation_id=confirmation_id,
        )
        assert cached is not None
        assert cached["result"] == {"r": "first"}


# =============================================================================
# ConfirmationService 测试
# =============================================================================

class TestConfirmationService:
    """测试二次确认服务"""

    def setup_method(self):
        from backend.services.agent.confirmation_service import get_confirmation_service
        self.service = get_confirmation_service()
        self.user_id = 1
        self.session_id = self._create_test_session()
        # 清空幂等缓存
        from backend.services.agent.idempotency import get_idempotency_cache
        get_idempotency_cache().clear()

    def teardown_method(self):
        pass

    def _create_test_session(self):
        """创建测试会话"""
        from backend.tests.agent_db import connect_test_db
        conn = connect_test_db()
        cursor = conn.cursor()
        session_id = str(uuidlib.uuid4())
        now = datetime.now()
        cursor.execute("""
            INSERT INTO chat_sessions (id, user_id, title, scope, status, route_context, message_count, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (session_id, self.user_id, "P1 Test", "global_agent", "active", "{}", 0, now, now))
        conn.commit()
        conn.close()
        return session_id

    def test_create_confirmation(self):
        confirmation = self.service.create_confirmation(
            user_id=self.user_id,
            session_id=self.session_id,
            tool_id="content.save_draft@v1",
            tool_input={"title": "测试", "content": "内容"},
            risk_level="medium",
        )
        assert confirmation.id is not None
        assert confirmation.status == "pending"
        assert confirmation.risk_level == "medium"
        assert confirmation.tool_version == "v1"

    def test_get_confirmation(self):
        c = self.service.create_confirmation(
            user_id=self.user_id,
            session_id=self.session_id,
            tool_id="content.save_draft@v1",
            tool_input={"title": "测试"},
            risk_level="medium",
        )

        fetched = self.service.get_confirmation(c.id, self.user_id)
        assert fetched is not None
        assert fetched.id == c.id

    def test_get_confirmation_wrong_user(self):
        c = self.service.create_confirmation(
            user_id=self.user_id,
            session_id=self.session_id,
            tool_id="content.save_draft@v1",
            tool_input={"title": "测试"},
            risk_level="medium",
        )
        fetched = self.service.get_confirmation(c.id, 99999)
        assert fetched is None

    def test_confirm_and_execute(self):
        """测试原子确认（pending → executing）"""
        c = self.service.create_confirmation(
            user_id=self.user_id,
            session_id=self.session_id,
            tool_id="content.save_draft@v1",
            tool_input={"title": "测试", "content": "内容"},
            risk_level="medium",
        )

        result = self.service.confirm_and_execute(
            confirmation_id=c.id,
            user_id=self.user_id,
            tool_input={"title": "测试", "content": "内容"},
        )
        assert result["ok"] is True
        assert result["confirmation"]["tool_id"] == "content.save_draft@v1"

    def test_confirm_twice_should_fail(self):
        """同一 token 二次确认应失败（AGENT_CONFIRMATION_CONFLICT）"""
        from backend.services.agent.error_codes import AgentErrorCode

        c = self.service.create_confirmation(
            user_id=self.user_id,
            session_id=self.session_id,
            tool_id="content.save_draft@v1",
            tool_input={"title": "测试"},
            risk_level="medium",
        )

        r1 = self.service.confirm_and_execute(
            confirmation_id=c.id,
            user_id=self.user_id,
            tool_input={"title": "测试"},
        )
        # 第一次成功（pending → executing）
        assert r1["ok"] is True

        # 第二次：状态已消费（executing）→ AGENT_CONFIRMATION_CONFLICT
        r2 = self.service.confirm_and_execute(
            confirmation_id=c.id,
            user_id=self.user_id,
            tool_input={"title": "测试"},
        )
        assert r2["ok"] is False
        assert r2["error_code"] == AgentErrorCode.CONFIRMATION_CONFLICT

    def test_confirm_with_modified_input(self):
        """修改输入参数应被拒绝（AGENT_CONFIRMATION_CONFLICT）"""
        from backend.services.agent.error_codes import AgentErrorCode

        c = self.service.create_confirmation(
            user_id=self.user_id,
            session_id=self.session_id,
            tool_id="content.save_draft@v1",
            tool_input={"title": "原标题"},
            risk_level="medium",
        )

        r = self.service.confirm_and_execute(
            confirmation_id=c.id,
            user_id=self.user_id,
            tool_input={"title": "新标题"},
        )
        assert r["ok"] is False
        assert r["error_code"] == AgentErrorCode.CONFIRMATION_CONFLICT

    def test_cancel(self):
        c = self.service.create_confirmation(
            user_id=self.user_id,
            session_id=self.session_id,
            tool_id="content.save_draft@v1",
            tool_input={"title": "测试"},
            risk_level="medium",
        )

        result = self.service.cancel(
            confirmation_id=c.id,
            user_id=self.user_id,
        )
        assert result["ok"] is True

        # 取消后无法再使用
        r = self.service.confirm_and_execute(
            confirmation_id=c.id,
            user_id=self.user_id,
            tool_input={"title": "测试"},
        )
        assert r["ok"] is False

    def test_list_pending(self):
        for i in range(3):
            self.service.create_confirmation(
                user_id=self.user_id,
                session_id=self.session_id,
                tool_id="content.save_draft@v1",
                tool_input={"title": f"测试 {i}"},
                risk_level="medium",
            )

        pending = self.service.list_pending(
            user_id=self.user_id,
            session_id=self.session_id,
        )
        assert len(pending) >= 3

    def test_cross_confirmation_idempotency_rejected(self):
        """跨 confirmation 同名键必须被拒绝（架构 5.1，QA 阻塞项 1）"""
        from backend.services.agent.error_codes import AgentErrorCode

        same_key = "test-cross-conf-key"

        # 创建第一个 confirmation
        c1 = self.service.create_confirmation(
            user_id=self.user_id,
            session_id=self.session_id,
            tool_id="content.save_draft@v1",
            tool_input={"title": "草稿 A", "content": "内容 A"},
            risk_level="medium",
        )

        # 第一次确认 + 幂等键
        r1 = self.service.confirm_and_execute(
            confirmation_id=c1.id,
            user_id=self.user_id,
            tool_input={"title": "草稿 A", "content": "内容 A"},
            idempotency_key=same_key,
        )
        assert r1["ok"] is True

        # 创建第二个 confirmation（不同内容）
        c2 = self.service.create_confirmation(
            user_id=self.user_id,
            session_id=self.session_id,
            tool_id="content.save_draft@v1",
            tool_input={"title": "草稿 B", "content": "内容 B"},
            risk_level="medium",
        )

        # 第二次用相同 idempotency_key 提交不同 confirmation
        r2 = self.service.confirm_and_execute(
            confirmation_id=c2.id,
            user_id=self.user_id,
            tool_input={"title": "草稿 B", "content": "内容 B"},
            idempotency_key=same_key,
        )
        # 必须被拒绝：AGENT_CONFIRMATION_CONFLICT
        assert r2["ok"] is False
        assert r2["error_code"] == AgentErrorCode.CONFIRMATION_CONFLICT

    def test_error_codes_complete(self):
        """测试 10 个错误码全部可访问"""
        from backend.services.agent.error_codes import (
            AgentErrorCode, get_http_status, get_default_message,
        )

        expected_codes = [
            AgentErrorCode.CONFIRMATION_REQUIRED,
            AgentErrorCode.CONFIRMATION_NOT_FOUND,
            AgentErrorCode.CONFIRMATION_EXPIRED,
            AgentErrorCode.CONFIRMATION_CONFLICT,
            AgentErrorCode.ACTION_DISABLED,
            AgentErrorCode.ACTION_DAILY_LIMIT_EXCEEDED,
            AgentErrorCode.IDEMPOTENCY_IN_PROGRESS,
            AgentErrorCode.DUPLICATE_REQUEST,
            AgentErrorCode.TOOL_NOT_ALLOWED,
            AgentErrorCode.ACTION_FAILED,
        ]
        assert len(expected_codes) == 10
        for code in expected_codes:
            assert get_http_status(code) > 0
            assert get_default_message(code)


# =============================================================================
# 写工具测试
# =============================================================================

class TestSaveDraftTool:
    """测试 content.save_draft 工具"""

    def setup_method(self):
        from backend.services.agent.tool_registry import AgentToolContext
        self.context = AgentToolContext(
            user_id=1,
            session_id="test",
            request_id="test-req"
        )

    @pytest.mark.asyncio
    async def test_save_draft_success(self):
        """测试成功保存草稿"""
        from backend.services.agent.tools.write.save_draft import handle_save_draft
        from backend.services.agent.tool_registry import get_tool_registry

        registry = get_tool_registry()
        spec = registry.get_tool("content.save_draft@v1")

        result = await handle_save_draft(
            spec=spec,
            context=self.context,
            input_data={
                "title": "测试草稿",
                "content": "这是测试内容",
            }
        )

        assert result.success is True
        assert result.data["type"] == "draft_saved"
        assert "draft_id" in result.data

    @pytest.mark.asyncio
    async def test_save_draft_missing_title(self):
        """测试缺少标题"""
        from backend.services.agent.tools.write.save_draft import handle_save_draft
        from backend.services.agent.tool_registry import get_tool_registry

        registry = get_tool_registry()
        spec = registry.get_tool("content.save_draft@v1")

        result = await handle_save_draft(
            spec=spec,
            context=self.context,
            input_data={"content": "只有内容"}
        )

        assert result.success is False
        assert result.error_code == "MISSING_TITLE"

    @pytest.mark.asyncio
    async def test_save_draft_missing_content(self):
        """测试缺少内容"""
        from backend.services.agent.tools.write.save_draft import handle_save_draft
        from backend.services.agent.tool_registry import get_tool_registry

        registry = get_tool_registry()
        spec = registry.get_tool("content.save_draft@v1")

        result = await handle_save_draft(
            spec=spec,
            context=self.context,
            input_data={"title": "只有标题"}
        )

        assert result.success is False
        assert result.error_code == "MISSING_CONTENT"


class TestStartTrackingTool:
    """测试 citation.start_tracking 工具"""

    def setup_method(self):
        from backend.services.agent.tool_registry import AgentToolContext
        self.context = AgentToolContext(
            user_id=1,
            session_id="test",
            request_id="test-req"
        )

    @pytest.mark.asyncio
    async def test_start_tracking_success(self):
        """测试成功创建追踪"""
        from backend.services.agent.tools.write.start_tracking import handle_start_tracking
        from backend.services.agent.tool_registry import get_tool_registry

        registry = get_tool_registry()
        spec = registry.get_tool("citation.start_tracking@v1")

        result = await handle_start_tracking(
            spec=spec,
            context=self.context,
            input_data={
                "target_name": "测试品牌",
                "platforms": ["chatgpt"],
            }
        )

        assert result.success is True
        assert result.data["type"] == "tracking_created"

    @pytest.mark.asyncio
    async def test_start_tracking_missing_target(self):
        """测试缺少目标"""
        from backend.services.agent.tools.write.start_tracking import handle_start_tracking
        from backend.services.agent.tool_registry import get_tool_registry

        registry = get_tool_registry()
        spec = registry.get_tool("citation.start_tracking@v1")

        result = await handle_start_tracking(
            spec=spec,
            context=self.context,
            input_data={"platforms": ["chatgpt"]}
        )

        assert result.success is False
        assert result.error_code == "MISSING_TARGET"

    @pytest.mark.asyncio
    async def test_start_tracking_invalid_platform(self):
        """测试不支持的平台"""
        from backend.services.agent.tools.write.start_tracking import handle_start_tracking
        from backend.services.agent.tool_registry import get_tool_registry

        registry = get_tool_registry()
        spec = registry.get_tool("citation.start_tracking@v1")

        result = await handle_start_tracking(
            spec=spec,
            context=self.context,
            input_data={
                "target_name": "测试",
                "platforms": ["invalid_platform"],
            }
        )

        assert result.success is False
        assert result.error_code == "UNSUPPORTED_PLATFORM"


# =============================================================================
# Tool Registry 集成测试
# =============================================================================

class TestWriteToolRegistry:
    """测试写工具注册"""

    def test_write_tools_registered(self):
        """测试写工具已注册"""
        from backend.services.agent.tool_registry import get_tool_registry

        registry = get_tool_registry()

        # P1 写工具
        assert registry.get_tool("content.save_draft@v1") is not None
        assert registry.get_tool("citation.start_tracking@v1") is not None

    def test_write_tool_metadata(self):
        """测试写工具元数据"""
        from backend.services.agent.tool_registry import get_tool_registry

        registry = get_tool_registry()

        save_draft = registry.get_tool("content.save_draft@v1")
        assert save_draft.read_only is False
        assert save_draft.risk_level.value == "medium"
        assert save_draft.idempotency_required is True

        tracking = registry.get_tool("citation.start_tracking@v1")
        assert tracking.read_only is False
        assert tracking.risk_level.value == "high"
        assert tracking.idempotency_required is True


# =============================================================================
# Intent Router 写意图测试
# =============================================================================

class TestWriteIntentRouting:
    """测试写意图路由"""

    def setup_method(self):
        from backend.services.agent.intent_router import IntentRouter
        self.router = IntentRouter()

    @pytest.mark.asyncio
    async def test_save_draft_intent(self):
        """测试保存草稿意图"""
        from backend.services.agent.intent_router import Intent

        result = await self.router.route("把刚才的内容保存为草稿")
        assert result.intent == Intent.CONTENT_SAVE_DRAFT
        assert result.requires_confirmation is True

    @pytest.mark.asyncio
    async def test_citation_tracking_intent(self):
        """测试创建引用追踪意图"""
        from backend.services.agent.intent_router import Intent

        result = await self.router.route("帮我为我的品牌发起引用追踪")
        assert result.intent == Intent.CITATION_START_TRACKING
        assert result.requires_confirmation is True

    @pytest.mark.asyncio
    async def test_publish_intent(self):
        """测试发布意图"""
        from backend.services.agent.intent_router import Intent

        result = await self.router.route("一键发布到公众号")
        assert result.intent == Intent.CONTENT_PUBLISH
        assert result.requires_confirmation is True

    @pytest.mark.asyncio
    async def test_citation_track_intent_fix(self):
        """观察项 1 修复：citation.start_tracking 不应被误路由到 geo.audit（只读）"""
        from backend.services.agent.intent_router import Intent

        # 各种"追踪"写动词表达
        for message in [
            "帮我追踪我的品牌的引用",
            "监控这个品牌的引用",
            "扫描这个主题的引用",
            "开始引用追踪",
        ]:
            result = await self.router.route(message)
            assert result.intent == Intent.CITATION_START_TRACKING, \
                f"消息 '{message}' 应匹配写意图但实际是 {result.intent.value}"
            assert result.requires_confirmation is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
