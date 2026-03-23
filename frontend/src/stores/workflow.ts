import { defineStore, storeToRefs } from "pinia";
import { ref, computed, watch } from "vue";
import api from "@/api";
import { createLogger } from "@/utils/logger";
import { useSelectionStore } from "./selection";
import {
  useEventBusStore,
  DATA_CHANGE_EVENTS as _DATA_CHANGE_EVENTS,
} from "./eventBus";

const log = createLogger("workflow");

// 重新导出事件类型常量，保持向后兼容
export const DATA_CHANGE_EVENTS = _DATA_CHANGE_EVENTS;

// localStorage key for workflow state persistence
const WORKFLOW_STORAGE_KEY = "autograph_workflow_state";
const WORKFLOW_EXPIRY_HOURS = 24;

/**
 * Workflow Store - 工作流状态管理（门面层）
 *
 * 核心职责：创作中心标签页管理、工作流上下文、数据流转
 * 委托职责：批量选择/操作历史 → useSelectionStore
 *           事件广播 → useEventBusStore
 */
export const useWorkflowStore = defineStore("workflow", () => {
  // ==================== 子 Store 委托 ====================
  const selectionStore = useSelectionStore();
  const eventBusStore = useEventBusStore();

  // ==================== 创作中心状态 ====================
  const currentTab = ref("collection");

  const pipelineCounts = ref({
    collection: 0,
    generation: 0,
    publishing: 0,
  });

  const selectedCollectionIds = ref([]);
  const selectedGenerationId = ref(null);

  const collectionState = ref({
    isCollecting: false,
    lastCollectedAt: null,
    selectedIds: [],
    form: {
      keyword: "",
      platform: "weibo",
    },
  });

  const generationState = ref({
    isGenerating: false,
    lastGeneratedAt: null,
    form: {},
  });

  const publishingState = ref({
    isPublishing: false,
    lastPublishedAt: null,
    form: {},
  });

  const tabStateSnapshots = ref({
    collection: null,
    generation: null,
    publishing: null,
  });

  // ==================== 工作流上下文状态 ====================
  const workflowContext = ref({
    lastCompletedStep: null,
    pendingData: [],
    sourcePageContext: {},
    collection: {
      selectedPlatforms: [],
      keywords: [],
      lastCollectedIds: [],
      collectedCount: 0,
    },
    generation: {
      sourceDataIds: [],
      contentType: "",
      generatedContentId: null,
      generatedCount: 0,
    },
    publishing: {
      contentId: null,
      selectedPlatforms: [],
      publishedCount: 0,
    },
    createdAt: null,
    updatedAt: null,
  });

  // 工作流引导状态
  const workflowGuide = ref({
    showNextStepHint: false,
    nextStep: null,
    completedSteps: [],
    highlightedTab: null,
  });

  // 导航上下文
  const navigationContext = ref({
    from: null,
    fromTab: null,
    context: {},
    showBackHint: false,
    navigatedAt: null,
  });

  // 快速操作
  const quickActions = ref([]);
  const quickActionPosition = ref("bottom-right");

  // ==================== Getters - 创作中心 ====================

  const hasSelectedCollectionData = computed(() => {
    return (
      selectedCollectionIds.value.length > 0 ||
      collectionState.value.selectedIds?.length > 0
    );
  });

  const hasSelectedGenerationContent = computed(() => {
    return selectedGenerationId.value !== null;
  });

  const isAnyOperationInProgress = computed(() => {
    return (
      collectionState.value.isCollecting ||
      generationState.value.isGenerating ||
      publishingState.value.isPublishing
    );
  });

  const currentTabState = computed(() => {
    switch (currentTab.value) {
      case "collection":
        return collectionState.value;
      case "generation":
        return generationState.value;
      case "publishing":
        return publishingState.value;
      default:
        return {};
    }
  });

  const hasPipelineErrors = computed(() => {
    return Object.values(pipelineCounts.value).some((count) => count < 0);
  });

  const totalPipelineCount = computed(() => {
    return Object.values(pipelineCounts.value).reduce(
      (sum, count) => sum + Math.max(0, count),
      0,
    );
  });

  // ==================== Getters - 工作流上下文 ====================

  const hasIncompleteWorkflow = computed(() => {
    return (
      workflowContext.value.lastCompletedStep !== null &&
      workflowContext.value.lastCompletedStep !== "publishing"
    );
  });

  const suggestedNextStep = computed(() => {
    const lastStep = workflowContext.value.lastCompletedStep;
    if (lastStep === "collection") return "generation";
    if (lastStep === "generation") return "publishing";
    return null;
  });

  const shouldShowWorkflowGuide = computed(() => {
    return (
      workflowGuide.value.showNextStepHint &&
      workflowGuide.value.nextStep !== null
    );
  });

  // ==================== Actions - 创作中心 ====================

  function switchTab(tab) {
    if (!["collection", "generation", "publishing"].includes(tab)) return;
    if (tab === currentTab.value) return;

    // 保存当前标签页快照
    tabStateSnapshots.value[currentTab.value] = {
      scrollTop: 0,
      timestamp: Date.now(),
    };

    const previousTab = currentTab.value;
    currentTab.value = tab;

    // 恢复目标标签页快照
    const snapshot = tabStateSnapshots.value[tab];
    if (snapshot) {
      log.debug(`恢复标签页 ${tab} 的快照状态`);
    }

    // 广播标签页切换事件
    eventBusStore.broadcastDataChange("tab:switch", {
      from: previousTab,
      to: tab,
    });
  }

  function switchTabByIndex(tabIndex) {
    const tabs = ["collection", "generation", "publishing"];
    if (tabIndex >= 1 && tabIndex <= tabs.length) {
      switchTab(tabs[tabIndex - 1]);
    }
  }

  function passDataToGeneration(ids, autoSwitch = true) {
    selectedCollectionIds.value = ids;
    generationState.value.form = {
      ...generationState.value.form,
      sourceDataIds: ids,
    };
    if (autoSwitch) {
      switchTab("generation");
    }
  }

  function passContentToPublishing(contentId, autoSwitch = true) {
    selectedGenerationId.value = contentId;
    publishingState.value.form = {
      ...publishingState.value.form,
      contentId,
    };
    if (autoSwitch) {
      switchTab("publishing");
    }
  }

  async function refreshPipelineCounts() {
    try {
      const [collectionRes, generationRes, publishingRes] = await Promise.all([
        api.dataCollection.getList({ page: 1, size: 1 }).catch(() => null),
        api.aiGeneration.getList({ page: 1, size: 1 }).catch(() => null),
        api.publishing.getList({ page: 1, size: 1 }).catch(() => null),
      ]);

      pipelineCounts.value = {
        collection:
          collectionRes?.data?.total ?? pipelineCounts.value.collection,
        generation:
          generationRes?.data?.total ?? pipelineCounts.value.generation,
        publishing:
          publishingRes?.data?.total ?? pipelineCounts.value.publishing,
      };
    } catch (error) {
      log.error("刷新管道计数失败:", error);
    }
  }

  function updateCollectionState(state) {
    collectionState.value = { ...collectionState.value, ...state };
  }

  function updateGenerationState(state) {
    generationState.value = { ...generationState.value, ...state };
  }

  function updatePublishingState(state) {
    publishingState.value = { ...publishingState.value, ...state };
  }

  function clearCrossTabData() {
    selectedCollectionIds.value = [];
    selectedGenerationId.value = null;
  }

  function setCollectionKeyword(keyword, platform = null) {
    collectionState.value.form.keyword = keyword;
    if (platform) {
      collectionState.value.form.platform = platform;
    }
    switchTab("collection");
  }

  // 主要操作回调函数
  const primaryActionCallbacks = ref({
    collection: null,
    generation: null,
    publishing: null,
  });

  function registerPrimaryAction(tab, callback) {
    if (["collection", "generation", "publishing"].includes(tab)) {
      primaryActionCallbacks.value[tab] = callback;
    }
  }

  function unregisterPrimaryAction(tab) {
    if (["collection", "generation", "publishing"].includes(tab)) {
      primaryActionCallbacks.value[tab] = null;
    }
  }

  function executePrimaryAction(tab = null, ...args) {
    const targetTab = tab || currentTab.value;
    const callback = primaryActionCallbacks.value[targetTab];
    if (callback && typeof callback === "function") {
      callback(...args);
      return true;
    } else {
      log.warn(`No primary action registered for tab: ${targetTab}`);
      return false;
    }
  }

  // ==================== Actions - 工作流上下文管理 ====================

  function savePageContext(page, context) {
    if (!page || typeof context !== "object") {
      log.warn("savePageContext: Invalid parameters");
      return;
    }
    workflowContext.value.sourcePageContext[page] = {
      ...context,
      savedAt: Date.now(),
    };
    workflowContext.value.updatedAt = new Date().toISOString();
    persistWorkflowState();
  }

  function getPageContext(page) {
    if (!page) return null;
    return workflowContext.value.sourcePageContext[page] || null;
  }

  function clearPageContext(page = null) {
    if (page) {
      delete workflowContext.value.sourcePageContext[page];
    } else {
      workflowContext.value.sourcePageContext = {};
    }
    workflowContext.value.updatedAt = new Date().toISOString();
    persistWorkflowState();
  }

  function markStepCompleted(step) {
    const validSteps = ["collection", "generation", "publishing"];
    if (!validSteps.includes(step)) {
      log.warn("markStepCompleted: Invalid step");
      return;
    }
    workflowContext.value.lastCompletedStep = step;
    workflowContext.value.updatedAt = new Date().toISOString();
    if (!workflowGuide.value.completedSteps.includes(step)) {
      workflowGuide.value.completedSteps.push(step);
    }
    const nextStepMap = {
      collection: "generation",
      generation: "publishing",
      publishing: null,
    };
    workflowGuide.value.nextStep = nextStepMap[step];
    workflowGuide.value.showNextStepHint = nextStepMap[step] !== null;
    workflowGuide.value.highlightedTab = nextStepMap[step];
    persistWorkflowState();
  }

  function getNextStepSuggestion() {
    return workflowGuide.value.nextStep;
  }

  function clearWorkflowContext() {
    workflowContext.value = {
      lastCompletedStep: null,
      pendingData: [],
      sourcePageContext: {},
      collection: {
        selectedPlatforms: [],
        keywords: [],
        lastCollectedIds: [],
        collectedCount: 0,
      },
      generation: {
        sourceDataIds: [],
        contentType: "",
        generatedContentId: null,
        generatedCount: 0,
      },
      publishing: {
        contentId: null,
        selectedPlatforms: [],
        publishedCount: 0,
      },
      createdAt: null,
      updatedAt: null,
    };
    workflowGuide.value = {
      showNextStepHint: false,
      nextStep: null,
      completedSteps: [],
      highlightedTab: null,
    };
    try {
      localStorage.removeItem(WORKFLOW_STORAGE_KEY);
    } catch (e) {
      log.warn("Failed to clear workflow state from localStorage:", e);
    }
  }

  function updateCollectionContext(context) {
    workflowContext.value.collection = {
      ...workflowContext.value.collection,
      ...context,
    };
    workflowContext.value.updatedAt = new Date().toISOString();
    persistWorkflowState();
  }

  function updateGenerationContext(context) {
    workflowContext.value.generation = {
      ...workflowContext.value.generation,
      ...context,
    };
    workflowContext.value.updatedAt = new Date().toISOString();
    persistWorkflowState();
  }

  function updatePublishingContext(context) {
    workflowContext.value.publishing = {
      ...workflowContext.value.publishing,
      ...context,
    };
    workflowContext.value.updatedAt = new Date().toISOString();
    persistWorkflowState();
  }

  function hideWorkflowGuide() {
    workflowGuide.value.showNextStepHint = false;
    workflowGuide.value.highlightedTab = null;
  }

  function showWorkflowGuide(nextStep) {
    if (["collection", "generation", "publishing"].includes(nextStep)) {
      workflowGuide.value.showNextStepHint = true;
      workflowGuide.value.nextStep = nextStep;
      workflowGuide.value.highlightedTab = nextStep;
    }
  }

  // ==================== Actions - 事件通知（委托 eventBusStore） ====================

  function notifyCollectionComplete(result) {
    eventBusStore.broadcastDataChange(
      DATA_CHANGE_EVENTS.COLLECTION_COMPLETE,
      result,
    );
    updateCollectionContext({
      lastCollectedIds: result.ids || [],
      collectedCount:
        (workflowContext.value.collection.collectedCount || 0) +
        (result.count || 0),
    });
    markStepCompleted("collection");
  }

  function notifyCollectionUpdate(data) {
    eventBusStore.broadcastDataChange(
      DATA_CHANGE_EVENTS.COLLECTION_UPDATE,
      data,
    );
  }

  function notifyGenerationComplete(result) {
    eventBusStore.broadcastDataChange(
      DATA_CHANGE_EVENTS.GENERATION_COMPLETE,
      result,
    );
    updateGenerationContext({
      generatedContentId: result.id || null,
      generatedCount:
        (workflowContext.value.generation.generatedCount || 0) + 1,
    });
    markStepCompleted("generation");
  }

  function notifyGenerationUpdate(data) {
    eventBusStore.broadcastDataChange(
      DATA_CHANGE_EVENTS.GENERATION_UPDATE,
      data,
    );
  }

  function notifyPublishingComplete(result) {
    eventBusStore.broadcastDataChange(
      DATA_CHANGE_EVENTS.PUBLISHING_COMPLETE,
      result,
    );
    updatePublishingContext({
      publishedCount:
        (workflowContext.value.publishing.publishedCount || 0) +
        (result.successCount || 1),
    });
    markStepCompleted("publishing");
  }

  function notifyPublishingUpdate(data) {
    eventBusStore.broadcastDataChange(
      DATA_CHANGE_EVENTS.PUBLISHING_UPDATE,
      data,
    );
  }

  // ==================== Actions - 导航上下文 ====================

  function setNavigationContext(params) {
    navigationContext.value = {
      from: params.from || null,
      fromTab: params.fromTab || null,
      context: params.context || {},
      showBackHint: params.showBackHint !== false,
      navigatedAt: Date.now(),
    };
    if (params.from && params.context) {
      savePageContext(params.from, params.context);
    }
    eventBusStore.broadcastDataChange(
      DATA_CHANGE_EVENTS.CONTEXT_UPDATE,
      navigationContext.value,
    );
  }

  function getNavigationContext() {
    return { ...navigationContext.value };
  }

  function clearNavigationContext() {
    navigationContext.value = {
      from: null,
      fromTab: null,
      context: {},
      showBackHint: false,
      navigatedAt: null,
    };
  }

  function hasNavigationContext() {
    return (
      navigationContext.value.from !== null &&
      navigationContext.value.navigatedAt !== null
    );
  }

  function prepareNavigateToFullPage(targetPage, context = {}) {
    setNavigationContext({
      from: "creation-center",
      fromTab: currentTab.value,
      context: {
        ...context,
        workflowState: {
          collectionState: collectionState.value,
          generationState: generationState.value,
          publishingState: publishingState.value,
        },
      },
      showBackHint: true,
    });
  }

  function prepareReturnToCreationCenter(sourcePage, result = {}) {
    setNavigationContext({
      from: sourcePage,
      fromTab: null,
      context: { result, returnedAt: Date.now() },
      showBackHint: false,
    });
  }

  function applyNavigationContext(targetPage) {
    const navContext = getNavigationContext();
    if (!navContext.from) return;
    const context = navContext.context || {};
    if (targetPage === "data-collection" && context.form) {
      updateCollectionState({ form: context.form });
    } else if (targetPage === "ai-generation" && context.form) {
      updateGenerationState({ form: context.form });
    } else if (targetPage === "publishing" && context.form) {
      updatePublishingState({ form: context.form });
    }
    if (context.workflowState) {
      if (context.workflowState.collectionState) {
        collectionState.value = {
          ...collectionState.value,
          ...context.workflowState.collectionState,
        };
      }
      if (context.workflowState.generationState) {
        generationState.value = {
          ...generationState.value,
          ...context.workflowState.generationState,
        };
      }
      if (context.workflowState.publishingState) {
        publishingState.value = {
          ...publishingState.value,
          ...context.workflowState.publishingState,
        };
      }
    }
  }

  // ==================== Actions - 快速操作 ====================

  function setQuickActions(actions) {
    quickActions.value = actions;
  }

  function addQuickAction(action) {
    quickActions.value.push(action);
  }

  function removeQuickAction(actionId) {
    const index = quickActions.value.findIndex(
      (a) => a.id === actionId || a === actionId,
    );
    if (index > -1) {
      quickActions.value.splice(index, 1);
    }
  }

  function setQuickActionPosition(position) {
    quickActionPosition.value = position;
  }

  // ==================== 持久化 ====================

  function persistWorkflowState() {
    try {
      const stateToSave = {
        workflowContext: workflowContext.value,
        workflowGuide: workflowGuide.value,
        savedAt: Date.now(),
      };
      localStorage.setItem(WORKFLOW_STORAGE_KEY, JSON.stringify(stateToSave));
    } catch (e) {
      log.warn("Failed to persist workflow state:", e);
    }
  }

  function restoreWorkflowState() {
    try {
      const savedState = localStorage.getItem(WORKFLOW_STORAGE_KEY);
      if (!savedState) return false;
      const parsed = JSON.parse(savedState);
      const expiryTime = WORKFLOW_EXPIRY_HOURS * 60 * 60 * 1000;
      if (Date.now() - parsed.savedAt > expiryTime) {
        localStorage.removeItem(WORKFLOW_STORAGE_KEY);
        return false;
      }
      if (parsed.workflowContext) {
        workflowContext.value = {
          ...workflowContext.value,
          ...parsed.workflowContext,
        };
      }
      if (parsed.workflowGuide) {
        workflowGuide.value = {
          ...workflowGuide.value,
          ...parsed.workflowGuide,
        };
      }
      return true;
    } catch (e) {
      log.warn("Failed to restore workflow state:", e);
      return false;
    }
  }

  function checkPendingWorkflow() {
    const restored = restoreWorkflowState();
    return restored && hasIncompleteWorkflow.value;
  }

  // ==================== 向后兼容：从子 Store 解构属性 ====================
  // 19 个消费者文件使用 useWorkflowStore()，需要在此暴露子 Store 的属性
  const {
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
    selectedCount,
    canUndo,
    canRedo,
    hasSelection,
  } = storeToRefs(selectionStore);

  const { lastDataChangeEvents, dataSyncVersion } = storeToRefs(eventBusStore);

  return {
    // State - 创作中心
    currentTab,
    pipelineCounts,
    selectedCollectionIds,
    selectedGenerationId,
    collectionState,
    generationState,
    publishingState,
    tabStateSnapshots,

    // State - 工作流上下文
    workflowContext,
    workflowGuide,

    // State - 导航/事件（含子 Store 委托）
    lastDataChangeEvents,
    dataSyncVersion,
    navigationContext,

    // State - 快速操作
    quickActions,
    quickActionPosition,

    // State - 选择/交互（委托 selectionStore）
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

    // Getters（委托 selectionStore）
    selectedCount,
    canUndo,
    canRedo,
    hasSelection,

    // Getters - 创作中心
    hasSelectedCollectionData,
    hasSelectedGenerationContent,
    isAnyOperationInProgress,
    currentTabState,
    hasPipelineErrors,
    totalPipelineCount,

    // Getters - 工作流上下文
    hasIncompleteWorkflow,
    suggestedNextStep,
    shouldShowWorkflowGuide,

    // Actions - 创作中心
    switchTab,
    switchTabByIndex,
    passDataToGeneration,
    passContentToPublishing,
    refreshPipelineCounts,
    updateCollectionState,
    updateGenerationState,
    updatePublishingState,
    clearCrossTabData,
    setCollectionKeyword,
    registerPrimaryAction,
    unregisterPrimaryAction,
    executePrimaryAction,

    // Actions - 工作流上下文管理
    savePageContext,
    getPageContext,
    clearPageContext,
    markStepCompleted,
    getNextStepSuggestion,
    clearWorkflowContext,
    updateCollectionContext,
    updateGenerationContext,
    updatePublishingContext,
    hideWorkflowGuide,
    showWorkflowGuide,

    // Actions - 事件广播（委托 eventBusStore）
    subscribeToDataChange: eventBusStore.subscribeToDataChange,
    broadcastDataChange: eventBusStore.broadcastDataChange,
    notifyCollectionComplete,
    notifyCollectionUpdate,
    notifyGenerationComplete,
    notifyGenerationUpdate,
    notifyPublishingComplete,
    notifyPublishingUpdate,
    getLastDataChangeEvent: eventBusStore.getLastDataChangeEvent,
    getDataSyncVersion: eventBusStore.getDataSyncVersion,
    clearAllEventListeners: eventBusStore.clearAllEventListeners,

    // Actions - 导航上下文
    setNavigationContext,
    getNavigationContext,
    clearNavigationContext,
    hasNavigationContext,
    prepareNavigateToFullPage,
    prepareReturnToCreationCenter,
    applyNavigationContext,

    // Actions - 持久化
    persistWorkflowState,
    restoreWorkflowState,
    checkPendingWorkflow,

    // Actions - 批量选择（委托 selectionStore）
    selectItem: selectionStore.selectItem,
    deselectItem: selectionStore.deselectItem,
    toggleItem: selectionStore.toggleItem,
    selectAll: selectionStore.selectAll,
    clearSelection: selectionStore.clearSelection,
    setSelectionMode: selectionStore.setSelectionMode,

    // Actions - 操作历史（委托 selectionStore）
    recordOperation: selectionStore.recordOperation,
    undo: selectionStore.undo,
    redo: selectionStore.redo,
    clearHistory: selectionStore.clearHistory,
    getHistory: selectionStore.getHistory,

    // Actions - 快捷键（委托 selectionStore）
    registerShortcut: selectionStore.registerShortcut,
    unregisterShortcut: selectionStore.unregisterShortcut,
    updateShortcut: selectionStore.updateShortcut,
    getShortcuts: selectionStore.getShortcuts,
    setShortcutsEnabled: selectionStore.setShortcutsEnabled,

    // Actions - 右键菜单（委托 selectionStore）
    showContextMenu: selectionStore.showContextMenu,
    hideContextMenu: selectionStore.hideContextMenu,

    // Actions - 拖拽（委托 selectionStore）
    startDrag: selectionStore.startDrag,
    endDrag: selectionStore.endDrag,

    // Actions - 快速操作
    setQuickActions,
    addQuickAction,
    removeQuickAction,
    setQuickActionPosition,
  };
});
