/**
 * 扩展错误处理器
 * 专门处理浏览器扩展引起的各种错误
 */

type ConsoleLevel = "info" | "warn" | "error" | "debug" | "log";

// 扩展错误模式列表
const EXTENSION_ERROR_PATTERNS = [
  /Service "undefined" not found/,
  /Service.*undefined.*not found/,
  /runtime\.lastError/,
  /message port closed/,
  /Extension context invalidated/,
  /Could not establish connection/,
  /Unchecked runtime\.lastError/,
  /content_scripts\.umd\.min\.js/,
  /setServiceName/,
  /setService/,
  /chrome-extension:/,
  /moz-extension:/,
  /safari-extension:/,
  /Extension.*not.*found/,
  /Service.*not.*found/,
  /kN\.setServiceName/,
  /CN\.setService/,
  /PN\.init/,
  /at kN\.setServiceName/,
  /at CN\.setService/,
  /at PN\.init/,
  /content_scripts.*umd.*min\.js/,
];

// 检查是否为扩展错误
function isExtensionError(error: unknown): boolean {
  if (!error) return false;

  const errorMessage =
    typeof error === "string"
      ? error
      : (error as { message?: string })?.message || String(error);

  return EXTENSION_ERROR_PATTERNS.some((pattern) => pattern.test(errorMessage));
}

// 安全的错误日志记录
function safeLog(level: ConsoleLevel, message: string, ...args: unknown[]) {
  try {
    const safeArgs = args.map((arg) => {
      if (arg === null) return "null";
      if (arg === undefined) return "undefined";
      if (typeof arg === "object") {
        try {
          return JSON.stringify(arg, null, 2);
        } catch (e) {
          return "[Object: " + Object.prototype.toString.call(arg) + "]";
        }
      }
      return String(arg);
    });

    const fn = (console as unknown as Record<ConsoleLevel, (...a: unknown[]) => void>)[level];
    fn(`[ExtensionErrorHandler] ${message}`, ...safeArgs);
  } catch (e) {
    // 如果连日志记录都失败了，就静默处理
  }
}

// 扩展错误处理器类
class ExtensionErrorHandler {
  isActive: boolean;
  errorCount: number;
  suppressedErrors: Set<string>;

  constructor() {
    this.isActive = false;
    this.errorCount = 0;
    this.suppressedErrors = new Set();
    this.init();
  }

  init() {
    if (this.isActive) return;

    // 立即设置错误拦截，在其他代码执行之前
    this.setupImmediateErrorInterception();
    this.setupGlobalErrorHandlers();
    this.setupConsoleOverrides();
    this.setupExtensionDetection();
    this.isActive = true;

    safeLog("info", "扩展错误处理器已激活");
  }

