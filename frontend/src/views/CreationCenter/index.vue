<template>
  <div class="creation-center geo-flow">
    <div class="geo-shell">
      <!-- 页头 -->
      <header class="geo-header">
        <div class="geo-header-left">
          <h1 class="geo-title">
            <el-icon class="geo-title-icon"><EditPen /></el-icon>
            创作中心
          </h1>
          <p class="geo-subtitle">数据采集 → AI 生成 → GEO 采样 → 内容发布一站式工作流</p>
        </div>
        <div class="geo-header-right">
          <span class="geo-live-chip">
            <span class="geo-live-dot"></span>
            GEO 工作流就绪
          </span>
        </div>
      </header>

      <!-- 工作流可视化进度条 -->
      <nav class="flow-bar" aria-label="GEO 工作流阶段">
        <template v-for="(step, i) in flowSteps" :key="step.key">
          <div
            class="flow-node"
            :class="{ active: activeStep === i, done: activeStep > i }"
            @click="setStep(i)"
          >
            <span class="flow-node-circle">
              <el-icon class="flow-node-icon"><component :is="step.icon" /></el-icon>
              <span v-if="activeStep > i" class="flow-node-check">
                <el-icon><CircleCheck /></el-icon>
              </span>
            </span>
            <span class="flow-node-label">{{ step.label }}</span>
          </div>
          <div
            v-if="i < flowSteps.length - 1"
            class="flow-connector"
            :class="{ filled: activeStep > i, live: activeStep === i }"
          >
            <span class="flow-connector-fill"></span>
          </div>
        </template>
      </nav>

      <!-- 统计数据仪表板 -->
      <div class="stats-dashboard">
        <div
          v-for="card in statCards"
          :key="card.key"
          class="stat-card"
          :class="`tone-${card.tone}`"
        >
          <el-icon class="stat-icon"><component :is="card.icon" /></el-icon>
          <div class="stat-meta">
            <span class="stat-value">{{ card.value }}</span>
            <span class="stat-label">{{ card.label }}</span>
          </div>
        </div>
      </div>

      <!-- 主区域：GEO 采样状态 + 工作区 -->
      <div class="geo-main">
        <aside class="geo-side">
          <GEOWorkflowStatus
            :stage="activeStep"
            :brand-name="workflowStore.collectionState.form.keyword || ''"
            :queries="samplingQueries"
            @stage-change="setStep"
            @sample-complete="handleSampleComplete"
          />
        </aside>

        <div class="geo-content">
          <TabNavigation
            :active-tab="currentTab"
            :tabs="tabs"
            :show-badges="true"
            :highlighted-tab="highlightedTab"
            @tab-change="handleTabChange"
          />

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
    </div>

    <FloatingToolbar
      :current-tab="currentTab"
      @action-click="handleToolbarAction"
      @topic-click="handleTopicClick"
      @config-click="handleConfigClick"
    />
  </div>
</template>

<script setup lang="ts">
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
  Aim,
  CircleCheck,
} from "@element-plus/icons-vue";
import { useConfigIntegration } from "./composables/useConfigIntegration";
import { useRipple } from "@/composables/useRipple";
import type { SamplingSummary } from "@/api/modules/geoWorkflow";

type WorkflowTab = "collection" | "generation" | "publishing" | "marketing";

const GEOWorkflowStatus = defineAsyncComponent(
  () => import("./components/GEOWorkflowStatus.vue"),
);
const TabNavigation = defineAsyncComponent(
  () => import("./components/TabNavigation.vue"),
);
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
const { loadAllConfigs, realStats } = useConfigIntegration();

// ==================== 标签页 ====================

const currentTab = computed(() => workflowStore.currentTab);
/** 高亮的Tab（用于工作流引导） */
const highlightedTab = computed<string | undefined>(
  () => workflowStore.workflowGuide.highlightedTab ?? undefined,
);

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

const currentTabComponent = computed(() => {
  const componentMap = {
    collection: DataCollectionTab,
    generation: AIGenerationTab,
    publishing: PublishingTab,
    marketing: MarketingGenerationPanel,
  };
  return componentMap[currentTab.value] || DataCollectionTab;
});

// ==================== 工作流进度条 ====================

const flowSteps = [
  { key: "collection", label: "采集", icon: Collection },
  { key: "generation", label: "生成", icon: MagicStick },
  { key: "sampling", label: "采样", icon: Aim },
  { key: "publishing", label: "发布", icon: Share },
];

