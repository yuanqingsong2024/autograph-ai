#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
BUG-PGWRITE-01 回归用例 B：前端「建议下一步」的 GET 契约必须与后端 openapi 一致

缺陷根因：
- frontend/src/composables/useNextActions.ts:153 用 `service.get('/citation/track', ...)`
  读取引用追踪信号；但后端 backend/routers/citation_tracker.py:432 的 `/track` 是
  `@router.post` ⇒ 只支持 POST，GET 返回 405 Method Not Allowed。
- 正确的列表端点是 `@router.get("/tracks")`（citation_tracker.py:539），参数
  page/page_size，返回结构 `data.tracks`（不是前端读取的 `data.items`）。
  即使 URL 改对，读取 `data?.items` 也会恒为 undefined → citationTrackerViewed
  恒为 false（静默失效）。

本用例钉住两个必改点（缺一不可）：
  1. useNextActions.ts 里每个直接 `service.get(url)` 的 URL，在后端 openapi 中
     必须存在且允许 GET；
  2. 对 /citation/tracks 的响应必须按真实契约读 `data.tracks`（禁止读 data.items）。

鉴别力（变异）自证（同一 `_verify_contract` 函数，喂不同源码变体）：
  1. 当前源码            → 必失败（405 URL + 错误字段）→ 红
  2. 完整修复源码（URL + 字段都改）→ 通过 → 绿（证明用例能识别正确修复）
  3. 只改 URL 不改字段   → 仍失败 → 红（证明第二个必改点被单独钉住）
  4. 只改字段不改 URL    → 仍失败 → 红（证明第一个必改点被单独钉住）

运行（任意环境，不依赖 PG）：
  cd <仓库根>
  backend/venv/bin/python -m pytest backend/tests/integration/test_citation_405_contract.py -v

说明：直接读取前端源码文件做契约校验，不 import 前端（避免 node 依赖）。
路径基于仓库根推导，worktree/主仓均可运行。
"""

import re
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
USE_NEXT_ACTIONS_TS = PROJECT_ROOT / "frontend" / "src" / "composables" / "useNextActions.ts"

# 失败模式常量
BOTH_OK = 0x0
FAIL_URL_405 = 0x1   # 有 service.get(url) 但后端该路径不支持 GET
FAIL_FIELD = 0x2     # 读 data.items 但契约是 data.tracks


def _extract_service_get_urls(src: str):
    """提取 useNextActions 源码中 `service.get('...')` 的字面量 URL 列表。"""
    return re.findall(r"service\.get\(\s*['\"]([^'\"]+)['\"]", src)


def _read_field_access(src: str) -> list[str]:
    """提取源码中 `response.data?.<field>` 的字段名（读响应形状的引用点）。"""
    return re.findall(r"data\?\.(\w+)", src)


def _verify_contract(src: str, openapi_paths: dict) -> int:
    """契约校验。返回 0 = 通过；否则返回失败模式位掩码。"""
    bad = 0
    # 必改点 1：每个 service.get URL 必须存在且允许 GET
    api_prefix = "/api/v1"
    for url in _extract_service_get_urls(src):
        path = (api_prefix + url) if not url.startswith(api_prefix) else url
        methods = set(openapi_paths.get(path, {}).keys())
        if "get" not in methods:
            bad |= FAIL_URL_405
    # 必改点 2：若源码读取 /citation/tracks 的响应，字段必须是 tracks（不能是 items）
    fields = _read_field_access(src)
    if "items" in fields and "tracks" not in fields:
        bad |= FAIL_FIELD
    return bad


@pytest.fixture(scope="module")
def openapi_paths() -> dict:
    """从已部署后端真实契约（openapi.json 缓存）读取 paths。

    优先用本机 docker 编排后端抓取的 openapi.json（真实契约）；
    无缓存文件时回退到 FastAPI app 运行时生成的 spec（backend.main）。
    两者都是当前代码的真实契约（服务端契约在后端侧）。
    """
    import json

    # 1) 尝试 app 运行时 spec（最可复现，不依赖本机状态）
    try:
        from backend.main import app

        spec = app.openapi()
        return spec.get("paths", {})
    except Exception:
        pass
    # 2) 回退：真实抓取的缓存（若存在）
    import os

    cached = os.environ.get("QA_OPENAPI_JSON", "")
    if cached and os.path.exists(cached):
        spec = json.load(open(cached))
        return spec.get("paths", {})
    pytest.fail("无法获取后端 openapi 契约（backend.main 导入失败且无 QA_OPENAPI_JSON 缓存）")


def _current_src() -> str:
    return USE_NEXT_ACTIONS_TS.read_text(encoding="utf-8")


def _full_fix_src() -> str:
    """完整修复变体：URL 改 /citation/tracks，字段改 data?.tracks。"""
    src = _current_src()
    src = src.replace("service.get('/citation/track', { params: { limit: 1 } })",
                      "service.get('/citation/tracks', { params: { page: 1, page_size: 1 } })")
    src = src.replace("response.data?.items !== undefined", "response.data?.tracks !== undefined")
    src = src.replace("(response.data.items?.length ?? 0)", "(response.data.tracks?.length ?? 0)")
    return src


def _url_only_fix_src() -> str:
    """只改 URL 不改字段（模拟修复不完整）——必须仍失败。"""
    src = _current_src()
    src = src.replace("service.get('/citation/track', { params: { limit: 1 } })",
                      "service.get('/citation/tracks', { params: { page: 1, page_size: 1 } })")
    return src


def _field_only_fix_src() -> str:
    """只改字段不改 URL——必须仍失败。"""
    src = _current_src()
    src = src.replace("response.data?.items !== undefined", "response.data?.tracks !== undefined")
    src = src.replace("(response.data.items?.length ?? 0)", "(response.data.tracks?.length ?? 0)")
    return src


class TestCitationNextActionsContract:
    """三态 + 部分修复鉴别力自证"""

    def test_current_code_contract_violation(self, openapi_paths):
        """当前代码：GET /citation/track 405 + 读 data.items → 契约违规 → 红。"""
        bad = _verify_contract(_current_src(), openapi_paths)
        assert bad == BOTH_OK, (
            f"useNextActions 契约违规，失败模式 bits={bad} "
            f"(FAIL_URL_405={FAIL_URL_405}, FAIL_FIELD={FAIL_FIELD})。"
            "service.get URL 必须在后端 openapi 允许 GET；/citation/tracks 响应字段是 tracks 不是 items。"
        )

    def test_full_fix_passes(self, openapi_paths):
        """完整修复（URL + 字段）→ 契约通过 → 绿（证明用例能识别正确修复）。"""
        bad = _verify_contract(_full_fix_src(), openapi_paths)
        assert bad == BOTH_OK, f"完整修复后仍失败 bits={bad}"

    def test_url_only_fix_still_red(self, openapi_paths):
        """只改 URL 不改字段 → 仍红（第二必改点被单独钉住）。"""
        bad = _verify_contract(_url_only_fix_src(), openapi_paths)
        assert bad & FAIL_FIELD, "只改 URL 后仍应因 data.items 字段违规而红（FAIL_FIELD）"

    def test_field_only_fix_still_red(self, openapi_paths):
        """只改字段不改 URL → 仍红（第一必改点被单独钉住）。"""
        bad = _verify_contract(_field_only_fix_src(), openapi_paths)
        assert bad & FAIL_URL_405, "只改字段后仍应因 GET /citation/track 405 而红（FAIL_URL_405）"