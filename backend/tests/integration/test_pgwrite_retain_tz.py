#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
BUG-COLLECT-TZ-01 · PostgreSQL 集成回归：
1) 缺陷 B：PG `timestamp without time zone` 列（真实生产列型）回读 naive（偏移被截断），
   过期判定必须与进程时区无关 —— 同一行数据在 TZ=Asia/Shanghai 与 TZ=UTC 下判定一致；
   写入侧墙钟必须为 UTC（与 PG 会话时区 UTC 对齐）。
2) 写点 3 复验（BUG-PGWRITE-02）：retain 流程后 collected_data 真实有行、临时行删除。

运行（必须在 PostgreSQL 测试库，库名需含 test 标识，见 backend/tests/conftest.py）：

  cd <仓库根>
  AG_TEST_DATABASE_URL='postgresql://<user>:***@127.0.0.1:5434/autograph_test' \
      backend/venv/bin/python -m pytest backend/tests/integration/test_pgwrite_retain_tz.py -v

SQLite 环境跑会立刻 fail（提示需要 PG）——本文件两处缺陷均只在 PG 分支有语义。

凭据一律外部注入，本文件零口令。
"""
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import text

from backend.core.database_config import db_manager
from backend.repositories.temp_result_repository import TempResultRepository


def _require_postgresql() -> None:
    """本用例只在 PostgreSQL 分支有缺陷语义。

    非 PG 环境 **skip**（⚠️ 不能算通过——缺陷只在 PG 暴露；也⛔ 不能 fail——
    SQLite 基线全量不允许新增设计性红）。口径与
    test_pgwrite_quota_param_binding.py 一致。
    PG 环境下本用例由 .github/workflows/ci.yml 的「PostgreSQL · pytest」作业执行。
    """
    if getattr(db_manager, "db_type", "sqlite") != "postgresql":
        pytest.skip(
            "本用例必须在 PostgreSQL 环境运行（AG_TEST_DATABASE_URL=postgresql://.../xxx_test），"
            "SQLite TEXT 列不回显 PG timestamp without time zone 的截断行为。"
            f"当前 db_type={getattr(db_manager, 'db_type', 'sqlite')!r}"
        )


def _ensure_user(uid: int) -> None:
    """确保测试用户存在（collected_data / temp_collection_results 均有 users FK）。

    users.created_at 在 PG 迁移 DDL 为 NOT NULL（无 server_default），必须显式给值。
    execute_query 契约：SQL 必须返回行 ⇒ INSERT 带 RETURNING。
    """
    rows = db_manager.execute_query("SELECT id FROM users WHERE id = ?", [uid])
    if not rows:
        db_manager.execute_query(
            "INSERT INTO users (id, username, password_hash, created_at, updated_at) "
            "VALUES (?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) RETURNING id",
            [uid, f"tz_retain_{uuid.uuid4().hex[:8]}", "x"],
        )


def _cleanup_sid(sid: str, uid: int = None) -> None:
    # DML 不返回行 ⇒ 走 execute_update（execute_query 契约要求返回行）
    db_manager.execute_update(
        "DELETE FROM temp_collection_results WHERE session_id = ?", [sid]
    )
    if uid is not None:
        # 只清本用例用户的数据，避免误删并发任务
        db_manager.execute_update(
            "DELETE FROM collected_data WHERE user_id = ? AND code LIKE ?", [uid, "COL-%"]
        )


def _insert_expiry_raw(sid: str, uid: int, expires_iso: str):
    """直插一条临时记录（created_at/expires_at 用显式字符串，模拟不同写入形态）。"""
    db_manager.execute_update(
        """
        INSERT INTO temp_collection_results
            (session_id, user_id, title, content, source, created_at, expires_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [sid, uid, "tz-pg", "probe", "probe", datetime.now(timezone.utc).isoformat(), expires_iso],
    )


@pytest.fixture
def uid():
    """返回一个确定的测试用户 id，并在结束时清理其测试数据。"""
    _uid = 900001  # 远离真实用户区段，避免碰撞
    _ensure_user(_uid)
    yield _uid
    db_manager.execute_update(
        "DELETE FROM temp_collection_results WHERE user_id = ?", [_uid]
    )
    db_manager.execute_update(
        "DELETE FROM collected_data WHERE user_id = ?", [_uid]
    )
    # 保留 users 行（幂等重建简单），避免误删其它用例数据


# =============================================================================
# 缺陷 B：PG 无时区列回读形态 + 判定与进程时区无关
# =============================================================================

