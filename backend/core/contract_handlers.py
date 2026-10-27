"""P1b AC-46：契约异常统一 handler（可复用、测试与生产同源）。

PM 需求文档 §9 第 9 条 / §55.3 施工图：
- 契约 handler 必须以可复用函数形式提供（register_contract_handlers(app)）——
  生产 main.py 调用；@qa 测试自建 app 也调用同一函数（测试与生产同源，一行接上）。
- 注册 backend.core.exceptions.AppException **基类**兜底（覆盖全仓 20 个
  AppException 子类：15 个 core/exceptions.py + 4 个契约类 + QuotaBackendUnavailableError）
- 再对 5 个契约类注册**精确** handler（状态码 + error_code 明确；Starlette 按
  异常类型精确匹配 + MRO 回退，基类 handler 不会吃掉子类精确 handler）
- §24 三层契约：异常层 details.plan = 机器码 / 响应体 data.plan = 中文名 /
  data.plan_id = 机器码 / message = 中文名（不得含英文 feature 标识符）

⚠️ 必须 import backend.core.exceptions.AppException（core.exceptions 是双导入
路径的另一个模块对象，注册错 = 检测器假绿）。
⚠️ 契约异常类定义在 backend/services/resource_quota.py → 惰性 import 防循环。
"""

import uuid
from typing import Dict, Tuple

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from backend.core.exceptions import AppException

#: 契约异常 → (status_code, error_code) 映射（§7 归属表 / PM 决策 33 双判据）
CONTRACT_ERROR_CODES: Dict[str, Tuple[int, str]] = {
    "PLAN_LIMIT_EXCEEDED": (403, "PLAN_LIMIT_EXCEEDED"),
    "PLAN_QUOTA_EXCEEDED": (429, "PLAN_QUOTA_EXCEEDED"),
    "PLAN_FREEZED": (403, "PLAN_FREEZED"),
    "PLAN_NO_ORG": (403, "PLAN_NO_ORG"),
    "PLAN_IDENTITY_MISSING": (401, "PLAN_IDENTITY_MISSING"),
}


def _plan_cn(plan: str) -> str:
    """响应体层 data.plan 中文名（§24 三层契约：data.plan 中文名 / plan_id 机器码）。

    details.plan 保持机器码；此处仅响应体展示层转换——对已传中文名的调用方
    幂等（PLAN_NAMES_CN.get(中文名) 不存在 → 返回原名）。
    """
    if not plan:
        return plan
    try:
        from backend.services.resource_quota_service import PLAN_NAMES_CN
        return PLAN_NAMES_CN.get(plan, plan)
    except Exception:
        return plan


def _build_contract_response(exc: AppException, request=None) -> JSONResponse:
    """契约异常响应体（复用 RFC7807ProblemDetails.from_error —— RFC7807 形态）。

    ⚠️ P1a 契约 test_rejection_detail_has_upgrade_url 要求 403 资源型走
    RFC7807 形态（`detail`/`details` 容器 + 顶层 `data`）——不能输出扁平 data。
    from_error 的 AppException 分支已处理：data 七字段 + data.plan 中文名
    （_cn_plan_name_for_response 转换 / AC-29）+ details.plan 机器码（§24）。
    """
    from backend.models.api_response import RFC7807ProblemDetails

    problem = RFC7807ProblemDetails.from_error(
        error=exc,
        instance=str(request.url.path) if request is not None else "",
        correlation_id=str(uuid.uuid4()),
    )
    return JSONResponse(
        status_code=problem.status,
        content=problem.to_dict(),
        headers={"X-Correlation-ID": problem.correlation_id},
    )


def register_contract_handlers(app: FastAPI) -> None:
    """契约异常统一 handler（AC-46 可复用函数）。

    ① 注册 backend.core.exceptions.AppException **基类**兜底（覆盖全仓 20 个子类）
    ② 再对 5 个契约类注册**精确** handler（状态码 + error_code 明确；
       Starlette 按异常类型精确匹配，基类 handler 不会吃掉子类精确 handler）
    ⚠️ 不处理 QuotaExceededError 本身（429）—— 它已由 main.py 的
       quota_exceeded_handler 处理（频次型 429 语义，勿动）。
    """
    # 契约异常类惰性 import（resource_quota.py → 本模块 → 无循环）
    from backend.services.resource_quota import (
        PlanFrozenError,
        PlanIdentityMissingError,
        PlanLimitExceededError,
        PlanNoOrgError,
        PlanQuotaExceededError,
    )

    # ① 基类兜底（覆盖未精确注册的 AppException 子类，如 BadRequestError /
    #    ForbiddenError / QuotaBackendUnavailableError 等 → 按自带 status/code 透出）
    @app.exception_handler(AppException)
    async def _contract_base_handler(request, exc: AppException) -> JSONResponse:
        return _build_contract_response(exc, request)

    # ② 契约类精确 handler（状态码 + error_code 明确，防 §7 归属漂移）
    @app.exception_handler(PlanLimitExceededError)
    async def _h_limit(request, exc: PlanLimitExceededError) -> JSONResponse:
        return _build_contract_response(exc, request)

    @app.exception_handler(PlanQuotaExceededError)
    async def _h_quota(request, exc: PlanQuotaExceededError) -> JSONResponse:
        return _build_contract_response(exc, request)

    @app.exception_handler(PlanFrozenError)
    async def _h_frozen(request, exc: PlanFrozenError) -> JSONResponse:
        return _build_contract_response(exc, request)

    @app.exception_handler(PlanNoOrgError)
    async def _h_noorg(request, exc: PlanNoOrgError) -> JSONResponse:
        return _build_contract_response(exc, request)

    @app.exception_handler(PlanIdentityMissingError)
    async def _h_identity(request, exc: PlanIdentityMissingError) -> JSONResponse:
        return _build_contract_response(exc, request)