/**
 * useCollectionPreferences - 数据采集偏好设置组合式函数
 *
 * 管理数据采集相关的用户偏好设置，包括：
 * - 默认平台选择
 * - 默认采集数量
 * - 默认采集模式
 * - 高级选项偏好
 * - UI偏好（如展开/折叠状态）
 *
 * @example
 * const {
 *   preferences,
 *   savePreference,
 *   getPreference,
 *   loadPreferences,
 *   resetPreferences
 * } = useCollectionPreferences()
 */

import { ref, reactive, onMounted } from "vue";
import { useAutoSave } from "./useAutoSave";

// 默认偏好设置
const DEFAULT_PREFERENCES = {
  // 采集偏好
  defaultPlatforms: ["weibo"],
  defaultCount: 20,
  defaultMode: "trending",
  defaultFormats: ["title", "content", "author"],
  defaultStrategy: "auto",
  useAIOptimization: false,

  // 高级选项偏好
  defaultContentTypes: ["article"],
  defaultSortBy: "hot",
  defaultQualityThreshold: 0,

  // UI偏好
  advancedOptionsExpanded: false,
  historyFiltersExpanded: false,
  showProgressDetails: true,

  // 历史记录偏好
  historyPageSize: 20,
  historyDefaultSort: "date_desc",

  // 其他偏好
  autoRefreshHistory: true,
  showNotifications: true,
  compactMode: false,
};

export function useCollectionPreferences() {
  const {
    setPreference,
    getPreference,
    loadAllPreferences,
    onPreferenceChange,
  } = useAutoSave();

  // 本地偏好缓存
  const preferences = reactive({ ...DEFAULT_PREFERENCES });

  /**
   * 加载所有偏好
   */
  const loadPreferences = () => {
    loadAllPreferences();

    // 从存储中加载每个偏好
    Object.keys(DEFAULT_PREFERENCES).forEach((key) => {
      const value = getPreference(`collection_${key}`);
      if (value !== null) {
        preferences[key] = value;
      }
    });
  };

  /**
   * 保存单个偏好
   */
  const savePreference = (key, value) => {
    preferences[key] = value;
    setPreference(`collection_${key}`, value);
  };

  /**
   * 获取偏好
   */
  const getPreferenceValue = (key, defaultValue = null) => {
    if (key in preferences) {
      return preferences[key];
    }
    return defaultValue !== null ? defaultValue : DEFAULT_PREFERENCES[key];
  };

  /**
   * 批量保存偏好
   */
  const savePreferences = (updates) => {
    Object.entries(updates).forEach(([key, value]) => {
      savePreference(key, value);
    });
  };

  /**
   * 重置为默认偏好
   */
  const resetPreferences = () => {
    Object.entries(DEFAULT_PREFERENCES).forEach(([key, value]) => {
      preferences[key] = value;
      setPreference(`collection_${key}`, value);
    });
  };

  /**
   * 监听偏好变更
   */
  const watchPreference = (key, callback) => {
    return onPreferenceChange(`collection_${key}`, callback);
  };

  /**
   * 获取采集表单默认值
   */
  const getFormDefaults = () => {
    return {
      platforms: preferences.defaultPlatforms,
      count: preferences.defaultCount,
      keywords: "",
      customUrl: "",
      mode: preferences.defaultMode,
      formats: preferences.defaultFormats,
      strategy: preferences.defaultStrategy,
      useAIOptimization: preferences.useAIOptimization,
      dateRange: null,
      contentTypes: preferences.defaultContentTypes,
      sortBy: preferences.defaultSortBy,
      qualityThreshold: preferences.defaultQualityThreshold,
    };
  };

  /**
   * 保存采集表单偏好
   */
  const saveFormPreferences = (formData) => {
    savePreferences({
      defaultPlatforms: formData.platforms,
      defaultCount: formData.count,
      defaultMode: formData.mode,
      defaultFormats: formData.formats,
      defaultStrategy: formData.strategy,
      useAIOptimization: formData.useAIOptimization,
      defaultContentTypes: formData.contentTypes,
      defaultSortBy: formData.sortBy,
      defaultQualityThreshold: formData.qualityThreshold,
    });
  };

  /**
   * 获取UI偏好
   */
  const getUIPreferences = () => {
    return {
      advancedOptionsExpanded: preferences.advancedOptionsExpanded,
      historyFiltersExpanded: preferences.historyFiltersExpanded,
      showProgressDetails: preferences.showProgressDetails,
      compactMode: preferences.compactMode,
    };
  };

  /**
   * 保存UI偏好
   */
  const saveUIPreferences = (uiPrefs) => {
    savePreferences(uiPrefs);
  };

  /**
   * 获取历史记录偏好
   */
  const getHistoryPreferences = () => {
    return {
      pageSize: preferences.historyPageSize,
      defaultSort: preferences.historyDefaultSort,
      autoRefresh: preferences.autoRefreshHistory,
    };
  };

  /**
   * 保存历史记录偏好
   */
  const saveHistoryPreferences = (historyPrefs) => {
    savePreferences({
      historyPageSize: historyPrefs.pageSize,
      historyDefaultSort: historyPrefs.defaultSort,
      autoRefreshHistory: historyPrefs.autoRefresh,
    });
  };

  /**
   * 切换UI状态偏好
   */
  const toggleUIPreference = (key) => {
    const newValue = !preferences[key];
    savePreference(key, newValue);
    return newValue;
  };

  // 组件挂载时加载偏好
  onMounted(() => {
    loadPreferences();
  });

  return {
    preferences,
    loadPreferences,
    savePreference,
    getPreferenceValue,
    savePreferences,
    resetPreferences,
    watchPreference,
    getFormDefaults,
    saveFormPreferences,
    getUIPreferences,
    saveUIPreferences,
    getHistoryPreferences,
    saveHistoryPreferences,
    toggleUIPreference,
  };
}

export default useCollectionPreferences;
