import { ref, computed, ComputedRef } from "vue";
import { useRouter } from "vue-router";
import { useWorkflowStore } from "@/stores/workflow";
import { saveQuickActions, loadQuickActions } from "@/utils/workflow-storage";
import type { QuickActionItem } from "@/utils/workflow-storage";
import { ElMessage } from "element-plus";
import { createLogger } from "@/utils/logger";
const log = createLogger("useQuickActions");

/** 快速操作接口（与 store/workflow.ts QuickAction 兼容） */
interface QuickAction {
  id: string;
  [key: string]: unknown;
}

/** 保存的快速操作（不含函数） */
interface SavedAction {
  id: string;
  label?: string;
  icon?: string;
  tooltip?: string;
  [key: string]: unknown;
}

/**
 * 快速操作 Composable
 * 提供快速操作的管理和执行逻辑
 */
export function useQuickActions() {
  const router = useRouter();
  const workflowStore = useWorkflowStore();

  // 默认快速操作列表（使用 as unknown as 桥接 index signature 兼容性）
  const DEFAULT_ACTIONS = [
    {
      id: "new-content",
      label: "新建内容",
      icon: "Plus",
      tooltip: "创建新的内容",
      action: () =>
        router.push({ path: "/creation-center", query: { tab: "generation" } }),
    },
    {
      id: "data-collection",
      label: "数据采集",
      icon: "Collection",
      tooltip: "采集新数据",
      action: () =>
        router.push({ path: "/creation-center", query: { tab: "collection" } }),
    },
    {
      id: "publish",
      label: "发布内容",
      icon: "Share",
      tooltip: "发布内容到平台",
      action: () =>
        router.push({ path: "/creation-center", query: { tab: "publishing" } }),
    },
    {
      id: "batch-delete",
      label: "批量删除",
      icon: "Delete",
      tooltip: "删除选中的项目",
      action: async () => {
        if (!workflowStore.hasSelection) {
          ElMessage.warning("请先选择要删除的项目");
          return;
        }
        // 批量删除逻辑将在 useBatchOperations 中实现
        ElMessage.info("批量删除功能");
      },
      disabled: computed(() => !workflowStore.hasSelection),
    },
    {
      id: "undo",
      label: "撤销",
      icon: "RefreshLeft",
      tooltip: "撤销上一步操作 (Ctrl+Z)",
      action: async () => {
        try {
          await workflowStore.undo();
          ElMessage.success("已撤销");
        } catch (error) {
          ElMessage.error("撤销失败");
        }
      },
      disabled: computed(() => !workflowStore.canUndo),
    },
    {
      id: "redo",
      label: "重做",
      icon: "RefreshRight",
      tooltip: "重做上一步操作 (Ctrl+Shift+Z)",
      action: async () => {
        try {
          await workflowStore.redo();
          ElMessage.success("已重做");
        } catch (error) {
          ElMessage.error("重做失败");
        }
      },
      disabled: computed(() => !workflowStore.canRedo),
    },
    {
      id: "settings",
      label: "设置",
      icon: "Setting",
      tooltip: "打开设置",
      action: () => router.push("/settings"),
    },
    {
      id: "help",
      label: "帮助",
      icon: "QuestionFilled",
      tooltip: "查看帮助文档 (F1)",
      action: () => {
        // 打开帮助文档
        ElMessage.info("帮助文档");
      },
    },
  ] as unknown as QuickAction[];

  // 当前快速操作列表
  const actions = ref<QuickAction[]>([]);

  // 是否正在执行操作
  const executing = ref(false);

  /**
   * 初始化快速操作
   */
  function initializeActions() {
    // 从 LocalStorage 加载配置
    const savedConfig = loadQuickActions();

    if (savedConfig.actions && savedConfig.actions.length > 0) {
      // 使用保存的配置,但需要恢复 action 函数
      const defaultActionIds = DEFAULT_ACTIONS.map((a) => a.id);
      const savedActions = savedConfig.actions as unknown as SavedAction[];
      actions.value = (
        savedActions.map((savedAction: SavedAction) => {
          const idx = defaultActionIds.indexOf(savedAction.id);
          const defaultAction = idx >= 0 ? DEFAULT_ACTIONS[idx] : undefined;
          return {
            id: savedAction.id,
            label: (savedAction.label as string) || savedAction.id,
            icon: (savedAction.icon as string) || "Setting",
            tooltip: (savedAction.tooltip as string) || "",
            action: defaultAction?.action || (() => {}),
            disabled: defaultAction?.disabled || false,
          };
        }) as unknown as QuickAction[]
      );
    } else {
      // 使用默认配置
      actions.value = [...DEFAULT_ACTIONS];
    }

    // 更新 store
    workflowStore.setQuickActions(actions.value as unknown as QuickAction[]);
    workflowStore.setQuickActionPosition(savedConfig.position || "fixed");
  }

  /**
   * 执行快速操作
   * @param {string} actionId - 操作ID
   */
  async function executeAction(actionId: string) {
    const action = actions.value.find((a: QuickAction) => a.id === actionId);

    if (!action) {
      log.error(`未找到操作: ${actionId}`);
      return;
    }

    // 检查是否禁用
    const disabledValue = action.disabled;
    if (
      disabledValue &&
      (typeof disabledValue === "boolean"
        ? disabledValue
        : (disabledValue as ComputedRef<boolean>).value)
    ) {
      return;
    }

    executing.value = true;

    try {
      const startTime = Date.now();

      // 执行操作
      await (action.action as (...args: unknown[]) => unknown)();

      const duration = Date.now() - startTime;

      // 检查响应时间(需求: 500ms内完成)
      if (duration > 500) {
        log.warn(`操作 ${actionId} 响应时间过长: ${duration}ms`);
      }
    } catch (error) {
      log.error(`执行操作失败: ${actionId}`, error);
      ElMessage.error(`操作失败: ${action.label}`);
    } finally {
      executing.value = false;
    }
  }

  /**
   * 添加自定义操作
   * @param {QuickAction} action - 操作对象
   */
  function addAction(action: QuickAction) {
    if (!action.id || !action.label || !action.action) {
      log.error("无效的操作对象");
      return false;
    }

    // 检查是否已存在
    if (actions.value.find((a: QuickAction) => a.id === action.id)) {
      log.warn(`操作已存在: ${action.id}`);
      return false;
    }

    actions.value.push(action);
    workflowStore.addQuickAction(action as unknown as QuickAction);
    saveActions();

    return true;
  }

  /**
   * 移除操作
   * @param {string} actionId - 操作ID
   */
  function removeAction(actionId: string) {
    const index = actions.value.findIndex((a: QuickAction) => a.id === actionId);

    if (index === -1) {
      return false;
    }

    actions.value.splice(index, 1);
    workflowStore.removeQuickAction(actionId);
    saveActions();

    return true;
  }

  /**
   * 更新操作顺序
   * @param {string[]} newOrder - 新的操作顺序(ID数组)
   */
  function reorderActions(newOrder: string[]) {
    const reordered = (
      newOrder
        .map((id: string) => actions.value.find((a: QuickAction) => a.id === id))
        .filter(Boolean) as QuickAction[]
    );

    actions.value = reordered;
    workflowStore.setQuickActions(reordered as unknown as QuickAction[]);
    saveActions();
  }

  /**
   * 保存操作配置
   */
  function saveActions() {
    const position = workflowStore.quickActionPosition;
    saveQuickActions(actions.value as unknown as QuickActionItem[], position);
  }

  /**
   * 重置为默认操作
   */
  function resetToDefault() {
    actions.value = [...DEFAULT_ACTIONS];
    workflowStore.setQuickActions(actions.value as unknown as QuickAction[]);
    saveActions();
    ElMessage.success("已重置为默认配置");
  }

  /**
   * 获取所有可用操作(包括默认和自定义)
   */
  function getAvailableActions() {
    return DEFAULT_ACTIONS;
  }

  return {
    // State
    actions,
    executing,

    // Methods
    initializeActions,
    executeAction,
    addAction,
    removeAction,
    reorderActions,
    saveActions,
    resetToDefault,
    getAvailableActions,
  };
}
