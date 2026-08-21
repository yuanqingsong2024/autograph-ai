/**
 * 浏览器相关辅助函数
 */

import { ElMessage, ElMessageBox } from "element-plus";

/**
 * 检查是否为移动设备
 * @returns {boolean} 是否为移动设备
 */
export function isMobile() {
  return /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(
    navigator.userAgent,
  );
}

/**
 * 获取浏览器信息
 * @returns {Object} 浏览器信息
 */
export function getBrowserInfo() {
  const ua = navigator.userAgent;
  const browsers = {
    chrome: /Chrome/.test(ua) && /Google Inc/.test(navigator.vendor),
    firefox: /Firefox/.test(ua),
    safari: /Safari/.test(ua) && /Apple Computer/.test(navigator.vendor),
    edge: /Edg/.test(ua),
    ie: /Trident/.test(ua),
  };

  const browser =
    Object.keys(browsers).find((key) => browsers[key as keyof typeof browsers]) || "unknown";

  return {
    name: browser,
    version:
      ua.match(new RegExp(browser + "\\/(\\d+\.\\d+)", "i"))?.[1] || "unknown",
    userAgent: ua,
  };
}

/**
 * 复制文本到剪贴板
 * @param {string} text - 要复制的文本
 * @returns {Promise<boolean>} 是否成功
 */
export async function copyToClipboard(text: string): Promise<boolean> {
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
    } else {
      // 降级方案
      const textArea = document.createElement("textarea");
      textArea.value = text;
      textArea.style.position = "fixed";
      textArea.style.left = "-999999px";
      textArea.style.top = "-999999px";
      document.body.appendChild(textArea);
      textArea.focus();
      textArea.select();
      document.execCommand("copy");
      textArea.remove();
    }

    ElMessage.success("复制成功");
    return true;
  } catch (error) {
    console.error("复制失败:", error);
    ElMessage.error("复制失败");
    return false;
  }
}

/**
 * 确认对话框
 * @param {string} message - 确认消息
 * @param {string} title - 标题
 * @param {string} type - 类型
 * @returns {Promise<boolean>} 用户选择
 */
export function confirmDialog(message: string, title = "确认", type: "success" | "warning" | "error" | "info" = "warning"): Promise<boolean> {
  return ElMessageBox.confirm(message, title, {
    confirmButtonText: "确定",
    cancelButtonText: "取消",
    type,
  })
    .then(() => true)
    .catch(() => false);
}

/**
 * 获取查询参数
 * @param {string} name - 参数名
 * @returns {string|null} 参数值
 */
export function getQueryParam(name: string): string | null {
  const urlParams = new URLSearchParams(window.location.search);
  return urlParams.get(name);
}

/**
 * 设置查询参数
 * @param {Object} params - 参数对象
 */
export function setQueryParams(params: Record<string, string | number | null | undefined>) {
  const url = new URL(window.location.href);
  Object.keys(params).forEach((key) => {
    if (params[key] !== null && params[key] !== undefined) {
      url.searchParams.set(key, String(params[key]));
    } else {
      url.searchParams.delete(key);
    }
  });
  window.history.replaceState({}, "", url);
}

/**
 * 滚动到顶部
 * @param {number} duration - 动画持续时间
 */
export function scrollToTop(duration = 300) {
  const start = window.pageYOffset;
  const startTime = performance.now();

  function scroll() {
    const now = performance.now();
    const time = Math.min(1, (now - startTime) / duration);
    const timeFunction = 1 - Math.pow(1 - time, 3); // easeOutCubic

    window.scroll(0, Math.ceil((1 - timeFunction) * start));

    if (time < 1) {
      requestAnimationFrame(scroll);
    }
  }

  requestAnimationFrame(scroll);
}

export default {
  isMobile,
  getBrowserInfo,
  copyToClipboard,
  confirmDialog,
  getQueryParam,
  setQueryParams,
  scrollToTop,
};
