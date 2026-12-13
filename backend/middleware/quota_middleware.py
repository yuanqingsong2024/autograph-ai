"""
配额中间件与依赖注入（F6 重写）

F6 变更：
- require_quota 改为 FastAPI 依赖工厂（不再是装饰器）
- 不再向端点注入 _quota_info kwarg
- 支持 yield 依赖（端点抛 5xx 时 refund）
- 支持 manual 模式（缓存命中时不扣费，端点自行调用 quota.consume()）
- 新增 QuotaFeature.EEAT_ANALYZE

用法：
    @router.post("/analyze")
    async def analyze(
        request: GEOScoreRequest,
        current_user: dict = Depends(get_current_user),
        quota: QuotaInfo = Depends(require_quota(QuotaFeature.GEO_SCORE)),
    ):
        # 正常流程
        ...

    # 缓存命中不扣费的端点（manual 模式）：
    @router.post("/analyze")
    async def analyze(
        ...
        quota: QuotaInfo = Depends(require_quota(QuotaFeature.GEO_SCORE, mode="manual")),
    ):
        cached_result = check_cache()
        if cached_result:
            return cached_result  # 不扣费
        result = do_analysis()
        await quota.consume()     # 手动扣费
        return result
"""
from __future__ import annotations

import logging
from typing import Optional, Dict, Any, Literal

from fastapi import Depends, HTTPException

from backend.services.quota_engine import (
    QuotaEngine,
    QuotaFeature,
    get_quota_engine,
)
from backend.services.org_context import resolve_quota_subject, QuotaSubject
from backend.core.exceptions import QuotaExceededError
from backend.middleware.auth_middleware import get_current_user

logger = logging.getLogger(__name__)


# =============================================================================
# 依赖返回值类型
# =============================================================================

class QuotaInfo:
    """
    配额信息持有者（yield 依赖的产出值）。

    正常扣费模式：consume() 在依赖入口自动调用。
    Manual 模式：consume() 由端点显式调用。
    """

    def __init__(
        self,
        engine: QuotaEngine,
        subject: QuotaSubject,
        feature: str,
        amount: int,
        mode: str,  # "auto" | "manual"
        consumed: bool,
    ):
        self.engine = engine
        self.subject = subject
        self.feature = feature
        self.amount = amount
        self.mode = mode
        self.consumed = consumed
        self._consume_failed = False
        # §177 双退款修复：幂等标志 —— refund() 成功后置位，防止「端点内手动
        # await quota.refund() + require_quota 依赖异常路径 await info.refund()」
        # 叠加造成净退 2 次（用户白拿 1 个单位配额）。8 处调用点一处覆盖。
        self._refunded = False

    async def consume(self) -> None:
        """手动扣费（仅 manual 模式）"""
        if self.consumed:
            return
        try:
            await self.engine.consume_or_raise(
                subject=self.subject.key,
                plan=self.subject.plan,
                feature=self.feature,
                amount=self.amount,
            )
            self.consumed = True
        except QuotaExceededError:
            self._consume_failed = True
            raise

    async def refund(self) -> None:
        """回退配额（依赖退出时若端点抛 5xx 则调用）

        §177 双退款修复：加 `_refunded` 幂等判断 —— 端点内手动 refund 与
        依赖异常路径 refund 叠加时只生效一次；首次成功后置位，后续调用直接
        跳过（防净退 2 次 = 用户白拿配额）。
        """
        if self.consumed and not self._consume_failed and not self._refunded:
            await self.engine.refund(
                subject=self.subject.key,
                feature=self.feature,
                amount=self.amount,
            )
            self._refunded = True


# =============================================================================
# 依赖工厂
# =============================================================================

