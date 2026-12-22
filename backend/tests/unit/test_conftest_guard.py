"""守卫自身的 smoke 测试：`_find_main_repo_pollution` 的判据正确性。

背景（TEST-INFRA-1）：`backend/tests/conftest.py` 的 sys.path 守卫曾把主仓路径**硬编码**，
而 conftest 又用 `os.path.abspath(__file__)` 动态推导并插入同一个路径 ⇒
在主仓内运行时守卫拦住的是 conftest 自己的合法插入，主仓 `pytest` 一律 RC=4。

修复后判据**相对当前 checkout**：
- 在主仓内运行（checkout 根 == 主仓根）→ 主仓路径是合法项，放行；
- 在 worktree 中运行（checkout 根 != 主仓根）→ 主仓路径只可能是硬编码污染，raise。

本文件锁死该判据，防止回归（尤其是「把判据退回无条件硬编码拦截」或
「把精确匹配退化成 in 子串匹配」这两种退化）。
"""

import pytest

from tests.conftest import _find_main_repo_pollution

MAIN_ROOT = "/Volumes/software/new-code/autograph.ai"
MAIN_BACKEND = "/Volumes/software/new-code/autograph.ai/backend"
# 含主仓前缀但**必须放行**的合法依赖路径（编排方指定用主仓 venv 跑测试）
MAIN_VENV_SITE_PACKAGES = (
    "/Volumes/software/new-code/autograph.ai/backend/venv/lib/python3.12/site-packages"
)
WORKTREE_ROOT = "/Volumes/software/new-code/autograph.ai/.worktrees/verify-72e1baac"
WORKTREE_BACKEND = WORKTREE_ROOT + "/backend"


class TestMainRepoCheckoutAllowed:
    """主仓内运行：主仓路径来自 conftest 自己的动态插入，必须放行。"""

    def test_main_repo_root_inserted_is_not_pollution(self):
        sys_path = [MAIN_ROOT, MAIN_BACKEND, MAIN_VENV_SITE_PACKAGES]
        assert _find_main_repo_pollution(sys_path, MAIN_ROOT, MAIN_ROOT) is None

    def test_main_repo_checkout_with_trailing_slash_still_allowed(self):
        sys_path = [MAIN_ROOT + "/", MAIN_BACKEND + "/"]
        assert _find_main_repo_pollution(sys_path, MAIN_ROOT + "/", MAIN_ROOT) is None


class TestWorktreeHardcodeDetected:
    """worktree 中运行：精确等于主仓根 / 主仓 backend 的项必须被判为污染。"""

    def test_main_repo_root_is_pollution_in_worktree(self):
        sys_path = [MAIN_ROOT, WORKTREE_BACKEND, WORKTREE_ROOT]
        assert _find_main_repo_pollution(sys_path, WORKTREE_ROOT, MAIN_ROOT) == MAIN_ROOT

    def test_main_repo_backend_is_pollution_in_worktree(self):
        sys_path = [MAIN_BACKEND, WORKTREE_BACKEND]
        assert _find_main_repo_pollution(sys_path, WORKTREE_ROOT, MAIN_ROOT) == MAIN_BACKEND

    def test_returns_the_actual_offending_entry_not_a_derived_path(self):
        """错误信息要能点名真正违规的项，而不是笼统指向推导路径。"""
        sys_path = [WORKTREE_BACKEND, MAIN_BACKEND]
        polluted = _find_main_repo_pollution(sys_path, WORKTREE_ROOT, MAIN_ROOT)
        assert polluted == MAIN_BACKEND
        assert polluted != WORKTREE_ROOT


class TestVenvSitePackagesAllowed:
    """主仓 venv site-packages 含主仓前缀但合法 —— 不得用 in 子串匹配。"""

    def test_site_packages_not_flagged_in_worktree(self):
        sys_path = [MAIN_VENV_SITE_PACKAGES, WORKTREE_BACKEND, WORKTREE_ROOT]
        assert _find_main_repo_pollution(sys_path, WORKTREE_ROOT, MAIN_ROOT) is None

    def test_site_packages_not_flagged_in_main_repo(self):
        sys_path = [MAIN_ROOT, MAIN_VENV_SITE_PACKAGES]
        assert _find_main_repo_pollution(sys_path, MAIN_ROOT, MAIN_ROOT) is None


class TestCleanSysPath:
    """干净 sys.path 不得误报。"""

    @pytest.mark.parametrize("checkout", [MAIN_ROOT, WORKTREE_ROOT])
    def test_clean_paths_pass(self, checkout):
        sys_path = [checkout, checkout + "/backend", MAIN_VENV_SITE_PACKAGES, "", None]
        assert _find_main_repo_pollution(sys_path, checkout, MAIN_ROOT) is None

    def test_empty_and_non_string_entries_are_skipped(self):
        sys_path = ["", None, 123]
        assert _find_main_repo_pollution(sys_path, WORKTREE_ROOT, MAIN_ROOT) is None


class TestRealSessionSysPathIsClean:
    """回归锁：本次会话真实 sys.path 不得被判为污染（即本 bug 的直接回归测试）。"""

    def test_live_sys_path_has_no_pollution(self):
        import sys

        from tests.conftest import _MAIN_REPO_ROOT, _PROJECT_ROOT

        assert _find_main_repo_pollution(sys.path, _PROJECT_ROOT, _MAIN_REPO_ROOT) is None


class TestCollectionPhaseRecheck:
    """收集期复核：拦住「测试模块顶层 insert」这种导入期断言看不到的形态。

    pytest 先导入 conftest、后导入测试模块，所以只在导入期断言是不够的
    （历史缺陷 test_agent.py 正是测试模块顶层硬编码）。
    """

    def test_hook_raises_usage_error_when_polluted(self, monkeypatch):
        import sys

        import pytest as _pytest

        from tests.conftest import (
            _MAIN_REPO_ROOT,
            _PROJECT_ROOT,
            pytest_collection_modifyitems,
        )

        if _PROJECT_ROOT == _MAIN_REPO_ROOT:
            _pytest.skip("在主仓内运行：守卫本就应放行，不适用")

        monkeypatch.setattr(sys, "path", [MAIN_ROOT, WORKTREE_BACKEND, WORKTREE_ROOT])
        with _pytest.raises(_pytest.UsageError) as exc_info:
            pytest_collection_modifyitems(session=None, config=None, items=[])
        assert MAIN_ROOT in str(exc_info.value)

    def test_hook_passes_clean_sys_path(self, monkeypatch):
        import sys

        from tests.conftest import pytest_collection_modifyitems

        monkeypatch.setattr(
            sys, "path", [WORKTREE_BACKEND, WORKTREE_ROOT, MAIN_VENV_SITE_PACKAGES]
        )
        pytest_collection_modifyitems(session=None, config=None, items=[])

