/**
 * Workflow Storage - 工作流配置持久化
 * 使用 LocalStorage 保存和加载工作流配置
 */

const STORAGE_KEY = "autograph_workflow_config";
const STORAGE_VERSION = "1.0.0";

/**
 * 默认配置
 */
const DEFAULT_CONFIG = {
  version: STORAGE_VERSION,
  quickActions: {
    actions: [],
    position: "fixed",
  },
  shortcuts: {},
  preferences: {
    enableAnimations: true,
    confirmBatchOperations: true,
    historySize: 50,
  },
};

/**
 * 保存配置到 LocalStorage
 * @param {Object} config - 配置对象
 * @returns {boolean} 是否保存成功
 */
export function saveConfig(config) {
  try {
    const configToSave = {
      ...DEFAULT_CONFIG,
      ...config,
      version: STORAGE_VERSION,
      lastUpdated: Date.now(),
    };

    localStorage.setItem(STORAGE_KEY, JSON.stringify(configToSave));
    return true;
  } catch (error) {
    console.error("保存工作流配置失败:", error);
    return false;
  }
}

/**
 * 从 LocalStorage 加载配置
 * @returns {Object} 配置对象
 */
export function loadConfig() {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);

    if (!stored) {
      return DEFAULT_CONFIG;
    }

    const config = JSON.parse(stored);

    // 检查版本兼容性
    if (config.version !== STORAGE_VERSION) {
      console.warn("配置版本不匹配,使用默认配置");
      return DEFAULT_CONFIG;
    }

    // 合并默认配置,确保所有字段都存在
    return {
      ...DEFAULT_CONFIG,
      ...config,
    };
  } catch (error) {
    console.error("加载工作流配置失败:", error);
    return DEFAULT_CONFIG;
  }
}

/**
 * 清除配置
 * @returns {boolean} 是否清除成功
 */
export function clearConfig() {
  try {
    localStorage.removeItem(STORAGE_KEY);
    return true;
  } catch (error) {
    console.error("清除工作流配置失败:", error);
    return false;
  }
}

/**
 * 保存快速操作配置
 * @param {Array} actions - 快速操作列表
 * @param {string} position - 面板位置
 * @returns {boolean} 是否保存成功
 */
export function saveQuickActions(actions, position) {
  const config = loadConfig();
  config.quickActions = {
    actions: actions.map((action) => ({
      id: action.id,
      label: action.label,
      icon: action.icon,
      tooltip: action.tooltip,
    })),
    position,
  };
  return saveConfig(config);
}

/**
 * 加载快速操作配置
 * @returns {Object} 快速操作配置
 */
export function loadQuickActions() {
  const config = loadConfig();
  return config.quickActions;
}

/**
 * 保存快捷键配置
 * @param {Object} shortcuts - 快捷键映射
 * @returns {boolean} 是否保存成功
 */
export function saveShortcuts(shortcuts) {
  const config = loadConfig();
  config.shortcuts = shortcuts;
  return saveConfig(config);
}

/**
 * 加载快捷键配置
 * @returns {Object} 快捷键映射
 */
export function loadShortcuts() {
  const config = loadConfig();
  return config.shortcuts;
}

/**
 * 保存偏好设置
 * @param {Object} preferences - 偏好设置
 * @returns {boolean} 是否保存成功
 */
export function savePreferences(preferences) {
  const config = loadConfig();
  config.preferences = {
    ...config.preferences,
    ...preferences,
  };
  return saveConfig(config);
}

/**
 * 加载偏好设置
 * @returns {Object} 偏好设置
 */
export function loadPreferences() {
  const config = loadConfig();
  return config.preferences;
}

/**
 * 导出配置为 JSON
 * @returns {string} JSON 字符串
 */
export function exportConfig() {
  const config = loadConfig();
  return JSON.stringify(config, null, 2);
}

/**
 * 从 JSON 导入配置
 * @param {string} jsonString - JSON 字符串
 * @returns {boolean} 是否导入成功
 */
export function importConfig(jsonString) {
  try {
    const config = JSON.parse(jsonString);
    return saveConfig(config);
  } catch (error) {
    console.error("导入配置失败:", error);
    return false;
  }
}

/**
 * 重置为默认配置
 * @returns {boolean} 是否重置成功
 */
export function resetToDefault() {
  return saveConfig(DEFAULT_CONFIG);
}
