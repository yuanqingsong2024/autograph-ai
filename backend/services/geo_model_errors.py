"""两条 GEO 采样路径共用的错误口径，不向客户透传供应商异常原文。"""

MODEL_TIMEOUT_SECONDS = 90

# 外部错误映射 — 设计 8.2
ERROR_MAP: dict[str, str] = {
    "RateLimitError": "RATE_LIMITED",
    "rate_limit": "RATE_LIMITED",
    "429": "RATE_LIMITED",
    "TimeoutError": "TIMEOUT",
    "timeout": "TIMEOUT",
    "APIKeyError": "CREDENTIAL_INVALID",
    "invalid_api_key": "CREDENTIAL_INVALID",
    "QuotaExceededError": "QUOTA_EXCEEDED",
    "quota": "QUOTA_EXCEEDED",
    "ModelNotFoundError": "MODEL_NOT_FOUND",
    "model_not_found": "MODEL_NOT_FOUND",
    "ContentFilterError": "CONTENT_REJECTED",
    "content_filter": "CONTENT_REJECTED",
    "provider_error": "PROVIDER_ERROR",
}


ERROR_MESSAGES = {
    "BUDGET_EXHAUSTED": "本品牌本月采样预算不足或单次费用超出预留，请核对预算后重试",
    "GEO_CREDENTIAL_NOT_CONFIGURED": "未配置任何AI模型或当前模型不可用，请在设置中添加并设为默认模型",
    "PROVIDER_ERROR": "AI 模型调用失败（未配置可用的 AI 模型或供应商返回错误）：请到 设置 → AI 模型 添加供应商与模型并设为默认",
    "CREDENTIAL_INVALID": "AI 模型凭据无效：请到 设置 → AI 模型 检查 API Key 是否有效",
    "MODEL_NOT_FOUND": "默认模型不存在：请到 设置 → AI 模型 重新选择可用模型",
    "RATE_LIMITED": "AI 模型调用被限流：请稍后重试",
    "QUOTA_EXCEEDED": "AI 模型额度已用尽：请检查供应商账户额度后重试",
    "TIMEOUT": "AI 模型调用超时：请稍后重试",
    "CONTENT_REJECTED": "问题内容被模型安全策略拒绝：请调整问题表述后重试",
    "NO_ANSWER": "模型未返回可解析答案：请稍后重试或调整问题表述",
    "QUESTION_MISSING": "观测对应的问题已被删除：请检查问题集后重新发起运行",
    "SAMPLING_EXCEPTION": "采样执行异常：请检查后端服务日志",
}


def model_error(exc: Exception) -> tuple[str, str]:
    name = type(exc).__name__
    message = str(exc).lower()
    code = ERROR_MAP.get(name) or ERROR_MAP.get(message)
    if code is None:
        if any(word in message for word in ("未配置", "没有配置", "not configured", "no available model")):
            code = "GEO_CREDENTIAL_NOT_CONFIGURED"
        elif "timeout" in name.lower() or any(word in message for word in ("timeout", "timed out", "超时")):
            code = "TIMEOUT"
        else:
            code = "PROVIDER_ERROR"
    return code, ERROR_MESSAGES[code]
