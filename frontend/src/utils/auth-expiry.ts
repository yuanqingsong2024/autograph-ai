/**
 * 401 语义判别 + 「登录态过期」提示的跨层传递（纯逻辑，无 Vue / 无 Pinia 依赖）。
 *
 * 为什么需要这一层（A4 根因）：
 * 后端 `backend/middleware/auth_middleware.py:31` 对**未登录**与**token 失效/过期**
 * 一律返回 `401 detail="请先登录"`。前端三处 axios 拦截器（`utils/request.ts`、
 * `utils/api/request.ts`、`api/client.ts`）原本把**所有** 401 都当成「登录已过期」：
 *   ① 弹「您的登录状态已过期，请重新登录」（走 showFriendlyError → AUTH_EXPIRED）；
 *   ② 调 `userStore.logout()`（其中**硬编码**了 `ElMessage.success("已退出登录")`）。
 * 于是**连 token 都没有**的访客打开登录页时，也会看到「已退出登录」×N +
 * 「登录状态已过期」两条提示 —— 触发点是 `src/main.js` 的全局热门话题预加载
 * （`/trending/topics` 需要登录，无 token 必然 401）。
 *
 * 判别口径（写死在这里，避免三处拦截器各自漂移）：
 * 判据是**这个请求本身有没有带 Authorization**，不是「当前 store 里有没有 token」。
 * 后者在并发 401 的场景下不可靠：第一个 401 已清空 token，第二个 401 就会被
 * 误判成「本来就没登录」而漏掉过期提示。
 * - 没带 token 的 401 ⇒ 本来就没有登录态：不算过期（不提示、不清 token、不跳转）。
 * - 带了 token 的 401 ⇒ 会话确实失效：判定为过期（登录页常驻横幅 + 清 token + 跳登录）。
 */

/** 会话过期提示文案（登录页常驻横幅；与 error-handler 的 AUTH_EXPIRED 同义） */
export const SESSION_EXPIRED_TEXT = "登录状态已过期，请重新登录";

/** 401 的两种语义 */
export type UnauthorizedDecision = "session_expired" | "not_authenticated";

/** 最小请求形状：只要 headers（axios 的 AxiosHeaders 与本项目的普通对象都适配） */
export interface RequestLike {
  headers?: unknown;
}

/* ------------------------------------------------------------------------- */
/* 错误对象标记：把「这次 401 属于哪种语义」带给下游的错误提示层               */
/* ------------------------------------------------------------------------- */

/**
 * 标记位名字。
 *
 * 为什么需要标记：错误拦截器 reject 出去的是**同一个 axios error**，
 * 下游业务层（useDataCollection / usePublishing / useAIGeneration …）会在
 * catch 里再调 `handleApiError` → `showFriendlyError`。而 showFriendlyError
 * 只看 HTTP 状态码，401 一律映射成 AUTH_EXPIRED ⇒ 「您的登录状态已过期」，
 * 这正是 A4 现场那句假提示的**真正来源**（拦截器自己已经不弹了，但下游又弹一遍）。
 *
 * 所以：拦截器在 reject 前给 error 打标记，showFriendlyError 读标记决定怎么显示。
 * - `__authNotAuthenticated` ⇒ 本来就没登录 ⇒ 显示「请先登录」而非「登录状态已过期」
 * - `__authSessionExpired`   ⇒ 会话确实过期 ⇒ 提示已由登录页常驻横幅承载，不再重复弹 toast
 */
export const AUTH_NOT_AUTHENTICATED = "__authNotAuthenticated";
export const AUTH_SESSION_EXPIRED = "__authSessionExpired";

/** 可打标记的错误形状 */
type MarkableError = Record<string, unknown>;

/** 给错误对象打标记（不可变，返回同一个对象；非对象则原样返回） */
function tagError<T>(error: T, flag: string): T {
  if (!error || typeof error !== "object") return error;
  (error as MarkableError)[flag] = true;
  return error;
}

/** 这个错误是否属于「本来就没登录」的 401 */
export function isUnauthenticatedError(error: unknown): boolean {
  return Boolean(
    error && typeof error === "object" && (error as MarkableError)[AUTH_NOT_AUTHENTICATED],
  );
}

/** 这个错误是否属于「会话确实过期」的 401 */
export function isSessionExpiredError(error: unknown): boolean {
  return Boolean(
    error && typeof error === "object" && (error as MarkableError)[AUTH_SESSION_EXPIRED],
  );
}

/** 把「本来就没登录」的 401 打上标记（拦截器在 reject 前调用） */
export function markUnauthenticatedError<T>(error: T): T {
  return tagError(error, AUTH_NOT_AUTHENTICATED);
}

/** 把「会话确实过期」的 401 打上标记（拦截器在 reject 前调用） */
export function markSessionExpiredError<T>(error: T): T {
  return tagError(error, AUTH_SESSION_EXPIRED);
}

/* ------------------------------------------------------------------------- */
/* 请求头处理                                                                 */
/* ------------------------------------------------------------------------- */

/**
 * 读取 header（大小写不敏感）。
 * axios v1 的 `config.headers` 是 AxiosHeaders 实例：既可 `headers.get(name)`，
 * 也能枚举出键名；普通对象则直接读属性。两种都要支持。
 */
