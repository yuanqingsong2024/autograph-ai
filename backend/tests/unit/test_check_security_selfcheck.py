#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""`backend/scripts/check_security.py` 弱密钥自检的**鉴别力**测试（P3 修复验证）。

## 被修复的缺陷

`check_security.py` 的「应用密钥」检查曾写成 `getattr(settings, 'secret_key', '')`，
但 `Settings` **没有** `secret_key` 字段（真实字段是 `jwt_secret_key`），
且 model_config 为 `extra="ignore"` ⇒ getattr 恒返回 `''`
⇒ `''` 永不在弱密钥清单中 ⇒「生产环境使用默认密钥！」这条 CRITICAL **永不触发**
（安全自检脚本失真 = 第二道防线失效）。

⚠️ 影响边界（不夸大）：`settings.py` 的 `validate_jwt_secret_key` 在 `Settings`
构造时就拒绝弱密钥，弱密钥本来进不了生产运行态。本文件验证的是**第二道防线**
（自检脚本）是否真的会报，而不是「弱密钥可上生产」。

## 本文件用例的性质（全部承载缺陷鉴别力）

1. `test_weak_jwt_secret_is_reported_as_critical_in_production` —— 行为级：弱密钥必须报 CRITICAL
2. `test_strong_jwt_secret_is_not_reported` —— 行为级：强密钥必须不报（防"永远报"的假修复）
3. `test_reading_missing_field_raises_instead_of_silently_empty` —— 行为级：字段缺失必须报错，不得静默返回空
4. `test_weak_key_judgement_reuses_settings_validator` —— 行为级：弱密钥判据复用 settings 侧 validator（同一份清单）
5. `test_no_getattr_on_undeclared_settings_fields` —— 结构守卫：脚本内不得再出现读未声明字段的 getattr