class TestPgExpiryTimeZoneAgnostic:
    def test_pg_column_reads_back_naive_without_offset(self, uid):
        """确证 PG timestamp without time zone 读回 naive（不带 tzinfo）——编排方取证点。

        写入 aware（+00:00）字符串到无时区列：PG 丢弃偏移、按字面墙钟存，
        读回 naive datetime（offset 不保留）。
        """
        _require_postgresql()
        sid = f"tz-pg-naive-{uuid.uuid4().hex[:8]}"
        try:
            now_utc = datetime.now(timezone.utc)
            _insert_expiry_raw(sid, uid, now_utc.isoformat())  # 带 +00:00 写入
            rows = db_manager.execute_query(
                "SELECT expires_at FROM temp_collection_results WHERE session_id = ?", [sid]
            )
            assert rows, "应插入成功"
            raw = rows[0]["expires_at"]
            assert isinstance(raw, datetime), f"execute_query 读回应为 datetime，实际 {type(raw)}"
            assert raw.tzinfo is None, f"PG 无时区列读回应为 naive，实际 {raw!r}（tzinfo={raw.tzinfo!r}）"
        finally:
            _cleanup_sid(sid, uid)

    def test_utc_and_naive_write_forms_agree(self, uid):
        """未来 4h：aware UTC（+00:00）与 naive-UTC 两种写入在 PG 上存同一墙钟 → 判定一致（未过期）。

        PG 无时区列对两者都存 UTC 墙钟（aware 偏移被丢弃、naive 原样），
        修复侧 `tzinfo is None → replace(UTC)` 保证两种形态都被解释为 UTC。
        """
        _require_postgresql()
        now_utc = datetime.now(timezone.utc)
        expires = now_utc + timedelta(hours=4)
        sids = [f"tz-pg-fu{uuid.uuid4().hex[:6]}", f"tz-pg-fn{uuid.uuid4().hex[:6]}"]
        try:
            _insert_expiry_raw(sids[0], uid, expires.isoformat())  # aware +00:00
            _insert_expiry_raw(sids[1], uid, expires.replace(tzinfo=None).isoformat())  # naive

            repo = TempResultRepository()
            results = [repo.is_session_expired(s) for s in sids]
            assert results == [False, False], f"两种写入形态应一致（未来未过期），实际 {results}"
        finally:
            for s in sids:
                _cleanup_sid(s, uid)

    def test_past_expiry_utc_and_naive_agree(self, uid):
        """过去 4h：UTC 表示 / naive 表示 → 判定一致（已过期）。"""
        _require_postgresql()
        now_utc = datetime.now(timezone.utc)
        expires = now_utc - timedelta(hours=4)
        sids = [f"tz-pg-pu{uuid.uuid4().hex[:6]}", f"tz-pg-pn{uuid.uuid4().hex[:6]}"]
        try:
            _insert_expiry_raw(sids[0], uid, expires.isoformat())
            _insert_expiry_raw(sids[1], uid, expires.replace(tzinfo=None).isoformat())

            repo = TempResultRepository()
            results = [repo.is_session_expired(s) for s in sids]
            assert results == [True, True], f"两种写入形态应一致（过去已过期），实际 {results}"
        finally:
            for s in sids:
                _cleanup_sid(s, uid)

    def test_create_via_repo_writes_utc_wallclock(self, uid):
        """repository.create() 在 PG 上写入 UTC 墙钟（读回 naive，墙钟≈now_utc+24h）。

        关键断言：墙钟值与 UTC 时刻对齐（不是本地 CST 墙钟）——若写入误用
        datetime.now()（CST），则墙钟比 UTC 大 8 小时，本断言超时差范围即红。
        """
        _require_postgresql()
        repo = TempResultRepository()
        sid = f"tz-pg-create-{uuid.uuid4().hex[:8]}"
        try:
            row = repo.create({"title": "t", "content": "c", "source": "pg"}, user_id=uid, session_id=sid)
            assert row is not None
            # 修复后：新会话未过期
            assert repo.is_session_expired(sid) is False

            rows = db_manager.execute_query(
                "SELECT expires_at FROM temp_collection_results WHERE session_id = ?", [sid]
            )
            raw = rows[0]["expires_at"]
            assert isinstance(raw, datetime) and raw.tzinfo is None  # PG 截断偏移
            # UTC 墙钟语义：expires ≈ now_utc(无 tz) + 24h；容忍 60s 时钟漂移
            expected = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=24)
            delta = abs((expected - raw).total_seconds())
            assert delta < 60, (
                f"expires_at 应为 UTC 墙钟（≈now_utc+24h），实际墙钟={raw}，期望≈{expected}，偏差 {delta}s"
            )
        finally:
            _cleanup_sid(sid, uid)

    def test_judgement_independent_of_process_timezone(self, uid):
        """QA 验收标准：同一行记录在 TZ=Asia/Shanghai 与 TZ=UTC 两进程下判定一致。

        用子进程分别设置 TZ 调用 is_session_expired，输出必须相同。
        旧实现在 CST 进程读 UTC 墙钟会提前 8h 误判过期（本用例差异即红）。
        """
        _require_postgresql()
        import os
        import subprocess
        import sys

        repo = TempResultRepository()
        sid = f"tz-pg-tz-{uuid.uuid4().hex[:8]}"
        try:
            now_utc = datetime.now(timezone.utc)
            # UTC 墙钟：未来 4h（CST 进程旧实现会把"还差 4h 过期"判成"已过期"）
            _insert_expiry_raw(sid, uid, (now_utc + timedelta(hours=4)).replace(tzinfo=None).isoformat())

            probe = r'''
import sys
from backend.repositories.temp_result_repository import TempResultRepository
print(TempResultRepository().is_session_expired(sys.argv[1]), end="")
'''
            # 解释器与工作目录必须动态推导：原实现硬编码了作者本机的
            # venv 路径与 worktree 路径，在 CI / 其他机器上必然 FileNotFoundError。
            # 与 backend/tests/conftest.py 的动态路径推导口径一致
            # （见 conftest 里禁止硬编码主仓绝对路径的兜底断言）。
            # 仓库根 = 本文件上溯 4 层（backend/tests/integration/x.py → 仓库根）；
            # 子进程以仓库根为 cwd 才能 import backend.*（命名空间包，backend/ 无 __init__.py）。
            _project_root = os.path.dirname(
                os.path.dirname(
                    os.path.dirname(
                        os.path.dirname(os.path.abspath(__file__))
                    )
                )
            )
            py = sys.executable
            results = {}
            for tzname in ("Asia/Shanghai", "Etc/UTC"):
                env = dict(__import__("os").environ)
                env["TZ"] = tzname
                env.pop("PYTHONPATH", None)
                env.pop("VIRTUAL_ENV", None)
                # 子进程需要能 import backend.*（命名空间包），故以仓库根为 cwd
                proc = subprocess.run(
                    [py, "-c", probe, sid],
                    cwd=_project_root,
                    env=env, capture_output=True, text=True, timeout=60,
                )
                assert proc.returncode == 0, f"TZ={tzname} 子进程失败: {proc.stderr}"
                results[tzname] = proc.stdout.strip()

            assert results["Asia/Shanghai"] == results["Etc/UTC"], (
                f"过期判定必须与进程时区无关：CST={results['Asia/Shanghai']} vs UTC={results['Etc/UTC']}"
            )
            assert results["Asia/Shanghai"] == "False", (
                f"未来 4h 的会话不应过期（修复语义），实际 CST 判定={results['Asia/Shanghai']!r}"
            )
        finally:
            _cleanup_sid(sid, uid)


