/**
 * Chrome扩展错误处理工具
 * 专门处理 "Unchecked runtime.lastError: The message port closed before a response was received" 错误
 */

// 创建安全的Chrome扩展通信包装器
export const safeChromeRuntime = {
  // 安全的sendMessage方法
  sendMessage: function (extensionId, message, options, callback) {
    if (typeof chrome === "undefined" || !chrome.runtime) {
      console.warn("Chrome runtime不可用");
      if (callback) callback(null);
      return;
    }

    try {
      // 如果没有提供callback，创建一个空的callback来处理lastError
      const safeCallback =
        callback ||
        function (response) {
          if (chrome.runtime.lastError) {
            // 静默处理错误，不在控制台显示
            console.debug(
              "Chrome扩展通信错误已处理:",
              chrome.runtime.lastError.message,
            );
          }
        };

      chrome.runtime.sendMessage(extensionId, message, options, safeCallback);
    } catch (error) {
      console.warn("Chrome扩展sendMessage调用失败:", error.message);
      if (callback) callback(null);
    }
  },

  // 安全的connect方法
  connect: function (extensionId, connectInfo) {
    if (typeof chrome === "undefined" || !chrome.runtime) {
      console.warn("Chrome runtime不可用");
      return null;
    }

    try {
      const port = chrome.runtime.connect(extensionId, connectInfo);

      // 为端口添加错误处理
      if (port) {
        port.onDisconnect.addListener(function () {
          if (chrome.runtime.lastError) {
            console.debug(
              "Chrome扩展端口断开连接:",
              chrome.runtime.lastError.message,
            );
          }
        });
      }

      return port;
    } catch (error) {
      console.warn("Chrome扩展connect调用失败:", error.message);
      return null;
    }
  },
};

// 全局Chrome扩展错误抑制器
export function suppressChromeExtensionErrors() {
  // 重写console.error来过滤Chrome扩展错误
  const originalConsoleError = console.error;
  console.error = function (...args) {
    // 安全地将参数转换为字符串，避免对象转换错误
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

    // 过滤掉Chrome扩展相关的错误消息
    if (
      message.includes("runtime.lastError") ||
      message.includes("message port closed") ||
      message.includes("Extension context invalidated") ||
      message.includes("Could not establish connection") ||
      message.includes("Unchecked runtime.lastError")
    ) {
      // 使用debug级别记录，不显示为错误
      console.debug("Chrome扩展错误已抑制:", ...args);
      return;
    }

    // 其他错误正常显示
    originalConsoleError.apply(console, args);
  };

  // 重写console.warn来过滤Chrome扩展警告
  const originalConsoleWarn = console.warn;
  console.warn = function (...args) {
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

    // 过滤掉Chrome扩展相关的警告消息
    if (
      message.includes("runtime.lastError") ||
      message.includes("message port closed") ||
      message.includes("Extension context invalidated") ||
      message.includes("Could not establish connection") ||
      message.includes("Unchecked runtime.lastError")
    ) {
      console.debug("Chrome扩展警告已抑制:", ...args);
      return;
    }

    originalConsoleWarn.apply(console, args);
  };

  // 监听并处理未捕获的Chrome扩展错误
  window.addEventListener(
    "error",
    function (event) {
      if (
        event.message &&
        (event.message.includes("runtime.lastError") ||
          event.message.includes("message port closed") ||
          event.message.includes("Extension context invalidated") ||
          event.message.includes("Unchecked runtime.lastError"))
      ) {
        console.debug("Chrome扩展全局错误已抑制:", event.message);
        event.preventDefault();
        event.stopPropagation();
        return false;
      }
    },
    true,
  );

  // 监听并处理未捕获的Promise拒绝
  window.addEventListener("unhandledrejection", function (event) {
    if (
      event.reason &&
      event.reason.message &&
      (event.reason.message.includes("runtime.lastError") ||
        event.reason.message.includes("message port closed") ||
        event.reason.message.includes("Extension context invalidated") ||
        event.reason.message.includes("Unchecked runtime.lastError"))
    ) {
      console.debug("Chrome扩展Promise拒绝已抑制:", event.reason.message);
      event.preventDefault();
      return false;
    }
  });

  // 定期清理Chrome runtime错误
  if (typeof chrome !== "undefined" && chrome.runtime) {
    setInterval(() => {
      try {
        if (chrome.runtime.lastError) {
          // 静默清理lastError
          chrome.runtime.lastError = null;
        }
      } catch (e) {
        // 忽略清理过程中的错误
      }
    }, 1000);
  }

  console.log("Chrome扩展错误抑制器已激活");
}

// 自动初始化
suppressChromeExtensionErrors();

export default {
  safeChromeRuntime,
  suppressChromeExtensionErrors,
};
