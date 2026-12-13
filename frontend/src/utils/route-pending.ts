/**
 * 路由待定状态（C-M3 首屏骨架衔接）
 *
 * 背景：路由表里每个页面都是 `defineLazyView(() => import(...))`（异步 loader）。
 * vue-router 会在导航守卫阶段 await 该 loader，**chunk 没到位就不确认导航**，
 * 于是首次打开页面期间 `.app-main` 里什么都没有——用户看到的是纯空白，
 * 在弱网 / 冷缓存下可持续数秒（编排方线上复现：人为延迟 chunk 2s ⇒ 空白 4.1s）。
 *
 * 做法：把「导航待定」抽成模块级响应式状态，由 router 的 beforeEach/afterEach 置位，
 * 应用外壳（Layout）据此渲染首屏骨架，让「骨架 → 内容」衔接起来，而不是「空白 → 内容」。
 *
 * Why 模块级而非 store：守卫在 router 模块内同步登记，若依赖 Pinia 需保证
 * store 实例已创建（守卫可能在 app.use(pinia) 之前触发），模块级状态最稳。
 */
import { readonly, ref } from "vue";

/**
 * 当前是否有路由导航在等待异步组件 chunk。
 *
 * ⛔ 初值必须是 `true`，不能是 `false`。
 *
 * Why：`main.js` 是 `app.mount("#app")` **立刻挂载**，不等 `router.isReady()`。
 * 而首个导航守卫链里有一段**真实网络 await**（`userStore.initializeUser()`
 * 校验 token，见 router/index.ts 的 beforeEach）。若初值为 false，
 * 从「挂载」到「第一个守卫真正开始执行」这段窗口里 pending=false ⇒ 骨架不渲染
 * ⇒ `#app` 里只有空 router-view ⇒ 依旧是一屏空白，缺陷形态原样保留。
 * 模块初始化时**必然**有一次导航在飞（router.install 立刻触发首个 push），
 * 所以初值 true 才是对这个时刻的事实描述；afterEach / onError 会把它落回 false。
 */
const pending = ref(true);

/** 首次路由是否已经渲染出真实页面（用于「只在首屏出骨架」，避免每次切页都闪骨架） */
const firstRouteRendered = ref(false);

export const routePending = readonly(pending);
export const routeFirstRendered = readonly(firstRouteRendered);

/** 导航开始：进入待定态 */
export function markRoutePending(): void {
  pending.value = true;
}

/**
 * 导航已落地（真实页面可以渲染了）：退出待定态。
 *
 * ⛔ 只在导航**成功**时调用。被重定向/中止的导航不能算「落地」——
 * 那种情况下真实页面还没出现，若在此退出待定态，紧接着的那次跳转
 * （例如守卫判定未登录 ⇒ next('/login')）会在 Login chunk 加载期间
 * 把骨架撤掉，用户看到的又是一屏空白。
 */
export function markRouteSettled(): void {
  pending.value = false;
}

/**
 * 标记「首次真实页面已渲染」——此后切页不再出首屏骨架。
 *
 * Why 与 markRouteSettled 分开：待定态每次导航都要翻，而「首屏已渲染」
 * 是**一次性**事实。合并成一个函数会让被重定向的那次导航误把首屏标记为已完成。
 */
export function markFirstRendered(): void {
  firstRouteRendered.value = true;
}

/** 首屏骨架是否该显示：导航待定 + 还没有任何真实页面渲染过 */
export function shouldShowBootSkeleton(
  isPending: boolean,
  hasRendered: boolean,
): boolean {
  return isPending && !hasRendered;
}