变异检验（A-6）：把修复改回 `getattr(settings, 'secret_key', '')` ⇒ 用例 1、4、5 必须变红。
"""

import ast
import importlib
import warnings
from pathlib import Path

import pytest

from backend.core.settings import Settings

# settings.py validator 登记的弱密钥之一（`settings.py:218-222`）
WEAK_KEY = "your_production_jwt_secret_key_here"
# 强密钥：40+ 字符（满足生产环境 >=32 字符要求，且不在任何弱密钥清单里）
STRONG_KEY = "Kx7Qv2Lb9Rt4Wm6Zs1Nd8Fg3Hj5Pc0Ya" "Eu2Ir7Ot9Al4Ds6Fh1Gj3Km5"

CHECK_SECURITY_PATH = (
    Path(__file__).resolve().parents[2] / "scripts" / "check_security.py"
)


@pytest.fixture(scope="module")
def checker_module():
    """导入被测脚本模块（`backend/scripts/check_security.py`）。"""
    return importlib.import_module("backend.scripts.check_security")


@pytest.fixture
def production_settings_factory(monkeypatch):
    """构造「环境=development 但 is_production=True」的 Settings。

    ⛔ 不能直接构造 `environment="production"` + 弱密钥：`validate_jwt_secret_key`
    会当场抛错（第一道防线）。这里刻意绕过第一道防线，单独验证第二道防线（自检脚本）
    是否真的会报 —— 若脚本读错字段，它就永远不会报。
    """

    def _make(key: str) -> Settings:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # settings.py 对弱默认值发 UserWarning
            s = Settings(
                _env_file=None,
                environment="development",
                jwt_secret_key=key,
                allowed_origins="",
                cors_origins="",
            )
        # 类级覆盖 property（实例级 setattr 对 pydantic property 无效）
        monkeypatch.setattr(Settings, "is_production", property(lambda self: True))
        return s

    return _make


# =========================================================================
# A-5 · 鉴别力检验：弱密钥必须报、强密钥必须不报
# =========================================================================

def test_weak_jwt_secret_is_reported_as_critical_in_production(
    checker_module, production_settings_factory
):
    """弱密钥 + 生产环境 ⇒ `_check_secret_keys` 必须报 CRITICAL/「SECRET_KEY」。"""
    s = production_settings_factory(WEAK_KEY)

    checker = checker_module.SecurityChecker()
    checker._check_secret_keys(s)

    criticals = [(level, item) for level, item, _desc in checker.issues]
    assert ("[CRITICAL]", "SECRET_KEY") in criticals, (
        "弱密钥未被自检报出 ⇒ 脚本读错字段（历史上读 getattr(settings,'secret_key','') "
        f"恒得空串）。实际 issues={checker.issues}，warnings={checker.warnings}"
    )


def test_strong_jwt_secret_is_not_reported(checker_module, monkeypatch):
    """强密钥 + 生产环境 ⇒ 既不得报 CRITICAL，也不得误报「使用默认密钥」。"""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        s = Settings(
            _env_file=None,
            environment="production",
            jwt_secret_key=STRONG_KEY,
            allowed_origins="",
            cors_origins="",
        )

    checker = checker_module.SecurityChecker()
    checker._check_jwt_config(s)
    checker._check_secret_keys(s)

    reported_items = {item for _level, item, _desc in checker.issues}
    assert "SECRET_KEY" not in reported_items, f"强密钥被误报为弱密钥：{checker.issues}"
    assert "JWT_SECRET_KEY" not in reported_items, f"强密钥被误报为弱密钥：{checker.issues}"
    assert not any(item == "SECRET_KEY" for item, _desc in checker.warnings), (
        f"强密钥被误判为「使用默认密钥」：{checker.warnings}"
    )
    assert "SECRET_KEY: 密钥强度符合要求" in checker.passed


# =========================================================================
# A-2 · 读取必须显式：字段缺失时报错，而非静默返回空串
# =========================================================================

def test_reading_missing_field_raises_instead_of_silently_empty(checker_module):
    """对象上没有 `jwt_secret_key` 属性时必须抛错（fail-closed），不得静默返回 ''。

    注：第一行故意放在 `pytest.raises` 之外 —— 若被测脚本里连这个显式读取函数都不存在
    （即被改回 `getattr(settings,'secret_key','')` 的旧写法），本用例直接变红，
    而不是被 `pytest.raises(AttributeError)` 意外"接住"。
    """
    reader = checker_module._read_jwt_secret_key

    with pytest.raises(AttributeError):
        reader(object())


# =========================================================================
# A-3 · 弱密钥清单只有一份：复用 settings 侧 validator
# =========================================================================

def test_weak_key_judgement_reuses_settings_validator(checker_module):
    """判据直接来自 `Settings.validate_jwt_secret_key`，不维护第二份清单。

    - 字段默认值（settings.py 登记的弱默认值）必须判为弱
    - 短密钥（<32）必须判为弱（settings.py 生产分支的长度要求）
    - 强密钥必须判为强
    """
    field_default = Settings.model_fields["jwt_secret_key"].default

    assert checker_module._is_insecure_secret(field_default) is True, (
        f"settings.py 的默认弱密钥 {field_default!r} 未被判定为弱"
    )
    assert checker_module._is_insecure_secret("short-key") is True
    assert checker_module._is_insecure_secret(STRONG_KEY) is False


# =========================================================================
# 结构守卫：不得再出现「读 Settings 未声明字段」的 getattr（同类根因防复发）
# =========================================================================

def test_no_getattr_on_undeclared_settings_fields():
    """AST 守卫：`getattr(<settings>, '<字段>', ...)` 的字段必须真实存在。

    历史缺陷正是 `getattr(settings, 'secret_key', '')` —— `secret_key` 未声明，
    于是静默回落空串、自检永不触发。此守卫保证同类写法不会再次混进来。
    """
    tree = ast.parse(CHECK_SECURITY_PATH.read_text(encoding="utf-8"))
    declared = set(Settings.model_fields) | {
        n for n in dir(Settings) if not n.startswith("_")
    }

    offenders = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)):
            continue
        if node.func.id != "getattr" or len(node.args) < 2:
            continue
        attr = node.args[1]
        if isinstance(attr, ast.Constant) and isinstance(attr.value, str):
            if attr.value not in declared:
                offenders.append(f"L{node.lineno}: getattr(..., {attr.value!r}, ...)")

    assert not offenders, (
        "check_security.py 仍在对 Settings 未声明的属性做 getattr（会静默回落默认值）：\n"
        + "\n".join(offenders)
    )
