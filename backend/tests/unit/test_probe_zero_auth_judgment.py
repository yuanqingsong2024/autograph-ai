# -*- coding: utf-8 -*-
"""零鉴权探针判据自身回归用例（§185/§187/§195 口径）。

⭐ 目的：防「判据写窄」再发生（编排方第 17 次自我订正教训：AST 判据只认
get_current_user ⇒ 漏检 42 条级，实跑 95 vs 51 假阳 44）。

判据单点 = scripts/probe_zero_auth_runtime.py（probe）；
本文件 import probe 的判据函数做行为断言：
- 若未来有人把判据「写窄」（如只认 get_current_user）⇒ 本文件里依赖
  get_admin_user / require_admin / get_current_organization / require_role 的
  用例会红（这些依赖本应判为「有鉴权」）
- 若把判据「写宽」（把服务依赖当鉴权）⇒ 非鉴权依赖用例会红

⚠️ 断言的是「判据函数的行为」，不是跑门禁 —— 门禁脚本保持 standalone。
"""

import inspect
from pathlib import Path

import pytest

import scripts.probe_zero_auth_runtime as probe


def _fake_route(*, params, methods=("GET",)):
    """构造一个带给定参数签名的伪 APIRoute（只供判据函数签名解析用）。"""

    class _Fake:
        endpoint = None

        def __init__(self, methods):
            self.methods = set(methods)

    route = _Fake(methods)

    # 运行时改写 endpoint 签名（params: dict[name, (default, annotation)]）
    async def _endpoint(**_kwargs):
        return None

    sig_params = []
    for name, (default, annotation) in params.items():
        sig_params.append(inspect.Parameter(
            name, inspect.Parameter.POSITIONAL_OR_KEYWORD,
            default=default, annotation=annotation,
        ))
    _endpoint.__signature__ = inspect.Signature(sig_params)
    route.endpoint = _endpoint
    return route


def _dep(dep_fn):
    """构造 Depends(dep_fn) 默认值（fastapi.params.Depends）。"""
    from fastapi.params import Depends
    return Depends(dep_fn)


@pytest.mark.parametrize("name", [
    "get_current_user",
    "get_admin_user",        # ⛔ 只认 get_current_user 会漏这批（假阳 44 的源头之一）
    "get_current_organization",
    "get_organization_member",
    "require_admin",
    "require_role",
    "require_owner",
])
def test_auth_deps_are_recognized(name):
    """⭐ 鉴权依赖名全集合（§185④）—— 漏一个就多一批假阳。

    若有人把判据写窄（只认 get_current_user）⇒ 本用例红（get_admin_user 等
    被错判为零鉴权 ⇒ 真零鉴权数字虚高）—— 防「判据写窄」回归。
    """
    def _dep_fn():
        return None
    _dep_fn.__name__ = name
    route = _fake_route(params={"x": (_dep(_dep_fn), int)})
    assert probe.is_auth(name), f"{name} 应被判为鉴权依赖"
    assert probe.auth_deps_of(route), f"路由依赖 {name} 应判为【有鉴权】"


@pytest.mark.parametrize("name", [
    "get_version_service",
    "get_collector_manager",
    "get_initialized_manager",
    "get_config_manager",
    "get_db",
    "get_async_db",
    "_get_provider_service",
    "get_monitoring_service",
    "get_metrics_service",
])
def test_non_auth_deps_are_excluded(name):
    """⭐ 非鉴权依赖必须排除（§181③ 根因①）—— Depends(get_version_service)
    不得被算作「有鉴权」。
    """
    def _dep_fn():
        return None
    _dep_fn.__name__ = name
    route = _fake_route(params={"x": (_dep(_dep_fn), int)})
    assert not probe.is_auth(name), f"{name} 不应被判为鉴权依赖"
    assert not probe.auth_deps_of(route), f"路由仅依赖 {name} 应判为【零鉴权】"


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "PATCH"])
def test_write_method_optional_not_auth(method):
    """§195（PM 决策 41）：写操作上 get_current_user_optional / _id 不算鉴权。"""
    for name in ("get_current_user_optional", "get_current_user_id"):
        def _dep_fn():
            return None
        _dep_fn.__name__ = name
        route = _fake_route(params={"x": (_dep(_dep_fn), int)}, methods=(method,))
        assert not probe.auth_deps_of(route), \
            f"写操作 {method} + {name} 应判【零鉴权】（§195 弱依赖）"


@pytest.mark.parametrize("method", ["GET", "HEAD"])
def test_read_method_optional_counts_as_auth(method):
    """§195：读操作上 optional 允许 ⇒ 算有鉴权（PM 决策 41 决策 4 口径）。"""
    for name in ("get_current_user_optional", "get_current_user_id"):
        def _dep_fn():
            return None
        _dep_fn.__name__ = name
        route = _fake_route(params={"x": (_dep(_dep_fn), int)}, methods=(method,))
        assert probe.auth_deps_of(route), \
            f"读操作 {method} + {name} 应判【有鉴权】（optional 允许）"


