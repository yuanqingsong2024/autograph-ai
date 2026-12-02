/**
 * 统一的「懒加载组件」封装 —— FRONTEND-CHUNK-RETRY-01
 *
 * 背景（编排方线上实测，2026-11-30）：Dashboard chunk 本体完好，但
 * Cloudflare 边缘 ↔ 隧道 ↔ 源站 这条链路偶发挂起/超时，浏览器拿到
 * `TypeError: Failed to fetch dynamically imported module: ...Dashboard-xxx.js`。
 * 旧实现 `() => import(...)` 没有任何重试，一次抖动就被 index.html 的
 * SPA 兜底块接管，整页不可用。
 *
 * 用法与裸的 `() => import(...)` **同形**，直接放在路由 `component` 上：
 *   const Dashboard = defineLazyView(() => import("@/views/Dashboard/index.vue"));
 *
 * 返回值是**异步 loader 函数**（与路由表既有形态一致，不是组件对象）：
 *   - 成功 ⇒ 返回 `{ default: 真实组件 }`，vue-router / 既有测试消费方式不变；
 *   - 自动重试全部失败 ⇒ 不抛错，返回 `{ default: 自愈降级组件 }`，
 *     用户点「重新加载」原地重新触发**同一个 loader**（不整页刷新、SPA 状态不丢）；
 *   - 非 chunk 类异常（组件初始化等真实缺陷）原样抛出，不掩盖。
 */
import {
  defineAsyncComponent,
  defineComponent,
  h,
  ref,
  shallowRef,
  type Component,
} from "vue";
import LazyLoadFallback from "@/components/LazyLoadFallback.vue";
import { createLogger } from "@/utils/logger";
import {
  isChunkLoadError,
  retryDynamicImport,
  type RetryDynamicImportOptions,
} from "./dynamic-import";

const log = createLogger("lazy-view");

export interface LazyViewOptions extends RetryDynamicImportOptions {
  /** page：路由级整页占位；inline：页面内区块占位（Dashboard 里的懒加载组件用） */
  variant?: "page" | "inline";
  /** 降级 UI 标题（默认「页面资源加载失败」） */
  failureTitle?: string;
}

/** 把 loader 的返回值（模块命名空间或组件本身）归一成组件 */
function toComponent(loaded: unknown): Component | null {
  if (!loaded) return null;
  const candidate =
    typeof loaded === "object" && loaded !== null && "default" in loaded
      ? (loaded as { default: unknown }).default
      : loaded;
  if (
    typeof candidate === "function" ||
    (typeof candidate === "object" && candidate !== null)
  ) {
    return candidate as Component;
  }
  return null;
}

/**
 * 构造「自动重试全部失败后」的自愈组件。
 *
 * 为什么需要一个包装组件而不是直接返回降级 UI：
 * 降级 UI 的「重新加载」按钮必须拿到**同一个 loader** 才能原地重新加载模块。
 * 所以这里把 loader 闭包进组件：按钮触发 `load()`，成功后就地换成真实组件，
 * 既不整页刷新（SPA 状态、当前路由 query 都不丢），也不依赖路由重进。
 */
function createRecoverableFallback<T>(
  loader: () => Promise<T>,
  options: LazyViewOptions,
  initialAttempts = 0,
): Component {
  return defineComponent({
    name: "LazyViewRecover",
    inheritAttrs: false,
    setup(_props, { attrs }) {
      const resolved = shallowRef<Component | null>(null);
      const retrying = ref(false);
      // 继承首轮自动重试的次数：用户第一眼就该看到「已自动重试 N 次仍未成功」
      const retriedTimes = ref(initialAttempts);

      async function load(): Promise<void> {
        retrying.value = true;
        try {
          const component = toComponent(
            await retryDynamicImport(loader, {
              ...options,
              onRetry: (info) => {
                retriedTimes.value = info.attempt;
                options.onRetry?.(info);
              },
            }),
          );
          if (!component) {
            // loader 返回了非组件值（例如空模块）：继续当失败处理，避免白屏
            throw new Error("懒加载模块未导出可用组件");
          }
          resolved.value = component;
        } catch (error) {
          // 仍然不 rethrow：错误交给本层降级 UI 呈现，
          // 再抛给 window 只会让 index.html 的兜底块盖掉整个应用。
          log.error("重新加载页面资源仍然失败", error);
        } finally {
          retrying.value = false;
        }
      }

      function handleRetry(): void {
        if (retrying.value) return;
        retriedTimes.value = 0;
        void load();
      }

      return () => {
        if (resolved.value) {
          // 父组件传的 props / 事件原样透传（Dashboard 里 :auto-refresh 等用法不丢）
          return h(resolved.value, attrs);
        }
        return h(LazyLoadFallback, {
          variant: options.variant ?? "page",
          title: options.failureTitle,
          attempts: retriedTimes.value,
          retrying: retrying.value,
          onRetry: handleRetry,
        });
      };
    },
  });
}

