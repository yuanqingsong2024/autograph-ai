/**
 * FE-R3c 真实浏览器取证公共库
 *
 * 目标：N19 / N20 / N21 / D-G7 / D-S1 / D-M4 全部用真实 Chrome 取证，
 * 不接受「读源码 + 静态推理」作为验收证据。
 *
 * 用法：先启动 preview（dist 产物），再由各 probe 脚本调用。
 */
import { chromium } from "@playwright/test";
import { writeFileSync, mkdirSync } from "node:fs";
import { resolve } from "node:path";

export const BASE = process.env.FE_R3C_BASE || "http://127.0.0.1:6665";
export const OUT = resolve(process.cwd(), ".evidence");

export const mockUser = {
  id: 1,
  username: "fe-r3c-probe",
  email: "fe-r3c@probe.test",
  role: "user",
  permissions: ["read", "write"],
  created_at: "2026-01-02T03:04:05",
};

/** 注入已登录态（与 src/stores/user.ts 的 token 存储一致） */
export async function installAuth(page) {
  await page.addInitScript(({ user }) => {
    localStorage.setItem("auth_token", "fe-r3c-probe-token");
    localStorage.setItem(`userInfo_${user.id}`, JSON.stringify(user));
    document.cookie = "token=fe-r3c-probe-token; path=/";
  }, { user: mockUser });
}

/**
 * Mock 全部 /api/v1：默认返回成功空数据，个别路径按需定制。
 * @param {import('@playwright/test').Page} page
 * @param {Record<string, (route:any)=>Promise<void>|void>} overrides
 */
export async function mockApi(page, overrides = {}) {
  await page.route("**/api/v1/**", async (route) => {
    const url = new URL(route.request().url());
    const path = url.pathname;
    for (const key of Object.keys(overrides)) {
      if (path.includes(key)) {
        await overrides[key](route, path, url);
        return;
      }
    }
    if (path.endsWith("/auth/verify-token")) {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ valid: true, user: mockUser }),
      });
    }
    if (path.endsWith("/auth/user-info")) {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ success: true, data: mockUser }),
      });
    }
    return route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ success: true, data: {} }),
    });
  });
}

export function ensureOut() {
  mkdirSync(OUT, { recursive: true });
  return OUT;
}

export function saveJson(name, data) {
  ensureOut();
  const p = resolve(OUT, name);
  writeFileSync(p, JSON.stringify(data, null, 2) + "\n", "utf-8");
  return p;
}

/**
 * 取全量无障碍树，只保留我们关心的节点（role / name / checked / disabled）。
 * CDP Accessibility.getFullAXTree 是最权威的「辅助技术实际读到的状态」。
 */
export async function axSnapshot(page, roles = ["switch", "button", "status", "link"]) {
  const cdp = await page.context().newCDPSession(page);
  const { nodes } = await cdp.send("Accessibility.getFullAXTree");
  await cdp.detach();
  const props = (n) => {
    const o = {};
    for (const p of n.properties || []) o[p.name] = p.value?.value;
    return o;
  };
  return nodes
    .filter((n) => !n.ignored && roles.includes(n.role?.value))
    .map((n) => {
      const p = props(n);
      return {
        role: n.role?.value,
        name: n.name?.value || "",
        checked: p.checked,
        disabled: p.disabled,
        expanded: p.expanded,
      };
    });
}

export async function launch({ headless = true, args = [] } = {}) {
  return chromium.launch({
    channel: "chrome",
    headless,
    args: ["--disable-features=CalculateNativeWinOcclusion", ...args],
  });
}
