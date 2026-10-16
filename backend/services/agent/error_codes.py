"""
Agent 错误码（架构 4.4 节）

10 个错误码（按 HTTP 状态分组）：

4xx 客户端错误：
- AGENT_CONFIRMATION_REQUIRED  (409)  写意图未经过确认
- AGENT_CONFIRMATION_NOT_FOUND  (404)  confirmation 不存在或不属于当前用户
- AGENT_CONFIRMATION_EXPIRED   (409)  超过 300 秒 TTL
- AGENT_CONFIRMATION_CONFLICT  (409)  状态已消费/输入哈希冲突/并发确认失败/幂等键跨项复用
- AGENT_ACTION_DISABLED        (403)  全局或工具 flag 关闭（fail-closed）
- AGENT_ACTION_DAILY_LIMIT_EXCEEDED (429)  当日已达 50 次
- AGENT_IDEMPOTENCY_IN_PROGRESS (409)  相同幂等键已有请求执行中
- AGENT_DUPLICATE_REQUEST      (409)  相同幂等键已有完成结果
- AGENT_TOOL_NOT_ALLOWED       (403)  工具不在白名单/角色/资源权限不足
- AGENT_ACTION_FAILED          (502)  领域服务或外部依赖失败
"""


class AgentErrorCode:
    """Agent 错误码常量"""

    # 确认协议
    CONFIRMATION_REQUIRED = "AGENT_CONFIRMATION_REQUIRED"  # 409
    CONFIRMATION_NOT_FOUND = "AGENT_CONFIRMATION_NOT_FOUND"  # 404
    CONFIRMATION_EXPIRED = "AGENT_CONFIRMATION_EXPIRED"  # 409
    CONFIRMATION_CONFLICT = "AGENT_CONFIRMATION_CONFLICT"  # 409

    # 动作控制
    ACTION_DISABLED = "AGENT_ACTION_DISABLED"  # 403
    ACTION_DAILY_LIMIT_EXCEEDED = "AGENT_ACTION_DAILY_LIMIT_EXCEEDED"  # 429

    # 幂等
    IDEMPOTENCY_IN_PROGRESS = "AGENT_IDEMPOTENCY_IN_PROGRESS"  # 409
    DUPLICATE_REQUEST = "AGENT_DUPLICATE_REQUEST"  # 409

    # 权限与工具
    TOOL_NOT_ALLOWED = "AGENT_TOOL_NOT_ALLOWED"  # 403
    ACTION_FAILED = "AGENT_ACTION_FAILED"  # 502/503

    # 输入校验
    INPUT_TOO_LONG = "AGENT_INPUT_TOO_LONG"  # 422
    SESSION_NOT_FOUND = "AGENT_SESSION_NOT_FOUND"  # 404

    # 系统
    UNAVAILABLE = "AGENT_UNAVAILABLE"  # 503
    INTERNAL_ERROR = "AGENT_INTERNAL_ERROR"  # 500


# 错误码 → HTTP 状态映射
ERROR_CODE_TO_HTTP_STATUS = {
    AgentErrorCode.CONFIRMATION_REQUIRED: 409,
    AgentErrorCode.CONFIRMATION_NOT_FOUND: 404,
    AgentErrorCode.CONFIRMATION_EXPIRED: 409,
    AgentErrorCode.CONFIRMATION_CONFLICT: 409,
    AgentErrorCode.ACTION_DISABLED: 403,
    AgentErrorCode.ACTION_DAILY_LIMIT_EXCEEDED: 429,
    AgentErrorCode.IDEMPOTENCY_IN_PROGRESS: 409,
    AgentErrorCode.DUPLICATE_REQUEST: 409,
    AgentErrorCode.TOOL_NOT_ALLOWED: 403,
    AgentErrorCode.ACTION_FAILED: 502,
    AgentErrorCode.INPUT_TOO_LONG: 422,
    AgentErrorCode.SESSION_NOT_FOUND: 404,
    AgentErrorCode.UNAVAILABLE: 503,
    AgentErrorCode.INTERNAL_ERROR: 500,
}


# 错误码 → 友好提示
ERROR_CODE_MESSAGES = {
    AgentErrorCode.CONFIRMATION_REQUIRED: "写意图未经过确认，请提交确认后执行",
    AgentErrorCode.CONFIRMATION_NOT_FOUND: "确认项不存在或不属于当前用户",
    AgentErrorCode.CONFIRMATION_EXPIRED: "确认项已过期（默认 5 分钟），请重新发起",
    AgentErrorCode.CONFIRMATION_CONFLICT: "确认项状态冲突：可能已使用、哈希不一致或幂等键跨项复用",
    AgentErrorCode.ACTION_DISABLED: "该写动作当前未启用，请联系管理员开启对应的 feature flag",
    AgentErrorCode.ACTION_DAILY_LIMIT_EXCEEDED: "今日写动作次数已达上限（50 次/日），明天再试",
    AgentErrorCode.IDEMPOTENCY_IN_PROGRESS: "相同幂等键已有请求执行中，请稍后重试",
    AgentErrorCode.DUPLICATE_REQUEST: "相同幂等键已处理，返回首次结果",
    AgentErrorCode.TOOL_NOT_ALLOWED: "工具不在白名单或当前用户无权限",
    AgentErrorCode.ACTION_FAILED: "写动作执行失败，请稍后重试或联系管理员",
    AgentErrorCode.INPUT_TOO_LONG: "输入内容过长",
    AgentErrorCode.SESSION_NOT_FOUND: "会话不存在或已过期",
    AgentErrorCode.UNAVAILABLE: "Agent 服务暂不可用",
    AgentErrorCode.INTERNAL_ERROR: "内部错误",
}


def get_http_status(error_code: str) -> int:
    """根据错误码获取 HTTP 状态"""
    return ERROR_CODE_TO_HTTP_STATUS.get(error_code, 500)


def get_default_message(error_code: str) -> str:
    """根据错误码获取默认提示"""
    return ERROR_CODE_MESSAGES.get(error_code, "未知错误")
