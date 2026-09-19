<template>
  <div class="creation-center page-background">
    <div class="creation-center-container">
      <div class="main-content-area">
        <!-- 页面头部 - 需求 1.1: 统计数据仅在 PageHeader 显示 -->
        <PageHeader
          title="创作中心"
          subtitle="数据采集、AI生成、内容发布一站式工作流"
          :icon="EditPen"
          :stats="headerStats"
          :compact="true"
        />

        <!-- 需求 1.1: 配置统计功能已整合到 FloatingToolbar 中，移除重复的 ConfigStatsPanel -->
        <!-- 需求 1.2, 1.3: 移除 PipelineIndicator (与 PageHeader 统计重复) -->
        <!-- 需求 1.3: 移除 QuickActionBar (与标签页内操作重复) -->

        <!-- 标签页导航 - 需求 1.1, 1.2, 4.4, 8.4 -->
        <TabNavigation
          :active-tab="currentTab"
          :tabs="tabs"
          :show-badges="true"
          :highlighted-tab="highlightedTab"
          @tab-change="handleTabChange"
        />

        <!-- 标签页内容区域 - 需求 1.2, 1.3 带过渡效果 -->
        <div class="tab-content">
          <Transition name="tab-fade" mode="out-in">
            <component
              :is="currentTabComponent"
              :key="currentTab"
              @collection-complete="handleCollectionComplete"
              @send-to-generation="handleSendToGeneration"
              @generation-complete="handleGenerationComplete"
              @send-to-publishing="handleSendToPublishing"
            />
          </Transition>
        </div>
      </div>
    </div>

    <!-- 浮动工具栏 - 需求 1.4, 2.1, 2.2 -->
    <FloatingToolbar
      :current-tab="currentTab"
      @action-click="handleToolbarAction"
      @topic-click="handleTopicClick"
      @config-click="handleConfigClick"
    />
  </div>
</template>

<script setup>
/**
 * CreationCenter - 创作中心主容器组件
 * 整合数据采集、AI生成、内容发布三个核心功能
 *
 * 优化说明 (需求 1.1-1.4):
 * - 移除 PipelineIndicator (与 PageHeader 统计重复)
 * - 移除 QuickActionBar (与标签页内操作重复)
 * - 移除 UnifiedSidebar (改为浮动工具栏)
 * - 添加 FloatingToolbar (浮动工具栏样式)
 *
 * @component
 * @example
 * <CreationCenter />
 */
import {
  ref,
  computed,
  defineAsyncComponent,
  onMounted,
  onUnmounted,
  watch,
  nextTick,
} from "vue";
import { useRouter, useRoute } from "vue-router";
import { useWorkflowStore } from "@/stores/workflow";
import {
  EditPen,
  Collection,
  MagicStick,
  Share,
  TrendCharts,
} from "@element-plus/icons-vue";
import PageHeader from "@/components/PageHeader.vue";
import { useConfigIntegration } from "./composables/useConfigIntegration";
import { useRipple } from "@/composables/useRipple";

// 懒加载子组件
const TabNavigation = defineAsyncComponent(
  () => import("./components/TabNavigation.vue"),
);
// ConfigStatsPanel 已移除 - 功能已整合到 FloatingToolbar 中 (Requirements 1.1)
const DataCollectionTab = defineAsyncComponent(
  () => import("./components/DataCollectionTab.vue"),
);
const AIGenerationTab = defineAsyncComponent(
  () => import("./components/AIGenerationTab.vue"),
);
const PublishingTab = defineAsyncComponent(
  () => import("./components/PublishingTab.vue"),
);
const MarketingGenerationPanel = defineAsyncComponent(
  () => import("./components/MarketingGenerationPanel.vue"),
);
const FloatingToolbar = defineAsyncComponent(
  () => import("./components/FloatingToolbar/index.vue"),
);

const router = useRouter();
const route = useRoute();
const workflowStore = useWorkflowStore();

// 使用配置整合 composable
// configStats 和 configLoading 已移至 FloatingToolbar (Requirements 1.1)
const { loadAllConfigs, realStats } = useConfigIntegration();

// 当前标签页
const currentTab = computed(() => workflowStore.currentTab);

// 需求 8.4: 高亮的Tab（用于工作流引导）
const highlightedTab = computed(
  () => workflowStore.workflowGuide.highlightedTab,
);