  // 立即设置错误拦截
  setupImmediateErrorInterception() {
    // 拦截所有可能的错误源
    const originalAddEventListener = EventTarget.prototype.addEventListener;
    EventTarget.prototype.addEventListener = function (
      this: EventTarget,
      type: string,
      listener: EventListenerOrEventListenerObject | null,
      options?: boolean | AddEventListenerOptions,
    ) {
      if (type === "error" && listener) {
        const original = listener as EventListener;
        const wrappedListener: EventListener = function (this: EventTarget, event: Event) {
          const errEvent = event as ErrorEvent;
          if (
            extensionErrorHandler.handleError(
              errEvent.error || errEvent.message,
            )
          ) {
            event.preventDefault();
            event.stopPropagation();
            return false;
          }
          return original.call(this, event);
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

    // 拦截setTimeout和setInterval中的错误
    const originalSetTimeout = window.setTimeout;
    const originalSetInterval = window.setInterval;

    window.setTimeout = function (
      this: unknown,
      callback: (...args: unknown[]) => unknown,
      delay?: number,
      ...args: unknown[]
    ) {
      const wrappedCallback = function (...cbArgs: unknown[]) {
        try {
          return callback.apply(null, cbArgs);
        } catch (error) {
          if (!extensionErrorHandler.handleError(error)) {
            throw error;
          }
        }
      };
      return originalSetTimeout.call(
        window,
        wrappedCallback,
        delay,
        ...args,
      );
    } as typeof window.setTimeout;

    window.setInterval = function (
      this: unknown,
      callback: (...args: unknown[]) => unknown,
      delay?: number,
      ...args: unknown[]
    ) {
      const wrappedCallback = function (...cbArgs: unknown[]) {
        try {
          return callback.apply(null, cbArgs);
        } catch (error) {
          if (!extensionErrorHandler.handleError(error)) {
            throw error;
          }
        }
      };
      return originalSetInterval.call(
        window,
        wrappedCallback,
        delay,
        ...args,
      );
    } as typeof window.setInterval;
  }

  // 设置全局错误处理器
  setupGlobalErrorHandlers() {
    // 处理全局JavaScript错误
    window.addEventListener(
      "error",
      (event) => {
        if (this.handleError(event.error || event.message || event.filename)) {
          event.preventDefault();
          event.stopPropagation();
          return false;
        }
      },
      true,
    );

    // 处理未捕获的Promise拒绝
    window.addEventListener("unhandledrejection", (event) => {
      const reason = event.reason;
      let errorToCheck = reason;

      // 尝试从不同的属性中提取错误信息
      if (reason && typeof reason === "object") {
        errorToCheck = reason.message || reason.error || reason.toString();
      }

      if (this.handleError(errorToCheck)) {
        event.preventDefault();
        return false;
      }
    });

    // 重写Promise.prototype.catch来拦截扩展错误
    const originalCatch = Promise.prototype.catch;
    Promise.prototype.catch = function (
      this: Promise<unknown>,
      onRejected?:
        | ((reason: unknown) => unknown | PromiseLike<unknown>)
        | null,
    ) {
      return originalCatch.call(this, (reason) => {
        if (extensionErrorHandler.handleError(reason)) {
          // 扩展错误已被处理，返回一个resolved promise
          return Promise.resolve();
        }
        // 不是扩展错误，正常处理
        if (onRejected) {
          return onRejected(reason);
        }
        throw reason;
      });
    };

    // 处理Vue错误（如果存在Vue实例）
    const w = window as Window & {
      Vue?: { config?: Record<string, unknown> };
      app?: { config?: Record<string, unknown> };
    };
    const globalApp = w.app;
    if (w.Vue || (globalApp && globalApp.config)) {
      const vueApp = w.Vue || globalApp!;
      if (vueApp.config) {
        const config = vueApp.config as {
          errorHandler?: (err: unknown, vm: unknown, info: unknown) => void;
        };
        const originalErrorHandler = config.errorHandler;
        config.errorHandler = (err: unknown, vm: unknown, info: unknown) => {
          if (!this.handleError(err)) {
            // 如果不是扩展错误，调用原始处理器
            if (originalErrorHandler) {
              originalErrorHandler(err, vm, info);
            } else {
              safeLog("error", "Vue Error:", err, "Info:", info);
            }
          }
        };
      }
    }
  }

  // 设置控制台重写
  setupConsoleOverrides() {
    const originalError = console.error;
    const originalWarn = console.warn;

    console.error = (...args) => {
      if (!this.handleConsoleMessage("error", args)) {
        originalError.apply(console, args);
      }
    };

    console.warn = (...args) => {
      if (!this.handleConsoleMessage("warn", args)) {
        originalWarn.apply(console, args);
      }
    };
  }

  // 设置扩展检测
  setupExtensionDetection() {
    // 检测常见的扩展对象
    const extensionObjects = [
      "chrome.runtime",
      "browser.runtime",
      "safari.extension",
      "window.chrome",
      "window.browser",
    ];

    extensionObjects.forEach((objPath) => {
      try {
        const obj = this.getNestedObject(window, objPath);
        if (obj) {
          safeLog("debug", `检测到扩展对象: ${objPath}`);
        }
      } catch (e) {
        // 忽略检测错误
      }
    });
  }

  // 获取嵌套对象
  getNestedObject(obj: unknown, path: string): unknown {
    return path.split(".").reduce<unknown>((current, key) => {
      const c = current as Record<string, unknown> | null;
      return c && c[key] !== undefined ? c[key] : null;
    }, obj);
  }

  // 处理错误
  handleError(error: unknown): boolean {
    if (!error) return false;

    const errorKey = this.getErrorKey(error);

    if (isExtensionError(error)) {
      // 避免重复记录相同的错误
      if (!this.suppressedErrors.has(errorKey)) {
        this.suppressedErrors.add(errorKey);
        this.errorCount++;

        safeLog("debug", `扩展错误已抑制 (#${this.errorCount}):`, error);

        // 限制错误记录数量，避免内存泄漏
        if (this.suppressedErrors.size > 100) {
          this.suppressedErrors.clear();
        }
      }

      return true; // 表示错误已被处理
    }

    return false; // 表示错误未被处理
  }

  // 处理控制台消息
  handleConsoleMessage(level: ConsoleLevel, args: unknown[]): boolean {
    const message = args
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

    if (isExtensionError(message)) {
      const errorKey = this.getErrorKey(message);

      if (!this.suppressedErrors.has(errorKey)) {
        this.suppressedErrors.add(errorKey);
        this.errorCount++;

        safeLog(
          "debug",
          `扩展${level}消息已抑制 (#${this.errorCount}):`,
          message,
        );
      }

      return true; // 表示消息已被处理
    }

    return false; // 表示消息未被处理
  }

  // 生成错误键用于去重
  getErrorKey(error: unknown): string {
    const message =
      typeof error === "string"
        ? error
        : (error as { message?: string })?.message || String(error);

    // 生成简短的错误键
    return message.substring(0, 100);
  }

  // 获取统计信息
  getStats() {
    return {
      isActive: this.isActive,
      errorCount: this.errorCount,
      suppressedErrorTypes: this.suppressedErrors.size,
    };
  }

  // 重置统计
  reset() {
    this.errorCount = 0;
    this.suppressedErrors.clear();
    safeLog("info", "扩展错误处理器统计已重置");
  }
}

// 创建全局实例
const extensionErrorHandler = new ExtensionErrorHandler();

// 导出处理器和工具函数
export default extensionErrorHandler;
export { ExtensionErrorHandler, isExtensionError };

// 在开发环境下提供调试信息
if (process.env.NODE_ENV === "development") {
  (window as Window & { extensionErrorHandler?: ExtensionErrorHandler }).extensionErrorHandler =
    extensionErrorHandler;

  // 每30秒报告一次统计信息（如果有错误的话）
  setInterval(() => {
    const stats = extensionErrorHandler.getStats();
    if (stats.errorCount > 0) {
      safeLog("info", "扩展错误统计:", stats);
    }
  }, 30000);
}
