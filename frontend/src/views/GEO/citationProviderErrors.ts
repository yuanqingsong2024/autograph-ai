/**
 * GEO 引用/观察服务（后端 citation_tracker.py）的「配置类失败」识别与文案。
 *
 * N-C 根因：Jina 检索服务未配置时后端返回 503 +
 * error_code=CITATION_PROVIDER_UNAVAILABLE，前端此前按 HTTP 状态码归类成
 * 「服务器错误 + 稍后重试」⇒ **误导**（未配置时重试永远不会成功）。
 *
 * 判定边界（编排方口径）：
 * - 未配置 / 鉴权失败 = **配置问题** ⇒ 文案要指向「去哪配」；
 * - 超时 / 5xx 上游故障 = 暂时故障 ⇒ 才适用「稍后重试」。
 *
 * 本模块只做**识别与翻译**，⛔ 不改全局错误处理的其它行为。
 */

/** 后端「服务未配置」错误码（引用检测 / 引用观察两套路由） */
export const PROVIDER_UNCONFIGURED_CODES: readonly string[] = [
  'CITATION_PROVIDER_UNAVAILABLE',
  'OBSERVATION_PROVIDER_UNAVAILABLE',
];

/** 后端「鉴权失败」错误码（key 已配置但被拒） */
export const PROVIDER_AUTH_FAILED_CODES: readonly string[] = [
  'CITATION_PROVIDER_AUTH_FAILED',
  'OBSERVATION_PROVIDER_AUTH_FAILED',
];

const UNCONFIGURED_SET = new Set(PROVIDER_UNCONFIGURED_CODES);
const AUTH_FAILED_SET = new Set(PROVIDER_AUTH_FAILED_CODES);

/** 从 axios 风格错误里取出后端的 error_code（顶层或 detail 内） */
export function extractProviderErrorCode(error: unknown): string {
  const e = error as {
    response?: {
      data?: { error_code?: string; detail?: unknown; message?: string };
    };
  };
  const data = e?.response?.data;
  if (data?.error_code) return String(data.error_code);
  const detail = data?.detail;
  if (detail && typeof detail === 'object' && !Array.isArray(detail)) {
    const code = (detail as { error_code?: string }).error_code;
    if (code) return String(code);
  }
  return '';
}

/**
 * 把检索服务的配置类失败翻译成**可操作**文案。
 * 返回 null 表示「不适用」⇒ 调用方走原有路径（超时/5xx 等才用得上「稍后重试」）。
 */
export function describeProviderConfigIssue(error: unknown): string | null {
  const code = extractProviderErrorCode(error);
  if (UNCONFIGURED_SET.has(code)) {
    return '未配置 Jina 检索服务，无法进行引用检测。请到「设置 → API 服务」配置 JINA_READER_API_KEY 后重试';
  }
  if (AUTH_FAILED_SET.has(code)) {
    return 'Jina 检索服务鉴权失败，请到「设置 → API 服务」检查 JINA_READER_API_KEY 是否有效';
  }
  return null;
}