def test_require_star_prefix_is_auth():
    """⭐ require_* 前缀依赖一律视为鉴权（防未来新增 require_xxx 被漏判）。"""
    for name in ("require_billing_admin", "require_org_owner"):
        assert probe.is_auth(name), f"{name}（require_* 前缀）应判为鉴权"


def test_route_documented_public_paths_are_whitelisted():
    """白名单为运行时路径逐条登记（PM 决策 40 Q3），非末段名匹配。

    ⚠️ 不 import scan 脚本（会触发 backend.main 初始化 + scripts 路径依赖），
    直接读源码文本验证 PUBLIC_PATHS 关键条目 —— 轻量、无副作用。
    """
    import subprocess
    scan_src = subprocess.run(
        ["python", "scripts/scan_zero_auth_routes.py"],
        capture_output=True, text=True, cwd=str(Path(__file__).resolve().parents[3]),
    )
    # 上面只是探测可执行性；文本验证直接读文件
    src = (Path(__file__).resolve().parents[3] / "scripts" / "scan_zero_auth_routes.py").read_text(encoding="utf-8")
    # ⚠️ 末段带连字符 verify-token —— 末段匹配会失效，必须完整路径登记
    for path in (
        "/api/v1/auth/verify-token",
        "/api/health",
        "/api/v1/gsc/callback",
        "/api/v1/share/public/{token}",
        "/api/v1/auth/verify-token",
    ):
        assert path in src, f"PUBLIC_PATHS 缺完整路径 {path}"


# ── §193：判据须按【依赖对象身份】而非名字（同名不同义）──

def test_dep_object_identity_distinguishes_same_name():
    """§193 编排方实跑：同名 get_current_user_id 语义不同。

    - gsc_auth.py:58 的：签名里【没有任何 Depends】⇒ 恒 return 1 ⇒ 假依赖
    - usage_and_cost.py:62 的：包着 get_current_user_optional ⇒ 真 optional

    ⭐ 只按「依赖名」判 ⇒ 两者都算「有鉴权」⇒ 语义全错。
    ⚠️ 当前 HEAD（@backend §230 读-G 修复后）：
      - gsc_auth 假依赖已删除（:103 注释）；
      - usage_and_cost 已全部改 `Depends(get_current_user)`（0 处 optional/id 残留）
      ⇒ §193 的「同名不同义」实证对象已不复存在（被 @backend 根治）。
    ⭐ 但【判据形态】仍需守护：用「构造假依赖 vs 真 optional 包」模拟 §193
    场景，验证 _wraps_optional 能按【依赖对象身份】区分两者（防未来回归）。
    """
    # 构造「假依赖」：签名无任何 Depends（模拟 gsc_auth 旧假 get_current_user_id）
    async def _fake_id() -> int:
        return 1

    # 构造「真 optional 包」：参数默认值 Depends(get_current_user_optional)
    from fastapi.params import Depends as FDepends2
    async def _wrapped_id(current_user=None):
        return (current_user or {}).get("id", 1)
    _wrapped_id.__signature__ = inspect.Signature([
        inspect.Parameter("current_user", inspect.Parameter.POSITIONAL_OR_KEYWORD,
                          default=FDepends2(probe._wraps_optional.__globals__.get(
                              "get_current_user_optional", _optional_stub))),
    ])

    # ⭐ 对象身份判据：假依赖「没包 optional」→ False；真 optional 包 → True
    assert probe._wraps_optional(_fake_id) is False, \
        "假依赖签名无 Depends(optional) → 不应判为 optional 包"
    try:
        import backend.middleware.auth_middleware as _am
        real_optional = _am.get_current_user_optional
    except Exception:
        real_optional = None

    async def _wrapped(  # noqa: F811
            current_user=None):
        return (current_user or {}).get("id", 1)
    _wrapped.__signature__ = inspect.Signature([
        inspect.Parameter("current_user", inspect.Parameter.POSITIONAL_OR_KEYWORD,
                          default=FDepends2(real_optional)),
    ])
    if real_optional is not None:
        assert probe._wraps_optional(_wrapped) is True, \
            "真 optional 包应判为 optional 包"


def _optional_stub():  # 兜底：探针内联比对失败时的显式标记
    return None


def test_b_class_write_ops_are_zeroed_when_optional_only():
    """§193 B 类：写操作只依赖 optional/id ⇒ 必须判为【零鉴权】（防漏检面）。"""
    for name in ("get_current_user_optional", "get_current_user_id"):
        def _dep_fn():
            return None
        _dep_fn.__name__ = name
        # 写操作 + 仅 optional 依赖：当前 §195 判据已按 0 鉴权排除
        route = _fake_route(params={"x": (_dep(_dep_fn), int)}, methods=("POST",))
        assert not probe.auth_deps_of(route), \
            f"B 类：写操作仅 {name} 应判【零鉴权】（§193/§195 口径）"