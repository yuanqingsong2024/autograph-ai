#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""quota_reset_guard：reset_quota_engine_for_tests 守卫纯函数（P2 批次2 甲）。

背景
----
reset_quota_engine_for_tests 会执行 DELETE FROM quota_usage —— 若误打到生产库
= 清空全站配额数据（不可逆）。守卫四硬要求（@architect a1f08c77 统一判据 +
指挥官 P2-批次2-补单-丙与守卫.md §2.2）：

① SQLite 目标库路径必须位于 ag-pytest- 前缀临时目录（os.path.realpath
   比对防 ../ 穿越）；
② 目标库 alembic_version 不含 p1b_* → 历史库 → 禁 DELETE；
③ 目标是 PostgreSQL → raise（非静默跳过）；仅当 AG_TEST_DATABASE_URL
   **与 DATABASE_URL 相等 且 URL 自身含显式测试标识**（库名含
   test/ag_test/_test）才允许 DELETE；
④ 禁 SQLite 独有 table_info 改表（调用方用 SELECT/execute_update 双兼容）。

设计（指挥官 §17.4.3-c 硬要求）
-------------------------------
- 纯函数内**不允许 IO / 文件系统 / env 读取** —— 所有判据由调用方填好入参，
  单测可纯内存构造
- 失败路径自测 = 纯函数级单测（backend/tests 直接 import 喂参数组合断言
  raise/不 raise），**零生产代码变异**（并发实跑会污染 → 1192 errors 教训）
- 落点独立于 schema_bootstrap.py（两件事职责分离）

签名（固定，@qa 单测依赖）：check_reset_safety(sqlite_path, db_type,
alembic_version, test_pg_url) -> None；判据不满足抛 RuntimeError，满足无返回。
"""

from __future__ import annotations

import os
from typing import Optional


def _has_test_marker(url: str) -> bool:
    """URL 是否含显式测试标识（判据 = 只看数据库名 path 段，不看 host/密码）。

    为什么只看库名：生产库 host 可能叫 test-db（误判→漏保护）；密码可能含
    test（如 Test123456，误判→误放行）。库名是部署方显式命名测试库的位置。

    测试标识：库名小写含 test / ag-test / ag_test / _test 任一即视为测试库。
    """
    _name = (url or "").split("?", 1)[0].rstrip("/").split("/")[-1].lower()
    return any(m in _name for m in ("test", "ag-test", "ag_test", "_test"))


def check_reset_safety(
    sqlite_path: Optional[str],      # SQLite 目标库绝对路径（无则 None）
    db_type: str,                    # "sqlite" / "postgresql"
    alembic_version: Optional[str],  # 目标库 alembic_version（无版本表则 None/""）
    test_pg_url: Optional[str],      # AG_TEST_DATABASE_URL（无则 None）
    current_pg_url: Optional[str] = None,  #  当前目标库 URL（PG 时必填；防「test_url 指向别的库」攻击路径）
) -> None:
    """守卫判据。不满足抛 RuntimeError；满足无返回值。

    - realpath 在纯函数内部做（macOS /var → /private/var 坑；调用方直传
      db_manager.sqlite_path 即可）→ 单测可直接喂「穿越路径」测守卫①
    - PG 目标 → 判 URL（test_url 非空 → current_url 非空 → **两者相等** →
      库名含显式测试标识），短路顺序即判据顺序
    - SQLite 目标 → 判路径 + alembic_version
    """
    if db_type == "postgresql":
        # 相等性必须由纯函数判（「由 conftest 保证」= 假设环境正确，守卫就没
        # 做它该做的事）——AG_TEST_DATABASE_URL 指向任意含 test 的库名 +
        # DATABASE_URL 指向生产库 = 攻击路径，必须拦。
        if not test_pg_url:
            raise RuntimeError(
                "reset_quota_engine_for_tests 拒绝执行：AG_TEST_DATABASE_URL 未设置"
                "（生产库数据保护，P2 批次2 甲守卫③）"
            )
        if not current_pg_url:
            raise RuntimeError(
                "reset_quota_engine_for_tests 拒绝执行：无法确认当前目标库 URL"
                "（生产库数据保护，P2 批次2 甲守卫③）"
            )
        if test_pg_url.strip().lower() != current_pg_url.strip().lower():
            raise RuntimeError(
                "reset_quota_engine_for_tests 拒绝执行：AG_TEST_DATABASE_URL 与"
                "当前目标库 URL 不一致（生产库数据保护，P2 批次2 甲守卫③）"
            )
        if not _has_test_marker(test_pg_url):
            raise RuntimeError(
                "reset_quota_engine_for_tests 拒绝执行：AG_TEST_DATABASE_URL "
                "不含显式测试标识（库名需含 test/ag_test/_test）"
                "（生产库数据保护，P2 批次2 甲守卫③）"
            )
        return

    # SQLite 分支
    _path = os.path.realpath(str(sqlite_path))
    _dir = os.path.realpath(os.path.dirname(_path))
    # ① 目标库路径必须位于 ag-pytest- 前缀临时目录内（防 ../ 穿越）
    _dir_name = os.path.basename(_dir)
    if not _dir_name.startswith("ag-pytest-"):
        raise RuntimeError(
            f"reset_quota_engine_for_tests 拒绝删除非测试库 {_path}："
            f"目标目录 {_dir} 不是 ag-pytest- 前缀临时目录（P2 批次2 甲守卫）"
        )
    # ② alembic_version 不含 p1b_* 且不是 BUG-040 链头（unify_generated_content_v1）→ 历史库 → 禁 DELETE
    # （BUG-040 合入后链头从 p1b_saved_keywords_org_v1 变为 unify_generated_content_v1，
    #   见合并语义裁决 §1.1；新链头同样视为测试链成员，历史库仍以「不在链上」拒绝。
    #   AI Visibility P0 合入后链头再次变为 geo_ai_visibility_p0_v1 —— 同步追加。
    #   OBS-1 密码重置令牌表合入后链头变为 obs1_password_reset_v1 —— 同步追加。
    #   P1-9-BE 发布记录 publish_url 列合入后链头变为 p1_9_publish_url_v1 —— 同步追加。
    #   BE-R2b 竞品 name 列 + 分析快照 created_at 回填后链头变为 be_r2b_v1 —— 同步追加。
    _KNOWN_CHAIN_HEADS = (
        "unify_generated_content_v1",
        "geo_ai_visibility_p0_v1",
        "obs1_password_reset_v1",
        "p1_9_publish_url_v1",
        "be_r2b_v1",
        "geo_delivery_b_v1",
        "geo_retention_c_v1",
        "geo_pilot_d_v1",
        "geo_rights_d_v2",
        "product_experience_e_v1",
        "geo_operations_f_v1",
        "geo_workspace_g_v1",
        "geo_handoff_h_v1",
        "geo_studio_i_v1",
        "geo_production_k_v1",
        "geo_editor_n_v1",
        "geo_review_o_v1",
        "diagnosis_booking_guard_v1",
    )
    if "p1b_" not in (alembic_version or "") and alembic_version not in _KNOWN_CHAIN_HEADS:
        raise RuntimeError(
            f"reset_quota_engine_for_tests 拒绝删除历史库 {_path}："
            f"alembic_version={alembic_version!r} 不在已知测试链（p1b_* 或 {_KNOWN_CHAIN_HEADS}）"
            "（P2 批次2 甲守卫）"
        )