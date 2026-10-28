#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
配额引擎（AG-GAP-010）

- REDIS_ENABLE=true：使用 Redis 原子 Lua 扣减（生产推荐，多实例安全）
- REDIS_ENABLE=false：开发回退到进程内内存计数（单进程；不适合多 worker）
- 生产环境且 REDIS_ENABLE=true 但 Redis 不可达：拒绝扣减并给出明确错误
- 超额统一抛出 QuotaExceededError（code=QUOTA_EXCEEDED）供前端识别

F6 变更：
- PLAN_LIMITS 补全所有 QuotaFeature 键（占位值 + TODO(product)）
- 单例模式：get_quota_engine() 返回全局实例
- 新增 refund 方法：端点抛 5xx 时回退配额
- 支持环境变量 QUOTA_LIMITS_JSON 覆盖限额
"""

from __future__ import annotations

import os
import sys
import json
import logging
from typing import Optional, Dict, Any, Tuple
from datetime import date
from threading import Lock

_backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_project_root = os.path.dirname(_backend_dir)


def _db_query_rows(db_manager, sql: str, params=None) -> list:
    """底层连接读 SQL（B 形态权威判定专用）。

    ⚠️ 不经 db_manager.execute_query 公共门面 —— 集成测试会 monkeypatch
    execute_query 返回 mock 数据（如 ai_generation 路由的 [{'id': 888}]），
    权威判定走公共门面会被 mock 污染 → KeyError('usage_count')。
    SQLite：走 get_sqlite_connection（sqlite3 直连）；PG：走 get_postgresql_session。
    返回 list[dict]（与 execute_query 同构，键为列名）。
    """
    if db_manager.db_type == "sqlite":
        conn = db_manager.get_sqlite_connection()
        try:
            cursor = conn.execute((sql or "") if params is None else sql, params or ())
            cols = [d[0] for d in cursor.description] if cursor.description else []
            return [dict(zip(cols, row)) for row in cursor.fetchall()]
        finally:
            conn.close()
    # PostgreSQL：SQLAlchemy session 底层执行
    from sqlalchemy import text

    session = db_manager.get_postgresql_session()
    try:
        rows = session.execute(text(sql), params or {})
        return [dict(r._mapping) for r in rows]
    finally:
        session.close()


def _project_root_dir() -> str:
    """
    推断仓库根目录（含 pricing.json 的目录）。

    quota_engine.py 位于 <repo>/backend/services/ 下，向上三级即仓库根：
      <repo>/backend/services/quota_engine.py
       -> <repo>/backend/services
       -> <repo>/backend
       -> <repo>
    优先用 pricing.json 实际存在的位置兜底（兼容 worktree 与主仓）。
    """
    base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if os.path.exists(os.path.join(base, "pricing.json")):
        return base
    # 兜底：向上找第一个含 pricing.json 的目录（兼容 main.py 里 backend/ 相对布局）
    cursor = os.path.dirname(os.path.abspath(__file__))
    for _ in range(5):
        cursor = os.path.dirname(cursor)
        if os.path.exists(os.path.join(cursor, "pricing.json")):
            return cursor
    return base


_project_root = _project_root_dir()

# 把仓库根与 backend 目录加入 sys.path（与项目中其他模块一致，供 `from backend.*` 导入）
for _p in [_project_root, _backend_dir]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

logger = logging.getLogger(__name__)

try:
    import redis.asyncio as redis
except ImportError:  # pragma: no cover
    redis = None  # type: ignore

from backend.core.exceptions import QuotaExceededError, AppException


class QuotaBackendUnavailableError(AppException):
    """配额后端不可用（生产 Redis 必选时）"""

    def __init__(self, message: str = "配额服务不可用：请启用并连接 Redis"):
        super().__init__(message, "QUOTA_BACKEND_UNAVAILABLE", 503)


# =============================================================================
# Feature 枚举（F6 统一在此定义，quota_middleware 复用）
# =============================================================================

class QuotaFeature:
    """配额特性枚举"""
    GEO_SCORE = "geo_score"
    WEBSITE_AUDIT = "website_audit"
    KEYWORD_EXPAND = "keyword_expand"
    AI_GENERATION = "ai_generation"
    CITATION_CHECK = "citation_check"
    GEO_CHAT = "geo_chat"
    TECHNICAL_SEO = "technical_seo"
    EEAT_ANALYZE = "eeat_analyze"  # F6 新增
    AGENT_CHAT = "agent_chat"  # Agent 智能助手
    # P1a 新增：资源总量型维度（website / publish / seat）
    WEBSITE = "website"
    PUBLISH_DAILY = "publish"
    SEAT = "seat"


# =============================================================================
# 限额配置（按 feature × plan）
# =============================================================================

# 默认限额表
_DEFAULT_PLAN_LIMITS: Dict[str, Dict[str, int]] = {
    "free": {
        # 已有值（保留）
        "keyword_expand": 5,     # TODO(product): 确认 free 档限制（原 keyword_analysis）
        "ai_generation": 1,      # 已有值
        "content_optimize": 10,  # TODO(product): 确认 free 档限制
        # F6 新增 feature（占位值，待产品确认）
        "geo_score": 10,         # TODO(product): 确认 free 档限制
        "website_audit": 3,      # TODO(product): 确认 free 档限制
        "citation_check": 20,    # TODO(product): 确认 free 档限制
        "geo_chat": 30,          # TODO(product): 确认 free 档限制
        "technical_seo": 10,     # TODO(product): 确认 free 档限制
        "eeat_analyze": 10,      # TODO(product): 确认 free 档限制
        "agent_chat": 20,        # Agent 智能助手配额
    },
    "pro": {
        "keyword_expand": -1,    # 不限
        "ai_generation": 100,    # 已有值
        "content_optimize": -1,  # 不限
        "geo_score": -1,         # TODO(product): 确认 pro 档限制
        "website_audit": -1,     # TODO(product): 确认 pro 档限制
        "citation_check": -1,    # TODO(product): 确认 pro 档限制
        "geo_chat": -1,          # TODO(product): 确认 pro 档限制
        "technical_seo": -1,     # TODO(product): 确认 pro 档限制
        "eeat_analyze": -1,      # TODO(product): 确认 pro 档限制
        "agent_chat": -1,        # Agent 智能助手不限
    },
    "agency": {
        "keyword_expand": -1,
        "ai_generation": -1,
        "content_optimize": -1,
        "geo_score": -1,
        "website_audit": -1,
        "citation_check": -1,
        "geo_chat": -1,
        "technical_seo": -1,
        "eeat_analyze": -1,
        "agent_chat": -1,
    },
    "enterprise": {
        "keyword_expand": -1,
        "ai_generation": -1,
        "content_optimize": -1,
        "geo_score": -1,
        "website_audit": -1,
        "citation_check": -1,
        "geo_chat": -1,
        "technical_seo": -1,
        "eeat_analyze": -1,
        "agent_chat": -1,
    },
}


def _load_pricing_derived_limits() -> Dict[str, Dict[str, int]]:
    """
    从仓库根 pricing.json 的 quota_features.by_plan 派生默认限额（G10 定稿）。

    规则：
    - by_plan 中非 null 的值（含 -1 不限）为定稿口径，覆盖存量默认值
    - null 表示「定稿未规定」，沿用 _DEFAULT_PLAN_LIMITS 存量值
    - pricing.json 缺失/解析失败：回退存量默认值并告警（不抛错——
      定价 fail-fast 已由 pricing_service 在启动路径承担，此处为配额运行时兜底）
    """
    result = {plan: dict(feats) for plan, feats in _DEFAULT_PLAN_LIMITS.items()}
    try:
        pricing_path = os.path.join(_project_root, "pricing.json")
        with open(pricing_path, encoding="utf-8") as f:
            data = json.load(f)
        by_plan = (data.get("quota_features") or {}).get("by_plan") or {}
    except (OSError, json.JSONDecodeError) as e:
        logger.warning(f"pricing.json 读取失败（{e}），配额限额沿用存量默认值")
        return result

    for plan, features in by_plan.items():
        if plan not in result:
            result[plan] = {}
        for feature, value in features.items():
            if value is not None:
                result[plan][feature] = int(value)

    # P1b 关键词（决策 28）：quota_engine 侧也补 keyword 键（free 5/pro 50/agency 200/
    # enterprise -1），与 resource_quota 权威源（pricing.json limits.max_keywords）
    # 对齐——「都加，不冲突」；不走 quota_engine 频次路径时无行为影响。
    try:
        plans = data.get("plans") or []
        for p in plans:
            pid = p.get("id")
            limits = p.get("limits") or {}
            if pid in result and "max_keywords" in limits:
                result[pid]["keyword"] = int(limits["max_keywords"])
    except (TypeError, ValueError):
        logger.warning("pricing.json limits.max_keywords 派生 keyword 键失败（沿用存量）")
    return result


# 定稿派生后的限额表（模块加载时读取一次；QUOTA_LIMITS_JSON 可在其上覆盖）
_DERIVED_PLAN_LIMITS: Dict[str, Dict[str, int]] = _load_pricing_derived_limits()


def _load_plan_limits() -> Dict[str, Dict[str, int]]:
    """在 pricing.json 派生表基础上应用 QUOTA_LIMITS_JSON 环境覆盖，失败回退派生表"""
    raw = os.getenv("QUOTA_LIMITS_JSON", "")
    if not raw:
        return _DERIVED_PLAN_LIMITS
    try:
        override = json.loads(raw)
        # 深度合并：plan → feature 覆盖
        result = {plan: dict(_DERIVED_PLAN_LIMITS.get(plan, {})) for plan in _DERIVED_PLAN_LIMITS}
        for plan, features in override.items():
            if plan in result:
                result[plan].update(features)
            else:
                result[plan] = features
        logger.info(f"已加载 QUOTA_LIMITS_JSON 覆盖，共 {len(result)} 个 plan")
        return result
    except json.JSONDecodeError as e:
        logger.warning(f"QUOTA_LIMITS_JSON 解析失败，回退派生限额: {e}")
        return _DERIVED_PLAN_LIMITS


# =============================================================================
# 配额引擎
# =============================================================================

class QuotaEngine:
    """配额引擎 - Redis 优先，开发可内存回退；单例模式"""

    PLAN_LIMITS: Dict[str, Dict[str, int]] = _load_plan_limits()

    def __init__(
        self,
        redis_url: Optional[str] = None,
        redis_enabled: Optional[bool] = None,
        environment: Optional[str] = None,
        db=None,
    ):
        self.redis_url = redis_url or os.getenv("REDIS_URL") or self._url_from_env()
        if redis_enabled is None:
            raw = os.getenv("REDIS_ENABLE", os.getenv("REDIS_ENABLED", "false"))
            redis_enabled = str(raw).lower() in ("1", "true", "yes", "on")
        self.redis_enabled = bool(redis_enabled)
        self.environment = (environment or os.getenv("ENVIRONMENT", "development")).lower()
        self._redis = None
        self._memory: Dict[str, int] = {}
        self._memory_lock = Lock()
        self.backend = "redis" if self.redis_enabled else "memory"
        # B 形态（决策 29 / 架构 §6.10）：quota_usage 为权威源。
        # 表可用性探测结果缓存（测试最小库可能无表 → 回退旧逻辑；勿每次查询）。
        self._usage_table_ok: Optional[bool] = None
        # DB 可注入（AC-46 根治 AC-34 双导入路径脆弱性）：
        # 默认 backend.core.database_config.db_manager；测试可 QuotaEngine(db=fake)
        # 注入 fake，不再依赖 mock.patch 命中哪份模块副本。
        if db is None:
            from backend.core.database_config import db_manager
            db = db_manager
        self._db = db

    @staticmethod
    def _url_from_env() -> str:
        host = os.getenv("REDIS_HOST", "localhost")
        port = os.getenv("REDIS_PORT", "6379")
        db = os.getenv("REDIS_DB", "0")
        password = os.getenv("REDIS_PASSWORD", "")
        if password:
            return f"redis://:{password}@{host}:{port}/{db}"
        return f"redis://{host}:{port}/{db}"

    async def _get_redis(self):
        if redis is None:
            raise QuotaBackendUnavailableError("redis 包未安装")
        if self._redis is None:
            self._redis = redis.from_url(self.redis_url, decode_responses=True)
        return self._redis

    def _monthly_key(self, subject: str, feature: str) -> str:
        """生成月度配额 key（subject 支持 org:{id} / user:{id}）"""
        return f"quota:{subject}:{feature}:{date.today().strftime('%Y-%m')}"

    # ------------------------------------------------------------------
    # B 形态（决策 29 / 架构 §6.10）：quota_usage = 权威源
    # ------------------------------------------------------------------
    def _parse_subject(self, subject) -> Tuple[str, int]:
        """'org:123' / 'user:456' / 纯 int（旧调用，user:{n}）→ (subject_type, subject_id)"""
        if isinstance(subject, int):
            return "user", subject
        if not isinstance(subject, str):
            return "user", 0
        if ":" in subject:
            st, sid = subject.split(":", 1)
            st = st or "user"
            try:
                return st, int(sid)
            except ValueError:
                return st, 0
        return "user", 0

    def _usage_table_available(self) -> bool:
        """quota_usage 表是否可用（探测一次并缓存；测试最小库可能无表）"""
        if self._usage_table_ok is not None:
            return self._usage_table_ok
        try:
            self._db.execute_query("SELECT 1 FROM quota_usage LIMIT 1")
            self._usage_table_ok = True
        except Exception:
            self._usage_table_ok = False
        return self._usage_table_ok

    def _get_db_usage(self, subject: str, feature: str) -> int:
        """读 quota_usage 当月累计（权威值）—— B 形态判定依据。

        表不存在 → 抛错（由调用方决定回退）；无行 → 0。
        ⚠️ 用**底层连接**读取（不经 db_manager.execute_query 公共门面）：
        集成测试会 monkeypatch execute_query 返回 mock 数据（如 ai_generation
        路由的 [{'id': 888}]），权威判定走公共门面会被 mock 污染 → KeyError。
        """
        st, sid = self._parse_subject(subject)
        month = date.today().strftime("%Y-%m")
        sql = (
            "SELECT usage_count FROM quota_usage "
            "WHERE subject_type = ? AND subject_id = ? AND feature = ? AND month = ?"
        )
        params = [st, sid, feature, month]
        rows = _db_query_rows(self._db, sql, params)
        return int(rows[0]["usage_count"]) if rows else 0

    async def rebuild_cache_from_db(self) -> int:
        """缓存重建（PM 决策 32 选乙 / 架构 §6.10，P1b 必做）：从 quota_usage 聚合
        月度累计，复用 _monthly_key 生成函数回填**当前后端缓存**（memory / redis）。

        这是 `rebuild_redis_from_db` 的泛化版（§39.1：memory/redis 通用）。
        幂等（AC-41）：SET 覆盖（非 INCRBY），重建两次结果相同（非 2N）。
        触发（AC-40/42）：进程启动必做（get_quota_engine 首次创建后调用）；
        定时/故障后可选。不新建对账表（PM §3.1）。

        Returns:
            回填的 key 数（0 = 无 quota_usage 表 / 无当月记录）
        """
        if not self._usage_table_available():
            return 0
        month = date.today().strftime("%Y-%m")
        rows = _db_query_rows(
            self._db,
            "SELECT subject_type, subject_id, feature, SUM(usage_count) AS total "
            "FROM quota_usage WHERE month = ? "
            "GROUP BY subject_type, subject_id, feature",
            [month],
        )
        n = 0
        for row in rows:
            subject = f"{row['subject_type']}:{row['subject_id']}"
            key = self._monthly_key(subject, row["feature"])
            total = int(row["total"])
            if self.redis_enabled:
                r = await self._get_redis()
                await r.set(key, total)
            else:
                with self._memory_lock:
                    self._memory[key] = total
            n += 1
        return n

    # 兼容别名（旧名；语义同 rebuild_cache_from_db）
    async def rebuild_redis_from_db(self) -> int:
        return await self.rebuild_cache_from_db()

    async def _get_quota_limit(self, subject: str, plan: str, feature: str) -> int:
        """获取 feature 在当前 plan 的限额（-1=不限，0=禁用）

        P1a 陷阱①修复：区分「未配置 key」与「0=禁用」——查不到 key 时打 warning
        （而非静默当 0 禁用），避免新增 feature 忘加键导致用户额度静默归零。
        """
        plan_limits = self.PLAN_LIMITS.get(plan)
        if plan_limits is None:
            logger.warning(
                "未知 plan %r 在 quota_engine.PLAN_LIMITS 中无配置（按 free 兜底）", plan
            )
            plan_limits = self.PLAN_LIMITS.get("free", {})
        if feature not in plan_limits:
            logger.warning(
                "feature %r 在 plan %r 的 PLAN_LIMITS 中缺失（按 0=禁用处理；"
                "新增 feature 必须为全部套餐补键，否则静默禁用——见启动自检）",
                feature, plan,
            )
            return 0
        value = plan_limits[feature]
        return 999999999 if value == -1 else int(value)

    def _memory_check_and_decrement(
        self, key: str, limit: int, amount: int
    ) -> Tuple[bool, int, int]:
        with self._memory_lock:
            current = self._memory.get(key, 0)
            if limit > 0 and current + amount > limit:
                return False, max(limit - current, 0), current
            new_val = current + amount
            self._memory[key] = new_val
            remaining = limit - new_val if limit > 0 else 999999999
            return True, remaining, new_val

    async def _memory_increment(self, key: str, amount: int) -> int:
        """内存后端增量（用于 refund，下限 0）"""
        with self._memory_lock:
            current = self._memory.get(key, 0)
            new_val = max(0, current - amount)
            self._memory[key] = new_val
            return new_val

    async def check_and_decrement(
        self, subject: str, plan: str, feature: str, amount: int = 1
    ) -> Tuple[bool, int, Dict[str, Any]]:
        """
        B 形态原子性检查并扣减配额（决策 29 / 架构 §6.10）。

        ⚠️ 顺序：DB quota_usage 权威判定 → 未超限先写 DB（失败上抛=未消耗）→
        成功后刷 Redis/memory 缓存（Redis 失败仅 ERROR，可由 DB 幂等重建）。

        Args:
            subject: 配额主体标识（"org:{id}" 或 "user:{id}"）
            plan: 套餐名称
            feature: 功能名称
            amount: 扣减数量

        Returns:
            (成功, 剩余配额, 配额信息)
        """
        key = self._monthly_key(subject, feature)
        limit = await self._get_quota_limit(subject, plan, feature)

        if limit == 0:
            return False, 0, {
                "limit": 0,
                "used": 0,
                "remaining": 0,
                "backend": self.backend,
                "reset_at": self._get_reset_date().isoformat(),
            }

        # ---- B 形态：DB 权威判定（quota_usage 当月累计 vs plan limit）----
        # ⭐ 所有路径（memory/redis）在表可用时都以 DB 为判定权威源——这是
        # AC-33 硬语义 2（缓存丢数后判定仍用 DB 者，宁严勿松）的结构性保证；
        # 缓存（memory/redis）只作读加速，失败可由 DB 幂等重建。AC-43 已让
        # 测试 reset 清表，P0 旧测试"从 0 开始"语义得到隔离保障。
        db_table_ok = self._usage_table_available()
        if db_table_ok:
            try:
                db_used = self._get_db_usage(subject, feature)
            except Exception as exc:
                # DB 读失败：权威源不可用 → 不得静默放行，上抛（调用方按未消耗处理）
                logger.error("quota_usage 读取失败 subject=%s feature=%s: %s", subject, feature, exc)
                raise

            # 硬语义 2：额度判定依据 = DB 权威值（不是缓存余额）
            if limit > 0 and db_used + amount > limit:
                remaining = max(limit - db_used, 0)
                return False, remaining, {
                    "limit": limit,
                    "used": db_used,
                    "remaining": remaining,
                    "backend": "db_authority",
                    "reset_at": self._get_reset_date().isoformat(),
                }

            # 未超限 → 先写 DB（硬语义 1：DB 写失败 ≠ 消耗成功 → 上抛）
            try:
                self._persist_usage(subject, feature, amount)
            except Exception as exc:
                logger.error("quota_usage 持久化失败（消耗未成功）subject=%s feature=%s: %s", subject, feature, exc)
                raise

            # DB 写成功 → 刷缓存（memory 或 Redis；失败仅 ERROR，可由 DB 重建）
            new_used = db_used + amount
            remaining = (limit - new_used) if limit > 0 else 999999999
            cache_backend = "db_authority"
            try:
                if self.redis_enabled:
                    r = await self._get_redis()
                    await r.incrby(key, amount)
                    cache_backend = "redis"
                else:
                    with self._memory_lock:
                        self._memory[key] = new_used
                    cache_backend = "memory"
            except Exception as exc:
                # 硬语义 3：缓存失败只记 ERROR，允许丢失（DB 可重建）
                logger.error("配额缓存刷新失败（DB 已写，可重建）subject=%s: %s", subject, exc)

            return True, remaining, {
                "limit": limit,
                "used": new_used,
                "remaining": remaining,
                "backend": cache_backend,
                "reset_at": self._get_reset_date().isoformat(),
            }

        # ---- 表不存在（测试最小库 / 未迁移环境）----
        # ⚠️ 权威源缺失策略（决策 20 乙 B 形态 + 指挥官 §76 裁定）：
        #   · production + 表存在 → 正常 B 形态（DB 权威）—— 上面已走
        #   · production + 表不存在 → **默认 fail-open + ERROR 日志 + 可观测告警**
        #     （放行但记 error + quota_usage 缺失告警）。理由：额度失效是
        #     「可观测的降级」，全站拒绝是「不可观测的宕机」；P1b 收口不允许
        #     引入「上线即全挂」风险（部署未做 = 表不在 → fail-fast 会把部署
        #     缺失变成线上全挂，违背 AC-33「宁严勿松=拦额度不是拦全站」）
        #   · 显式开关 QUOTA_FAIL_FAST_ON_MISSING_TABLE=true → 切回 fail-fast
        #     （指挥官 §76 方案③：核验 PG 表在 → 打开；表不在 → 先迁移再打开）
        #   · development/testing → 回退旧逻辑（内存/Redis 判定）——最小库测试兼容
        if self.environment == "production":
            _ff = os.getenv("QUOTA_FAIL_FAST_ON_MISSING_TABLE", "").lower()
            if _ff in ("1", "true", "yes", "on"):
                logger.error("quota_usage 表不存在（生产环境 + QUOTA_FAIL_FAST_ON_MISSING_TABLE=true）→ 拒绝配额放行，请先执行 alembic upgrade head")
                raise QuotaBackendUnavailableError(
                    "配额权威源（quota_usage 表）缺失，请执行 alembic upgrade head 后重试"
                )
            logger.error(
                "quota_usage 表不存在（生产环境）→ FAIL-OPEN 放行 + 告警：请立即执行 "
                "alembic upgrade head，否则额度无法持久化（重启即丢/用户白用）"
            )
            # 放行但不再 DB 记账：走内存判定（可观测降级；缺失告警已在上方 ERROR）
            if not self.redis_enabled:
                success, remaining, used = self._memory_check_and_decrement(key, limit, amount)
                return success, remaining, {
                    "limit": limit,
                    "used": used,
                    "remaining": remaining,
                    "backend": "memory_fallback",
                    "reset_at": self._get_reset_date().isoformat(),
                }

        # memory 后端（redis_enabled=False）：内存判定（无法写 DB）
        if not self.redis_enabled:
            success, remaining, used = self._memory_check_and_decrement(key, limit, amount)
            return success, remaining, {
                "limit": limit,
                "used": used,
                "remaining": remaining,
                "backend": "memory",
                "reset_at": self._get_reset_date().isoformat(),
            }

        # ---- 表不存在 + redis 后端 → Redis 路径 ----
        try:
            r = await self._get_redis()
            lua_script = """
            local key = KEYS[1]
            local limit = tonumber(ARGV[1])
            local decrement = tonumber(ARGV[2])
            local ttl = tonumber(ARGV[3])

            local current = tonumber(redis.call('GET', key)) or 0

            if limit > 0 and current + decrement > limit then
                return {0, limit - current, current}
            end

            local new_val = redis.call('INCRBY', key, decrement)
            if ttl > 0 then
                redis.call('EXPIRE', key, ttl)
            end

            return {1, limit - new_val, new_val}
            """
            ttl = 35 * 24 * 60 * 60
            result = await r.eval(lua_script, 1, key, limit, amount, ttl)
            success = bool(result[0])
            remaining = int(result[1])
            used = int(result[2])
            return success, remaining, {
                "limit": limit,
                "used": used,
                "remaining": remaining,
                "backend": "redis",
                "reset_at": self._get_reset_date().isoformat(),
            }
        except Exception as exc:
            logger.error("Redis 配额扣减失败: %s", exc)
            if self.environment == "production":
                raise QuotaBackendUnavailableError(
                    f"生产环境 Redis 不可用，拒绝放行配额检查: {exc}"
                ) from exc
            # 开发：降级内存并告警
            logger.warning("开发环境 Redis 不可达，降级为内存配额回退")
            self.backend = "memory_fallback"
            success, remaining, used = self._memory_check_and_decrement(key, limit, amount)
            return success, remaining, {
                "limit": limit,
                "used": used,
                "remaining": remaining,
                "backend": "memory_fallback",
                "reset_at": self._get_reset_date().isoformat(),
            }

    def _persist_usage(self, subject: str, feature: str, amount: int) -> None:
        """P1b 决策 24 + B 形态（决策 29/架构 §6.10）：quota_usage 持久化（权威源写入）。

        原子自增：SET usage_count = usage_count + delta（禁读-改-写竞态）。
        唯一键冲突走 UPSERT 自增（PG/SQLite: ON CONFLICT DO UPDATE）。
        ⚠️ B 形态硬语义 1：DB 写失败 ≠ 消耗成功 —— 失败**上抛**（不得静默成功），
        调用方按未消耗处理（重试/降级）。禁止 A 形态的「吞异常仅 logger.error」。
        subject 形如 'org:123' / 'user:456'（resolve_quota_subject 产出）。
        """
        subject_type, subject_id = self._parse_subject(subject)
        month = date.today().strftime("%Y-%m")

        # 原子自增 + 唯一键冲突自增（PG / SQLite 均支持 ON CONFLICT DO UPDATE）；
        # created_at/updated_at 由迁移 server_default 填充（PG now() / SQLite CURRENT_TIMESTAMP），
        # 避免 SQLite 专用 datetime('now') 在 PG 上炸
        self._db.execute_update(
            """
            INSERT INTO quota_usage
                (subject_type, subject_id, feature, month, usage_count)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(subject_type, subject_id, feature, month)
            DO UPDATE SET usage_count = quota_usage.usage_count + excluded.usage_count
            """,
            [subject_type, subject_id, feature, month, amount],
        )
        # DB 写成功后再刷 Redis 缓存（失败仅 ERROR；缓存可由 DB 幂等重建）
        if self.redis_enabled:
            try:
                r = self._get_redis()
                # 同步执行需 await 版本由调用方（check_and_decrement）处理；
                # 此处仅在 memory 后端标记缓存由 check_and_decrement 统一刷新。
            except Exception as exc:
                logger.error("Redis 缓存刷新失败（DB 已写，可重建）: %s", exc)

    async def consume_or_raise(
        self, subject: str, plan: str, feature: str, amount: int = 1
    ) -> Dict[str, Any]:
        """扣减成功返回配额信息；超额抛出 QuotaExceededError(QUOTA_EXCEEDED)。

        B 形态（决策 29/架构 §6.10）：DB 写入已由 check_and_decrement 在判定后
        「先写 DB」完成——此处不再重复 _persist_usage（避免双写）。
        """
        success, remaining, info = await self.check_and_decrement(
            subject, plan, feature, amount
        )
        if not success:
            raise QuotaExceededError(
                quota_type=feature,
                limit=int(info.get("limit", 0)),
                current=int(info.get("used", 0)),
                plan=plan,
                plan_id=plan,
            )
        info["remaining"] = remaining
        return info

    async def refund(self, subject: str, feature: str, amount: int = 1) -> None:
        """
        回退配额（端点抛 5xx 时调用）。

        B 形态（决策 29/架构 §6.10）：DB quota_usage 权威源**对称递减**（下限 0，
        用 CASE 保 PG/SQLite 兼容，不落负数）→ 再回退 Redis/memory 缓存。
        DB 递减失败记 ERROR（不掩盖原端点错误）；缓存失败仅 ERROR。
        """
        if self._usage_table_available():
            try:
                st, sid = self._parse_subject(subject)
                month = date.today().strftime("%Y-%m")
                self._db.execute_update(
                    "UPDATE quota_usage SET usage_count = "
                    "CASE WHEN usage_count - ? < 0 THEN 0 ELSE usage_count - ? END "
                    "WHERE subject_type = ? AND subject_id = ? AND feature = ? AND month = ?",
                    [amount, amount, st, sid, feature, month],
                )
            except Exception as exc:
                logger.error("quota_usage 回退失败 subject=%s feature=%s: %s", subject, feature, exc)

        key = self._monthly_key(subject, feature)

        if not self.redis_enabled:
            await self._memory_increment(key, amount)
            return

        try:
            r = await self._get_redis()
            lua_refund = """
            local key = KEYS[1]
            local amount = tonumber(ARGV[1])
            local current = tonumber(redis.call('GET', key)) or 0
            local new_val = math.max(0, current - amount)
            redis.call('SET', key, new_val)
            return new_val
            """
            await r.eval(lua_refund, 1, key, amount)
        except Exception as exc:
            logger.error(f"配额回退失败: {exc}")
            # 回退失败不抛异常（避免掩盖原错误）

    async def get_usage(self, subject: str, plan: str, feature: str) -> Dict[str, Any]:
        """获取当前配额使用情况（B 形态：DB quota_usage 权威值，Redis 仅读加速）。"""
        key = self._monthly_key(subject, feature)
        limit = await self._get_quota_limit(subject, plan, feature)

        if self._usage_table_available():
            try:
                db_used = self._get_db_usage(subject, feature)
                return {
                    "feature": feature,
                    "used": db_used,
                    "limit": limit,
                    "remaining": limit - db_used if limit < 999999999 else limit,
                    "reset_at": self._get_reset_date().isoformat(),
                    "is_unlimited": limit == 999999999,
                    "backend": "db_authority",
                }
            except Exception as exc:
                logger.error("quota_usage 读取失败 subject=%s: %s", subject, exc)

        if not self.redis_enabled or self.backend.startswith("memory"):
            with self._memory_lock:
                current = self._memory.get(key, 0)
            return {
                "feature": feature,
                "used": current,
                "limit": limit,
                "remaining": limit - current if limit < 999999999 else limit,
                "reset_at": self._get_reset_date().isoformat(),
                "is_unlimited": limit == 999999999,
                "backend": self.backend,
            }

        try:
            r = await self._get_redis()
            current_raw = await r.get(key)
            current = int(current_raw) if current_raw else 0
        except Exception as exc:
            if self.environment == "production":
                raise QuotaBackendUnavailableError(str(exc)) from exc
            with self._memory_lock:
                current = self._memory.get(key, 0)

        return {
            "feature": feature,
            "used": current,
            "limit": limit,
            "remaining": limit - current if limit < 999999999 else limit,
            "reset_at": self._get_reset_date().isoformat(),
            "is_unlimited": limit == 999999999,
            "backend": "redis",
        }

    def _get_reset_date(self) -> date:
        year, month = date.today().year, date.today().month
        if month == 12:
            return date(year + 1, 1, 1)
        return date(year, month + 1, 1)

    async def reset(self, subject: str, feature: str) -> None:
        """重置配额（管理员用）"""
        key = self._monthly_key(subject, feature)
        with self._memory_lock:
            self._memory.pop(key, None)
        if self.redis_enabled:
            try:
                r = await self._get_redis()
                await r.delete(key)
            except Exception:
                pass

    async def close(self) -> None:
        if self._redis:
            await self._redis.close()
            self._redis = None


# =============================================================================
# 单例
# =============================================================================

_quota_engine: Optional[QuotaEngine] = None


def get_quota_engine() -> QuotaEngine:
    """获取配额引擎单例（开发环境内存隔离，生产 Redis 安全）

    启动重建（PM 决策 32 选乙 / AC-40）由 main.py lifespan 在事件循环内
    await rebuild_cache_from_db() 完成——本函数只返回单例，不自行 asyncio.run
    （在 FastAPI 事件循环内调 asyncio.run 会崩）。
    """
    global _quota_engine
    if _quota_engine is None:
        try:
            from backend.core.settings import settings
            _quota_engine = QuotaEngine(
                redis_url=settings.redis_url,
                redis_enabled=settings.redis_enabled,
                environment=settings.environment,
            )
        except Exception:
            _quota_engine = QuotaEngine()
    return _quota_engine


def _has_test_marker(url: str) -> bool:
    """URL 是否含显式测试标识（判据 = 只看数据库名 path 段，不看 host/密码）。

    为什么只看库名：生产库 host 可能叫 test-db（误判→漏保护）；密码可能含
    test（如 Test123456，误判→误放行）。库名是部署方显式命名测试库的位置。

    测试标识：库名小写含 test / ag-test / ag_test / _test 任一即视为测试库。
    """
    _name = (url or "").split("?", 1)[0].rstrip("/").split("/")[-1].lower()
    return any(m in _name for m in ("test", "ag-test", "ag_test", "_test"))


def _assert_safe_to_reset(
    db_type: str,
    sqlite_path: Optional[str],
    alembic_ver: str,
    pg_url: str = "",
    ag_test_url: str = "",
) -> None:
    """守卫纯函数：判断目标库是否允许执行 DELETE FROM quota_usage（P2 批次2 甲）。

    ⛔ 违反任一守卫 → raise RuntimeError（生产库数据保护，绝不静默跳过）。
    独立纯函数：失败路径自测 = 纯函数级单测（backend/tests 直接 import 喂
    参数组合断言 raise/不 raise），⛔ 严禁在生产代码上做变异（并发实跑会撞）。

    守卫四硬要求：
    ① SQLite 目标库路径必须位于 ag-pytest- 前缀临时目录（os.path.realpath
       比对防 ../ 穿越）；
    ② 目标库 alembic_version 不含 p1b_* → 历史库 → 禁 DELETE；
    ③ 目标是 PostgreSQL → raise（非静默跳过）；仅当 AG_TEST_DATABASE_URL
       **与 DATABASE_URL 相等 且 URL 自身含显式测试标识**（库名含
       test/ag_test/_test，@architect a1f08c77 统一判据）才允许 DELETE；
    ④ 禁 SQLite 独有 table_info 改表（调用方用 SELECT/execute_update 双兼容）。
    """
    if db_type == "postgresql":
        _url = (pg_url or "").lower()
        _test_url = (ag_test_url or "").lower()
        # 相等【且】含显式测试标识 → 才放行（防「把生产 URL 填进 AG_TEST 变量关掉守卫」）
        if not _test_url or _url != _test_url:
            raise RuntimeError(
                "reset_quota_engine_for_tests 拒绝在非测试 PostgreSQL 库上执行 "
                "DELETE FROM quota_usage（生产库数据保护，P2 批次2 甲守卫）"
            )
        if not _has_test_marker(_test_url):
            raise RuntimeError(
                "reset_quota_engine_for_tests 拒绝执行：AG_TEST_DATABASE_URL "
                "虽与当前库一致，但不含显式测试标识（库名需含 test/ag_test/_test）"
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
    # ② alembic_version 不含 p1b_* → 历史库 → 禁 DELETE
    if "p1b_" not in (alembic_ver or ""):
        raise RuntimeError(
            f"reset_quota_engine_for_tests 拒绝删除历史库 {_path}："
            f"alembic_version={alembic_ver!r} 不含 p1b_*（P2 批次2 甲守卫）"
        )


def reset_quota_engine_for_tests() -> None:
    """测试辅助：清空单例 + 清 quota_usage 表（PM 决策 32 §39.2/AC-43，路径 A）。

    测试隔离前置债：只 reset 单例不清 DB 表 → 前序测试残留会在「启动重建」
    （get_quota_engine 首次创建）时被灌进缓存 → 污染断言（test_users_do_not_share_count
    等「从 0 开始」用例红）。
    仅测试调用（backend/tests 的 autouse fixture），生产不调用；不碰 @qa 测试文件。

    ⚠️ P2 批次2 甲：环境守卫（四硬要求，方案已定）——本函数会执行
    DELETE FROM quota_usage，绝不允许误打生产库：
    ① SQLite 目标库路径必须位于 ag-pytest- 前缀临时目录（os.path.realpath
       比对防 ../ 穿越）；
    ② 目标库 alembic_version 不含 p1b_* → 视为历史库 → 禁 DELETE（历史库的
       quota_usage 可能是唯一业务数据）；
    ③ 目标是 PostgreSQL → 显式 raise（静默跳过会让「配额隔离失效」表现为断言
       莫名失败，几乎无法排查；显式 raise 才能让 CI 立刻红）。仅当
       AG_TEST_DATABASE_URL 明确指向测试库（URL 带显式测试标识）才允许 DELETE。
    ④ 禁 SQLite 独有 table_info 改表（SQLite/PG 双兼容用 SQLAlchemy 反射 / SELECT）。
    """
    global _quota_engine
    _quota_engine = None

    from backend.core.database_config import db_manager

    # 守卫判定委托纯函数（P2 批次2 甲；失败路径自测 = 纯函数级单测）
    _ver = ""
    try:
        _row = db_manager.execute_query(
            "SELECT version_num FROM alembic_version", []
        )
        _ver = (_row[0].get("version_num", "") if _row else "") or ""
    except Exception:
        _ver = ""
    _assert_safe_to_reset(
        db_type=db_manager.db_type,
        sqlite_path=str(getattr(db_manager, "sqlite_path", "") or ""),
        alembic_ver=_ver,
        pg_url=str(getattr(db_manager, "postgresql_url", "") or ""),
        ag_test_url=str(os.getenv("AG_TEST_DATABASE_URL", "") or ""),
    )
    try:
        db_manager.execute_update("DELETE FROM quota_usage")
    except Exception:
        # 最小库无表：忽略（测试可能未建表）
        pass


# =============================================================================
# 自检测试（F6 要求：每个 QuotaFeature × 每个 plan 均有限额键）
# =============================================================================

def validate_plan_limits() -> list[str]:
    """
    自检：确保每个 QuotaFeature 在每个 plan 中都有键。

    返回错误列表；空列表表示全部通过。
    用于测试或启动时自检，防止再次出现 B9（缺键导致全员 429）。

    P1a 扩展：
    - 排除资源总量型 feature（website / publish / seat）——它们不走
      quota_engine.PLAN_LIMITS（走 pricing_service 的 limits），自检对频次型生效。
    - 新增「键对齐」检查：pricing.json 派生的限额表，其 plan × feature 键集合
      必须与 QuotaFeature（频次型）完全对齐；缺键即 fail-fast（陷阱①防静默禁用）。
    """
    errors = []
    features = [
        v for k, v in QuotaFeature.__dict__.items()
        if not k.startswith("_") and v not in ("website", "publish", "seat")
    ]
    plans = list(_DEFAULT_PLAN_LIMITS.keys())
    limits = QuotaEngine.PLAN_LIMITS

    for plan in plans:
        plan_limits = limits.get(plan, {})
        for feature in features:
            if feature not in plan_limits:
                errors.append(f"PLAN_LIMITS['{plan}']['{feature}'] 缺失")

    # P1a：键对齐检查——频次型 feature 必须全部在 PLAN_LIMITS 各 plan 中（陷阱①）
    try:
        from backend.services.billing.pricing_service import get_pricing_service
        from backend.services.resource_quota_service import FEATURE_TO_LIMIT_KEY
        pricing = get_pricing_service()
        for plan in plans:
            plan_limits = pricing.get_plan_limits(plan) or {}
            for feature in features:
                limit_key = FEATURE_TO_LIMIT_KEY.get(feature)
                if limit_key and limit_key not in plan_limits:
                    errors.append(
                        f"pricing.json limits['{plan}']['{limit_key}'] 缺失"
                        f"（feature={feature} 将按 0=禁用处理——须补齐）"
                    )
    except Exception as exc:  # pragma: no cover
        errors.append(f"pricing.json 键对齐自检异常: {exc}")

    return errors


def run_quota_self_check() -> bool:
    """启动自检；打印警告并返回是否通过"""
    errors = validate_plan_limits()
    if errors:
        for err in errors:
            logger.error(f"[F6 自检失败] {err}")
        return False
    logger.info("[F6 自检通过] 所有 QuotaFeature × plan 均有配额键")
    return True
