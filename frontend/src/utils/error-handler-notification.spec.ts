/**
 * A-S4 · 全局报错弹窗回归：切页清除 + 不跨页残留。
 *
 * 缺陷根因（走查 A-S4）：采样/审计失败弹出的 top-right 全局通知带操作建议、
 * showClose，用户切到别的页面（如仪表盘）后通知仍挂在右上角，且文案是发起
 * 请求时的上下文（「审计任务已失败，无可用报告」）⇒ 跨页残留 + 文案与当前页无关。
 *
 * 修复契约：showFriendlyError 创建全局提示时把句柄登记；路由切换调用
 * closeAllErrorNotifications() 统一关闭仍在的提示。
 *
 * 本用例只断言 closeAllErrorNotifications 的收敛行为（对缺陷有鉴别力），
 * 不依赖真实 Element Plus DOM。
 */
import { beforeEach, describe, expect, it, vi } from "vitest";

const { notificationMock, messageMock } = vi.hoisted(() => ({
  notificationMock: vi.fn(),
  messageMock: vi.fn(),
}));

vi.mock("element-plus", () => ({
  ElMessage: Object.assign(messageMock, { closeAll: vi.fn() }),
  ElMessageBox: { confirm: vi.fn(), alert: vi.fn() },
  ElNotification: notificationMock,
}));

vi.mock("@/utils/planNames", () => ({ getPlanName: vi.fn(() => "测试套餐") }));
vi.mock("@/utils/auth-expiry", () => ({
  isSessionExpiredError: vi.fn(() => false),
  isUnauthenticatedError: vi.fn(() => false),
  markSessionExpired: vi.fn(),
  markUnauthenticatedError: vi.fn((e: unknown) => e),
}));

import {
  closeAllErrorNotifications,
  showFriendlyError,
} from "./error-handler";

/** 造一个 axios 风格业务错误（带操作建议 → 走 ElNotification 分支） */
const businessError = (detail: string) => ({
  response: {
    status: 400,
    data: { detail, error_code: "BUSINESS_ERROR" },
  },
});

describe("A-S4 · closeAllErrorNotifications（切页清除全局报错）", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    // 清空上一用例残留的句柄
    closeAllErrorNotifications();
  });

  it("showFriendlyError 弹出 ElNotification（带操作建议）", () => {
    notificationMock.mockReturnValue({ close: vi.fn() });
    showFriendlyError(businessError("问题集未冻结"), { context: "GEO 采样" });
    expect(notificationMock).toHaveBeenCalled();
  });

  it("切页清除后调用 close，且再次清除返回 0（幂等，不残留）", () => {
    const close = vi.fn();
    notificationMock.mockReturnValue({ close });
    messageMock.mockReturnValue({ close });

    // 弹两个通知（走 notification 分支）
    showFriendlyError(businessError("第一个"), { context: "采样" });
    showFriendlyError(businessError("第二个"), { context: "审计" });

    const closed = closeAllErrorNotifications();
    expect(closed).toBeGreaterThanOrEqual(2);
    expect(close).toHaveBeenCalled();

    // 幂等：再次清除没有残留
    const again = closeAllErrorNotifications();
    expect(again).toBe(0);
  });

  it("句柄已被组件自行关闭（close 抛错）时不报错、仍不残留", () => {
    const close = vi.fn(() => {
      throw new Error("already closed");
    });
    notificationMock.mockReturnValue({ close });
    showFriendlyError(businessError("x"), { context: "采样" });

    // 不抛错、返回计数、清空数组
    expect(() => closeAllErrorNotifications()).not.toThrow();
    expect(closeAllErrorNotifications()).toBe(0);
  });
});