# =============================================================================
# 写点 3 复验（BUG-PGWRITE-02）：retain 后 collected_data 真实落库 + 临时行删除
# =============================================================================

class TestRetainWritePoint3:
    async def test_retain_persists_collected_data_and_removes_temp(self, uid):
        """PSQL 同级证据：retain 后 collected_data 有行、temp_collection_results 该会话 0 行。"""
        _require_postgresql()
        from backend.routers.temp_results import RetainRequest, retain_collection_results

        repo = TempResultRepository()
        sid = f"tz-retain-{uuid.uuid4().hex[:8]}"
        try:
            # 1) 建一条临时记录（走 repository，修复后 UTC 语义）
            repo.create({
                "title": "QA临时结果标题", "content": "正文", "source": "weibo",
                "source_url": "https://example.com/x", "metadata": {"keywords": ["qa"]},
            }, user_id=uid, session_id=sid)
            assert repo.get_by_session(sid, uid), "临时记录应存在"

            # 2) 调用 retain（真实 router 逻辑，内部走 db_manager.execute_query INSERT）
            resp = await retain_collection_results(
                RetainRequest(session_id=sid, retain_all=True),
                current_user={"id": uid},
            )
            assert resp["status"] == "success"
            assert resp["data"]["retained_count"] == 1, f"响应: {resp}"

            # 3) psql 同级证据：collected_data 真实有行（独立连接读）
            rows = db_manager.execute_query(
                "SELECT id, user_id, title, platform FROM collected_data WHERE user_id = ? AND title = ?",
                [uid, "QA临时结果标题"],
            )
            assert len(rows) == 1, f"collected_data 应真实落库 1 行，实际 {len(rows)} 行"
            assert rows[0]["platform"] == "weibo"

            # 4) 临时行已删除（retain 后清理逻辑正确）
            left = repo.get_by_session(sid, uid)
            assert left == [], f"保留后临时行应删除，实际剩余 {len(left)} 行"

            # 5) 幂等性：临时行已删 ⇒ 会话不存在 ⇒ 再次 retain 抛 404 SESSION_NOT_FOUND
            #    （session_exists 前置校验，不返回 retained_count=0）
            from fastapi import HTTPException as FastAPIHTTPException
            with pytest.raises(FastAPIHTTPException) as exc_info:
                await retain_collection_results(
                    RetainRequest(session_id=sid, retain_all=True),
                    current_user={"id": uid},
                )
            assert exc_info.value.status_code == 404
        finally:
            _cleanup_sid(sid, uid)