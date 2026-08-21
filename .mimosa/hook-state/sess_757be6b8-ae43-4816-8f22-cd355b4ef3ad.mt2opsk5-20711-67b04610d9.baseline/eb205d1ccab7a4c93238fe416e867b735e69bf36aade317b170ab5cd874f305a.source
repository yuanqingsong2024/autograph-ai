/**
 * 全局 API 响应体声明
 *
 * 约定：client.ts 响应拦截器返回整个 {success, message, data} 对象。
 * 本文件用 declare module 扩展 axios/AxiosResponse，告知 TypeScript
 * 拦截器解包后的实际响应体结构，避免 TS2339 "属性不存在" 错误。
 *
 * 用法：无需 import，tsconfig 扫描到即生效。
 */
import type { ApiResponse } from "@/api/types";

// 让 axios 响应拦截器的 data 被识别为 ApiResponse<unknown>
declare module "axios" {
  export interface AxiosResponse<T = unknown, D = unknown> {
    data: ApiResponse<T>;
  }
}