def require_quota(
    feature: str,
    amount: int = 1,
    mode: Literal["auto", "manual"] = "auto",
):
    """
    配额检查 FastAPI 依赖工厂。

    Args:
        feature: QuotaFeature 值（如 QuotaFeature.GEO_SCORE）
        amount: 本次扣减数量（批量分析时 > 1）
        mode: "auto" = 依赖入口自动扣费；"manual" = 端点显式调用 consume()

    用法（auto 模式）：
        @router.post("/analyze")
        async def analyze(
            request: GEOScoreRequest,
            current_user: dict = Depends(get_current_user),
            quota: QuotaInfo = Depends(require_quota(QuotaFeature.GEO_SCORE)),
        ):
            ...

    用法（manual 模式，缓存命中不扣费）：
        @router.post("/analyze")
        async def analyze(
            request: GEOScoreRequest,
            current_user: dict = Depends(get_current_user),
            quota: QuotaInfo = Depends(require_quota(QuotaFeature.GEO_SCORE, mode="manual")),
        ):
            if is_cached:
                return cached  # 不扣费
            result = do_work()
            await quota.consume()  # 手动扣费
            return result
    """

    async def _quota_dependency(
        current_user: dict = Depends(get_current_user),
    ) -> QuotaInfo:
        # 解析用户 ID（仅从鉴权结果获取，绝不从请求体读取）
        user_id = current_user.get("id")
        if user_id is None:
            raise HTTPException(status_code=401, detail="未认证")

        # 解析配额主体（org 或 user）
        # PM 决策 34（§60）：组织解析真失败 = 服务不可用 → 503（可重试/负载均衡），
        # 非 500（bug 告警）。不静默降级（禁「按 free 桶放行」= 违 AC-33）。
        # 仅兜「真失败」（决策 25 的 no such table 等可降级情形不兜 —— 测试库缺表）。
        # ⚠️ HTTPException 继承自 Exception → 先 except HTTPException: raise
        #    原样透出业务 4xx（如 403 无权访问组织），否则被吞成 503 → 重试风暴（P2 批次2 乙）。
        try:
            subject = resolve_quota_subject(user_id, current_user)
        except HTTPException:
            raise
        except Exception:
            logger.exception("解析配额主体失败 user_id=%s → 503", user_id)
            raise HTTPException(status_code=503, detail="服务暂时不可用，请稍后重试")

        # 获取引擎单例
        engine = get_quota_engine()

        info = QuotaInfo(
            engine=engine,
            subject=subject,
            feature=feature,
            amount=amount,
            mode=mode,
            consumed=False,
        )

        # auto 模式：立即扣费
        if mode == "auto":
            try:
                await engine.consume_or_raise(
                    subject=subject.key,
                    plan=subject.plan,
                    feature=feature,
                    amount=amount,
                )
                info.consumed = True
            except QuotaExceededError:
                # 构造统一 429 响应
                # BE-R2b / B-S5：reset_at 直接取 quota_engine.get_usage() 的值
                # （UTC 自然月，与 quota_usage 权威源同源），此前这里没接上，
                # 异常只能自己猜一个本地日期 → 走查「额度用尽时未明示重置时间」。
                usage = await engine.get_usage(
                    subject=subject.key,
                    plan=subject.plan,
                    feature=feature,
                )
                raise QuotaExceededError(
                    quota_type=feature,
                    limit=usage.get("limit", 0),
                    current=usage.get("used", 0),
                    plan=subject.plan,
                    plan_id=subject.plan,
                    reset_at=usage.get("reset_at") or None,
                )

        # QA-1016 R1 BUG-016 / R2 BUG-019: 先扣后执行；只要没有成功提供服务就退还。
        # 端点抛出的任何异常（4xx 业务错误如 404/400/422、5xx、未处理异常、请求校验失败）
        # 都退还；唯一例外是 429（配额/限流本身，不应"退还"）。
        try:
            yield info
        except Exception as exc:
            status = getattr(exc, "status_code", 500)
            if not isinstance(status, int):
                status = 500
            if status != 429 and info.consumed:
                try:
                    await info.refund()
                except Exception as refund_err:  # 退款失败不能掩盖原始错误
                    logger.warning(f"配额退还失败 feature={feature}: {refund_err}")
            raise

    return _quota_dependency


# =============================================================================
# 便捷函数（向后兼容 check_quota）
# =============================================================================

async def check_quota(current_user: dict, feature: str, amount: int = 1) -> Dict[str, Any]:
    """
    检查配额（不扣减），返回使用情况。

    用法:
        async def my_endpoint(current_user: dict = Depends(get_current_user)):
            quota_info = await check_quota(current_user, QuotaFeature.GEO_SCORE)
            if quota_info['remaining'] < 5:
                return {"warning": "配额即将用完"}
    """
    user_id = current_user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="未认证")

    # PM 决策 34（§60 / P2 §4）：解析真失败 → 503（服务不可用），非 500；不静默降级。
    # no such table 已在 org_context 内部容错（返回 None → 走 user subject），不会抛到此处。
    # ⚠️ HTTPException 继承自 Exception → 必须先 except HTTPException: raise
    #    原样透出业务 4xx（如 403 无权访问组织），否则被吞成 503 → 重试风暴（P2 批次2 乙）。
    try:
        subject = resolve_quota_subject(user_id, current_user)
    except HTTPException:
        raise
    except Exception:
        logger.exception("解析配额主体失败 user_id=%s → 503（check_quota）", user_id)
        raise HTTPException(status_code=503, detail="服务暂时不可用，请稍后重试")
    engine = get_quota_engine()
    return await engine.get_usage(
        subject=subject.key,
        plan=subject.plan,
        feature=feature,
    )