// 处理路由查询参数中的 tab 参数（用于从旧路由重定向）
watch(
  () => route.query.tab,
  (tab) => {
    if (tab && ["collection", "generation", "publishing", "marketing"].includes(tab)) {
      if (workflowStore.currentTab !== tab) {
        workflowStore.switchTab(tab);
      }
    } else if (!tab && route.name === "CreationCenter") {
      // 如果没有 tab 参数，默认选中 collection (或者 store 里的 default)
      // 但如果我们已经在 store 里有了值，就不用变
      // 这里是为了处理从 /creation-center 访问的情况，保持默认值
    }
  },
  { immediate: true },
);

// 标签页配置 - 使用真实数据，没有数据时默认显示 0
const tabs = computed(() => [
  {
    key: "collection",
    label: "数据采集",
    icon: Collection,
    badge: realStats.value.collected.total ?? 0,
  },
  {
    key: "generation",
    label: "AI生成",
    icon: MagicStick,
    badge: realStats.value.generated.total ?? 0,
  },
  {
    key: "publishing",
    label: "内容发布",
    icon: Share,
    badge: realStats.value.published.total ?? 0,
  },
  {
    key: "marketing",
    label: "营销生成",
    icon: TrendCharts,
    badge: 0,
  },
]);

// 当前标签页组件
const currentTabComponent = computed(() => {
  const componentMap = {
    collection: DataCollectionTab,
    generation: AIGenerationTab,
    publishing: PublishingTab,
    marketing: MarketingGenerationPanel,
  };
  return componentMap[currentTab.value] || DataCollectionTab;
});

// 页面头部统计 - 使用真实数据，没有数据时默认显示 0
const headerStats = computed(() => [
  {
    value: realStats.value.collected.total ?? 0,
    label: "已采集",
    icon: Collection,
    type: "success",
  },
  {
    value: realStats.value.generated.total ?? 0,
    label: "已生成",
    icon: MagicStick,
    type: "primary",
  },
  {
    value: realStats.value.published.total ?? 0,
    label: "已发布",
    icon: Share,
    type: "warning",
  },
]);

/**
 * 处理标签页切换
 * 需求 8.4: 切换到高亮Tab时清除高亮状态
 */
const handleTabChange = (tab) => {
  // 如果切换到高亮的Tab，清除高亮状态
  if (tab === workflowStore.workflowGuide.highlightedTab) {
    workflowStore.hideWorkflowGuide();
  }
  workflowStore.switchTab(tab);
  // 更新 URL 查询参数，保持状态可刷新
  router.push({ query: { ...route.query, tab: tab } });
};

/**
 * 处理浮动工具栏操作点击
 */
const handleToolbarAction = (action) => {
  if (action.handler) {
    action.handler();
  }
};

/**
 * 处理配置点击 - 跳转到设置页面
 */
const handleConfigClick = (section) => {
  router.push({
    path: "/settings",
    query: { section },
  });
};

/**
 * 处理采集完成
 */
const handleCollectionComplete = (data) => {
  workflowStore.refreshPipelineCounts();
};

/**
 * 处理发送到生成
 */
const handleSendToGeneration = (ids) => {
  workflowStore.passDataToGeneration(ids);
  workflowStore.switchTab("generation");
};

/**
 * 处理生成完成
 */
const handleGenerationComplete = (content) => {
  workflowStore.refreshPipelineCounts();
};

/**
 * 处理发送到发布
 */
const handleSendToPublishing = (contentId) => {
  workflowStore.passContentToPublishing(contentId);
  workflowStore.switchTab("publishing");
};

/**
 * 处理热门话题点击 - 需求 7.3
 * 注意：HotTopicsContent.vue 已经通过 workflowStore.setCollectionKeyword()
 * 完成了关键词填充和标签页切换，这里不需要重复操作
 */
const handleTopicClick = (topic) => {
  // HotTopicsContent.vue 已经处理了关键词填充、标签页切换和提示消息
};

// 当前标签页组件引用
const currentTabRef = ref(null);

/**
 * 键盘快捷键处理 (需求 4.4, 4.5)
 */
const handleKeydown = (e) => {
  // Ctrl+1/2/3 切换标签页 (需求 4.4)
  if (e.ctrlKey && !e.shiftKey && !e.altKey) {
    if (e.key === "1") {
      e.preventDefault();
      workflowStore.switchTab("collection");
    } else if (e.key === "2") {
      e.preventDefault();
      workflowStore.switchTab("generation");
    } else if (e.key === "3") {
      e.preventDefault();
      workflowStore.switchTab("publishing");
    }
  }

  // Ctrl+Enter 执行当前标签页的主要操作 (需求 4.5)
  if (e.ctrlKey && e.key === "Enter" && !e.shiftKey && !e.altKey) {
    e.preventDefault();
    executePrimaryAction();
  }
};