/**
 * 解析「重试后的组件」：
 *
 * 成功 ⇒ 返回真实组件；
 * chunk 加载类错误全部失败 ⇒ 返回自愈降级组件（不抛错）；
 * 其它异常 ⇒ 原样抛出，交由调用方 / app.config.errorHandler 处理（不掩盖真实缺陷）。
 *
 * defineLazyView（路由级）与 defineLazyComponent（模板内联级）共用本逻辑，
 * 保证两条路径的重试次数、降级 UI、日志口径完全一致。
 */
async function resolveLazyComponent<T>(
  loader: () => Promise<T>,
  options: LazyViewOptions,
): Promise<Component> {
  // 记录首轮自动重试实际发生了几次，降级组件要原样展示给用户
  let attempted = 0;
  const tracked: LazyViewOptions = {
    ...options,
    onRetry: (info) => {
      attempted = info.attempt;
      options.onRetry?.(info);
    },
  };

  try {
    const component = toComponent(await retryDynamicImport(loader, tracked));
    if (component) {
      return component;
    }
    // loader 返回了非组件值：按失败处理，走降级 UI（不静默白屏）
    log.error("懒加载模块未导出可用组件，改用降级 UI");
  } catch (error) {
    if (!isChunkLoadError(error)) throw error;
    // 只在所有自动重试都失败后才会到这里；不再抛给上层，
    // 让「一次网络抖动」停在应用内的降级 UI，而不是 index.html 的整页兜底块。
    log.error("页面资源加载失败，改用降级 UI", error);
  }
  return createRecoverableFallback(loader, tracked, attempted);
}

/**
 * 创建带「重试 + 降级 UI」的懒加载 loader（**仅供路由表 `component` 使用**）。
 *
 *   const Dashboard = defineLazyView(() => import("@/views/Dashboard/index.vue"));
 *   // 路由表里：component: Dashboard   ← 与 () => import(...) 同形
 *
 * ⚠️ 返回值是**异步 loader 函数**（vue-router 期望的形态），**不是组件对象**，
 * 不要把它放进模板 `<Xxx />` —— 那会把 Promise 渲染成字符串 `[object Promise]`。
 * 模板内联懒加载请改用 {@link defineLazyComponent}。
 *
 * 成功 ⇒ `{ default: 真实组件 }`；
 * chunk 加载类错误全部失败 ⇒ `{ default: 自愈降级组件 }`（不抛错）；
 * 其它异常 ⇒ 原样抛出。
 */
export function defineLazyView<T>(
  loader: () => Promise<T>,
  options: LazyViewOptions = {},
): () => Promise<{ default: Component }> {
  return async (): Promise<{ default: Component }> => {
    return { default: await resolveLazyComponent(loader, options) };
  };
}

/**
 * 创建「页面内联」的懒加载异步组件（模板里 `<Xxx />` 直接用）。
 *
 *   const CostMonitor = defineLazyComponent(() => import("@/components/CostMonitor.vue"), {
 *     variant: "inline",
 *     failureTitle: "成本监控模块加载失败",
 *   });
 *
 * 与 {@link defineLazyView} 的关键差别：本函数返回的是**真正的异步组件**，
 * Vue 会正确挂起 / 渲染，绝不会把 Promise 渲染成 `[object Promise]`。
 * chunk 加载失败同样回落到「可原地重新加载」的内联降级卡；非 chunk 类
 * 真实缺陷交给 errorComponent 兜底，避免整页区块拖成空白。
 */
export function defineLazyComponent<T>(
  loader: () => Promise<T>,
  options: LazyViewOptions = {},
): Component {
  return defineAsyncComponent({
    loader: async (): Promise<Component> => {
      try {
        return await resolveLazyComponent(loader, options);
      } catch (error) {
        // 内联区块不整页报错：非 chunk 类真实缺陷也交给降级卡呈现，并保留日志。
        log.error("内联懒加载组件初始化失败，改用降级 UI", error);
        return LazyLoadFallback as Component;
      }
    },
    // 非网络类真实缺陷（组件初始化异常等）的兜底呈现层：一个最小函数组件
    errorComponent: () =>
      h(LazyLoadFallback, {
        variant: options.variant ?? "inline",
        title: options.failureTitle,
      }),
    delay: 200,
  });
}
