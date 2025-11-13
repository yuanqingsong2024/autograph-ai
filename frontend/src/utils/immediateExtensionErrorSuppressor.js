/**
 * 立即执行的扩展错误抑制器
 * 在页面加载的最早阶段就开始拦截扩展错误
 */

(function () {
  "use strict";

  // 扩展错误模式
  const EXTENSION_ERROR_PATTERNS = [
    /Service "undefined" not found/,
    /Service ".*" not found/,
    /Service.*undefined.*not found/,
    /runtime\.lastError/,
    /message port closed/,
    /Extension context invalidated/,
    /Could not establish connection/,
    /Unchecked runtime\.lastError/,
    /content_scripts\.umd\.min\.js/,
    /content_scripts.*umd.*min\.js/,
    /content\.js/,
    /setServiceName/,
    /setService/,
    /chrome-extension:/,
    /moz-extension:/,
    /safari-extension:/,
    /kN\.setServiceName/,
    /CN\.setService/,
    /PN\.init/,
    /at kN\.setServiceName/,
    /at CN\.setService/,
    /at PN\.init/,
    /horizen\.js/,
    /eth-provider/,
    /Invalid provider preset\/location/,
    /p is not a function/,
    /Extension.*context.*invalidated/,
    /chrome\.runtime\.sendMessage/,
    /browser\.runtime\.sendMessage/,
  ];

  // 检查是否为扩展错误
  function isExtensionError(error) {
    if (!error) return false;

    let errorMessage = "";

    if (typeof error === "string") {
      errorMessage = error;
    } else if (error && error.message) {
      errorMessage = error.message;
    } else if (error && error.toString) {
      try {
        errorMessage = error.toString();
      } catch (e) {
        errorMessage = String(error);
      }
    } else {
      errorMessage = String(error);
    }

    return EXTENSION_ERROR_PATTERNS.some((pattern) => {
      try {
        return pattern.test(errorMessage);
      } catch (e) {
        return false;
      }
    });
  }

  // 安全日志记录
  function safeLog(message) {
    try {
      if (window.console && window.console.debug) {
        console.debug("[ExtensionSuppressor]", message);
      }
    } catch (e) {
      // 忽略日志错误
    }
  }

  let suppressedCount = 0;

  // 立即重写console方法
  if (window.console) {
    const originalError = console.error;
    const originalWarn = console.warn;
    const originalLog = console.log;

    console.error = function (...args) {
      const message = args
        .map((arg) => {
          if (arg === null) return "null";
          if (arg === undefined) return "undefined";
          try {
            return typeof arg === "object" ? JSON.stringify(arg) : String(arg);
          } catch (e) {
            return String(arg);
          }
        })
        .join(" ");

      if (isExtensionError(message)) {
        suppressedCount++;
        safeLog(
          `扩展错误已抑制 (#${suppressedCount}): ${message.substring(0, 100)}`,
        );
        return;
      }

      originalError.apply(console, args);
    };

    console.warn = function (...args) {
      const message = args
        .map((arg) => {
          if (arg === null) return "null";
          if (arg === undefined) return "undefined";
          try {
            return typeof arg === "object" ? JSON.stringify(arg) : String(arg);
          } catch (e) {
            return String(arg);
          }
        })
        .join(" ");

      if (isExtensionError(message)) {
        suppressedCount++;
        safeLog(
          `扩展警告已抑制 (#${suppressedCount}): ${message.substring(0, 100)}`,
        );
        return;
      }

      originalWarn.apply(console, args);
    };
  }

  // 立即设置全局错误处理
  window.addEventListener(
    "error",
    function (event) {
      const error = event.error || event.message || event.filename;
      if (isExtensionError(error)) {
        suppressedCount++;
        safeLog(`全局扩展错误已抑制 (#${suppressedCount})`);
        event.preventDefault();
        event.stopPropagation();
        return false;
      }
    },
    true,
  );

  // 立即设置Promise错误处理
  window.addEventListener("unhandledrejection", function (event) {
    const reason = event.reason;
    if (isExtensionError(reason)) {
      suppressedCount++;
      safeLog(`Promise扩展错误已抑制 (#${suppressedCount})`);
      event.preventDefault();
      return false;
    }
  });

  // 重写Promise.prototype.catch（更激进的方法）
  if (window.Promise && Promise.prototype.catch) {
    const originalCatch = Promise.prototype.catch;
    Promise.prototype.catch = function (onRejected) {
      return originalCatch.call(this, function (reason) {
        if (isExtensionError(reason)) {
          suppressedCount++;
          safeLog(`Promise catch扩展错误已抑制 (#${suppressedCount})`);
          return Promise.resolve(); // 返回resolved promise
        }

        if (onRejected) {
          return onRejected(reason);
        }
        throw reason;
      });
    };
  }

  // 监听DOM加载完成
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () {
      safeLog(`扩展错误抑制器已激活，已抑制 ${suppressedCount} 个错误`);
    });
  } else {
    safeLog(`扩展错误抑制器已激活，已抑制 ${suppressedCount} 个错误`);
  }

  // 暴露统计信息到全局（仅开发环境）
  if (
    typeof process !== "undefined" &&
    process.env &&
    process.env.NODE_ENV === "development"
  ) {
    window.extensionErrorSuppressor = {
      getSuppressedCount: () => suppressedCount,
      isExtensionError: isExtensionError,
    };
  }

  safeLog("立即扩展错误抑制器已初始化");
})();
