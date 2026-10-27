"""P1b AC-46 / §59：契约异常统一 handler（可复用、测试与生产同源）。

- 契约 handler 必须以可复用函数形式提供（register_contract_handlers(app)）——
  生产 main.py 调用；@qa 测试自建 app 也调用同一函数（测试与生产同源，一行接上）。
- 注册 backend.core.exceptions.AppException **基类** handler —— Starlette 按
  异常类型精确匹配 + MRO 回退，**一个基类 handler 即覆盖全仓 20 个子类**
  （§59.4：不需要逐个注册 5 个契约类）。
- 响应体 = 契约形态（§59.3 缺口①）：复用 RFC7807ProblemDetails.from_error
  （顶层 error_code / data 七字段 / detail+details 容器；data.plan 中文名 §24 /
  data.plan_id 机器码；**禁** error.details 嵌套形态）。

⚠️ 必须 import backend.core.exceptions.AppException（core.exceptions 是双导入
路径的另一个模块对象，注册错 = 检测器假绿）。
⚠️ 不调用 register_exception_handlers(app)（exceptions.py:265）——它还会注册
HTTPException / Exception 兜底，会覆盖 main.py 已有的 http/rfc7807 handler。
"""

import uuid

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from backend.core.exceptions import AppException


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
    """契约异常统一 handler（AC-46 可复用函数，§59 施工规格）。

    ① 注册 backend.core.exceptions.AppException **基类** handler —— Starlette
       按异常类型精确匹配 + MRO 回退，**一个基类 handler 即覆盖全部 20 个子类**
       （§59.4：不需要逐个注册 5 个契约类）。
    ② 响应体 = 契约形态（§59.3 缺口① 修复）：顶层 `error_code` / `status:"error"` /
       顶层 `data` 七字段（data.plan 中文名 §24 / data.plan_id 机器码），
       **禁** `error.details` 嵌套形态；复用 RFC7807ProblemDetails.from_error
       （含顶层 detail/details 容器 —— P1a test_rejection_detail_has_upgrade_url
       与 test_limit_error_message_has_chinese_plan_and_no_english 要求）。
    ⚠️ 不调用 register_exception_handlers(app)（exceptions.py:265）——它还会注册
       HTTPException / Exception 兜底，会覆盖 main.py 已有的 http/rfc7807 handler
       → 回归风险；这里只注册 AppException 基类。
    ⚠️ 不处理 QuotaExceededError 本身（429）—— 它已由 main.py 的
       quota_exceeded_handler 处理（频次型 429 语义，勿动）。
    """
    # ① 基类兜底（覆盖全仓 20 个 AppException 子类：BadRequestError /
    #    ForbiddenError / Plan*Error / QuotaBackendUnavailableError 等 → 按自带
    #    status/code 透出 + 契约形态响应体）
    @app.exception_handler(AppException)
    async def _contract_base_handler(request, exc: AppException) -> JSONResponse:
        return _build_contract_response(exc, request)