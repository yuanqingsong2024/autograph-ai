/**
 * useCreationCenter - 创作中心状态管理 composable
 * 管理创作中心的整体状态和跨标签页数据流
 *
 * @module composables/useCreationCenter
 */
import { ref, computed } from "vue";
import { useWorkflowStore } from "@/stores/workflow";

/**
 * 创作中心状态管理
 * @returns {Object} 创作中心状态和方法
 */
export function useCreationCenter() {
  const workflowStore = useWorkflowStore();

  // 当前标签页
  const currentTab = computed(() => workflowStore.currentTab);

  // 管道计数
  const pipelineCounts = computed(() => workflowStore.pipelineCounts);

  // 选中的采集数据ID
  const selectedCollectionIds = computed(
    () => workflowStore.selectedCollectionIds,
  );

  // 选中的生成内容ID
  const selectedGenerationId = computed(
    () => workflowStore.selectedGenerationId,
  );

  /**
   * 切换标签页
   * @param {string} tab - 标签页key
   */
  const switchTab = (tab) => {
    workflowStore.switchTab(tab);
  };

  /**
   * 传递数据到生成标签页
   * @param {string[]} ids - 采集数据ID列表
   */
  const passDataToGeneration = (ids) => {
    workflowStore.passDataToGeneration(ids);
  };

  /**
   * 传递内容到发布标签页
   * @param {string} contentId - 生成内容ID
   */
  const passContentToPublishing = (contentId) => {
    workflowStore.passContentToPublishing(contentId);
  };

  /**
   * 刷新管道计数
   */
  const refreshPipelineCounts = () => {
    workflowStore.refreshPipelineCounts();
  };

  return {
    currentTab,
    pipelineCounts,
    selectedCollectionIds,
    selectedGenerationId,
    switchTab,
    passDataToGeneration,
    passContentToPublishing,
    refreshPipelineCounts,
  };
}

export default useCreationCenter;
