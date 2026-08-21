/**
 * useSettingsData - 设置数据管理组合式函数
 *
 * @description 封装设置页面的数据获取和管理逻辑
 * @returns {Object} 设置相关的状态和方法
 * @returns {Ref<Object>} overviewData - 概览数据
 * @returns {Ref<boolean>} loading - 加载状态
 * @returns {Function} loadOverviewData - 加载概览数据
 * @returns {Function} refreshData - 刷新所有数据
 *
 * @example
 * const {
 *   overviewData,
 *   loading,
 *   loadOverviewData
 * } = useSettingsData()
 */

import { ref, reactive } from "vue";
import { service } from "@/api";
import { createLogger } from "@/utils/logger";
const log = createLogger("useSettingsData");

export function useSettingsData() {
  // 加载状态
  const loading = ref(false);

  // 概览数据 - 初始化为0,等待从API加载实际数据
  const overviewData = reactive({
    ai_models: { total: 0, enabled: 0 },
    platforms: { total: 8, configured: 0, enabled: 0 },
  });

  /**
   * 加载概览数据
   * 从后端API获取AI模型和平台配置的概览信息
   */
  const loadOverviewData = async () => {
    try {
      loading.value = true;
      const response = await service.get("/api/configs/overview");

      if (response && response.success && response.data) {
        Object.assign(overviewData, response.data);
      }
    } catch (error) {
      log.error("加载概览数据失败:", error);
    } finally {
      loading.value = false;
    }
  };

  /**
   * 刷新所有数据
   * 重新加载概览数据
   */
  const refreshData = async () => {
    await loadOverviewData();
  };

  return {
    overviewData,
    loading,
    loadOverviewData,
    refreshData,
  };
}
