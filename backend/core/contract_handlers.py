"""P1b AC-46 / P2：契约异常统一 handler（可复用、测试与生产同源）。

- 契约 handler 必须以可复用函数形式提供（register_contract_handlers(app)）——
  生产 main.py 调用；@qa 测试自建 app 也调用同一函数（测试与生产同源，一行接上）。
- 背景（为何要可复用函数）：@qa 的集成测试自建 FastAPI()，若 handler 注册逻辑
  内联在 main.py 就不可 import → 自建 app 无 handler → 异常冒泡（ASGITransport
  raise_app_exceptions=True）→ 假绿/假红漂移。AC-46 的解法是把注册逻辑抽成
  可 import 函数，测试与生产同源。
- 注册 backend.core.exceptions.AppException **基类** handler —— Starlette 按
  异常类型精确匹配 + MRO 回退，**一个基类 handler 即覆盖全仓 20 个子类**
  （不需要逐个注册 5 个契约类）。
- 响应体 = 契约形态：复用 RFC7807ProblemDetails.from_error（顶层 error_code /
  data 七字段 / detail+details 容器；data.plan 中文名 §24 / data.plan_id 机器码；
  **禁** error.details 嵌套形态）。**决定成败的是 handler 产出什么形态**：
  复用 from_error → RFC7807 完整形态（与 main.py Exception 兜底相同）→ 合法正确；
  输出扁平形态 → 才会打红 P1a 契约（test_resource_limit_does_not_reuse_429_handler 等）。

⚠️ 必须 import backend.core.exceptions.AppException（core.exceptions 是双导入
路径的另一个模块对象，注册错 = 检测器假绿）。
⚠️ 不调用 register_exception_handlers(app)（exceptions.py:265）——它还会注册
HTTPException / Exception 兜底，会覆盖 main.py 已有的 http/rfc7807 handler。
⚠️ 不处理 QuotaExceededError 本身（429）—— 它已由 main.py 的
quota_exceeded_handler 处理（频次型 429 语义，勿动）。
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
    """契约异常统一 handler（AC-46 可复用函数）。

    ① 注册 backend.core.exceptions.AppException **基类** handler —— Starlette
       按异常类型精确匹配 + MRO 回退，**一个基类 handler 即覆盖全部 20 个子类**。
    ② 响应体 = 契约形态：顶层 `error_code` / `status:"error"` / 顶层 `data`
       七字段（data.plan 中文名 §24 / data.plan_id 机器码），**禁** `error.details`
       嵌套形态；复用 RFC7807ProblemDetails.from_error（含顶层 detail/details
       容器 —— P1a test_rejection_detail_has_upgrade_url 与
       test_limit_error_message_has_chinese_plan_and_no_english 要求）。
    ⚠️ 不调用 register_exception_handlers(app)（exceptions.py:265）——它还会注册
       HTTPException / Exception 兜底，会覆盖 main.py 已有的 http/rfc7807 handler
       → 回归风险；这里只注册 AppException 基类。
    ⚠️ 不处理 QuotaExceededError 本身（429）—— 它已由 main.py 的
       quota_exceeded_handler 处理（频次型 429 语义，勿动）。
    """
    # ① 基类兜底（覆盖全仓 20 个 AppException 子类：BadRequestError /
    #    ForbiddenError / Plan*Error / QuotaBackendUnavailableError 等 → 按自带
    #    status/code 透出 + 契约形态响应体）
    # ⚠️ §74 防御评估（指挥官第③件）：不加「core.exceptions.AppException 同时
    #    注册」防御 —— 与 @qa test_no_duplicate_registration_across_dual_imports
    #    硬冲突（该测试断言注册表不得同时出现 core.exceptions 与
    #    backend.core.exceptions 同名类）。真解 = 统一导入基准（动作① exceptions
    #    + 动作② db_manager 已收敛 backend.core 份；仓级 74 处 core.* 统一归
    #    P0.5 批次 1）→ core 版异常落 Exception 兜底的隐患由统一基准根治。
    @app.exception_handler(AppException)
    async def _contract_base_handler(request, exc: AppException) -> JSONResponse:
        return _build_contract_response(exc, request)