/**
 * 专门的服务错误抑制器
 * 针对 "Service undefined not found" 错误的强化版本
 */

// ==================== 类型定义 ====================

/** 包含 message/stack 的错误形状 */
interface ErrorLike {
  message?: string;
  stack?: string;
  toString?: () => string;
}

/** 扩展 window 以缓存抑制器调试接口 */
declare global {
  interface Window {
    serviceErrorSuppressor?: {
      getSuppressedCount: () => number;
      getSuppressedErrors: () => string[];
      isServiceError: (error: unknown) => boolean;
      reset: () => void;
    };
  }
}

(function () {
  "use strict";

  // 专门针对服务错误的模式
  const SERVICE_ERROR_PATTERNS: RegExp[] = [
    /Service "undefined" not found/,
    /Service \"undefined\" not found/,
    /Service 'undefined' not found/,
    /Service \'undefined\' not found/,
    /Service.*undefined.*not found/,
    /Service.*"undefined".*not found/,
    /Service.*'undefined'.*not found/,
    /content_scripts\.umd\.min\.js/,
    /content_scripts.*umd.*min\.js/,
    /content\.scripts/,
    /setServiceName/,
    /setService/,
    /kN\.setServiceName/,
    /CN\.setService/,
    /PN\.init/,
    /at kN\.setServiceName/,
    /at CN\.setService/,
    /at PN\.init/,
    /at kN\.setServiceName.*content_scripts/,
    /at CN\.setService.*content_scripts/,
    /at PN\.init.*content_scripts/,
    /kN\.setServiceName.*content_scripts\.umd\.min\.js/,
    /CN\.setService.*content_scripts\.umd\.min\.js/,
    /PN\.init.*content_scripts\.umd\.min\.js/,
  ];

  let suppressedCount = 0;
  const suppressedErrors = new Set<string>();

  // 检查是否为服务错误
  function isServiceError(error: unknown): boolean {
    if (!error) return false;

    let errorMessage = "";
    let stackTrace = "";

    if (typeof error === "string") {
      errorMessage = error;
    } else if (error && typeof error === "object") {
      const err = error as ErrorLike;
      errorMessage = err.message || (err.toString ? err.toString() : "");
      stackTrace = err.stack || "";
    } else {
      errorMessage = String(error);
    }

    const fullErrorText = errorMessage + " " + stackTrace;

    return SERVICE_ERROR_PATTERNS.some((pattern) => {
      try {
        return pattern.test(fullErrorText);
      } catch (e) {
        return false;
      }
    });
  }

  // 安全日志
  function safeLog(message: string, ...args: unknown[]): void {
    try {
      if (window.console && typeof window.console.debug === "function") {
        console.debug("[ServiceErrorSuppressor]", message, ...args);
      }
    } catch (e) {
      // 忽略日志错误
    }
  }

  // 生成错误键用于去重
  function getErrorKey(error: unknown): string {
    const message =
      typeof error === "string"
        ? error
        : (error && (error as ErrorLike).message) || String(error);
    return String(message).substring(0, 50); // 取前50个字符作为键
  }

  // 处理错误的通用函数
  function handleError(error: unknown, source = "unknown"): boolean {
    if (isServiceError(error)) {
      const errorKey = getErrorKey(error);

      if (!suppressedErrors.has(errorKey)) {
        suppressedErrors.add(errorKey);
        suppressedCount++;
        safeLog(`服务错误已抑制 (#${suppressedCount}) [${source}]:`, errorKey);

        // 限制缓存大小
        if (suppressedErrors.size > 50) {
          suppressedErrors.clear();
        }
      }

      return true; // 错误已处理
    }
    return false; // 错误未处理
  }

  // 1. 重写console方法 - 最高优先级
  if (window.console) {
    const originalError = console.error;
    const originalWarn = console.warn;

    console.error = function (...args: unknown[]) {
      let message = "";
      try {
        message = args
          .map((arg) => {
            if (arg === null) return "null";
            if (arg === undefined) return "undefined";
            if (typeof arg === "object") {
              try {
                return JSON.stringify(arg);
              } catch (e) {
                return String(arg);
              }
            }
            return String(arg);
          })
          .join(" ");
      } catch (e) {
        message = String(args);
      }
      if (handleError(message, "console.error")) {
        return; // 抑制输出
      }
      originalError.apply(console, args);
    };

    console.warn = function (...args: unknown[]) {
      let message = "";
      try {
        message = args
          .map((arg) => {
            if (arg === null) return "null";
            if (arg === undefined) return "undefined";
            if (typeof arg === "object") {
              try {
                return JSON.stringify(arg);
              } catch (e) {
                return String(arg);
              }
            }
            return String(arg);
          })
          .join(" ");
      } catch (e) {
        message = String(args);
      }
      if (handleError(message, "console.warn")) {
        return; // 抑制输出
      }
      originalWarn.apply(console, args);
    };
  }

  // 2. 全局错误处理
  window.addEventListener(
    "error",
    function (event) {
      const errEvt = event as ErrorEvent;
      const error = errEvt.error || errEvt.message;
      if (handleError(error, "window.error")) {
        event.preventDefault();
        event.stopPropagation();
        event.stopImmediatePropagation();
        return false;
      }
    },
    true,
  ); // 使用捕获阶段

  // 3. Promise错误处理
  window.addEventListener(
    "unhandledrejection",
    function (event) {
      const rejEvt = event as PromiseRejectionEvent;
      if (handleError(rejEvt.reason, "unhandledrejection")) {
        event.preventDefault();
        event.stopPropagation();
        event.stopImmediatePropagation();
        return false;
      }
    },
    true,
  );

  // 4. 重写Promise.prototype.catch
  if (window.Promise && Promise.prototype.catch) {
    const originalCatch = Promise.prototype.catch;
    Promise.prototype.catch = function (
      this: Promise<unknown>,
      onRejected?:
        | ((reason: unknown) => unknown | PromiseLike<unknown>)
        | null,
    ) {
      return originalCatch.call(this, function (reason: unknown) {
        if (handleError(reason, "promise.catch")) {
          return Promise.resolve(); // 返回resolved promise
        }

        if (onRejected) {
          return onRejected(reason);
        }
        throw reason;
      });
    };
  }

  // 5. 重写Promise构造函数
  if (window.Promise) {
    const OriginalPromise = window.Promise;
    const NewPromise = function (executor: (
      resolve: (value?: unknown) => void,
      reject: (reason?: unknown) => void,
    ) => void) {
      return new OriginalPromise(function (resolve, reject) {
        try {
          executor(resolve, function (reason: unknown) {
            if (handleError(reason, "promise.constructor")) {
              (resolve as (value?: unknown) => void)(); // 转换为resolved
            } else {
              reject(reason);
            }
          });
        } catch (error) {
          if (handleError(error, "promise.executor")) {
            (resolve as (value?: unknown) => void)(); // 转换为resolved
          } else {
            reject(error);
          }
        }
      });
    } as unknown as PromiseConstructor;

    // 复制静态方法
    Object.setPrototypeOf(NewPromise, OriginalPromise);
    Object.getOwnPropertyNames(OriginalPromise).forEach((name) => {
      if (name !== "length" && name !== "name" && name !== "prototype") {
        (NewPromise as unknown as Record<string, unknown>)[name] = (
          OriginalPromise as unknown as Record<string, unknown>
        )[name];
      }
    });
    window.Promise = NewPromise;
  }

  // 6. 拦截setTimeout和setInterval中的错误
  if (window.setTimeout) {
    const originalSetTimeout = window.setTimeout;
    window.setTimeout = function (
      this: unknown,
      handler: TimerHandler,
      timeout?: number,
      ...args: unknown[]
    ): ReturnType<typeof setTimeout> {
      const wrappedHandler: TimerHandler = function (this: unknown) {
        try {
          if (typeof handler === "function") {
            return (handler as (...a: unknown[]) => void).apply(
              this,
              arguments as unknown as unknown[],
            );
          }
        } catch (error) {
          if (handleError(error, "setTimeout")) {
            return; // 抑制错误
          }
          throw error;
        }
      };
      return (
        originalSetTimeout as unknown as (
          handler: TimerHandler,
          timeout?: number,
          ...args: unknown[]
        ) => ReturnType<typeof setTimeout>
      ).call(this, wrappedHandler, timeout, ...args);
    } as unknown as typeof window.setTimeout;
  }

  if (window.setInterval) {
    const originalSetInterval = window.setInterval;
    window.setInterval = function (
      this: unknown,
      handler: TimerHandler,
      timeout?: number,
      ...args: unknown[]
    ): ReturnType<typeof setInterval> {
      const wrappedHandler: TimerHandler = function (this: unknown) {
        try {
          if (typeof handler === "function") {
            return (handler as (...a: unknown[]) => void).apply(
              this,
              arguments as unknown as unknown[],
            );
          }
        } catch (error) {
          if (handleError(error, "setInterval")) {
            return; // 抑制错误
          }
          throw error;
        }
      };
      return (
        originalSetInterval as unknown as (
          handler: TimerHandler,
          timeout?: number,
          ...args: unknown[]
        ) => ReturnType<typeof setInterval>
      ).call(this, wrappedHandler, timeout, ...args);
    } as unknown as typeof window.setInterval;
  }

  // 7. 拦截事件监听器中的错误
  if (window.EventTarget && EventTarget.prototype.addEventListener) {
    const originalAddEventListener = EventTarget.prototype.addEventListener;
    EventTarget.prototype.addEventListener = function (
      this: EventTarget,
      type: string,
      listener: EventListenerOrEventListenerObject | null,
      options?: boolean | AddEventListenerOptions,
    ) {
      if (typeof listener === "function") {
        const wrappedListener = function (this: EventTarget, event: Event) {
          try {
            return listener.call(this, event);
          } catch (error) {
            if (handleError(error, "eventListener")) {
              return; // 抑制错误
            }
            throw error;
          }
        };
        return originalAddEventListener.call(
          this,
          type,
          wrappedListener,
          options,
        );
      }
      return originalAddEventListener.call(this, type, listener, options);
    };
  }

  // 8. 特殊处理：直接拦截可能的扩展脚本执行
  const originalEval = window.eval;
  window.eval = function (this: unknown, code: string): unknown {
    try {
      return originalEval.call(this, code);
    } catch (error) {
      if (handleError(error, "eval")) {
        return undefined; // 返回undefined而不是抛出错误
      }
      throw error;
    }
  };

  // 9. 监听DOM变化，拦截动态添加的脚本
  if (window.MutationObserver) {
    const observer = new MutationObserver(function (mutations) {
      mutations.forEach(function (mutation) {
        mutation.addedNodes.forEach(function (node) {
          const el = node as HTMLScriptElement;
          if (el.nodeType === 1 && el.tagName === "SCRIPT") {
            const src = el.src || "";
            if (src.includes("content_scripts") || src.includes("extension")) {
              safeLog("检测到扩展脚本，已标记监控:", src);

              // 为脚本添加错误处理
              el.addEventListener("error", function (event) {
                const errEvt = event as ErrorEvent;
                handleError(errEvt.error || errEvt.message, "script.error");
                event.preventDefault();
              });
            }
          }
        });
      });
    });

    observer.observe(document.documentElement, {
      childList: true,
      subtree: true,
    });
  }

  // 10. 页面卸载时的清理
  window.addEventListener("beforeunload", function () {
    if (suppressedCount > 0) {
      safeLog(`页面卸载，总共抑制了 ${suppressedCount} 个服务错误`);
    }
  });

  // 初始化完成日志
  safeLog('服务错误抑制器已激活，专门处理 "Service undefined not found" 错误');

  // 开发环境下暴露调试接口
  if (
    typeof process !== "undefined" &&
    process.env &&
    process.env.NODE_ENV === "development"
  ) {
    window.serviceErrorSuppressor = {
      getSuppressedCount: () => suppressedCount,
      getSuppressedErrors: () => Array.from(suppressedErrors),
      isServiceError: isServiceError,
      reset: () => {
        suppressedCount = 0;
        suppressedErrors.clear();
        safeLog("服务错误抑制器统计已重置");
      },
    };
  }

  // 定期报告（仅在有错误时）
  setInterval(function () {
    if (suppressedCount > 0) {
      safeLog(
        `服务错误抑制器状态: 已抑制 ${suppressedCount} 个错误，${suppressedErrors.size} 种不同类型`,
      );
    }
  }, 60000); // 每分钟报告一次
})();
