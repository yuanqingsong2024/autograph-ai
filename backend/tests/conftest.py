"""
pytest 共享 fixtures

提供测试中常用的 fixtures，如测试客户端、数据库会话等。
"""

import pytest
import sys
import os

# =============================================================================
# Mock limiter - 必须在导入使用 limiter 的模块之前执行
# =============================================================================

class MockLimiter:
    """Mock 限流器，始终返回成功"""
    def limit(self, *args, **kwargs):
        def decorator(func):
            return func
        return decorator

sys.modules['backend.core.limiter'] = type(sys)('backend.core.limiter')
sys.modules['backend.core.limiter'].limiter = MockLimiter()


# 添加项目根目录与 backend 目录到 Python 路径
# - BACKEND_DIR：使 `from core.xxx` / `from services.xxx` 可解析
# - PROJECT_ROOT：使 `from backend.xxx` 命名空间包可解析（backend/ 无 __init__.py）
_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PROJECT_ROOT = os.path.dirname(_BACKEND_DIR)
for _p in (_BACKEND_DIR, _PROJECT_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# =============================================================================
# 兜底断言：sys.path 前部不得出现「主仓绝对路径」（@orchestrator f4770d1a 后加）
#
# 背景：test_agent.py / test_agent_p1.py 曾硬编码
#   sys.path.insert(0, "/Volumes/software/new-code/autograph.ai")
# 把主仓代码插到 sys.path 最前 → worktree 里跑全量时 `backend.*` 解析到**主仓**，
# 主仓没有 `_normalize_plan` 等 P1a 新符号 → ImportError / 行为错乱，且结果与
# 执行顺序强相关（flaky）。本断言在任何测试执行前 fail-fast：
# 但凡 sys.path 含主仓路径，立即报错并提示用动态推导（os.path.abspath(__file__)）。
# =============================================================================
_MAIN_REPO_ROOT = "/Volumes/software/new-code/autograph.ai"


def _norm_path(p: str) -> str:
    """路径规范化，用于**精确**比较（展开符号链接 + 去尾斜杠），不做子串匹配。"""
    return os.path.normpath(os.path.realpath(p))


def _find_main_repo_pollution(sys_path, checkout_root: str, main_repo_root: str):
    """返回 sys.path 中第一个「硬编码主仓路径」项；无污染返回 None。

    判据**相对当前 checkout**（这才是关键：主仓路径不一定非法，取决于在哪儿跑）：

    - 当前 checkout 的推导根 == 主仓根（在主仓内运行）
      ⇒ sys.path 里的主仓根正是本 conftest 动态推导后**自己插入**的合法项，
        必须整体放行，否则守卫会自我拦截（历史缺陷：主仓内跑一律 RC=4）。
    - 否则（在 worktree 中运行）
      ⇒ sys.path 里精确等于主仓根 / 主仓 backend 的项只可能是别处**硬编码**插进来的，
        它会把 `backend.*` 解析到主仓 ⇒ P1a 新符号缺失 ⇒ ImportError / flaky。

    ⚠️ 只做精确相等，不做前缀/子串匹配：主仓 venv 的 site-packages
      （.../autograph.ai/backend/venv/lib/python3.12/site-packages）含主仓前缀但合法
      （@orchestrator 指定用主仓 venv 跑测试），必须放行。
    """
    checkout = _norm_path(checkout_root)
    main_root = _norm_path(main_repo_root)
    if checkout == main_root:
        # 在主仓内运行：主仓路径来自本 conftest 自己的动态插入，合法。
        return None
    hardcoded = {main_root, os.path.join(main_root, "backend")}
    for _p in sys_path:
        if not isinstance(_p, str) or not _p:
            continue
        if _norm_path(_p) in hardcoded:
            return _p
    return None


def _main_repo_pollution_message(polluted: str) -> str:
    """守卫的统一错误文案：点名**真正违规的那个路径**，并给出可执行的修法。"""
    return (
        "sys.path 含硬编码的主仓绝对路径（{!r}）——当前在 worktree 中运行"
        "（checkout 根={!r}），该路径会把 backend 包解析到主仓，"
        "导致 P1a 新代码失效且测试与执行顺序强相关（flaky）。"
        "请删除硬编码 insert，改用 backend/tests/conftest.py 的动态路径推导"
        "（os.path.abspath(__file__)）。".format(polluted, _PROJECT_ROOT)
    )


def _assert_no_main_repo_in_syspath() -> None:
    polluted = _find_main_repo_pollution(sys.path, _PROJECT_ROOT, _MAIN_REPO_ROOT)
    if polluted is None:
        return
    raise RuntimeError(_main_repo_pollution_message(polluted))


def pytest_collection_modifyitems(session, config, items) -> None:
    """收集阶段复核 sys.path。

    为什么需要这一步（TEST-INFRA-1）：上面的导入期断言只能看到「conftest 被导入之前」
    就已存在的污染（PYTHONPATH、rootdir 级 conftest.py、`-p` 插件等）。而历史缺陷的
    真实形态是**测试模块顶层** `sys.path.insert(0, "/Volumes/.../autograph.ai")` ——
    pytest 是「先导入 conftest、再导入测试模块」的，所以导入期断言看不到它。

    收集阶段所有测试模块都已导入完毕，此时复核才能拦住这种硬编码
    （否则 `backend.*` 会解析到主仓，表现为 P1a 新符号缺失 / 与执行顺序相关的 flaky）。
    判据与导入期完全一致：只在 worktree 中拦截，主仓内放行。

    这里抛 `pytest.UsageError` 而不是 RuntimeError：收集期已在 hook 内，
    用 RuntimeError 会被 pytest 包装成 INTERNALERROR（误导成 pytest 自身出错）。
    """
    polluted = _find_main_repo_pollution(sys.path, _PROJECT_ROOT, _MAIN_REPO_ROOT)
    if polluted is not None:
        raise pytest.UsageError(_main_repo_pollution_message(polluted))


_assert_no_main_repo_in_syspath()

# 测试进程默认关闭「关键词研究相关搜索」外部联网：
# 走查 B-S2 的关键词发现端点是高频接口，测试不应依赖外部搜索可达性，
# 且避免把网络抖动误判成代码缺陷。需要联网的用例请自行 monkeypatch 打开。
os.environ.setdefault("KEYWORD_RESEARCH_ALLOW_NETWORK", "0")

# =============================================================================
# 隔离测试库（QA-1016 R1）：测试不再读写仓库里的 database/autograph_ai.db，
# 改用会话级临时 SQLite，并按 ORM 模型建全表（含 seo_quota / workspace_analysis_snapshots）。
# 必须在导入 backend.core.database_config 之前设置环境变量。
# =============================================================================
import tempfile as _tempfile

_AG_TEST_PG_URL = os.environ.get("AG_TEST_DATABASE_URL", "").strip()
if _AG_TEST_PG_URL:
    # QA R4: 用 PostgreSQL 跑测试。AG_TEST_DATABASE_URL 指向一个**专用的空测试库**
    # （会执行 alembic upgrade head 并按模型补表）；CI 见 .github/workflows/ci.yml 的 postgres-migrations 作业。
    if not _AG_TEST_PG_URL.startswith("postgresql"):
        raise RuntimeError("AG_TEST_DATABASE_URL 仅支持 postgresql:// URL")
    os.environ["DATABASE_TYPE"] = "postgresql"
    os.environ["DATABASE_URL"] = _AG_TEST_PG_URL
    from alembic import command as _alembic_command
    from alembic.config import Config as _AlembicConfig
    _cfg = _AlembicConfig(os.path.join(_BACKEND_DIR, "alembic.ini"))
    _cfg.set_main_option("script_location", os.path.join(_BACKEND_DIR, "alembic"))
    _alembic_command.upgrade(_cfg, "head")
    import sqlalchemy as _sa
    from backend.models.db_models import Base as _Base
    _eng = _sa.create_engine(_AG_TEST_PG_URL)
    _Base.metadata.create_all(_eng)
    _eng.dispose()
elif not os.environ.get("AG_TEST_USE_REAL_DB"):
    _TEST_DB_DIR = _tempfile.mkdtemp(prefix="ag-pytest-")
    os.environ["DATABASE_TYPE"] = "sqlite"
    os.environ["SQLITE_DATABASE_FILE"] = os.path.join(_TEST_DB_DIR, "test_autograph.db")
    # 先跑完整 alembic 链（含仅迁移创建的表，如 workspace_analysis_snapshots），再按模型补齐
    from alembic import command as _alembic_command
    from alembic.config import Config as _AlembicConfig
    _cfg = _AlembicConfig(os.path.join(_BACKEND_DIR, "alembic.ini"))
    _cfg.set_main_option("script_location", os.path.join(_BACKEND_DIR, "alembic"))
    _alembic_command.upgrade(_cfg, "head")
    import sqlalchemy as _sa
    from backend.models.db_models import Base as _Base
    _eng = _sa.create_engine(f"sqlite:///{os.environ['SQLITE_DATABASE_FILE']}")
    _Base.metadata.create_all(_eng)
    _eng.dispose()

from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def app():
    """创建 FastAPI 应用实例"""
    from backend.main import app as fastapi_app
    return fastapi_app


@pytest.fixture(scope="session")
def client(app):
    """
    创建测试客户端
    
    使用 session scope 以提高测试效率
    """
    return TestClient(app)


@pytest.fixture
def mock_user():
    """默认 mock 用户数据（可被各测试覆盖）"""
    return {"id": 1, "role": "admin", "tenant_id": 1, "username": "test_user"}


@pytest.fixture
def auth_user_override():
    """P2 零鉴权批 1+（可复制鉴权测试范式，§2 形态甲）：

    路由已加 `Depends(get_current_user)` 后，测试需要提供合法身份。
    返回 (get_current_user, override_lambda)：
    - 用法甲（本仓库集成测试多数形态）：finder = 自建 app → 显式
      `app.dependency_overrides[get_current_user] = override`
    - 用法乙（批 2/3 还有 ~40 条路由要加鉴权）：每个测试文件贴一次本
      fixture 依赖 + 一行 override，避免 40 份重复代码。

    返回 override **函数**（不是 dict）——FastAPI dependency_overrides 的
    key 必须与路由里 `Depends(get_current_user)` 是【同一个函数对象】；
    value 是同步/异步均可的返回用户 dict 的 callable。
    """
    from backend.middleware.auth_middleware import get_current_user

    def _override():
        return {
            "id": 1,
            "username": "tester",
            "email": "tester@example.com",
            "role": "user",
            "permissions": ["read", "write"],
        }

    return get_current_user, _override


@pytest.fixture(autouse=True)
def reset_quota_engine():
    """每个测试后重置配额引擎，避免测试间状态污染

    ⚠️ 双重保险（QA 2026-10-28，@orchestrator 高危项派单）：
    `reset_quota_engine_for_tests()` 内部执行 `DELETE FROM quota_usage`（无环境守卫），
    若在 `DATABASE_TYPE=postgresql` 环境跑全量（CI / 生产机）→ 会打到生产 PostgreSQL
    → 清空全站用户配额数据。宁可测试跑不起来，也不允许测试清空生产数据。
    → 本 fixture 执行前必须确认目标库是【隔离的测试库】，否则 fail-fast。
    """
    from backend.core.database_config import DATABASE_TYPE, SQLITE_DATABASE_FILE, db_manager
    import os as _os

    # 守卫 1：仅允许 sqlite 测试库，或显式专用测试 PG（AG_TEST_DATABASE_URL）。
    # 禁止在生产 PostgreSQL 上执行清表（reset_quota_engine_for_tests 会
    # DELETE FROM quota_usage 全表）。
    _dedicated_test_pg = _os.getenv("AG_TEST_DATABASE_URL", "").strip()
    if DATABASE_TYPE != "sqlite" and not _dedicated_test_pg:
        raise RuntimeError(
            f"[{__name__}] 测试禁用非 sqlite 数据库：DATABASE_TYPE={DATABASE_TYPE}。"
            "reset_quota_engine_for_tests 会 DELETE FROM quota_usage，禁止触碰生产库。"
            "（显式专用测试 PG 需设置 AG_TEST_DATABASE_URL）"
        )
    # 守卫 2：sqlite 路径必须是隔离测试库（不得指向仓库外的生产库）
    # 允许：显式 SQLITE_DATABASE_FILE（CI/本地临时库）、路径含 tmp/test、位于当前仓库
    # 根内（测试用的 worktree 副本 database/autograph_ai.db）；拒绝仓库外生产库。
    import tempfile
    from pathlib import Path
    import os as _os
    _db_file = Path(SQLITE_DATABASE_FILE)
    _repo_root = Path(__file__).resolve().parent.parent.parent
    _is_explicit_test_path = (
        _os.getenv("SQLITE_DATABASE_FILE") is not None
        or "tmp" in str(_db_file).lower()
        or "test" in str(_db_file).lower()
        or str(_db_file).startswith(tempfile.gettempdir())
    )
    _is_within_repo = str(_db_file.resolve()).startswith(str(_repo_root.resolve()))
    if not _is_explicit_test_path and not _is_within_repo:
        raise RuntimeError(
            f"[{__name__}] 测试库路径指向仓库外（疑似生产库）：{_db_file}。"
            "reset_quota_engine_for_tests 会清空 quota_usage，禁止触碰生产库。"
        )

    from backend.services.quota_engine import reset_quota_engine_for_tests
    reset_quota_engine_for_tests()
    yield
    reset_quota_engine_for_tests()


@pytest.fixture(autouse=True)
def setup_test_user(app, mock_user):
    """
    自动为每个测试设置 mock 用户认证
    
    使用 autouse=True 确保每个测试都自动设置 mock 用户。
    """
    from backend.middleware.auth_middleware import get_current_user
    
    async def default_override():
        return mock_user
    
    app.dependency_overrides[get_current_user] = default_override
    yield


@pytest.fixture(scope="function")
def db_session():
    """
    创建独立的数据库会话
    
    每个测试函数使用独立的会话，测试结束后回滚
    """
    from backend.core.database import SessionLocal
    
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def sample_user_data():
    """示例用户数据"""
    return {
        "username": "testuser",
        "email": "test@example.com",
        "password": "testpassword123"
    }


@pytest.fixture
def sample_collection_data():
    """示例数据采集请求"""
    return {
        "platforms": ["weibo"],
        "keywords": ["测试关键词"],
        "max_count": 10,
        "source_type": "auto"
    }


@pytest.fixture
def auth_headers(client, sample_user_data):
    """
    获取认证头

    注意：这是一个简化的实现，实际测试中可能需要模拟登录
    """
    # 返回带有测试 token 的 headers
    # 实际实现中应该通过登录获取真实 token
    return {"Authorization": "Bearer test_token"}


@pytest.fixture
def test_user_token():
    """测试用户 token（用户1）"""
    return "test_token_user_1"


@pytest.fixture
def second_user_token():
    """第二个测试用户 token（用户2，用于跨用户测试）"""
    return "test_token_user_2"


@pytest.fixture
def sample_track_id(client, test_user_token):
    """
    示例追踪记录 ID（用于 verify 接口测试）

    注：测试环境无 citation_tracks 表，直接返回 1。
    真实集成测试应使用真实数据库 fixture。
    """
    return 1
