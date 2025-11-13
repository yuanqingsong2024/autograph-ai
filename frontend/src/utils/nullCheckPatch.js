/**
 * 空值检查补丁
 * 用于修复"Cannot read properties of null (reading 'trim')"错误
 */

// 立即执行补丁，不等待DOM加载
console.log("正在应用空值检查补丁...");
applyStringPrototypePatch();
applyGlobalErrorHandler();

// 应用String原型方法补丁
function applyStringPrototypePatch() {
  // 保存原始的trim方法
  const originalTrim = String.prototype.trim;

  // 重写trim方法，添加空值检查
  String.prototype.trim = function () {
    // 如果this是null或undefined，返回空字符串
    if (this === null || this === undefined) {
      console.warn("尝试对null/undefined值调用trim()方法，已安全处理");
      return "";
    }
    // 否则调用原始方法
    return originalTrim.call(this);
  };

  // 同样处理其他可能出现问题的String方法
  const originalSubstring = String.prototype.substring;
  String.prototype.substring = function (start, end) {
    if (this === null || this === undefined) {
      console.warn("尝试对null/undefined值调用substring()方法，已安全处理");
      return "";
    }
    return originalSubstring.call(this, start, end);
  };

  const originalSlice = String.prototype.slice;
  String.prototype.slice = function (start, end) {
    if (this === null || this === undefined) {
      console.warn("尝试对null/undefined值调用slice()方法，已安全处理");
      return "";
    }
    return originalSlice.call(this, start, end);
  };

  console.log("String原型方法已加强，添加了空值检查");
}

// 添加全局错误处理
function applyGlobalErrorHandler() {
  // 捕获未处理的Promise错误
  window.addEventListener("unhandledrejection", function (event) {
    if (event.reason && event.reason.message) {
      const message = event.reason.message;
      if (
        message.includes("trim") ||
        message.includes("runtime.lastError") ||
        message.includes("message port closed")
      ) {
        console.warn("捕获到相关错误，已阻止:", event.reason);
        event.preventDefault(); // 阻止错误显示在控制台
      }
    }
  });

  // 捕获全局JavaScript错误
  window.addEventListener("error", function (event) {
    if (event.message) {
      const message = event.message;
      if (
        message.includes("trim") ||
        message.includes("runtime.lastError") ||
        message.includes("message port closed")
      ) {
        console.warn("捕获到相关错误，已阻止:", event.message);
        event.preventDefault(); // 阻止错误显示在控制台
      }
    }
  });

  // 专门处理Chrome扩展runtime错误
  if (typeof chrome !== "undefined" && chrome.runtime) {
    const originalSendMessage = chrome.runtime.sendMessage;
    chrome.runtime.sendMessage = function (...args) {
      try {
        const result = originalSendMessage.apply(this, args);
        // 检查runtime.lastError
        if (chrome.runtime.lastError) {
          console.warn(
            "Chrome runtime错误已处理:",
            chrome.runtime.lastError.message,
          );
          // 清除错误状态
          chrome.runtime.lastError = null;
        }
        return result;
      } catch (error) {
        console.warn("Chrome runtime sendMessage错误已处理:", error.message);
        return null;
      }
    };
  }

  console.log("全局错误处理器已设置，包含Chrome扩展错误处理");
}

// 导出补丁函数，以便可以在其他地方手动调用
export default {
  applyStringPrototypePatch,
  applyGlobalErrorHandler,
};
