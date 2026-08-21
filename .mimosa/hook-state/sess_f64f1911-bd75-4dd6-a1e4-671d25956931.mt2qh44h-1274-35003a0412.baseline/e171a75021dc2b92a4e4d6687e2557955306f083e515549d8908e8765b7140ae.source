/**
 * 模板偏好管理 Composable
 *
 * 管理用户的模板使用偏好，包括最近使用、面板状态等
 * 使用 localStorage 进行持久化
 *
 * @module composables/useTemplatePreferences
 */

import { ref, computed, watch, onMounted } from "vue";
import { updateRecentTemplates } from "@/utils/templateUtils";
import { createLogger } from "@/utils/logger";
const log = createLogger("useTemplatePreferences");

// localStorage 键名
const STORAGE_KEYS = {
  RECENT_TEMPLATES: "autograph_recent_templates",
  PANEL_STATES: "autograph_sidebar_panel_states",
  HELP_DOC_READ: "autograph_help_doc_read",
  LAST_CATEGORY: "autograph_last_template_category",
};

// 默认面板状态
const DEFAULT_PANEL_STATES = {
  templates: true,
  help: false,
  history: true,
};

// 最大最近使用数量
const MAX_RECENT_COUNT = 3;

/**
 * 从 localStorage 读取数据
 * @param {string} key
 * @param {*} defaultValue
 * @returns {*}
 */
const loadFromStorage = <T>(key: string, defaultValue: T): T => {
  try {
    const stored = localStorage.getItem(key);
    if (stored) {
      return JSON.parse(stored) as T;
    }
  } catch (error) {
    log.warn(`Failed to load ${key} from localStorage:`, error);
  }
  return defaultValue;
};

/**
 * 保存数据到 localStorage
 * @param {string} key
 * @param {*} value
 */
const saveToStorage = (key: string, value: unknown): void => {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch (error) {
    log.warn(`Failed to save ${key} to localStorage:`, error);
  }
};

/**
 * 模板偏好管理 Composable
 *
 * @returns {Object} 偏好管理方法和状态
 */
