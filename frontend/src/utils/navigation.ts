/**
 * 导航工具 —— 登录回跳目标解析
 *
 * 401 拦截器跳登录时把当前路径放入 query.redirect；登录成功后回跳。
 * 仅接受站内绝对路径（以 / 开头且非 // 开头），避免开放重定向：
 * vue-router 会把 "//evil.com" 解析为站内 path（不会跨域导航），
 * 但显式挡掉双斜杠可同时消除 vue-router 的 "cannot start with multiple slashes" warn。
 */
export function resolveRedirectTarget(raw: unknown, fallback = "/"): string {
  return typeof raw === "string" && raw.startsWith("/") && !raw.startsWith("//")
    ? raw
    : fallback;
}

/**
 * 计算 401 跳登录时应当携带的 redirect 目标。
 *
 * 缺陷修复（2026-11-14，编排方本地实测发现）：
 * 原实现在**三处**拦截器里各自写死
 *   query: { redirect: router.currentRoute.value.fullPath }
 * 当当前路由**已经是** `/login?redirect=/geo/xxx`（登录页自身发起的 API 401，
 * 例如登录接口失败、登录页上的附加请求）时，fullPath 会把已有的 redirect
 * 再包一层 ⇒ `/login?redirect=/login?redirect=/geo/xxx`，
 * 登录成功后再回跳到 /login，形成二次跳登录。
 *
 * 这里统一口径：
 * - 当前路由不是 /login → 用当前 fullPath（保持原行为）
 * - 当前路由是 /login    → 沿用其**已有**的原始 redirect（没有则不给 redirect）
 */
export function buildLoginRedirectQuery(currentRoute: {
  path: string;
  fullPath: string;
  query?: Record<string, unknown>;
}): { redirect?: string } {
  if (currentRoute.path === "/login") {
    const existing = currentRoute.query?.redirect;
    // 已有 redirect 本身又是 /login?redirect=... ⇒ 说明已被重复包裹，解开一层
    const unwrapped =
      typeof existing === "string" && existing.startsWith("/login?redirect=")
        ? existing.slice("/login?redirect=".length)
        : existing;
    const target = resolveRedirectTarget(unwrapped, "");
    return target ? { redirect: target } : {};
  }
  return { redirect: currentRoute.fullPath };
}