/**
 * 执行当前标签页的主要操作 (需求 4.5)
 */
const executePrimaryAction = () => {
  // 通过 store 触发主要操作
  workflowStore.executePrimaryAction(currentTab.value);
};

onMounted(() => {
  window.addEventListener("keydown", handleKeydown);
  workflowStore.refreshPipelineCounts();
  // 加载配置数据
  loadAllConfigs();

  // 应用涟漪效果到所有按钮
  const { addRipple } = useRipple();
  nextTick(() => {
    const buttons = document.querySelectorAll('.creation-center .el-button');
    buttons.forEach(button => {
      if (!button.classList.contains('ripple-container')) {
        button.classList.add('ripple-container');
        button.addEventListener('click', addRipple);
      }
    });
  });
});

onUnmounted(() => {
  window.removeEventListener("keydown", handleKeydown);
});
</script>

<style lang="scss" scoped>
/**
 * CreationCenter 样式
 * 
 * 实现需求:
 * - 1.1: 统一的创作中心界面
 * - 1.2: 标签页切换带状态保持
 * - 1.3: 完成操作后显示通知
 * - 1.5: 响应式布局 (viewport < 1200px)
 */

.creation-center {
  width: 100%;
  max-width: 100%;
  overflow-x: hidden;
  box-sizing: border-box;
  min-height: 100vh;
  position: relative;

  * {
    box-sizing: border-box;
  }

  > * {
    position: relative;
    z-index: 1;
  }
}

.creation-center-container {
  width: 100%;
  max-width: var(--page-container-max-width, none);
  padding: var(
    --page-container-padding,
    var(--page-top-spacing, 4px) var(--page-side-spacing, 8px)
  );
  box-sizing: border-box;
}

.main-content-area {
  display: flex;
  flex-direction: column;
  gap: var(--section-gap, 12px);
  width: 100%;
}

.tab-content {
  /* 浅色主题默认背景 - 使用明确的白色而非 CSS 变量，避免系统深色模式影响 */
  background: #ffffff;
  background-color: #ffffff;
  border-radius: 12px;
  padding: 16px;
  min-height: 400px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  transition:
    background-color 0.3s ease,
    box-shadow 0.3s ease;
  position: relative;
  overflow: visible;
  /* 移除固定的 margin-right，由侧边栏动态控制 */
}

/* 深色主题下的 tab-content 背景 */
.dark .tab-content,
html.dark .tab-content,
[data-theme="dark"] .tab-content {
  background: rgba(31, 41, 55, 0.6) !important;
  background-color: rgba(31, 41, 55, 0.6) !important;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
}

/* 标签页切换动画 - 需求 1.2 带过渡效果 */
.tab-fade-enter-active {
  transition:
    opacity 0.25s ease-out,
    transform 0.25s ease-out;
}

.tab-fade-leave-active {
  transition:
    opacity 0.2s ease-in,
    transform 0.2s ease-in;
}

.tab-fade-enter-from {
  opacity: 0;
  transform: translateX(10px);
}

.tab-fade-leave-to {
  opacity: 0;
  transform: translateX(-10px);
}

/* 深色主题 */
.dark .creation-center {
  color: #e2e8f0;
}

/* 响应式布局 - 需求 1.5: viewport < 1200px */
@media (max-width: 1200px) {
  .creation-center-container {
    padding: var(--page-top-spacing, 4px) var(--page-spacing-md, 8px);
  }

  .main-content-area {
    gap: var(--section-gap-compact, 8px);
  }

  .tab-content {
    padding: 12px;
    border-radius: 6px;
  }
}

/* 平板适配 */
@media (max-width: 992px) {
  .main-content-area {
    gap: 8px;
  }

  .tab-content {
    padding: 10px;
  }
}

/* 移动端适配 */
@media (max-width: 768px) {
  .creation-center-container {
    padding: 4px 6px;
  }

  .main-content-area {
    gap: 6px;
  }

  .tab-content {
    padding: 8px;
    border-radius: 4px;
    min-height: 300px;
  }
}

/* 减少动画偏好 */
@media (prefers-reduced-motion: reduce) {
  .tab-fade-enter-active,
  .tab-fade-leave-active {
    transition: none;
  }
}

/* ==================== 交互动效优化 ==================== */

/* 按钮涟漪效果容器 */
.el-button.ripple-container {
  position: relative;
  overflow: hidden;
}
</style>
