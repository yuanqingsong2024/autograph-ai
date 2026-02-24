import { defineStore } from "pinia";
import { ref, computed, watch } from "vue";
import api from "@/api";

// localStorage key for workflow state persistence
const WORKFLOW_STORAGE_KEY = "autograph_workflow_state";
const WORKFLOW_EXPIRY_HOURS = 24;

// Event types for data change broadcasting - Requirements 2.1, 2.2
const DATA_CHANGE_EVENTS = {
  COLLECTION_COMPLETE: "collection:complete",
  COLLECTION_UPDATE: "collection:update",
  GENERATION_COMPLETE: "generation:complete",
  GENERATION_UPDATE: "generation:update",
  PUBLISHING_COMPLETE: "publishing:complete",
  PUBLISHING_UPDATE: "publishing:update",
  WORKFLOW_STEP_COMPLETE: "workflow:step:complete",
  CONTEXT_UPDATE: "context:update",
};

/**
 * Workflow Store - 工作流状态管理
 * 管理快速操作、批量选择、操作历史、快捷键等状态
 * 以及创作中心的标签页状态和数据流转
 */
export const useWorkflowStore = defineStore("workflow", () => {
  // ==================== 创作中心状态 ====================
  // 当前标签页
  const currentTab = ref("collection"); // 'collection' | 'generation' | 'publishing'

  // 管道计数
  const pipelineCounts = ref({
    collected: 0,
    generated: 0,
    published: 0,
    errors: 0,
  });

  // 跨标签页传递的数据
  const selectedCollectionIds = ref([]);
  const selectedGenerationId = ref(null);

  // 各标签页状态 - 按设计文档 WorkflowState 接口定义
  const collectionState = ref({
    form: {
      platform: "",
      keyword: "",
      count: 10,
      filters: {},
    },
    isCollecting: false,
    recentItems: [],
    selectedIds: [],
  });

  const generationState = ref({
    form: {
      dataSource: [],
      contentType: "",
      model: "",
      options: {},
    },
    isGenerating: false,
    currentResult: null,
    recentItems: [],
  });

  const publishingState = ref({
    form: {
      contentId: null,
      platforms: [],
      scheduleTime: null,
      options: {},
    },
    isPublishing: false,
    platformProgress: {},
    recentItems: [],
  });

  // 标签页状态快照（用于状态保持）
  const tabStateSnapshots = ref({
    collection: null,
    generation: null,
    publishing: null,
  });

  // ==================== 工作流上下文状态 (Requirements 2.3, 2.4) ====================
  /**
   * 工作流上下文 - 存储跨页面传递的工作流数据
   * 用于创作中心与独立页面之间的数据同步
   */
  const workflowContext = ref({
    // 最后完成的步骤
    lastCompletedStep: null, // 'collection' | 'generation' | 'publishing' | null
    // 待处理的数据
    pendingData: [],
    // 来源页面的上下文
    sourcePageContext: {},
    // 采集阶段上下文
    collection: {
      selectedPlatforms: [],
      keywords: [],
      lastCollectedIds: [],
      collectedCount: 0,
    },
    // 生成阶段上下文
    generation: {
      sourceDataIds: [],
      contentType: "",
      generatedContentId: null,
      generatedCount: 0,
    },
    // 发布阶段上下文
    publishing: {
      contentId: null,
      selectedPlatforms: [],
      publishedCount: 0,
    },
    // 时间戳
    createdAt: null,
    updatedAt: null,
  });

  /**
   * 工作流引导状态 - 存储工作流引导相关状态
   * 用于显示下一步提示和高亮
   */
  const workflowGuide = ref({
    // 是否显示下一步提示
    showNextStepHint: false,
    // 下一步建议
    nextStep: null, // 'collection' | 'generation' | 'publishing' | null
    // 已完成的步骤列表
    completedSteps: [],
    // 高亮的Tab
    highlightedTab: null,
  });

  // ==================== 数据变更事件广播系统 (Requirements 2.1, 2.2) ====================
  /**
   * 事件监听器存储
   * 用于Tab和独立页面监听数据变更事件
   */
  const eventListeners = ref(new Map());

  /**
   * 最近的数据变更事件
   * 用于新订阅者获取最新状态
   */
  const lastDataChangeEvents = ref({
    collection: null,
    generation: null,
    publishing: null,
  });

  /**
   * 数据同步版本号
   * 用于检测数据是否已更新
   */
  const dataSyncVersion = ref({
    collection: 0,
    generation: 0,
    publishing: 0,
  });

  // ==================== 页面跳转上下文 (Requirements 2.3, 4.6) ====================
  /**
   * 页面导航参数
   * 用于创作中心与独立页面之间的上下文传递
   */
  const navigationContext = ref({
    // 来源页面
    from: null, // 'creation-center' | 'data-collection' | 'ai-generation' | 'publishing'
    // 来源Tab（如果从创作中心跳转）
    fromTab: null,
    // 携带的上下文数据
    context: {},
    // 是否显示返回提示
    showBackHint: false,
    // 导航时间戳
    navigatedAt: null,
  });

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

  // ==================== Getters - 创作中心 ====================

  /**
   * 是否有选中的采集数据（用于启用"发送到生成"按钮）
   */
  const hasSelectedCollectionData = computed(() => {
    return (
      selectedCollectionIds.value.length > 0 ||
      collectionState.value.selectedIds?.length > 0
    );
  });

  /**
   * 是否有选中的生成内容（用于启用"发送到发布"按钮）
   */
  const hasSelectedGenerationContent = computed(() => {
    return selectedGenerationId.value !== null;
  });

  /**
   * 是否正在进行任何操作
   */
  const isAnyOperationInProgress = computed(() => {
    return (
      collectionState.value.isCollecting ||
      generationState.value.isGenerating ||
      publishingState.value.isPublishing
    );
  });

  /**
   * 获取当前标签页状态
   */
  const currentTabState = computed(() => {
    switch (currentTab.value) {
      case "collection":
        return collectionState.value;
      case "generation":
        return generationState.value;
      case "publishing":
        return publishingState.value;
      default:
        return null;
    }
  });

  /**
   * 管道是否有错误
   */
  const hasPipelineErrors = computed(() => pipelineCounts.value.errors > 0);

  /**
   * 获取管道总数
   */
  const totalPipelineCount = computed(() => {
    return (
      pipelineCounts.value.collected +
      pipelineCounts.value.generated +
      pipelineCounts.value.published
    );
  });

  // ==================== Getters - 工作流上下文 ====================

  /**
   * 是否有未完成的工作流
   */
  const hasIncompleteWorkflow = computed(() => {
    return (
      workflowContext.value.lastCompletedStep !== null &&
      workflowContext.value.lastCompletedStep !== "publishing"
    );
  });

  /**
   * 获取建议的下一步
   */
  const suggestedNextStep = computed(() => {
    const lastStep = workflowContext.value.lastCompletedStep;
    if (lastStep === "collection") return "generation";
    if (lastStep === "generation") return "publishing";
    return null;
  });

  /**
   * 是否应该显示工作流引导
   */
  const shouldShowWorkflowGuide = computed(() => {
    return (
      workflowGuide.value.showNextStepHint &&
      workflowGuide.value.nextStep !== null
    );
  });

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
      id: `op_${Date.now()}_${Math.random().toString(36).slice(2, 11)}`,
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

  // ==================== Actions - 创作中心 ====================

  /**
   * 切换标签页（带状态保持）
   * 切换前保存当前标签页状态，切换后恢复目标标签页状态
   */
  function switchTab(tab) {
    const validTabs = ["collection", "generation", "publishing"];
    if (!validTabs.includes(tab)) {
      return;
    }

    // 保存当前标签页状态快照
    const currentTabValue = currentTab.value;
    if (currentTabValue === "collection") {
      tabStateSnapshots.value.collection = JSON.parse(
        JSON.stringify(collectionState.value),
      );
    } else if (currentTabValue === "generation") {
      tabStateSnapshots.value.generation = JSON.parse(
        JSON.stringify(generationState.value),
      );
    } else if (currentTabValue === "publishing") {
      tabStateSnapshots.value.publishing = JSON.parse(
        JSON.stringify(publishingState.value),
      );
    }

    // 切换到新标签页
    currentTab.value = tab;

    // 恢复目标标签页状态（如果有快照）
    if (tab === "collection" && tabStateSnapshots.value.collection) {
      collectionState.value = {
        ...collectionState.value,
        ...tabStateSnapshots.value.collection,
      };
    } else if (tab === "generation" && tabStateSnapshots.value.generation) {
      generationState.value = {
        ...generationState.value,
        ...tabStateSnapshots.value.generation,
      };
    } else if (tab === "publishing" && tabStateSnapshots.value.publishing) {
      publishingState.value = {
        ...publishingState.value,
        ...tabStateSnapshots.value.publishing,
      };
    }
  }

  /**
   * 通过键盘快捷键切换标签页
   * @param {number} tabIndex - 标签页索引 (1, 2, 3)
   */
  function switchTabByIndex(tabIndex) {
    const tabs = ["collection", "generation", "publishing"];
    if (tabIndex >= 1 && tabIndex <= 3) {
      switchTab(tabs[tabIndex - 1]);
    }
  }

  /**
   * 传递数据到生成标签页
   * 自动填充数据源选择并可选择性切换到生成标签页
   * @param {string[]} ids - 选中的采集数据ID列表
   * @param {boolean} autoSwitch - 是否自动切换到生成标签页
   */
  function passDataToGeneration(ids, autoSwitch = true) {
    if (!Array.isArray(ids)) {
      ids = [ids];
    }
    selectedCollectionIds.value = [...ids];
    generationState.value.form.dataSource = [...ids];

    if (autoSwitch) {
      switchTab("generation");
    }
  }

  /**
   * 传递内容到发布标签页
   * 自动选择内容并可选择性切换到发布标签页
   * @param {string} contentId - 生成的内容ID
   * @param {boolean} autoSwitch - 是否自动切换到发布标签页
   */
  function passContentToPublishing(contentId, autoSwitch = true) {
    selectedGenerationId.value = contentId;
    publishingState.value.form.contentId = contentId;

    if (autoSwitch) {
      switchTab("publishing");
    }
  }

  /**
   * 刷新管道计数 - 从API获取真实数据
   */
  async function refreshPipelineCounts() {
    try {
      // 并行获取各项统计数据
      const [collectionRes, generationRes, publishingRes] =
        await Promise.allSettled([
          api.dataCollection.getList({ page: 1, size: 1 }),
          api.aiGeneration.getList({ page: 1, size: 1 }),
          api.publishing.getList({ page: 1, size: 1 }),
        ]);

      // 处理采集统计
      let collected = 0;
      if (collectionRes.status === "fulfilled" && collectionRes.value) {
        const data = collectionRes.value.data || collectionRes.value;
        collected = data.total || data.items?.length || 0;
      }

      // 处理生成统计
      let generated = 0;
      if (generationRes.status === "fulfilled" && generationRes.value) {
        const data = generationRes.value.data || generationRes.value;
        generated = data.total || data.items?.length || 0;
      }

      // 处理发布统计
      let published = 0;
      if (publishingRes.status === "fulfilled" && publishingRes.value) {
        const data = publishingRes.value.data || publishingRes.value;
        published = data.total || data.items?.length || 0;
      }

      pipelineCounts.value = {
        collected,
        generated,
        published,
        errors: 0,
      };
    } catch (error) {
      console.error("刷新管道计数失败:", error);
      // 保持当前值不变
    }
  }

  /**
   * 更新采集状态
   */
  function updateCollectionState(state) {
    collectionState.value = { ...collectionState.value, ...state };
  }

  /**
   * 更新生成状态
   */
  function updateGenerationState(state) {
    generationState.value = { ...generationState.value, ...state };
  }

  /**
   * 更新发布状态
   */
  function updatePublishingState(state) {
    publishingState.value = { ...publishingState.value, ...state };
  }

  /**
   * 清除跨标签页数据
   */
  function clearCrossTabData() {
    selectedCollectionIds.value = [];
    selectedGenerationId.value = null;
  }

  /**
   * 设置采集关键词（从热门话题点击）
   * Requirements 7.3: 点击将话题关键词填充到采集表单
   * @param {string} keyword - 关键词
   * @param {string} platform - 平台（可选）
   */
  function setCollectionKeyword(keyword, platform = null) {
    collectionState.value.form.keyword = keyword;
    if (platform) {
      collectionState.value.form.platform = platform;
    }
    // 切换到采集标签页
    switchTab("collection");
  }

  // 主要操作回调函数（由各标签页组件注册）
  const primaryActionCallbacks = ref({
    collection: null,
    generation: null,
    publishing: null,
  });

  /**
   * 注册主要操作回调 (需求 4.5)
   * 由各标签页组件在挂载时调用
   * @param {string} tab - 标签页名称
   * @param {Function} callback - 主要操作回调函数
   */
  function registerPrimaryAction(tab, callback) {
    if (["collection", "generation", "publishing"].includes(tab)) {
      primaryActionCallbacks.value[tab] = callback;
    }
  }

  /**
   * 注销主要操作回调
   * 由各标签页组件在卸载时调用
   * @param {string} tab - 标签页名称
   */
  function unregisterPrimaryAction(tab) {
    if (["collection", "generation", "publishing"].includes(tab)) {
      primaryActionCallbacks.value[tab] = null;
    }
  }

  /**
   * 执行当前标签页的主要操作 (需求 4.5)
   * 响应 Ctrl+Enter 快捷键
   * @param {string} tab - 标签页名称（可选，默认使用当前标签页）
   * @param {...any} args - 传递给回调函数的参数
   * @returns {boolean} 是否成功执行了回调
   */
  function executePrimaryAction(tab = null, ...args) {
    const targetTab = tab || currentTab.value;
    const callback = primaryActionCallbacks.value[targetTab];

    if (callback && typeof callback === "function") {
      callback(...args);
      return true;
    } else {
      console.warn(`No primary action registered for tab: ${targetTab}`);
      return false;
    }
  }

  // ==================== Actions - 工作流上下文管理 (Requirements 2.3, 2.4) ====================

  /**
   * 保存页面上下文
   * 用于从创作中心跳转到独立页面时传递上下文
   * @param {string} page - 页面标识 ('data-collection' | 'ai-generation' | 'publishing')
   * @param {object} context - 上下文数据
   */
  function savePageContext(page, context) {
    if (!page || typeof context !== "object") {
      console.warn("savePageContext: Invalid parameters");
      return;
    }

    workflowContext.value.sourcePageContext[page] = {
      ...context,
      savedAt: Date.now(),
    };
    workflowContext.value.updatedAt = new Date().toISOString();

    // 持久化到 localStorage
    persistWorkflowState();
  }

  /**
   * 获取页面上下文
   * 用于独立页面读取从创作中心传递的上下文
   * @param {string} page - 页面标识
   * @returns {object|null} 上下文数据
   */
  function getPageContext(page) {
    if (!page) {
      return null;
    }
    return workflowContext.value.sourcePageContext[page] || null;
  }

  /**
   * 清除页面上下文
   * @param {string} page - 页面标识（可选，不传则清除所有）
   */
  function clearPageContext(page = null) {
    if (page) {
      delete workflowContext.value.sourcePageContext[page];
    } else {
      workflowContext.value.sourcePageContext = {};
    }
    workflowContext.value.updatedAt = new Date().toISOString();
    persistWorkflowState();
  }

  /**
   * 标记步骤完成
   * @param {string} step - 步骤名称 ('collection' | 'generation' | 'publishing')
   */
  function markStepCompleted(step) {
    const validSteps = ["collection", "generation", "publishing"];
    if (!validSteps.includes(step)) {
      console.warn("markStepCompleted: Invalid step");
      return;
    }

    workflowContext.value.lastCompletedStep = step;
    workflowContext.value.updatedAt = new Date().toISOString();

    // 更新已完成步骤列表
    if (!workflowGuide.value.completedSteps.includes(step)) {
      workflowGuide.value.completedSteps.push(step);
    }

    // 设置下一步建议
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

  /**
   * 获取下一步建议
   * @returns {string|null} 下一步名称
   */
  function getNextStepSuggestion() {
    return workflowGuide.value.nextStep;
  }

  /**
   * 清除工作流上下文
   * 重置所有工作流相关状态
   */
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

    // 清除持久化数据
    try {
      localStorage.removeItem(WORKFLOW_STORAGE_KEY);
    } catch (e) {
      console.warn("Failed to clear workflow state from localStorage:", e);
    }
  }

  /**
   * 更新采集阶段上下文
   * @param {object} context - 采集上下文数据
   */
  function updateCollectionContext(context) {
    workflowContext.value.collection = {
      ...workflowContext.value.collection,
      ...context,
    };
    workflowContext.value.updatedAt = new Date().toISOString();
    persistWorkflowState();
  }

  /**
   * 更新生成阶段上下文
   * @param {object} context - 生成上下文数据
   */
  function updateGenerationContext(context) {
    workflowContext.value.generation = {
      ...workflowContext.value.generation,
      ...context,
    };
    workflowContext.value.updatedAt = new Date().toISOString();
    persistWorkflowState();
  }

  /**
   * 更新发布阶段上下文
   * @param {object} context - 发布上下文数据
   */
  function updatePublishingContext(context) {
    workflowContext.value.publishing = {
      ...workflowContext.value.publishing,
      ...context,
    };
    workflowContext.value.updatedAt = new Date().toISOString();
    persistWorkflowState();
  }

  /**
   * 隐藏工作流引导提示
   */
  function hideWorkflowGuide() {
    workflowGuide.value.showNextStepHint = false;
    workflowGuide.value.highlightedTab = null;
  }

  /**
   * 显示工作流引导提示
   * @param {string} nextStep - 下一步名称
   */
  function showWorkflowGuide(nextStep) {
    if (["collection", "generation", "publishing"].includes(nextStep)) {
      workflowGuide.value.showNextStepHint = true;
      workflowGuide.value.nextStep = nextStep;
      workflowGuide.value.highlightedTab = nextStep;
    }
  }

  // ==================== 数据变更事件广播 (Requirements 2.1, 2.2) ====================

  /**
   * 订阅数据变更事件
   * Tab和独立页面可以通过此方法监听数据变更
   * @param {string} eventType - 事件类型
   * @param {Function} callback - 回调函数
   * @returns {Function} 取消订阅函数
   */
  function subscribeToDataChange(eventType, callback) {
    if (!eventListeners.value.has(eventType)) {
      eventListeners.value.set(eventType, new Set());
    }
    eventListeners.value.get(eventType).add(callback);

    // 返回取消订阅函数
    return () => {
      const listeners = eventListeners.value.get(eventType);
      if (listeners) {
        listeners.delete(callback);
      }
    };
  }

  /**
   * 广播数据变更事件
   * 当数据发生变化时调用此方法通知所有订阅者
   * @param {string} eventType - 事件类型
   * @param {object} data - 事件数据
   */
  function broadcastDataChange(eventType, data) {
    const eventData = {
      type: eventType,
      data,
      timestamp: Date.now(),
    };

    // 更新最近事件记录
    const category = eventType.split(":")[0];
    if (["collection", "generation", "publishing"].includes(category)) {
      lastDataChangeEvents.value[category] = eventData;
      dataSyncVersion.value[category]++;
    }

    // 通知所有订阅者
    const listeners = eventListeners.value.get(eventType);
    if (listeners) {
      listeners.forEach((callback) => {
        try {
          callback(eventData);
        } catch (error) {
          console.error("Error in data change listener:", error);
        }
      });
    }

    // 同时广播通用事件
    const allListeners = eventListeners.value.get("*");
    if (allListeners) {
      allListeners.forEach((callback) => {
        try {
          callback(eventData);
        } catch (error) {
          console.error("Error in wildcard listener:", error);
        }
      });
    }
  }

  /**
   * 通知采集完成
   * @param {object} result - 采集结果数据
   */
  function notifyCollectionComplete(result) {
    broadcastDataChange(DATA_CHANGE_EVENTS.COLLECTION_COMPLETE, result);

    // 更新工作流上下文
    updateCollectionContext({
      lastCollectedIds: result.ids || [],
      collectedCount:
        (workflowContext.value.collection.collectedCount || 0) +
        (result.count || 0),
    });

    // 标记步骤完成
    markStepCompleted("collection");
  }

  /**
   * 通知采集数据更新
   * @param {object} data - 更新的数据
   */
  function notifyCollectionUpdate(data) {
    broadcastDataChange(DATA_CHANGE_EVENTS.COLLECTION_UPDATE, data);
  }

  /**
   * 通知生成完成
   * @param {object} result - 生成结果数据
   */
  function notifyGenerationComplete(result) {
    broadcastDataChange(DATA_CHANGE_EVENTS.GENERATION_COMPLETE, result);

    // 更新工作流上下文
    updateGenerationContext({
      generatedContentId: result.id || null,
      generatedCount:
        (workflowContext.value.generation.generatedCount || 0) + 1,
    });

    // 标记步骤完成
    markStepCompleted("generation");
  }

  /**
   * 通知生成数据更新
   * @param {object} data - 更新的数据
   */
  function notifyGenerationUpdate(data) {
    broadcastDataChange(DATA_CHANGE_EVENTS.GENERATION_UPDATE, data);
  }

  /**
   * 通知发布完成
   * @param {object} result - 发布结果数据
   */
  function notifyPublishingComplete(result) {
    broadcastDataChange(DATA_CHANGE_EVENTS.PUBLISHING_COMPLETE, result);

    // 更新工作流上下文
    updatePublishingContext({
      publishedCount:
        (workflowContext.value.publishing.publishedCount || 0) +
        (result.successCount || 1),
    });

    // 标记步骤完成
    markStepCompleted("publishing");
  }

  /**
   * 通知发布数据更新
   * @param {object} data - 更新的数据
   */
  function notifyPublishingUpdate(data) {
    broadcastDataChange(DATA_CHANGE_EVENTS.PUBLISHING_UPDATE, data);
  }

  /**
   * 获取最近的数据变更事件
   * @param {string} category - 类别 ('collection' | 'generation' | 'publishing')
   * @returns {object|null} 最近的事件数据
   */
  function getLastDataChangeEvent(category) {
    return lastDataChangeEvents.value[category] || null;
  }

  /**
   * 获取数据同步版本号
   * @param {string} category - 类别
   * @returns {number} 版本号
   */
  function getDataSyncVersion(category) {
    return dataSyncVersion.value[category] || 0;
  }

  /**
   * 清除所有事件监听器
   */
  function clearAllEventListeners() {
    eventListeners.value.clear();
  }

  // ==================== 页面跳转上下文传递 (Requirements 2.3, 4.6) ====================

  /**
   * 设置导航上下文
   * 在跳转前调用，保存当前上下文供目标页面使用
   * @param {object} params - 导航参数
   */
  function setNavigationContext(params) {
    navigationContext.value = {
      from: params.from || null,
      fromTab: params.fromTab || null,
      context: params.context || {},
      showBackHint: params.showBackHint !== false,
      navigatedAt: Date.now(),
    };

    // 同时保存到页面上下文
    if (params.from && params.context) {
      savePageContext(params.from, params.context);
    }

    // 广播上下文更新事件
    broadcastDataChange(
      DATA_CHANGE_EVENTS.CONTEXT_UPDATE,
      navigationContext.value,
    );
  }

  /**
   * 获取导航上下文
   * 目标页面调用此方法获取传递的上下文
   * @returns {object} 导航上下文
   */
  function getNavigationContext() {
    return { ...navigationContext.value };
  }

  /**
   * 清除导航上下文
   * 目标页面处理完上下文后调用
   */
  function clearNavigationContext() {
    navigationContext.value = {
      from: null,
      fromTab: null,
      context: {},
      showBackHint: false,
      navigatedAt: null,
    };
  }

  /**
   * 检查是否有待处理的导航上下文
   * @returns {boolean} 是否有上下文
   */
  function hasNavigationContext() {
    return (
      navigationContext.value.from !== null &&
      navigationContext.value.navigatedAt !== null
    );
  }

  /**
   * 准备跳转到独立页面
   * 从创作中心跳转到独立页面时调用
   * @param {string} targetPage - 目标页面 ('data-collection' | 'ai-generation' | 'publishing')
   * @param {object} context - 要传递的上下文数据
   */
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

  /**
   * 准备返回创作中心
   * 从独立页面返回创作中心时调用
   * @param {string} sourcePage - 来源页面
   * @param {object} result - 操作结果数据
   */
  function prepareReturnToCreationCenter(sourcePage, result = {}) {
    setNavigationContext({
      from: sourcePage,
      fromTab: null,
      context: {
        result,
        returnedAt: Date.now(),
      },
      showBackHint: false,
    });
  }

  /**
   * 应用导航上下文到当前状态
   * 目标页面调用此方法应用传递的上下文
   * @param {string} targetPage - 当前页面标识
   */
  function applyNavigationContext(targetPage) {
    const navContext = getNavigationContext();
    if (!navContext.from) return;

    const context = navContext.context || {};

    // 根据目标页面应用不同的上下文
    if (targetPage === "data-collection" && context.form) {
      updateCollectionState({ form: context.form });
    } else if (targetPage === "ai-generation" && context.form) {
      updateGenerationState({ form: context.form });
    } else if (targetPage === "publishing" && context.form) {
      updatePublishingState({ form: context.form });
    }

    // 如果有工作流状态，恢复它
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

  // ==================== 工作流状态持久化 (Requirements 8.5) ====================

  /**
   * 持久化工作流状态到 localStorage
   */
  function persistWorkflowState() {
    try {
      const stateToSave = {
        workflowContext: workflowContext.value,
        workflowGuide: workflowGuide.value,
        savedAt: Date.now(),
      };
      localStorage.setItem(WORKFLOW_STORAGE_KEY, JSON.stringify(stateToSave));
    } catch (e) {
      console.warn("Failed to persist workflow state:", e);
    }
  }

  /**
   * 从 localStorage 恢复工作流状态
   */
  function restoreWorkflowState() {
    try {
      const savedState = localStorage.getItem(WORKFLOW_STORAGE_KEY);
      if (!savedState) return false;

      const parsed = JSON.parse(savedState);

      // 检查是否过期（24小时）
      const expiryTime = WORKFLOW_EXPIRY_HOURS * 60 * 60 * 1000;
      if (Date.now() - parsed.savedAt > expiryTime) {
        localStorage.removeItem(WORKFLOW_STORAGE_KEY);
        return false;
      }

      // 恢复状态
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
      console.warn("Failed to restore workflow state:", e);
      return false;
    }
  }

  /**
   * 检查是否有未完成的工作流需要恢复
   * @returns {boolean} 是否有可恢复的工作流
   */
  function checkPendingWorkflow() {
    const restored = restoreWorkflowState();
    return restored && hasIncompleteWorkflow.value;
  }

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

    // State - 工作流上下文 (Requirements 2.3, 2.4)
    workflowContext,
    workflowGuide,

    // State - 数据变更事件 (Requirements 2.1, 2.2)
    lastDataChangeEvents,
    dataSyncVersion,
    navigationContext,

    // State - 快速操作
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

    // Actions - 工作流上下文管理 (Requirements 2.3, 2.4)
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

    // Actions - 数据变更事件广播 (Requirements 2.1, 2.2)
    subscribeToDataChange,
    broadcastDataChange,
    notifyCollectionComplete,
    notifyCollectionUpdate,
    notifyGenerationComplete,
    notifyGenerationUpdate,
    notifyPublishingComplete,
    notifyPublishingUpdate,
    getLastDataChangeEvent,
    getDataSyncVersion,
    clearAllEventListeners,

    // Actions - 页面跳转上下文传递 (Requirements 2.3, 4.6)
    setNavigationContext,
    getNavigationContext,
    clearNavigationContext,
    hasNavigationContext,
    prepareNavigateToFullPage,
    prepareReturnToCreationCenter,
    applyNavigationContext,

    // Actions - 工作流状态持久化 (Requirements 8.5)
    persistWorkflowState,
    restoreWorkflowState,
    checkPendingWorkflow,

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

// Export event types for external use
export { DATA_CHANGE_EVENTS };
