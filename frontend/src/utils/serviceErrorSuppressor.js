/**
 * 专门的服务错误抑制器
 * 针对 "Service undefined not found" 错误的强化版本
 */

(function () {
  "use strict";

  // 专门针对服务错误的模式
  const SERVICE_ERROR_PATTERNS = [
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
  const suppressedErrors = new Set();

  // 检查是否为服务错误
  function isServiceError(error) {
    if (!error) return false;

    let errorMessage = "";
    let stackTrace = "";

    if (typeof error === "string") {
      errorMessage = error;
    } else if (error && typeof error === "object") {
      errorMessage = error.message || error.toString();
      stackTrace = error.stack || "";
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
  function safeLog(message, ...args) {
    try {
      if (window.console && window.console.debug) {
        console.debug("[ServiceErrorSuppressor]", message, ...args);
      }
    } catch (e) {
      // 忽略日志错误
    }
  }

  // 生成错误键用于去重
  function getErrorKey(error) {
    const message =
      typeof error === "string"
        ? error
        : (error && error.message) || String(error);
    return message.substring(0, 50); // 取前50个字符作为键
  }

  // 处理错误的通用函数
  function handleError(error, source = "unknown") {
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

    console.error = function (...args) {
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

    console.warn = function (...args) {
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
      const error = event.error || event.message;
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
      if (handleError(event.reason, "unhandledrejection")) {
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
    Promise.prototype.catch = function (onRejected) {
      return originalCatch.call(this, function (reason) {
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
    window.Promise = function (executor) {
      return new OriginalPromise(function (resolve, reject) {
        try {
          executor(resolve, function (reason) {
            if (handleError(reason, "promise.constructor")) {
              resolve(); // 转换为resolved
            } else {
              reject(reason);
            }
          });
        } catch (error) {
          if (handleError(error, "promise.executor")) {
            resolve(); // 转换为resolved
          } else {
            reject(error);
          }
        }
      });
    };

    // 复制静态方法
    Object.setPrototypeOf(window.Promise, OriginalPromise);
    Object.getOwnPropertyNames(OriginalPromise).forEach((name) => {
      if (name !== "length" && name !== "name" && name !== "prototype") {
        window.Promise[name] = OriginalPromise[name];
      }
    });
    window.Promise.prototype = OriginalPromise.prototype;
  }

  // 6. 拦截setTimeout和setInterval中的错误
  if (window.setTimeout) {
    const originalSetTimeout = window.setTimeout;
    window.setTimeout = function (callback, delay, ...args) {
      const wrappedCallback = function () {
        try {
          return callback.apply(this, arguments);
        } catch (error) {
          if (handleError(error, "setTimeout")) {
            return; // 抑制错误
          }
          throw error;
        }
      };
      return originalSetTimeout.call(this, wrappedCallback, delay, ...args);
    };
  }

  if (window.setInterval) {
    const originalSetInterval = window.setInterval;
    window.setInterval = function (callback, delay, ...args) {
      const wrappedCallback = function () {
        try {
          return callback.apply(this, arguments);
        } catch (error) {
          if (handleError(error, "setInterval")) {
            return; // 抑制错误
          }
          throw error;
        }
      };
      return originalSetInterval.call(this, wrappedCallback, delay, ...args);
    };
  }

  // 7. 拦截事件监听器中的错误
  if (window.EventTarget && EventTarget.prototype.addEventListener) {
    const originalAddEventListener = EventTarget.prototype.addEventListener;
    EventTarget.prototype.addEventListener = function (
      type,
      listener,
      options,
    ) {
      if (typeof listener === "function") {
        const wrappedListener = function (event) {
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
  window.eval = function (code) {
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
          if (node.nodeType === 1 && node.tagName === "SCRIPT") {
            const src = node.src || "";
            if (src.includes("content_scripts") || src.includes("extension")) {
              safeLog("检测到扩展脚本，已标记监控:", src);

              // 为脚本添加错误处理
              node.addEventListener("error", function (event) {
                handleError(event.error || event.message, "script.error");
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
