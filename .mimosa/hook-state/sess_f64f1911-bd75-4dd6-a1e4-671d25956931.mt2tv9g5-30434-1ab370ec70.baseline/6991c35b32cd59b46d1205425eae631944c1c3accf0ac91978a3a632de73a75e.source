/**
 * Workflow Storage - 工作流配置持久化
 * 使用 LocalStorage 保存和加载工作流配置
 */

const STORAGE_KEY = "autograph_workflow_config";
const STORAGE_VERSION = "1.0.0";

/**
 * 快速操作项
 */
export interface QuickActionItem {
  id: string;
  label?: string;
  icon?: string;
  tooltip?: string;
}

/**
 * 快速操作配置
 */
interface QuickActionsConfig {
  actions: QuickActionItem[];
  position: string;
}

/**
 * 偏好设置
 */
interface PreferencesConfig {
  enableAnimations: boolean;
  confirmBatchOperations: boolean;
  historySize: number;
}

/**
 * 工作流配置
 */
interface WorkflowConfig {
  version: string;
  quickActions: QuickActionsConfig;
  shortcuts: Record<string, unknown>;
  preferences: PreferencesConfig;
  lastUpdated?: number;
}

/**
 * 默认配置
 */
const DEFAULT_CONFIG: WorkflowConfig = {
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
 * @param {Partial<WorkflowConfig>} config - 配置对象
 * @returns {boolean} 是否保存成功
 */
export function saveConfig(config: Partial<WorkflowConfig>): boolean {
  try {
    const configToSave: WorkflowConfig = {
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
 * @returns {WorkflowConfig} 配置对象
 */
export function loadConfig(): WorkflowConfig {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);

    if (!stored) {
      return DEFAULT_CONFIG;
    }

    const config: WorkflowConfig = JSON.parse(stored);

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
export function clearConfig(): boolean {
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
 * @param {QuickActionItem[]} actions - 快速操作列表
 * @param {string} position - 面板位置
 * @returns {boolean} 是否保存成功
 */
export function saveQuickActions(actions: QuickActionItem[], position: string): boolean {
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
 * @returns {QuickActionsConfig} 快速操作配置
 */
export function loadQuickActions(): QuickActionsConfig {
  const config = loadConfig();
  return config.quickActions;
}

/**
 * 保存快捷键配置
 * @param {Record<string, unknown>} shortcuts - 快捷键映射
 * @returns {boolean} 是否保存成功
 */
export function saveShortcuts(shortcuts: Record<string, unknown>): boolean {
  const config = loadConfig();
  config.shortcuts = shortcuts;
  return saveConfig(config);
}

/**
 * 加载快捷键配置
 * @returns {Record<string, unknown>} 快捷键映射
 */
export function loadShortcuts(): Record<string, unknown> {
  const config = loadConfig();
  return config.shortcuts;
}

/**
 * 保存偏好设置
 * @param {Partial<PreferencesConfig>} preferences - 偏好设置
 * @returns {boolean} 是否保存成功
 */
export function savePreferences(preferences: Partial<PreferencesConfig>): boolean {
  const config = loadConfig();
  config.preferences = {
    ...config.preferences,
    ...preferences,
  };
  return saveConfig(config);
}

/**
 * 加载偏好设置
 * @returns {PreferencesConfig} 偏好设置
 */
export function loadPreferences(): PreferencesConfig {
  const config = loadConfig();
  return config.preferences;
}

/**
 * 导出配置为 JSON
 * @returns {string} JSON 字符串
 */
export function exportConfig(): string {
  const config = loadConfig();
  return JSON.stringify(config, null, 2);
}

/**
 * 从 JSON 导入配置
 * @param {string} jsonString - JSON 字符串
 * @returns {boolean} 是否导入成功
 */
export function importConfig(jsonString: string): boolean {
  try {
    const config = JSON.parse(jsonString) as WorkflowConfig;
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
export function resetToDefault(): boolean {
  return saveConfig(DEFAULT_CONFIG);
}
