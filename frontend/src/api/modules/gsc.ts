/**
 * Google Search Console 集成 API 模块
 *
 * 对应后端 /api/v1/gsc/* 端点（OAuth 连接 / 状态 / 网站列表 / 断开）
 */
import { service } from "../client";

export interface GSCSite {
  site_url: string;
  permission_level: string;
}

/**
 * 后端 GSC 配置就绪状态（GET /gsc/config）
 *
 * 只含布尔值：后端不返回宿主机路径、不返回任何 secret。
 * 前端据此区分「平台未配凭据」与「用户未授权」，不再写死静态提示。
 */
export interface GSCBackendConfig {
  /** OAuth 客户端凭据文件存在且可被解析 */
  credentials_configured: boolean;
  /** OAuth state 的 HMAC 密钥已配置 */
  state_hmac_configured: boolean;
  /** api_base_url 可解析 */
  api_base_configured: boolean;
}

export interface GSCConnectionStatus {
  connected: boolean;
  email?: string | null;
  sites: GSCSite[];
  default_site?: string | null;
}

export const gsc = {
  /** 获取 GSC OAuth 授权 URL（返回 auth_url 供跳转） */
  connect: () =>
    service.get<{
      success: boolean;
      auth_url?: string;
      state?: string;
      redirect_uri?: string;
      message?: string;
    }>(
      "/gsc/connect",
      // A 层 cookie 通道：跨源部署时保证后端 Set-Cookie 被浏览器接收（httpOnly cookie 种入）。
      // 同源时 withCredentials 无副作用；未来 Web 分离部署/指向远端后端时，缺此行会静默丢 cookie。
      { withCredentials: true },
    ),

  /** 获取 GSC 连接状态 */
  status: () => service.get<GSCConnectionStatus>("/gsc/status"),

  /**
   * 获取后端 GSC 配置就绪状态（是否需要管理员先配凭据）
   *
   * 端点缺失/网络错误时会 reject，调用方必须按「状态未知」降级处理，
   * 不可当成「凭据未配置」——否则端点一挂用户就永久无法连接。
   */
  config: () => service.get<GSCBackendConfig>("/gsc/config"),

  /** 列出 GSC 网站 */
  sites: () => service.get<GSCSite[]>("/gsc/sites"),

  /** 断开 GSC 连接 */
  disconnect: () =>
    service.post<{ success: boolean; message?: string }>("/gsc/disconnect"),

  /** 测试 GSC 连接 */
  test: () => service.post<{ success: boolean; message?: string }>("/gsc/test"),
};
