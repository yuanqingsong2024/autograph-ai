import { ref, computed } from "vue";
import { useWorkflowStore } from "@/stores/workflow";
import { ElMessage, ElMessageBox } from "element-plus";
import api from "@/api";
import { createLogger } from "@/utils/logger";
const log = createLogger("useBatchOperations");

// ==================== 类型定义 ====================

/** 批量操作结果 */
interface BatchResult {
  success_count: number;
  failed_count: number;
  [key: string]: unknown;
}

/** 批量操作响应（运行时由拦截器解包为该形状） */
interface BatchResponse {
  result: BatchResult;
}

/** batchDelete 选项 */
interface BatchDeleteOptions {
  force?: boolean;
}

/** batchPublish 选项 */
interface BatchPublishOptions {
  scheduleTime?: string | null;
  publishOptions?: Record<string, unknown>;
}

/** validateOperation 结果 */
interface ValidateResult {
  valid: boolean;
  message?: string;
}

/** 操作结果（成功/失败/取消统一形态） */
interface OperationOutcome {
  success: boolean;
  cancelled?: boolean;
  result?: BatchResult;
  error?: string;
}

/**
 * 批量操作 Composable
 * 提供批量选择、批量删除、批量发布等功能
 */
export function useBatchOperations(contentType = "data_collection") {
  const workflowStore = useWorkflowStore();

  // 是否正在执行批量操作
  const executing = ref(false);

  // 批量操作进度
  const progress = ref({
    current: 0,
    total: 0,
    percentage: 0,
  });

  /**
   * 选中项列表(数组形式)
   */
  const selectedList = computed(() => {
    return Array.from(workflowStore.selectedItems);
  });

  /**
   * 选中项数量
   */
  const selectedCount = computed(() => {
    return workflowStore.selectedCount;
  });

  /**
   * 是否有选中项
   */
  const hasSelection = computed(() => {
    return workflowStore.hasSelection;
  });

  /**
   * 是否全选
   */
  const isAllSelected = computed(() => {
    // 这个需要根据实际列表数据判断
    // 暂时返回false
    return false;
  });

  /**
   * 选中项目
   * @param {string|number} id - 项目ID
   */
  function selectItem(id: string | number) {
    workflowStore.selectItem(id);
  }

  /**
   * 取消选中项目
   * @param {string|number} id - 项目ID
   */
  function deselectItem(id: string | number) {
    workflowStore.deselectItem(id);
  }

  /**
   * 切换项目选中状态
   * @param {string|number} id - 项目ID
   */
  function toggleItem(id: string | number) {
    workflowStore.toggleItem(id);
  }

  /**
   * 全选
   * @param {Array} items - 项目列表
   */
  function selectAll(items: Array<{ id: string | number } | string | number>) {
    workflowStore.selectAll(items);
    ElMessage.success(`已选中 ${items.length} 项`);
  }

  /**
   * 清空选择
   */
  function clearSelection() {
    workflowStore.clearSelection();
  }

  /**
   * 批量删除
   * @param {Object} options - 选项
   * @returns {Promise<Object>} 操作结果
   */
  async function batchDelete(
    options: BatchDeleteOptions = {},
  ): Promise<OperationOutcome> {
    if (!hasSelection.value) {
      ElMessage.warning("请先选择要删除的项目");
      return { success: false, cancelled: true };
    }

    const ids = selectedList.value;
    const count = ids.length;

    try {
      // 显示确认对话框
      await ElMessageBox.confirm(
        `确定要删除选中的 ${count} 项吗?此操作不可撤销。`,
        "批量删除确认",
        {
          confirmButtonText: "确定删除",
          cancelButtonText: "取消",
          type: "warning",
          distinguishCancelAndClose: true,
        },
      );
    } catch (action) {
      // 用户取消
      return { success: false, cancelled: true };
    }

    executing.value = true;
    progress.value = { current: 0, total: count, percentage: 0 };

    try {
      const startTime = Date.now();

      // 调用批量删除API
      const response = (await api.batch.delete({
        ids: ids.map((id) => Number(id)),
        content_type: contentType,
        force: options.force || false,
      } as unknown as Parameters<typeof api.batch.delete>[0])) as unknown as BatchResponse;

      const duration = Date.now() - startTime;

      // 检查性能(需求: 100项在3秒内完成)
      if (count <= 100 && duration > 3000) {
        log.warn(`批量删除性能警告: ${count}项耗时${duration}ms`);
      }

      // 记录操作历史
      workflowStore.recordOperation({
        type: "batch_delete",
        description: `批量删除了 ${response.result.success_count} 项`,
        data: {
          ids,
          contentType,
          result: response.result,
        },
        // 批量删除不可逆，undo 需要后端支持软删除或回收站机制
        undo: async () => {
          ElMessage.info("批量删除不可撤销：需后端支持软删除/回收站机制");
        },
        // 批量删除不支持 redo
        redo: async () => {
          ElMessage.info("该操作不支持重做，请重新执行批量删除");
        },
      });

      // 清空选择
      clearSelection();

      // 显示结果
      if (response.result.failed_count === 0) {
        ElMessage.success(`成功删除 ${response.result.success_count} 项`);
      } else {
        ElMessage.warning(
          `成功删除 ${response.result.success_count} 项, 失败 ${response.result.failed_count} 项`,
        );
      }

      return {
        success: true,
        result: response.result,
      };
    } catch (error) {
      const err = error as Error;
      log.error("批量删除失败:", error);
      ElMessage.error(`批量删除失败: ${err.message || "未知错误"}`);

      return {
        success: false,
        error: err.message,
      };
    } finally {
      executing.value = false;
      progress.value = { current: 0, total: 0, percentage: 0 };
    }
  }

  /**
   * 批量发布
   * @param {Array} platforms - 平台列表
   * @param {Object} options - 发布选项
   * @returns {Promise<Object>} 操作结果
   */
  async function batchPublish(
    platforms: string[],
    options: BatchPublishOptions = {},
  ): Promise<OperationOutcome> {
    if (!hasSelection.value) {
      ElMessage.warning("请先选择要发布的内容");
      return { success: false, cancelled: true };
    }

    if (!platforms || platforms.length === 0) {
      ElMessage.warning("请选择发布平台");
      return { success: false, cancelled: true };
    }

    const ids = selectedList.value;
    const count = ids.length;

    try {
      // 显示确认对话框
      await ElMessageBox.confirm(
        `确定要将选中的 ${count} 项发布到 ${platforms.join(", ")} 吗?`,
        "批量发布确认",
        {
          confirmButtonText: "确定发布",
          cancelButtonText: "取消",
          type: "info",
        },
      );
    } catch (action) {
      // 用户取消
      return { success: false, cancelled: true };
    }

    executing.value = true;
    progress.value = { current: 0, total: count, percentage: 0 };

    try {
      const startTime = Date.now();

      // 调用批量发布API
      const response = (await api.batch.publish({
        ids: ids.map((id) => Number(id)),
        platforms,
        schedule_time: options.scheduleTime || null,
        options: options.publishOptions || {},
      } as unknown as Parameters<typeof api.batch.publish>[0])) as unknown as BatchResponse;

      const duration = Date.now() - startTime;

      // 检查性能(需求: 100项在5秒内完成)
      if (count <= 100 && duration > 5000) {
        log.warn(`批量发布性能警告: ${count}项耗时${duration}ms`);
      }

      // 记录操作历史
      workflowStore.recordOperation({
        type: "batch_publish",
        description: `批量发布了 ${response.result.success_count} 项到 ${platforms.length} 个平台`,
        data: {
          ids,
          platforms,
          result: response.result,
        },
        // 批量发布撤销：需后端支持取消已提交的任务
        undo: async () => {
          ElMessage.info("批量发布撤销需后端支持任务取消机制");
        },
        redo: async () => {
          ElMessage.info("该操作不支持重做，请重新执行批量发布");
        },
      });

      // 清空选择
      clearSelection();

      // 显示结果
      if (response.result.failed_count === 0) {
        ElMessage.success(
          `成功发布 ${response.result.success_count} 项到 ${platforms.length} 个平台`,
        );
      } else {
        ElMessage.warning(
          `成功发布 ${response.result.success_count} 项, 失败 ${response.result.failed_count} 项`,
        );
      }

      return {
        success: true,
        result: response.result,
      };
    } catch (error) {
      const err = error as Error;
      log.error("批量发布失败:", error);
      ElMessage.error(`批量发布失败: ${err.message || "未知错误"}`);

      return {
        success: false,
        error: err.message,
      };
    } finally {
      executing.value = false;
      progress.value = { current: 0, total: 0, percentage: 0 };
    }
  }

  /**
   * 批量更新
   * @param {Object} updates - 更新字段
   * @returns {Promise<Object>} 操作结果
   */
  async function batchUpdate(
    updates: Record<string, unknown>,
  ): Promise<OperationOutcome> {
    if (!hasSelection.value) {
      ElMessage.warning("请先选择要更新的项目");
      return { success: false, cancelled: true };
    }

    const ids = selectedList.value;
    const count = ids.length;

    executing.value = true;

    try {
      const response = (await api.batch.update({
        ids: ids.map((id) => Number(id)),
        content_type: contentType,
        updates,
      } as unknown as Parameters<typeof api.batch.update>[0])) as unknown as BatchResponse;

      // 记录操作历史
      workflowStore.recordOperation({
        type: "batch_update",
        description: `批量更新了 ${response.result.success_count} 项`,
        data: {
          ids,
          updates,
          result: response.result,
        },
      });

      // 清空选择
      clearSelection();

      ElMessage.success(`成功更新 ${response.result.success_count} 项`);

      return {
        success: true,
        result: response.result,
      };
    } catch (error) {
      const err = error as Error;
      log.error("批量更新失败:", error);
      ElMessage.error(`批量更新失败: ${err.message || "未知错误"}`);

      return {
        success: false,
        error: err.message,
      };
    } finally {
      executing.value = false;
    }
  }

  /**
   * 验证批量操作
   * @param {string} operation - 操作类型
   * @returns {Promise<Object>} 验证结果
   */
  async function validateOperation(
    operation: string,
  ): Promise<ValidateResult> {
    if (!hasSelection.value) {
      return {
        valid: false,
        message: "未选择任何项目",
      };
    }

    try {
      const response = (await api.batch.validate({
        ids: selectedList.value.map((id) => Number(id)),
        content_type: contentType,
        operation,
      } as unknown as Parameters<typeof api.batch.validate>[0])) as unknown as ValidateResult;

      return response;
    } catch (error) {
      const err = error as Error;
      log.error("验证批量操作失败:", error);
      return {
        valid: false,
        message: err.message,
      };
    }
  }

  return {
    // State
    executing,
    progress,
    selectedList,
    selectedCount,
    hasSelection,
    isAllSelected,

    // Methods - 选择
    selectItem,
    deselectItem,
    toggleItem,
    selectAll,
    clearSelection,

    // Methods - 批量操作
    batchDelete,
    batchPublish,
    batchUpdate,
    validateOperation,
  };
}