function readHeader(headers: unknown, name: string): unknown {
  if (!headers || typeof headers !== "object") return undefined;
  const bag = headers as Record<string, unknown>;
  const lowered = name.toLowerCase();
  for (const key of Object.keys(bag)) {
    if (key.toLowerCase() === lowered) return bag[key];
  }
  const getter = (headers as { get?: (key: string) => unknown }).get;
  if (typeof getter === "function") {
    try {
      return getter.call(headers, name);
    } catch {
      return undefined;
    }
  }
  return undefined;
}

/**
 * 该请求是否携带了 Bearer token（即「发起时是否处于登录态」）。
 * 空串 / 仅空白都算「没带」。
 */
export function requestCarriedToken(config?: RequestLike | null): boolean {
  const raw = readHeader(config?.headers, "Authorization");
  if (raw === undefined || raw === null) return false;
  if (typeof raw === "string") return raw.trim().length > 0;
  return true;
}

/**
 * 写/删请求头里的 Authorization。
 *
 * 为什么必须**显式删除**而不是「没 token 就不管」：
 * `axios.create()` 会把 `axios.defaults.headers.common` **快照**进实例 defaults。
 * 而 `stores/auth.ts` 的 `setAuthHeader()` 会写 `axios.defaults.headers.common.Authorization`
 * 这个**全局**默认值。于是存在一种污染路径：实例是在全局默认值被写入**之后**创建的，
 * 它会继承到一个**陈旧的** Authorization ⇒ 未登录请求也带上了一个无效 token ⇒
 * 后端照样 401，但前端会误判成「会话过期」⇒ 又回到 A4 的假提示。
 *
 * 显式删除把这条污染路径关死：请求头只由「当前 token」决定。
 */
export function applyAuthorizationHeader(
  headers: unknown,
  token: string | null | undefined,
): void {
  if (!headers || typeof headers !== "object") return;
  const bag = headers as {
    set?: (key: string, value: unknown) => void;
    delete?: (key: string) => void;
  } & Record<string, unknown>;
  const value = token ? `Bearer ${token}` : null;

  // AxiosHeaders：优先用 set/delete（大小写不敏感）
  if (typeof bag.set === "function" && typeof bag.delete === "function") {
    if (value) bag.set("Authorization", value);
    else bag.delete("Authorization");
    return;
  }
  // 普通对象：直接赋值/删除
  if (value) bag.Authorization = value;
  else delete bag.Authorization;
}

/**
 * 判定一个 401 响应该按「会话过期」还是「本来就没登录」处理。
 * 变异防线：把它改成恒返回 "session_expired"（旧行为），对应用例必须转红。
 */
export function decideUnauthorized401(input: {
  requestHadToken: boolean;
}): UnauthorizedDecision {
  return input.requestHadToken ? "session_expired" : "not_authenticated";
}

/* ------------------------------------------------------------------------- */
/* 「会话已过期」→ 登录页常驻横幅                                             */
/* ------------------------------------------------------------------------- */

/**
 * 拦截器把「会话已过期」写在这里，登录页取走并渲染成**常驻横幅**
 * （与 A3 的登录失败横幅同一视觉位置、同样不自动消失），
 * 而不是 `ElMessage` toast（toast 5 秒就消失，读不完 —— 正是 A4 要求修的点）。
 *
 * 用模块级变量而非 Pinia：401 发生在拦截器里、提示由 Login.vue 消费，
 * 生命周期只有「跳转前 → 登录页挂载」一次，不需要响应式与持久化。
 */
let pendingSessionExpired: string | null = null;

/**
 * 订阅者（登录页挂载后注册，用于「标记晚于挂载」的场景）
 *
 * 为什么需要订阅者、而不是只存一个变量：过期可能**晚于**登录页挂载才被发现
 * （App.vue 挂载时的 checkUserStatus 异步返回 401 时，登录页已经渲染完），
 * 只靠「挂载时取一次」会漏掉，横幅就永远不出现。
 */
type SessionExpiredListener = (message: string) => void;
let listener: SessionExpiredListener | null = null;

/**
 * 标记「会话已过期」（由 401 拦截器 / checkUserStatus 调用，幂等）。
 *
 * 幂等含义：重复标记不会重复堆积文案（同一横幅覆盖显示）。
 */
export function markSessionExpired(message: string = SESSION_EXPIRED_TEXT): void {
  pendingSessionExpired = message;
  listener?.(message);
}

/**
 * 订阅过期提示（登录页 onMounted 注册、onUnmounted 退订）。
 * 注册时若已有待展示提示，会**立即**回调一次（不漏「先标记、后挂载」的顺序）。
 * @returns 退订函数
 */
export function subscribeSessionExpired(fn: SessionExpiredListener): () => void {
  listener = fn;
  if (pendingSessionExpired) fn(pendingSessionExpired);
  return () => {
    if (listener === fn) listener = null;
  };
}

/**
 * 取出并清空待展示的过期提示。
 *
 * 由登录页**消费**一次：标记是「一次性事件」，不是「持久状态」。
 * 若只标记不消费（本次修复前的缺陷），提示会一直残留到用户下一次打开登录页，
 * 变成「昨天过期，今天打开登录页还看到过期提示」—— 同样是错的。
 */
export function consumeSessionExpired(): string | null {
  const message = pendingSessionExpired;
  pendingSessionExpired = null;
  return message;
}

/** 只读窥视（供单测/调试，不影响消费） */
export function peekSessionExpired(): string | null {
  return pendingSessionExpired;
}

/**
 * 清空待展示的过期提示。
 *
 * 用于「用户主动登出」路径：主动登出不是会话过期，不该留过期提示。
 */
export function clearSessionExpired(): void {
  pendingSessionExpired = null;
}
