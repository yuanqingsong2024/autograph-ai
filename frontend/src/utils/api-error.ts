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