import { defineStore } from "pinia";
import { ref, computed } from "vue";

/**
 * Workflow Store - 工作流状态管理
 * 管理快速操作、批量选择、操作历史、快捷键等状态
 */
export const useWorkflowStore = defineStore("workflow", () => {
  // ==================== 快速操作面板状态 ====================
  const quickActions = ref([]);
  const quickActionPosition = ref("fixed"); // 'fixed' | 'floating' | 'inline'

  // ==================== 批量选择状态 ====================
  const selectedItems = ref(new Set());
  const selectionMode = ref(false);

  // ==================== 操作历史状态 ====================
  const operationHistory = ref([]);
  const currentHistoryIndex = ref(-1);
  const maxHistorySize = ref(50);

  // ==================== 快捷键状态 ====================
  const shortcuts = ref({});
  const shortcutsEnabled = ref(true);

  // ==================== 右键菜单状态 ====================
  const contextMenuVisible = ref(false);
  const contextMenuPosition = ref({ x: 0, y: 0 });
  const contextMenuItems = ref([]);

  // ==================== 拖拽状态 ====================
  const isDragging = ref(false);
  const draggedItem = ref(null);

  // ==================== Getters ====================

  /**
   * 获取选中项数量
   */
  const selectedCount = computed(() => selectedItems.value.size);

  /**
   * 是否可以撤销
   */
  const canUndo = computed(() => currentHistoryIndex.value >= 0);

  /**
   * 是否可以重做
   */
  const canRedo = computed(() => {
    return currentHistoryIndex.value < operationHistory.value.length - 1;
  });

  /**
   * 是否有选中项
   */
  const hasSelection = computed(() => selectedItems.value.size > 0);

  // ==================== Actions - 批量选择 ====================

  /**
   * 选中项目
   */
  function selectItem(id) {
    selectedItems.value.add(id);
  }

  /**
   * 取消选中项目
   */
  function deselectItem(id) {
    selectedItems.value.delete(id);
  }

  /**
   * 切换项目选中状态
   */
  function toggleItem(id) {
    if (selectedItems.value.has(id)) {
      selectedItems.value.delete(id);
    } else {
      selectedItems.value.add(id);
    }
  }

  /**
   * 全选
   */
  function selectAll(items) {
    items.forEach((item) => {
      selectedItems.value.add(item.id || item);
    });
  }

  /**
   * 清空选择
   */
  function clearSelection() {
    selectedItems.value.clear();
  }

  /**
   * 设置选择模式
   */
  function setSelectionMode(enabled) {
    selectionMode.value = enabled;
    if (!enabled) {
      clearSelection();
    }
  }

  // ==================== Actions - 操作历史 ====================

  /**
   * 记录操作
   */
  function recordOperation(operation) {
    // 如果当前不在历史末尾,清除后面的历史
    if (currentHistoryIndex.value < operationHistory.value.length - 1) {
      operationHistory.value = operationHistory.value.slice(
        0,
        currentHistoryIndex.value + 1,
      );
    }

    // 添加新操作
    operationHistory.value.push({
      ...operation,
      id: `op_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      timestamp: Date.now(),
    });

    // 限制历史记录数量
    if (operationHistory.value.length > maxHistorySize.value) {
      operationHistory.value.shift();
    } else {
      currentHistoryIndex.value++;
    }
  }

  /**
   * 撤销操作
   */
  async function undo() {
    if (!canUndo.value) {
      return false;
    }

    const operation = operationHistory.value[currentHistoryIndex.value];

    try {
      if (operation.undo && typeof operation.undo === "function") {
        await operation.undo();
      }
      currentHistoryIndex.value--;
      return true;
    } catch (error) {
      console.error("撤销操作失败:", error);
      throw error;
    }
  }

  /**
   * 重做操作
   */
  async function redo() {
    if (!canRedo.value) {
      return false;
    }

    const operation = operationHistory.value[currentHistoryIndex.value + 1];

    try {
      if (operation.redo && typeof operation.redo === "function") {
        await operation.redo();
      }
      currentHistoryIndex.value++;
      return true;
    } catch (error) {
      console.error("重做操作失败:", error);
      throw error;
    }
  }

  /**
   * 清空历史
   */
  function clearHistory() {
    operationHistory.value = [];
    currentHistoryIndex.value = -1;
  }

  /**
   * 获取历史记录
   */
  function getHistory(limit = 10) {
    const start = Math.max(0, operationHistory.value.length - limit);
    return operationHistory.value.slice(start).reverse();
  }

  // ==================== Actions - 快捷键 ====================

  /**
   * 注册快捷键
   */
  function registerShortcut(shortcut) {
    shortcuts.value[shortcut.id] = shortcut;
  }

  /**
   * 注销快捷键
   */
  function unregisterShortcut(id) {
    delete shortcuts.value[id];
  }

  /**
   * 更新快捷键
   */
  function updateShortcut(id, keys) {
    if (shortcuts.value[id]) {
      shortcuts.value[id].keys = keys;
    }
  }

  /**
   * 获取所有快捷键
   */
  function getShortcuts() {
    return Object.values(shortcuts.value);
  }

  /**
   * 启用/禁用快捷键
   */
  function setShortcutsEnabled(enabled) {
    shortcutsEnabled.value = enabled;
  }

  // ==================== Actions - 右键菜单 ====================

  /**
   * 显示右键菜单
   */
  function showContextMenu(position, items) {
    contextMenuPosition.value = position;
    contextMenuItems.value = items;
    contextMenuVisible.value = true;
  }

  /**
   * 隐藏右键菜单
   */
  function hideContextMenu() {
    contextMenuVisible.value = false;
    contextMenuItems.value = [];
  }

  // ==================== Actions - 拖拽 ====================

  /**
   * 开始拖拽
   */
  function startDrag(item) {
    isDragging.value = true;
    draggedItem.value = item;
  }

  /**
   * 结束拖拽
   */
  function endDrag() {
    isDragging.value = false;
    draggedItem.value = null;
  }

  // ==================== Actions - 快速操作 ====================

  /**
   * 设置快速操作
   */
  function setQuickActions(actions) {
    quickActions.value = actions;
  }

  /**
   * 添加快速操作
   */
  function addQuickAction(action) {
    quickActions.value.push(action);
  }

  /**
   * 移除快速操作
   */
  function removeQuickAction(actionId) {
    const index = quickActions.value.findIndex((a) => a.id === actionId);
    if (index !== -1) {
      quickActions.value.splice(index, 1);
    }
  }

  /**
   * 设置快速操作面板位置
   */
  function setQuickActionPosition(position) {
    quickActionPosition.value = position;
  }

  return {
    // State
    quickActions,
    quickActionPosition,
    selectedItems,
    selectionMode,
    operationHistory,
    currentHistoryIndex,
    maxHistorySize,
    shortcuts,
    shortcutsEnabled,
    contextMenuVisible,
    contextMenuPosition,
    contextMenuItems,
    isDragging,
    draggedItem,

    // Getters
    selectedCount,
    canUndo,
    canRedo,
    hasSelection,

    // Actions - 批量选择
    selectItem,
    deselectItem,
    toggleItem,
    selectAll,
    clearSelection,
    setSelectionMode,

    // Actions - 操作历史
    recordOperation,
    undo,
    redo,
    clearHistory,
    getHistory,

    // Actions - 快捷键
    registerShortcut,
    unregisterShortcut,
    updateShortcut,
    getShortcuts,
    setShortcutsEnabled,

    // Actions - 右键菜单
    showContextMenu,
    hideContextMenu,

    // Actions - 拖拽
    startDrag,
    endDrag,

    // Actions - 快速操作
    setQuickActions,
    addQuickAction,
    removeQuickAction,
    setQuickActionPosition,
  };
});
