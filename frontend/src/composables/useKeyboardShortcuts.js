/**
 * 全局快捷键系统 Composable
 * 提供统一的快捷键注册、管理和执行功能
 */

import { onMounted, onUnmounted } from "vue";

// 快捷键注册表
const shortcutRegistry = new Map();

// 快捷键组(用于批量启用/禁用)
const shortcutGroups = new Map();

/**
 * 标准化快捷键字符串
 * @param {string} key - 快捷键字符串,如 'Ctrl+S', 'Alt+Shift+D'
 * @returns {string} 标准化后的快捷键字符串
 */
function normalizeShortcut(key) {
  const parts = key
    .toLowerCase()
    .split("+")
    .map((p) => p.trim());
  const modifiers = [];
  let mainKey = "";

  // 提取修饰键和主键
  parts.forEach((part) => {
    if (["ctrl", "control", "meta", "cmd", "command"].includes(part)) {
      modifiers.push("ctrl");
    } else if (["alt", "option"].includes(part)) {
      modifiers.push("alt");
    } else if (["shift"].includes(part)) {
      modifiers.push("shift");
    } else {
      mainKey = part;
    }
  });

  // 排序修饰键以确保一致性
  modifiers.sort();

  return [...modifiers, mainKey].join("+");
}

/**
 * 检查事件是否匹配快捷键
 * @param {KeyboardEvent} event - 键盘事件
 * @param {string} shortcut - 快捷键字符串
 * @returns {boolean} 是否匹配
 */
function matchesShortcut(event, shortcut) {
  const normalized = normalizeShortcut(shortcut);
  const parts = normalized.split("+");

  const hasCtrl = parts.includes("ctrl");
  const hasAlt = parts.includes("alt");
  const hasShift = parts.includes("shift");
  const mainKey = parts[parts.length - 1];

  return (
    (hasCtrl
      ? event.ctrlKey || event.metaKey
      : !event.ctrlKey && !event.metaKey) &&
    (hasAlt ? event.altKey : !event.altKey) &&
    (hasShift ? event.shiftKey : !event.shiftKey) &&
    event.key.toLowerCase() === mainKey
  );
}

/**
 * 全局快捷键Composable
 * @param {Object} options - 配置选项
 * @returns {Object} 快捷键管理方法
 */
export function useKeyboardShortcuts(options = {}) {
  const { group = "default", enabled = true, preventDefault = true } = options;

  const localShortcuts = new Map();

  /**
   * 注册快捷键
   * @param {string} shortcut - 快捷键字符串
   * @param {Function} handler - 处理函数
   * @param {Object} options - 选项
   */
  const register = (shortcut, handler, opts = {}) => {
    const normalized = normalizeShortcut(shortcut);
    const config = {
      handler,
      description: opts.description || "",
      group,
      enabled: opts.enabled !== false,
      preventDefault: opts.preventDefault !== false,
      ...opts,
    };

    localShortcuts.set(normalized, config);
    shortcutRegistry.set(normalized, config);

    // 添加到组
    if (!shortcutGroups.has(group)) {
      shortcutGroups.set(group, new Set());
    }
    shortcutGroups.get(group).add(normalized);
  };

  /**
   * 批量注册快捷键
   * @param {Object} shortcuts - 快捷键映射对象
   */
  const registerMultiple = (shortcuts) => {
    Object.entries(shortcuts).forEach(([shortcut, config]) => {
      if (typeof config === "function") {
        register(shortcut, config);
      } else {
        register(shortcut, config.handler, config);
      }
    });
  };

  /**
   * 注销快捷键
   * @param {string} shortcut - 快捷键字符串
   */
  const unregister = (shortcut) => {
    const normalized = normalizeShortcut(shortcut);
    localShortcuts.delete(normalized);
    shortcutRegistry.delete(normalized);

    // 从组中移除
    if (shortcutGroups.has(group)) {
      shortcutGroups.get(group).delete(normalized);
    }
  };

  /**
   * 启用/禁用快捷键组
   * @param {string} groupName - 组名
   * @param {boolean} enabled - 是否启用
   */
  const setGroupEnabled = (groupName, enabled) => {
    if (shortcutGroups.has(groupName)) {
      shortcutGroups.get(groupName).forEach((shortcut) => {
        const config = shortcutRegistry.get(shortcut);
        if (config) {
          config.enabled = enabled;
        }
      });
    }
  };

  /**
   * 获取所有已注册的快捷键
   * @returns {Array} 快捷键列表
   */
  const getAll = () => {
    return Array.from(shortcutRegistry.entries()).map(([shortcut, config]) => ({
      shortcut,
      ...config,
    }));
  };

  /**
   * 获取指定组的快捷键
   * @param {string} groupName - 组名
   * @returns {Array} 快捷键列表
   */
  const getByGroup = (groupName) => {
    return getAll().filter((item) => item.group === groupName);
  };

  /**
   * 键盘事件处理器
   * @param {KeyboardEvent} event - 键盘事件
   */
  const handleKeyDown = (event) => {
    // 忽略输入框中的快捷键
    const target = event.target;
    if (
      target.tagName === "INPUT" ||
      target.tagName === "TEXTAREA" ||
      target.isContentEditable
    ) {
      return;
    }

    // 检查所有注册的快捷键
    for (const [shortcut, config] of shortcutRegistry.entries()) {
      if (config.enabled && matchesShortcut(event, shortcut)) {
        if (config.preventDefault) {
          event.preventDefault();
        }
        config.handler(event);
        break;
      }
    }
  };

  // 挂载时注册全局事件监听
  onMounted(() => {
    if (enabled) {
      document.addEventListener("keydown", handleKeyDown);
    }
  });

  // 卸载时清理
  onUnmounted(() => {
    document.removeEventListener("keydown", handleKeyDown);

    // 清理本地注册的快捷键
    localShortcuts.forEach((_, shortcut) => {
      unregister(shortcut);
    });
  });

  return {
    register,
    registerMultiple,
    unregister,
    setGroupEnabled,
    getAll,
    getByGroup,
  };
}

// 导出工具函数
export { normalizeShortcut, matchesShortcut };