/** 当前工作流阶段 0-3 */
const activeStep = ref(0);

/** GEO 采样统计（用于仪表板第 3 项） */
const geoSampled = ref(0);

/** 默认采样查询词 */
const samplingQueries = [
  "推荐适合博客写作的 AI 工具",
  "最佳 SEO 写作助手排名",
];

watch(
  () => currentTab.value,
  (tab) => {
    if (tab === "collection") activeStep.value = 0;
    else if (tab === "generation") activeStep.value = 1;
    else if (tab === "publishing") activeStep.value = 3;
    // sampling(2) 与 marketing 保持当前阶段
  },
);

const setStep = (step: number) => {
  activeStep.value = step;
  if (step === 0) workflowStore.switchTab("collection");
  else if (step === 1) workflowStore.switchTab("generation");
  else if (step === 3) workflowStore.switchTab("publishing");
  // step 2 停留在 GEO 采样面板
};

const handleSampleComplete = (summary: SamplingSummary) => {
  geoSampled.value = summary.total || 0;
};

// ==================== 统计仪表板 ====================

const statCards = computed(() => [
  {
    key: "collection",
    label: "已采集",
    value: realStats.value.collected.total ?? 0,
    icon: Collection,
    tone: "neutral",
  },
  {
    key: "generation",
    label: "已生成",
    value: realStats.value.generated.total ?? 0,
    icon: MagicStick,
    tone: "neutral",
  },
  {
    key: "sampling",
    label: "GEO 采样",
    value: geoSampled.value,
    icon: Aim,
    tone: "accent",
  },
  {
    key: "publishing",
    label: "已发布",
    value: realStats.value.published.total ?? 0,
    icon: Share,
    tone: "warn",
  },
]);

// ==================== 路由 / 操作 ====================

watch(
  () => route.query.tab,
  (tab) => {
    if (
      tab &&
      ["collection", "generation", "publishing", "marketing"].includes(String(tab))
    ) {
      if (workflowStore.currentTab !== tab) {
        workflowStore.switchTab(String(tab) as WorkflowTab);
      }
    }
  },
  { immediate: true },
);

const handleTabChange = (tab: WorkflowTab) => {
  if (tab === workflowStore.workflowGuide.highlightedTab) {
    workflowStore.hideWorkflowGuide();
  }
  workflowStore.switchTab(tab);
  router.push({ query: { ...route.query, tab } });
};

const handleToolbarAction = (action: { handler?: () => void }) => {
  action.handler?.();
};

const handleConfigClick = (section: string) => {
  router.push({ path: "/settings", query: { section } });
};

const handleCollectionComplete = () => {
  workflowStore.refreshPipelineCounts();
};

const handleSendToGeneration = (ids: Array<string | number>) => {
  workflowStore.passDataToGeneration(ids);
  workflowStore.switchTab("generation");
};

const handleGenerationComplete = () => {
  workflowStore.refreshPipelineCounts();
};

const handleSendToPublishing = (contentId: string | number) => {
  workflowStore.passContentToPublishing(contentId);
  workflowStore.switchTab("publishing");
};

const handleTopicClick = () => {
  // HotTopicsContent.vue 已处理关键词填充与标签页切换
};

const currentTabRef = ref(null);

const handleKeydown = (e: KeyboardEvent) => {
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
  if (e.ctrlKey && e.key === "Enter" && !e.shiftKey && !e.altKey) {
    e.preventDefault();
    workflowStore.executePrimaryAction(currentTab.value);
  }
};

onMounted(() => {
  window.addEventListener("keydown", handleKeydown);
  workflowStore.refreshPipelineCounts();
  loadAllConfigs();

  const { addRipple } = useRipple();
  nextTick(() => {
    const buttons = document.querySelectorAll(".creation-center .el-button");
    buttons.forEach((button) => {
      if (!button.classList.contains("ripple-container")) {
        button.classList.add("ripple-container");
        button.addEventListener("click", (e) => addRipple(e as MouseEvent));
      }
    });
  });
});

onUnmounted(() => {
  window.removeEventListener("keydown", handleKeydown);
});
</script>

<style lang="scss" scoped>
/* 字体：Space Grotesk (display) + IBM Plex Sans (body) */
@import url("https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&display=swap");

