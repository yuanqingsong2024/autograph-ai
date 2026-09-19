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

// ==================== 类型定义 ====================
type TabName = "collection" | "generation" | "publishing" | "marketing";

interface TabSnapshot {
  scrollTop: number;
  timestamp: number;
}

interface CollectionItem {
  id: number;
  title: string;
  platform?: string;
  source?: string;
  status?: string;
  created_at?: string;
  relevance_score?: number;
  [key: string]: unknown;
}

interface CollectionState {
  isCollecting: boolean;
  lastCollectedAt: string | null;
  selectedIds: Array<string | number>;
  recentItems?: CollectionItem[];
  form: {
    keyword: string;
    platform: string;
    [key: string]: unknown;
  };
}

interface GenerationState {
  isGenerating: boolean;
  lastGeneratedAt: string | null;
  form: Record<string, unknown>;
}

export interface TopicDraftSeed {
  sourceTopic: Record<string, unknown>;
  suggestedTitle: string;
  summary: string;
  keywords: string[];
  geoSuggestions: string[];
  generatedContent?: string;
}

interface PublishingState {
  isPublishing: boolean;
  lastPublishedAt: string | null;
  form: Record<string, unknown>;
}

interface WorkflowContext {
  lastCompletedStep: TabName | null;
  pendingData: unknown[];
  sourcePageContext: Record<string, { savedAt: number; [key: string]: unknown }>;
  collection: {
    selectedPlatforms: string[];
    keywords: string[];
    lastCollectedIds: Array<string | number>;
    collectedCount: number;
  };
  generation: {
    sourceDataIds: Array<string | number>;
    contentType: string;
    generatedContentId: string | number | null;
    generatedCount: number;
  };
  publishing: {
    contentId: string | number | null;
    selectedPlatforms: string[];
    publishedCount: number;
  };
  createdAt: string | null;
  updatedAt: string | null;
}

interface WorkflowGuide {
  showNextStepHint: boolean;
  nextStep: TabName | null;
  completedSteps: TabName[];
  highlightedTab: TabName | null;
}

interface NavigationContext {
  from: string | null;
  fromTab: TabName | null;
  context: Record<string, unknown>;
  showBackHint: boolean;
  navigatedAt: number | null;
}

