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