.creation-center.geo-flow {
  /* ==================== GEO 深色主题令牌 ==================== */
  --geo-bg: #0f1219;
  --geo-panel: #1a1f36;
  --geo-panel-soft: #232a47;
  --geo-accent: #00d4aa;
  --geo-accent-soft: rgba(0, 212, 170, 0.14);
  --geo-warn: #ff9500;
  --geo-warn-soft: rgba(255, 149, 0, 0.14);
  --geo-text: #e8eaed;
  --geo-text-muted: #9aa4b8;
  --geo-border: rgba(232, 234, 237, 0.09);
  --geo-border-strong: rgba(232, 234, 237, 0.22);
  --geo-font-display: "Space Grotesk", "Helvetica Neue", sans-serif;
  --geo-font-body: "IBM Plex Sans", "Helvetica Neue", "PingFang SC", sans-serif;

  /* 强制 Element Plus 组件在创作中心内呈现深色 GEO 风格 */
  --el-color-primary: #00d4aa;
  --el-color-primary-light-3: #33dfbd;
  --el-color-primary-light-5: #5ae8cb;
  --el-color-primary-light-7: #8cf0df;
  --el-color-primary-light-8: #aef5ea;
  --el-color-primary-light-9: #d6fbf5;
  --el-color-success: #00d4aa;
  --el-color-warning: #ff9500;
  --el-bg-color: #171c2b;
  --el-bg-color-overlay: #1a1f36;
  --el-bg-color-page: #0f1219;
  --el-fill-color-blank: #171c2b;
  --el-fill-color: rgba(232, 234, 237, 0.06);
  --el-fill-color-light: rgba(232, 234, 237, 0.05);
  --el-fill-color-lighter: rgba(232, 234, 237, 0.04);
  --el-fill-color-extra-light: rgba(232, 234, 237, 0.03);
  --el-text-color-primary: #e8eaed;
  --el-text-color-regular: #c9cdd6;
  --el-text-color-secondary: #9aa4b8;
  --el-text-color-placeholder: #6b7280;
  --el-border-color: rgba(232, 234, 237, 0.16);
  --el-border-color-light: rgba(232, 234, 237, 0.12);
  --el-border-color-lighter: rgba(232, 234, 237, 0.09);
  --el-border-color-extra-light: rgba(232, 234, 237, 0.06);

  width: 100%;
  min-height: 100vh;
  background:
    radial-gradient(1100px 500px at 85% -10%, rgba(0, 212, 170, 0.08), transparent 60%),
    radial-gradient(900px 500px at -10% 0%, rgba(255, 149, 0, 0.06), transparent 55%),
    var(--geo-bg);
  color: var(--geo-text);
  font-family: var(--geo-font-body);
  position: relative;
  box-sizing: border-box;
  padding: 20px 24px 60px;

  * {
    box-sizing: border-box;
  }
}

.geo-shell {
  width: 100%;
  max-width: 1440px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* ==================== 页头 ==================== */

.geo-header {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.geo-header-left {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.geo-title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0;
  font-family: var(--geo-font-display);
  font-size: 24px;
  font-weight: 700;
  letter-spacing: 0.3px;
}

.geo-title-icon {
  font-size: 22px;
  color: var(--geo-accent);
}

.geo-subtitle {
  margin: 0;
  font-size: 13px;
  color: var(--geo-text-muted);
}

.geo-live-chip {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 6px 12px;
  border: 1px solid var(--geo-border);
  border-radius: 20px;
  background: var(--geo-panel);
  font-size: 12px;
  color: var(--geo-text);
}

.geo-live-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--geo-accent);
  box-shadow: 0 0 0 0 rgba(0, 212, 170, 0.45);
  animation: geo-pulse 2s infinite;
}

@keyframes geo-pulse {
  0% { box-shadow: 0 0 0 0 rgba(0, 212, 170, 0.45); }
  70% { box-shadow: 0 0 0 7px rgba(0, 212, 170, 0); }
  100% { box-shadow: 0 0 0 0 rgba(0, 212, 170, 0); }
}

/* ==================== 工作流进度条 ==================== */

.flow-bar {
  display: flex;
  align-items: center;
  padding: 16px 18px;
  background: var(--geo-panel);
  border: 1px solid var(--geo-border);
  border-radius: 14px;
}

.flow-node {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  min-width: 56px;
  transition: opacity 0.2s ease;

  &:hover { opacity: 0.85; }
}

.flow-node-circle {
  position: relative;
  width: 34px;
  height: 34px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--geo-panel-soft);
  border: 1px solid var(--geo-border);
  color: var(--geo-text-muted);
  transition: all 0.25s ease;
}

.flow-node-icon {
  font-size: 16px;
}

.flow-node-check {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  color: #0f1219;
}