export function useTemplatePreferences() {
  // 最近使用的模板 ID 列表
  const recentTemplateIds = ref<string[]>([]);

  // 面板展开状态
  const panelStates = ref<Record<"templates" | "help" | "history", boolean>>({ ...DEFAULT_PANEL_STATES });

  // 帮助文档是否已读
  const helpDocRead = ref(false);

  // 上次使用的分类
  const lastCategory = ref("all");

  // 是否已初始化
  const initialized = ref(false);

  /**
   * 初始化偏好设置
   */
  const initPreferences = () => {
    if (initialized.value) return;

    recentTemplateIds.value = loadFromStorage(
      STORAGE_KEYS.RECENT_TEMPLATES,
      [],
    );
    panelStates.value = loadFromStorage(STORAGE_KEYS.PANEL_STATES, {
      ...DEFAULT_PANEL_STATES,
    });
    helpDocRead.value = loadFromStorage(STORAGE_KEYS.HELP_DOC_READ, false);
    lastCategory.value = loadFromStorage(STORAGE_KEYS.LAST_CATEGORY, "all");

    initialized.value = true;
  };

  /**
   * 添加到最近使用
   * @param {string} templateId
   */
  const addToRecent = (templateId: string): void => {
    if (!templateId) return;

    recentTemplateIds.value = updateRecentTemplates(
      recentTemplateIds.value,
      templateId,
      MAX_RECENT_COUNT,
    );

    saveToStorage(STORAGE_KEYS.RECENT_TEMPLATES, recentTemplateIds.value);
  };

  /**
   * 获取最近使用的模板 ID 列表
   * @returns {Array<string>}
   */
  const getRecentTemplateIds = () => {
    return recentTemplateIds.value.slice(0, MAX_RECENT_COUNT);
  };

  /**
   * 清空最近使用
   */
  const clearRecentTemplates = () => {
    recentTemplateIds.value = [];
    saveToStorage(STORAGE_KEYS.RECENT_TEMPLATES, []);
  };

  /**
   * 设置面板展开状态
   * @param {string} panelName - 面板名称 (templates | help | history)
   * @param {boolean} expanded - 是否展开
   */
  const setPanelState = (
    panelName: "templates" | "help" | "history",
    expanded: boolean,
  ): void => {
    if (panelName in panelStates.value) {
      panelStates.value[panelName] = expanded;
      saveToStorage(STORAGE_KEYS.PANEL_STATES, panelStates.value);
    }
  };

  /**
   * 切换面板展开状态
   * @param {string} panelName
   */
  const togglePanelState = (
    panelName: "templates" | "help" | "history",
  ): void => {
    if (panelName in panelStates.value) {
      panelStates.value[panelName] = !panelStates.value[panelName];
      saveToStorage(STORAGE_KEYS.PANEL_STATES, panelStates.value);
    }
  };

  /**
   * 获取面板展开状态
   * @param {string} panelName
   * @returns {boolean}
   */
  const getPanelState = (
    panelName: "templates" | "help" | "history",
  ): boolean => {
    return panelStates.value[panelName] ?? false;
  };

  /**
   * 重置面板状态为默认值
   */
  const resetPanelStates = () => {
    panelStates.value = { ...DEFAULT_PANEL_STATES };
    saveToStorage(STORAGE_KEYS.PANEL_STATES, panelStates.value);
  };

  /**
   * 标记帮助文档已读
   */
  const markHelpDocAsRead = () => {
    helpDocRead.value = true;
    saveToStorage(STORAGE_KEYS.HELP_DOC_READ, true);
  };

  /**
   * 重置帮助文档已读状态
   */
  const resetHelpDocRead = () => {
    helpDocRead.value = false;
    saveToStorage(STORAGE_KEYS.HELP_DOC_READ, false);
  };

  /**
   * 设置上次使用的分类
   * @param {string} category
   */
  const setLastCategory = (category: string): void => {
    lastCategory.value = category;
    saveToStorage(STORAGE_KEYS.LAST_CATEGORY, category);
  };

  /**
   * 获取上次使用的分类
   * @returns {string}
   */
  const getLastCategory = () => {
    return lastCategory.value;
  };

  /**
   * 导出所有偏好设置
   * @returns {Object}
   */
  const exportPreferences = () => {
    return {
      recentTemplateIds: recentTemplateIds.value,
      panelStates: panelStates.value,
      helpDocRead: helpDocRead.value,
      lastCategory: lastCategory.value,
    };
  };

  /**
   * 导入偏好设置
   * @param {Object} preferences
   */
  interface TemplatePreferences {
    recentTemplateIds?: string[];
    panelStates?: Partial<Record<"templates" | "help" | "history", boolean>>;
    helpDocRead?: boolean;
    lastCategory?: string;
  }

  const importPreferences = (preferences: TemplatePreferences): void => {
    if (!preferences) return;

    if (Array.isArray(preferences.recentTemplateIds)) {
      recentTemplateIds.value = preferences.recentTemplateIds.slice(
        0,
        MAX_RECENT_COUNT,
      );
      saveToStorage(STORAGE_KEYS.RECENT_TEMPLATES, recentTemplateIds.value);
    }

    if (
      preferences.panelStates &&
      typeof preferences.panelStates === "object"
    ) {
      panelStates.value = {
        ...DEFAULT_PANEL_STATES,
        ...preferences.panelStates,
      };
      saveToStorage(STORAGE_KEYS.PANEL_STATES, panelStates.value);
    }

    if (typeof preferences.helpDocRead === "boolean") {
      helpDocRead.value = preferences.helpDocRead;
      saveToStorage(STORAGE_KEYS.HELP_DOC_READ, helpDocRead.value);
    }

    if (preferences.lastCategory) {
      lastCategory.value = preferences.lastCategory;
      saveToStorage(STORAGE_KEYS.LAST_CATEGORY, lastCategory.value);
    }
  };

  /**
   * 清除所有偏好设置
   */
  const clearAllPreferences = () => {
    recentTemplateIds.value = [];
    panelStates.value = { ...DEFAULT_PANEL_STATES };
    helpDocRead.value = false;
    lastCategory.value = "all";

    Object.values(STORAGE_KEYS).forEach((key) => {
      try {
        localStorage.removeItem(key);
      } catch (error) {
        log.warn(`Failed to remove ${key} from localStorage:`, error);
      }
    });
  };

  // 计算属性
  const hasRecentTemplates = computed(() => recentTemplateIds.value.length > 0);
  const recentCount = computed(() => recentTemplateIds.value.length);
  const shouldShowHelpDoc = computed(() => !helpDocRead.value);

  // 组件挂载时初始化
  onMounted(() => {
    initPreferences();
  });

  return {
    // 状态
    recentTemplateIds,
    panelStates,
    helpDocRead,
    lastCategory,
    initialized,

    // 计算属性
    hasRecentTemplates,
    recentCount,
    shouldShowHelpDoc,

    // 方法
    initPreferences,
    addToRecent,
    getRecentTemplateIds,
    clearRecentTemplates,
    setPanelState,
    togglePanelState,
    getPanelState,
    resetPanelStates,
    markHelpDocAsRead,
    resetHelpDocRead,
    setLastCategory,
    getLastCategory,
    exportPreferences,
    importPreferences,
    clearAllPreferences,

    // 常量
    MAX_RECENT_COUNT,
    DEFAULT_PANEL_STATES,
  };
}

export default useTemplatePreferences;
