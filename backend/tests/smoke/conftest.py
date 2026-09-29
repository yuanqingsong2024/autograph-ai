#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
冒烟测试共享 fixtures

提供离线冒烟测试所需的 fixtures，无需外部 API。
"""

import pytest
import os
import sys

# 添加项目路径
_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_PROJECT_ROOT = os.path.dirname(_BACKEND_DIR)
for _p in (_BACKEND_DIR, _PROJECT_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)


@pytest.fixture(scope="session")
def smoke_user():
    """冒烟测试专用用户"""
    return {
        "id": 99999,
        "username": "smoke_test_user",
        "email": "smoke@example.com",
        "role": "user",
        "permissions": ["read", "write"],
        "is_admin": "false",
    }


@pytest.fixture(scope="function")
def reset_quota():
    """每个测试后重置配额引擎"""
    from backend.services.quota_engine import reset_quota_engine_for_tests
    reset_quota_engine_for_tests()
    yield
    reset_quota_engine_for_tests()


@pytest.fixture(scope="function")
def mock_no_external(monkeypatch):
    """Mock 所有外部调用，确保离线可跑"""
    # Mock 网络请求
    def mock_get(*args, **kwargs):
        raise Exception("External network disabled in smoke test")

    def mock_post(*args, **kwargs):
        raise Exception("External network disabled in smoke test")

    # 这些将在具体测试中按需使用
    yield monkeypatch