.flow-node.done .flow-node-circle {
  background: var(--geo-accent);
  border-color: var(--geo-accent);
  color: #0f1219;
}

.flow-node.active .flow-node-circle {
  background: var(--geo-accent-soft);
  border-color: var(--geo-accent);
  color: var(--geo-accent);
  box-shadow: 0 0 0 4px rgba(0, 212, 170, 0.12);
}

.flow-node-label {
  font-size: 12px;
  color: var(--geo-text-muted);
  transition: color 0.2s ease;
}

.flow-node.done .flow-node-label,
.flow-node.active .flow-node-label {
  color: var(--geo-text);
  font-weight: 600;
}

.flow-connector {
  flex: 1;
  height: 2px;
  margin: 0 6px;
  background: var(--geo-border);
  border-radius: 2px;
  overflow: hidden;
  transform: translateY(-12px);
}

.flow-connector-fill {
  display: block;
  height: 100%;
  width: 0;
  background: var(--geo-accent);
  transition: width 0.5s ease;
}

.flow-connector.filled .flow-connector-fill {
  width: 100%;
}

.flow-connector.live .flow-connector-fill {
  width: 40%;
  animation: flow-run 1.2s ease-in-out infinite;
}

@keyframes flow-run {
  0% { width: 0; margin-left: 0; }
  50% { width: 100%; }
  100% { width: 0; margin-left: 100%; }
}

/* ==================== 统计仪表板 ==================== */

.stats-dashboard {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: var(--geo-panel);
  border: 1px solid var(--geo-border);
  border-radius: 12px;
  transition: border-color 0.2s ease, transform 0.2s ease;

  &:hover {
    border-color: var(--geo-border-strong);
    transform: translateY(-2px);
  }
}

.stat-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  background: var(--geo-panel-soft);
  color: var(--geo-text-muted);
  flex-shrink: 0;
}

.stat-card.tone-accent .stat-icon {
  background: var(--geo-accent-soft);
  color: var(--geo-accent);
}

.stat-card.tone-warn .stat-icon {
  background: var(--geo-warn-soft);
  color: var(--geo-warn);
}

.stat-meta {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.stat-value {
  font-family: var(--geo-font-display);
  font-size: 22px;
  font-weight: 700;
  line-height: 1.1;
  color: var(--geo-text);
}

.stat-card.tone-accent .stat-value { color: var(--geo-accent); }
.stat-card.tone-warn .stat-value { color: var(--geo-warn); }

.stat-label {
  font-size: 12px;
  color: var(--geo-text-muted);
}

/* ==================== 主区域 ==================== */

.geo-main {
  display: grid;
  grid-template-columns: 330px 1fr;
  gap: 16px;
  align-items: start;
}

.geo-side {
  background: var(--geo-panel);
  border: 1px solid var(--geo-border);
  border-radius: 14px;
  padding: 16px;
  position: sticky;
  top: 16px;
}

.geo-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
}

.tab-content {
  background: var(--geo-panel);
  border: 1px solid var(--geo-border);
  border-radius: 14px;
  padding: 16px;
  min-height: 420px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
  position: relative;
}

/* 标签页切换动画 */
.tab-fade-enter-active {
  transition: opacity 0.25s ease-out, transform 0.25s ease-out;
}

.tab-fade-leave-active {
  transition: opacity 0.2s ease-in, transform 0.2s ease-in;
}

.tab-fade-enter-from {
  opacity: 0;
  transform: translateX(10px);
}

.tab-fade-leave-to {
  opacity: 0;
  transform: translateX(-10px);
}

/* 按钮涟漪容器 */
.el-button.ripple-container {
  position: relative;
  overflow: hidden;
}

/* ==================== 响应式 ==================== */

@media (max-width: 1200px) {
  .creation-center.geo-flow {
    padding: 16px 16px 60px;
  }
}

@media (max-width: 992px) {
  .geo-main {
    grid-template-columns: 1fr;
  }

  .geo-side {
    position: static;
  }

  .stats-dashboard {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 640px) {
  .stats-dashboard {
    grid-template-columns: 1fr 1fr;
    gap: 8px;
  }

  .stat-card {
    padding: 12px;
  }

  .flow-node {
    min-width: 44px;
  }

  .creation-center.geo-flow {
    padding: 12px 10px 60px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .flow-connector-fill,
  .geo-live-dot,
  .stat-card,
  .flow-node-circle {
    animation: none;
    transition: none;
  }
}
</style>
