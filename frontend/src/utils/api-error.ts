/**
 * API 错误消息提取工具
 *
 * 后端统一错误响应形状（backend/routers/geo_promotion_support.py error()）：
 * { success: false, message, error_code, data: null }
 * 送审被 GEO_CORE_EEAT_BLOCKED 拒绝时前端必须展示后端返回的错误码/消息。
 */

interface ApiErrorResponse {
  response?: {
    data?: {
      message?: string;
      error_code?: string;
    };
  };
}

/**
 * 从请求错误中提取可展示的错误信息。
 * 优先使用后端返回的 message（业务语义最准确），并附上 error_code；
 * 后备为 Error.message 或调用方兜底文案。
 */
export function extractApiErrorMessage(err: unknown, fallback: string): string {
  const responseData = (err as ApiErrorResponse)?.response?.data;
  if (responseData?.message) {
    return responseData.error_code
      ? `${responseData.message}（${responseData.error_code}）`
      : responseData.message;
  }
  return (err as Error)?.message || fallback;
}

/**
 * 把后端返回的「详细信息」序列化成可读文本。
 *
 * Why：axios 错误链路里 `err.response.data.detail` 可能是 dict/list
 * （FastAPI 校验错误 422 返回 `detail: [{loc, msg, type}]`；
 * 部分业务路由返回 `detail: {reason: ..., field: ...}`）。
 * 直接模板插值或字符串拼接会得到 `[object Object]`，用户完全读不出原因。
 * 此处统一转 JSON（保留中文原样，不做 URL 编码）。
 */
export function serializeErrorDetail(detail: unknown): string | null {
  if (detail === null || detail === undefined) return null;
  if (typeof detail === "string") {
    const trimmed = detail.trim();
    return trimmed.length > 0 ? trimmed : null;
  }
  if (typeof detail === "number" || typeof detail === "boolean") {
    return String(detail);
  }
  // 对象 / 数组：JSON 序列化；空对象 / 空数组视为无信息
  try {
    const text = JSON.stringify(detail);
    if (!text || text === "{}" || text === "[]") return null;
    return text;
  } catch {
    // 循环引用等极端情况：放弃序列化
    return null;
  }
}