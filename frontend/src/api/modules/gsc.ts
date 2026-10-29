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

  /** 列出 GSC 网站 */
  sites: () => service.get<GSCSite[]>("/gsc/sites"),

  /** 断开 GSC 连接 */
  disconnect: () =>
    service.post<{ success: boolean; message?: string }>("/gsc/disconnect"),

  /** 测试 GSC 连接 */
  test: () => service.post<{ success: boolean; message?: string }>("/gsc/test"),
};
