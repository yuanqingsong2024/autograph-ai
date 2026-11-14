/**
 * buildLoginRedirectQuery 单元测试
 *
 * 缺陷背景（编排方本地实测发现，2026-11-14）：
 * 401 拦截器用 `router.currentRoute.value.fullPath` 作为登录 redirect。
 * 当当前路由已经是 `/login?redirect=/geo/xxx`（登录页自身发起的 API 401）时，
 * fullPath 会把已有 redirect 再包一层 ⇒ `/login?redirect=/login?redirect=/geo/xxx`，
 * 登录成功后再回跳到 /login，形成二次跳登录。
 *
 * 该缺陷在三处拦截器同款出现（utils/request.ts、utils/api/request.ts、api/client.ts），
 * 已统一收敛到 utils/navigation.ts 的 buildLoginRedirectQuery。
 */
import { describe, it, expect } from "vitest";
import {
  buildLoginRedirectQuery,
  resolveRedirectTarget,
} from "@/utils/navigation";

describe("buildLoginRedirectQuery", () => {
  it("非登录页：redirect 取当前 fullPath（保持原行为）", () => {
    const q = buildLoginRedirectQuery({
      path: "/geo/ai-visibility",
      fullPath: "/geo/ai-visibility?tab=results",
    });
    expect(q).toEqual({ redirect: "/geo/ai-visibility?tab=results" });
  });

  it("非登录页带查询串：完整保留", () => {
    const q = buildLoginRedirectQuery({
      path: "/geo/ai-visibility/3",
      fullPath: "/geo/ai-visibility/3?run=2",
    });
    expect(q.redirect).toBe("/geo/ai-visibility/3?run=2");
  });

  it("登录页已有 redirect：沿用原始目标，不重复包裹", () => {
    const q = buildLoginRedirectQuery({
      path: "/login",
      fullPath: "/login?redirect=/geo/ai-visibility",
      query: { redirect: "/geo/ai-visibility" },
    });
    expect(q).toEqual({ redirect: "/geo/ai-visibility" });
    expect(q.redirect).not.toContain("/login?redirect=");
  });

  it("登录页的 redirect 已被重复包裹过：解开一层", () => {
    const q = buildLoginRedirectQuery({
      path: "/login",
      fullPath: "/login?redirect=/login?redirect=/geo/ai-visibility",
      query: { redirect: "/login?redirect=/geo/ai-visibility" },
    });
    expect(q).toEqual({ redirect: "/geo/ai-visibility" });
  });

  it("登录页无 redirect：不产生 redirect 字段（避免回跳到 /login 自身）", () => {
    const q = buildLoginRedirectQuery({
      path: "/login",
      fullPath: "/login",
      query: {},
    });
    expect(q.redirect).toBeUndefined();
    expect("redirect" in q).toBe(false);
  });

  it("登录页 redirect 为非法值（外站/非绝对路径）：丢弃", () => {
    const q = buildLoginRedirectQuery({
      path: "/login",
      fullPath: "/login?redirect=https://evil.com",
      query: { redirect: "https://evil.com" },
    });
    expect(q.redirect).toBeUndefined();
  });

  it("登录页 redirect 为双斜杠协议相对路径：丢弃（防开放重定向）", () => {
    const q = buildLoginRedirectQuery({
      path: "/login",
      fullPath: "/login?redirect=//evil.com",
      query: { redirect: "//evil.com" },
    });
    expect(q.redirect).toBeUndefined();
  });
});

describe("resolveRedirectTarget（原行为不得被破坏）", () => {
  it("站内绝对路径原样返回", () => {
    expect(resolveRedirectTarget("/geo/ai-visibility")).toBe(
      "/geo/ai-visibility",
    );
  });

  it("非字符串回退到 fallback", () => {
    expect(resolveRedirectTarget(undefined)).toBe("/");
    expect(resolveRedirectTarget(123)).toBe("/");
  });

  it("协议相对路径被挡掉", () => {
    expect(resolveRedirectTarget("//evil.com")).toBe("/");
  });
});
