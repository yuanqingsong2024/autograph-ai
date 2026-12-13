/**
 * N5：视图缓存契约（路由 meta 声明制）
 *
 * 缺陷：侧栏导航偶发旧内容残留（仪表盘 URL 显示创作中心内容一次、追踪器详情文字
 * 残留进智能助手），第二下恢复。
 *
 * 根因（本次定位）：
 *  1) `keep-alive :include` 用的是**硬编码组件名数组**（Dashboard / DataCollection / …），
 *     而仓库里的视图全部是 `index.vue`、且没有任何 SFC 声明 `name` ⇒ 缓存名单与实际
 *     组件名对不上，缓存边界变成「undefined 行为」：某些页面被缓存、某些不被缓存，
 *     取决于名字是否碰巧命中，导致同一路由序列下时好时坏（与「偶发」「第二下恢复」吻合）。
 *  2) `<transition mode="out-in">` 没有时长上限，出栈动画一旦丢失 transitionend，
 *     out-in 会把新页面一直挡在门外 ⇒ URL 已变、屏幕仍是上一页内容。
 *
 * 契约：缓存只由路由 `meta.keepAlive` 显式声明，名字取 `meta.keepAliveName` 或路由 name；
 *       未声明的页面一律不缓存（每次进入都是新实例，不可能显示上一页内容）。
 */

export interface RouteLike {
  name?: unknown;
  path?: string;
  meta?: {
    keepAlive?: boolean;
    keepAliveName?: string;
  };
}

/** 视图切换动画时长上限（ms）——out-in 不会无限等待 */
export const VIEW_TRANSITION_MAX_MS = 180;

/**
 * 由路由表解析 keep-alive 的 include 名单。
 * 只收显式声明 meta.keepAlive 的路由；名字不可解析的路由直接跳过（宁可缓存不到，也不要错缓存）。
 */
export function resolveCachedViews(routes: readonly RouteLike[] | undefined): string[] {
  const names: string[] = [];
  for (const route of routes ?? []) {
    const meta = route?.meta ?? {};
    if (meta.keepAlive !== true) continue;
    const name =
      typeof meta.keepAliveName === "string" && meta.keepAliveName
        ? meta.keepAliveName
        : typeof route?.name === "string"
          ? route.name
          : "";
    if (name && !names.includes(name)) names.push(name);
  }
  return names;
}

/** 该路由是否可缓存（供用例与调试断言） */
export function isRouteCacheable(route: RouteLike | undefined): boolean {
  return resolveCachedViews(route ? [route] : []).length > 0;
}