interface QuickAction {
  id: string;
  label?: string;
  icon?: string;
  tooltip?: string;
  action?: (() => void | Promise<void>);
  disabled?: boolean;
  [key: string]: unknown;
}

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
  const currentTab = ref<TabName>("collection");

  const pipelineCounts = ref({
    collection: 0,
    generation: 0,
    publishing: 0,
  });

  const selectedCollectionIds = ref<Array<string | number>>([]);
  const selectedGenerationId = ref<string | number | null>(null);

  const collectionState = ref<CollectionState>({
    isCollecting: false,
    lastCollectedAt: null,
    selectedIds: [],
    form: {
      keyword: "",
      platform: "weibo",
    },
  });

  const generationState = ref<GenerationState>({
    isGenerating: false,
    lastGeneratedAt: null,
    form: {},
  });

  const topicDraftSeed = ref<TopicDraftSeed | null>(null);

  const publishingState = ref<PublishingState>({
    isPublishing: false,
    lastPublishedAt: null,
    form: {},
  });

  const tabStateSnapshots = ref<Record<TabName, TabSnapshot | null>>({
    collection: null,
    generation: null,
    publishing: null,
    marketing: null,
  });

  // ==================== 工作流上下文状态 ====================
  const workflowContext = ref<WorkflowContext>({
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
  const workflowGuide = ref<WorkflowGuide>({
    showNextStepHint: false,
    nextStep: null,
    completedSteps: [],
    highlightedTab: null,
  });

  // 导航上下文
  const navigationContext = ref<NavigationContext>({
    from: null,
    fromTab: null,
    context: {},
    showBackHint: false,
    navigatedAt: null,
  });

  // 快速操作
  const quickActions = ref<QuickAction[]>([]);
  const quickActionPosition = ref<string>("bottom-right");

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

  function switchTab(tab: TabName) {
    if (!["collection", "generation", "publishing", "marketing"].includes(tab)) return;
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

  function switchTabByIndex(tabIndex: number) {
    const tabs: TabName[] = ["collection", "generation", "publishing", "marketing"];
    if (tabIndex >= 1 && tabIndex <= tabs.length) {
      switchTab(tabs[tabIndex - 1]);
    }
  }

  function setTopicDraftSeed(seed: TopicDraftSeed) {
    topicDraftSeed.value = seed;
  }

  function consumeTopicDraftSeed() {
    const seed = topicDraftSeed.value;
    topicDraftSeed.value = null;
    return seed;
  }

  function passDataToGeneration(ids: Array<string | number>, autoSwitch = true) {
    // 添加边界检查：确保 ids 是有效数组
    if (!Array.isArray(ids) || ids.length === 0) {
      log.warn("passDataToGeneration: Invalid ids array");
      return;
    }
    
    selectedCollectionIds.value = [...ids]; // 创建新数组避免引用问题
    generationState.value.form = {
      ...generationState.value.form,
      sourceDataIds: [...ids],
    };
    if (autoSwitch) {
      switchTab("generation");
    }
  }

  function passContentToPublishing(contentId: string | number, autoSwitch = true) {
    // 添加边界检查：确保 contentId 有效
    if (contentId === null || contentId === undefined) {
      log.warn("passContentToPublishing: Invalid contentId");
      return;
    }
    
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

  function updateCollectionState(state: Partial<CollectionState>) {
    // 边界检查：确保 state 是有效对象
    if (!state || typeof state !== "object") {
      log.warn("updateCollectionState: Invalid state");
      return;
    }
    collectionState.value = { ...collectionState.value, ...state };
  }

  function updateGenerationState(state: Partial<GenerationState>) {
    // 边界检查：确保 state 是有效对象
    if (!state || typeof state !== "object") {
      log.warn("updateGenerationState: Invalid state");
      return;
    }
    generationState.value = { ...generationState.value, ...state };
  }

  function updatePublishingState(state: Partial<PublishingState>) {
    // 边界检查：确保 state 是有效对象
    if (!state || typeof state !== "object") {
      log.warn("updatePublishingState: Invalid state");
      return;
    }
    publishingState.value = { ...publishingState.value, ...state };
  }

  function clearCrossTabData() {
    selectedCollectionIds.value = [];
    selectedGenerationId.value = null;
  }

  function setCollectionKeyword(keyword: string, platform: string | null = null) {
    collectionState.value.form.keyword = keyword;
    if (platform) {
      collectionState.value.form.platform = platform;
    }
    switchTab("collection");
  }

  // 主要操作回调函数
  const primaryActionCallbacks = ref<Record<TabName, (() => void) | null>>({
    collection: null,
    generation: null,
    publishing: null,
    marketing: null,
  });

  function registerPrimaryAction(tab: TabName, callback: () => void) {
    if (["collection", "generation", "publishing", "marketing"].includes(tab)) {
      primaryActionCallbacks.value[tab] = callback;
    }
  }

  function unregisterPrimaryAction(tab: TabName) {
    if (["collection", "generation", "publishing", "marketing"].includes(tab)) {
      primaryActionCallbacks.value[tab] = null;
    }
  }

  function executePrimaryAction(tab: TabName | null = null, ...args: unknown[]) {
    const targetTab = tab || currentTab.value;
    const callback = primaryActionCallbacks.value[targetTab];
    if (callback && typeof callback === "function") {
      (callback as (...a: unknown[]) => void)(...args);
      return true;
    } else {
      log.warn(`No primary action registered for tab: ${targetTab}`);
      return false;
    }
  }

  // ==================== Actions - 工作流上下文管理 ====================

  function savePageContext(page: string, context: Record<string, unknown>) {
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

  function getPageContext(page: string) {
    if (!page) return null;
    return workflowContext.value.sourcePageContext[page] || null;
  }

  function clearPageContext(page: string | null = null) {
    if (page) {
      delete workflowContext.value.sourcePageContext[page];
    } else {
      workflowContext.value.sourcePageContext = {};
    }
    workflowContext.value.updatedAt = new Date().toISOString();
    persistWorkflowState();
  }

  function markStepCompleted(step: TabName) {
    const validSteps: TabName[] = ["collection", "generation", "publishing"];
    if (!validSteps.includes(step)) {
      log.warn("markStepCompleted: Invalid step");
      return;
    }
    workflowContext.value.lastCompletedStep = step;
    workflowContext.value.updatedAt = new Date().toISOString();
    if (!workflowGuide.value.completedSteps.includes(step)) {
      workflowGuide.value.completedSteps.push(step);
    }
    const nextStepMap: Record<TabName, TabName | null> = {
      collection: "generation",
      generation: "publishing",
      publishing: null,
      marketing: null,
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

  function updateCollectionContext(context: Partial<WorkflowContext["collection"]>) {
    workflowContext.value.collection = {
      ...workflowContext.value.collection,
      ...context,
    };
    workflowContext.value.updatedAt = new Date().toISOString();
    persistWorkflowState();
  }

  function updateGenerationContext(context: Partial<WorkflowContext["generation"]>) {
    workflowContext.value.generation = {
      ...workflowContext.value.generation,
      ...context,
    };
    workflowContext.value.updatedAt = new Date().toISOString();
    persistWorkflowState();
  }

  function updatePublishingContext(context: Partial<WorkflowContext["publishing"]>) {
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

  function showWorkflowGuide(nextStep: TabName) {
    if (["collection", "generation", "publishing"].includes(nextStep)) {
      workflowGuide.value.showNextStepHint = true;
      workflowGuide.value.nextStep = nextStep;
      workflowGuide.value.highlightedTab = nextStep;
    }
  }

  // ==================== Actions - 事件通知（委托 eventBusStore） ====================

  function notifyCollectionComplete(result: {
    ids?: Array<string | number>;
    count?: number;
  }) {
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

  function notifyCollectionUpdate(data: unknown) {
    eventBusStore.broadcastDataChange(
      DATA_CHANGE_EVENTS.COLLECTION_UPDATE,
      data,
    );
  }

  function notifyGenerationComplete(result: {
    id?: string | number | null;
  }) {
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

  function notifyGenerationUpdate(data: unknown) {
    eventBusStore.broadcastDataChange(
      DATA_CHANGE_EVENTS.GENERATION_UPDATE,
      data,
    );
  }

  function notifyPublishingComplete(result: { successCount?: number }) {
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

  function notifyPublishingUpdate(data: unknown) {
    eventBusStore.broadcastDataChange(
      DATA_CHANGE_EVENTS.PUBLISHING_UPDATE,
      data,
    );
  }

  // ==================== Actions - 导航上下文 ====================

  function setNavigationContext(params: {
    from?: string | null;
    fromTab?: TabName | null;
    context?: Record<string, unknown>;
    showBackHint?: boolean;
  }) {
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

  function prepareNavigateToFullPage(
    targetPage: string,
    context: Record<string, unknown> = {},
  ) {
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

  function prepareReturnToCreationCenter(
    sourcePage: string,
    result: Record<string, unknown> = {},
  ) {
    setNavigationContext({
      from: sourcePage,
      fromTab: null,
      context: { result, returnedAt: Date.now() },
      showBackHint: false,
    });
  }

  function applyNavigationContext(targetPage: string) {
    const navContext = getNavigationContext();
    if (!navContext.from) return;
    const context = (navContext.context || {}) as Record<string, any>;
    const form = context.form;
    if (targetPage === "data-collection" && form) {
      updateCollectionState({ form });
    } else if (targetPage === "ai-generation" && form) {
      updateGenerationState({ form });
    } else if (targetPage === "publishing" && form) {
      updatePublishingState({ form });
    }
    const workflowState = context.workflowState as
      | {
          collectionState?: Partial<CollectionState>;
          generationState?: Partial<GenerationState>;
          publishingState?: Partial<PublishingState>;
        }
      | undefined;
    if (workflowState) {
      if (workflowState.collectionState) {
        collectionState.value = {
          ...collectionState.value,
          ...workflowState.collectionState,
        };
      }
      if (workflowState.generationState) {
        generationState.value = {
          ...generationState.value,
          ...workflowState.generationState,
        };
      }
      if (workflowState.publishingState) {
        publishingState.value = {
          ...publishingState.value,
          ...workflowState.publishingState,
        };
      }
    }
  }

  // ==================== Actions - 快速操作 ====================

  function setQuickActions(actions: QuickAction[]) {
    quickActions.value = actions;
  }

  function addQuickAction(action: QuickAction) {
    quickActions.value.push(action);
  }

  function removeQuickAction(actionId: string) {
    const index = quickActions.value.findIndex(
      (a) => a.id === actionId || a.id === actionId,
    );
    if (index > -1) {
      quickActions.value.splice(index, 1);
    }
  }

  function setQuickActionPosition(position: string) {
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
      const serialized = JSON.stringify(stateToSave);
      // 检查序列化后的大小，避免超出 localStorage 限制
      if (serialized.length > 5 * 1024 * 1024) { // 5MB limit
        log.warn("Workflow state too large, skipping persist:", serialized.length);
        return;
      }
      localStorage.setItem(WORKFLOW_STORAGE_KEY, serialized);
    } catch (e) {
      // 处理 quota exceeded 错误
      if (e instanceof Error && e.name === "QuotaExceededError") {
        log.warn("LocalStorage quota exceeded, clearing old data");
        try {
          localStorage.removeItem(WORKFLOW_STORAGE_KEY);
        } catch {
          // ignore
        }
      } else {
        log.warn("Failed to persist workflow state:", e);
      }
    }
  }

  function restoreWorkflowState() {
    try {
      const savedState = localStorage.getItem(WORKFLOW_STORAGE_KEY);
      if (!savedState) return false;
      
      // 解析前检查是否为有效 JSON
      let parsed: any;
      try {
        parsed = JSON.parse(savedState);
      } catch {
        log.warn("Invalid JSON in workflow state, clearing");
        localStorage.removeItem(WORKFLOW_STORAGE_KEY);
        return false;
      }
      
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
    topicDraftSeed,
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
    setTopicDraftSeed,
    consumeTopicDraftSeed,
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
