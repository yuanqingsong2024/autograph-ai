/**
 * API 统一响应体类型
 *
 * 约定：client.ts 拦截器返回 {success, message, data} 结构。
 * 所有业务 API 模块返回此类型。
 */
export interface ApiResponse<T = unknown> {
  success: boolean;
  message?: string;
  data: T;
}
