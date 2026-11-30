/**
 * 动态 import（懒加载 chunk）失败自愈封装 —— FRONTEND-CHUNK-RETRY-01
 *
 * 背景（编排方线上实测，2026-11-30，结论直接采信）：
 * `Dashboard-Qc1yQY_U.js` 在容器内、源站直连、浏览器内并发拉取都 100% 完好，
 * 但「Cloudflare 边缘 ↔ 隧道 ↔ 源站」这条链路上偶发挂起/超时（curl 表现为 000），
 * 用户命中那一刻浏览器拿到的是：
 *   TypeError: Failed to fetch dynamically imported module: https://.../Dashboard-xxx.js
 *
 * 这不是构建产物问题、不是 404、不是路径写错——是链路瞬时故障。
 * 旧实现没有任何重试，一次抖动就被 `index.html` 的 SPA 兜底块接管，整页不可用。
 *
 * 本模块只做一件事：把「一次动态 import」升级成「带递增退避 + cache-buster 的多次尝试」，
 * 并且**只对 chunk 加载类错误重试**（业务代码抛出的异常一律原样上抛，不掩盖真实缺陷）。
 */

/** 浏览器上报 chunk 加载失败的几种文案（大小写不敏感匹配） */
export const CHUNK_LOAD_ERROR_PATTERNS = [
  // Chromium / Edge
  "failed to fetch dynamically imported module",
  // Firefox
  "error loading dynamically imported module",
  // Safari
  "importing a module script failed",
  // 旧版 Chromium 的 preload 失败文案
  "failed to load module script",
] as const;

/**
 * 默认退避表（毫秒）：重试 3 次，累计等待 3.2s。
 * 取值依据是编排方实测的「单次失败多为秒级挂起」，300/900/2000 的三段递增
 * 既能覆盖一次挂起，又不会让用户盯着空白页太久。
 */
export const DEFAULT_RETRY_DELAYS = [300, 900, 2000] as const;

/** 单次尝试的注入点：生产环境走浏览器原生动态 import，测试注入 mock */
export type ModuleImporter = (url: string) => Promise<unknown>;

/** 重试回调信息（供 UI 显示「正在第 N 次重试」） */
export interface RetryAttemptInfo {
  /** 第几次重试（从 1 开始，不含首次尝试） */
  attempt: number;
  /** 最多重试多少次 */
  maxRetries: number;
  /** 本次重试前的等待时长（毫秒） */
  delay: number;
  /** 上一次失败的错误 */
  error: unknown;
  /** 本次将要请求的 URL（带 cache-buster），无法从错误中提取时为 null */
  url: string | null;
}

export interface RetryDynamicImportOptions {
  /** 重试次数上限，默认 3（即最多尝试 1 + 3 次） */
  maxRetries?: number;
  /** 退避表（毫秒），不足时取最后一项，默认 [300, 900, 2000] */
  delays?: readonly number[];
  /** 重试前的等待实现，测试可注入假 sleep */
  sleep?: (ms: number) => Promise<void>;
  /** 时间源，测试可注入固定值让 cache-buster 可预测 */
  now?: () => number;
  /** 动态 import 注入点（测试用） */
  importer?: ModuleImporter;
  /** 每次重试前回调（UI 进度提示） */
  onRetry?: (info: RetryAttemptInfo) => void;
}

/** 浏览器原生动态 import：URL 由运行时决定，禁止 Vite 静态分析与改写 */
const defaultImporter: ModuleImporter = (url) => import(/* @vite-ignore */ url);

/** 默认等待实现 */
function defaultSleep(ms: number): Promise<void> {
  return new Promise((resolve) => {
    setTimeout(resolve, ms);
  });
}

/** 从任意错误对象里取出可读消息，取不到返回空串 */
function toErrorMessage(error: unknown): string {
  if (error === null || error === undefined) return "";
  if (typeof error === "string") return error;
  if (error instanceof Error) {
    return `${error.name}: ${error.message}`;
  }
  const message = (error as { message?: unknown }).message;
  return typeof message === "string" ? message : String(error);
}

/**
 * 判断是否为「chunk 加载失败」类错误。
 * 只有这类错误才值得重试：其它异常（组件内抛错、依赖报错）重试也没用，必须原样暴露。
 */
export function isChunkLoadError(error: unknown): boolean {
  const message = toErrorMessage(error).toLowerCase();
  if (!message) return false;
  return CHUNK_LOAD_ERROR_PATTERNS.some((pattern) => message.includes(pattern));
}

/**
 * 从错误消息里提取加载失败的模块 URL。
 * Chrome 的文案形如 `... dynamically imported module: https://host/js/x.js`；
 * Safari 的文案不带 URL，此时返回 null（重试退化为「再跑一次 loader」）。
 */
export function extractChunkUrl(error: unknown): string | null {
  const message = toErrorMessage(error);
  if (!message) return null;

  const absolute = message.match(/https?:\/\/[^\s"'<>]+/i);
  if (absolute) return absolute[0].replace(/[),.;]+$/, "");

  // 相对路径（同源部署或 dev server）兜底
  const relative = message.match(/\/[^\s"'<>]+\.(?:m?js)(?:\?[^\s"'<>]*)?/i);
  return relative ? relative[0].replace(/[),.;]+$/, "") : null;
}

/**
 * 给失败过的模块 URL 加 cache-buster。
 *
 * 为什么要改 URL：Cloudflare 边缘可能已经缓存了一份坏副本（旧版 cloudflared 还会
 * 返回被截断的响应体），原样重试只会再次命中同一份缓存。加上 `retry=<n>-<ts>`
 * 后是另一个缓存键，边缘会回源取一份新的。
 *
 * 用 URL API 而不是字符串拼接：dev 环境下模块 URL 自带 `?t=` / `?vue&type=script`
 * 之类的查询串，盲拼 `?retry=` 会把原有参数弄坏。
 */
export function buildCacheBustedUrl(
  url: string,
  attempt: number,
  timestamp: number,
): string {
  const base =
    typeof window !== "undefined" && window.location
      ? window.location.href
      : "http://localhost/";
  try {
    const parsed = new URL(url, base);
    parsed.searchParams.set("retry", `${attempt}-${timestamp}`);
    return parsed.toString();
  } catch {
    const separator = url.includes("?") ? "&" : "?";
    return `${url}${separator}retry=${attempt}-${timestamp}`;
  }
}

/**
 * 执行一次「可自愈」的动态 import。
 *
 * 首次尝试直接调用调用方传入的 loader（保持 Vite 生成的 chunk 依赖/预加载逻辑），
 * 失败后：
 *   1. 只有 chunk 加载类错误才重试，其它异常立即上抛；
 *   2. 每次重试前按退避表等待（默认 300/900/2000ms）；
 *   3. 重试请求改用「带 cache-buster 的模块 URL」直接 import，绕过可能已损坏的边缘缓存；
 *      若错误里拿不到 URL（Safari 文案），退化为再跑一次 loader；
 *   4. 全部失败后抛出最后一次错误，由上层渲染降级 UI。
 */
export async function retryDynamicImport<T>(
  loader: () => Promise<T>,
  options: RetryDynamicImportOptions = {},
): Promise<T> {
  const maxRetries = Math.max(
    0,
    options.maxRetries ?? DEFAULT_RETRY_DELAYS.length,
  );
  const delays =
    options.delays && options.delays.length > 0
      ? options.delays
      : DEFAULT_RETRY_DELAYS;
  const sleep = options.sleep ?? defaultSleep;
  const now = options.now ?? ((): number => Date.now());
  const importer = options.importer ?? defaultImporter;

  let lastError: unknown = null;
  /** 上一次失败时拿到的模块 URL；重试时以它为基础生成 cache-buster URL */
  let failedUrl: string | null = null;

  for (let retry = 0; retry <= maxRetries; retry += 1) {
    let requestUrl: string | null = null;

    if (retry > 0) {
      const delay = delays[Math.min(retry - 1, delays.length - 1)];
      requestUrl = failedUrl
        ? buildCacheBustedUrl(failedUrl, retry, now())
        : null;
      options.onRetry?.({
        attempt: retry,
        maxRetries,
        delay,
        error: lastError,
        url: requestUrl,
      });
      await sleep(delay);
    }

    try {
      if (requestUrl) {
        return (await importer(requestUrl)) as T;
      }
      return await loader();
    } catch (error) {
      if (!isChunkLoadError(error)) throw error;
      lastError = error;
      // 错误里没带 URL 时沿用上一轮的，避免丢失 cache-buster 能力
      failedUrl = extractChunkUrl(error) ?? failedUrl;
    }
  }

  throw lastError ?? new Error("动态 import 失败：重试次数已用尽");
}
