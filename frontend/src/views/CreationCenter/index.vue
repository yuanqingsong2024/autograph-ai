<template>
  <div class="creation-center geo-flow page-background">
    <div class="page-track">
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
          <!-- 工作流状态：A-G5 与配置统计同源（configStats + 工作流推进度），不再随单个字段抖动 -->
          <span class="geo-live-chip" :class="{ 'is-pending': !workflowReady }">
            <span class="geo-live-dot"></span>
            {{ workflowStatusText(workflowReady) }}
          </span>
          <!-- A-G5：未就绪时把「缺什么」放在状态旁的可见文字里（不只靠 tooltip） -->
          <span v-if="!workflowReady && workflowMissing" class="geo-live-hint">
            {{ workflowMissing }}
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
      <!-- 采样步(2)才显示侧栏 GEO 面板，其余步骤侧栏隐藏 -->
      <div class="geo-main" :class="{ 'geo-main--with-side': activeStep === 2 }">
        <aside v-if="activeStep === 2" class="geo-side">
          <GEOWorkflowStatus
            :stage="activeStep"
            :brand-name="workflowStore.collectionState.form.keyword || ''"
            :queries="workflowStore.collectionState.form.keyword ? [] : []"
            @stage-change="setStep"
            @sample-complete="handleSampleComplete"
          />
        </aside>

        <div class="geo-content">
          <!-- 步骤内容区：进度条是唯一主导航 -->
          <div class="step-content">
            <Transition name="tab-fade" mode="out-in">
              <DataCollectionTab
                v-if="activeStep === 0"
                key="collection"
                @collection-complete="handleCollectionComplete"
                @send-to-generation="handleSendToGeneration"
              />
              <!-- A-S3：置灰原因「先去采集」跳回采集步 -->
              <AIGenerationTab
                v-else-if="activeStep === 1"
                key="generation"
                @generation-complete="handleGenerationComplete"
                @send-to-publishing="handleSendToPublishing"
                @switch-step="setStep"
              />
              <!-- 采样步：显示采样说明 + 引导去侧栏操作 -->
              <div v-else-if="activeStep === 2" key="sampling" class="sampling-guide">
                <div class="sampling-guide__icon">
                  <el-icon><Aim /></el-icon>
                </div>
                <h3 class="sampling-guide__title">GEO 采样</h3>
                <p class="sampling-guide__desc">
                  在左侧面板填写品牌名和查询词，<br>
                  启动采样以检测 AI 搜索引擎中的提及与引用表现
                </p>
                <div class="sampling-guide__action">
                  <el-button type="primary" @click="showSamplingTip">
                    查看操作指南
                  </el-button>
                </div>
              </div>
              <!-- 发布步 -->
              <PublishingTab
                v-else-if="activeStep === 3"
                key="publishing"
                @send-to-publishing="handleSendToPublishing"
              />
            </Transition>
          </div>

          <!-- 移动端：底部下一步按钮 -->
          <div class="mobile-step-actions">
            <el-button
              type="primary"
              class="mobile-next-btn"
              @click="mobileNextStep"
            >
              {{ mobileNextLabel }}
              <el-icon><ArrowRight /></el-icon>
            </el-button>
          </div>
        </div>
      </div>
    </div>

    <FloatingToolbar
      :current-tab="stepToTab(activeStep)"
      @action-click="handleToolbarAction"
      @topic-click="handleTopicClick"
      @config-click="handleConfigClick"
    />
    </div>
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
  Aim,
  CircleCheck,
  ArrowRight,
} from "@element-plus/icons-vue";
import { ElMessage } from "element-plus";
import { useConfigIntegration } from "./composables/useConfigIntegration";
import { useRipple } from "@/composables/useRipple";
import {
  isWorkflowReady,
  workflowMissingHint,
  workflowStatusText,
} from "@/utils/workflow-readiness";
import type { SamplingSummary } from "@/api/modules/geoWorkflow";

type WorkflowTab = "collection" | "generation" | "publishing" | "marketing";

const GEOWorkflowStatus = defineAsyncComponent(
  () => import("./components/GEOWorkflowStatus.vue"),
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
const FloatingToolbar = defineAsyncComponent(
  () => import("./components/FloatingToolbar/index.vue"),
);

const router = useRouter();
const route = useRoute();
const workflowStore = useWorkflowStore();
const { loadAllConfigs, realStats, configStats } = useConfigIntegration();

/**
 * A-G5：右上状态与配置统计**同源**，且**只有配置齐全才叫「就绪」**。
 *
 * 缺陷（本卡修复）：上一版把「工作流有推进」（填了关键词 / 选了平台）也算成就绪
 * —— 采集一开始就翻成「GEO 工作流就绪」，而下方统计仍是「AI 模型 0/0」，两处互相打脸。
 *
 * 契约（见 utils/workflow-readiness.ts）：就绪只取决于真实配置（默认模型 + 可用 API 服务），
 * 工作流推进度不得抬高状态；未就绪时在状态旁给出「缺少什么」的可见文字。
 */
const workflowReady = computed(() => isWorkflowReady(configStats.value));
const workflowMissing = computed(() => workflowMissingHint(configStats.value));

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

/** 工作流阶段到 Tab 名的映射（供 FloatingToolbar 使用） */
const stepToTab = (step: number): string => {
  const map: Record<number, string> = {
    0: "collection",
    1: "generation",
    2: "generation", // 采样在生成步内
    3: "publishing",
  };
  return map[step] ?? "collection";
};

const setStep = (step: number) => {
  activeStep.value = step;
  // 进度条是唯一主导航，同步切换 store tab
  if (step === 0) workflowStore.switchTab("collection");
  else if (step === 1) workflowStore.switchTab("generation");
  else if (step === 2) workflowStore.switchTab("generation"); // 采样在生成步内
  else if (step === 3) workflowStore.switchTab("publishing");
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

/**
 * Tab 名 → 工作流步骤映射（与 stepToTab 互逆）
 * collection=0 采集；generation=1 生成；publishing=3 发布；marketing 无独立步骤。
 */
const tabToStep = (tab: string): number | null => {
  const map: Record<string, number> = {
    collection: 0,
    generation: 1,
    publishing: 3,
  };
  return map[tab] ?? null;
};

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
      // 页面内容由 activeStep 驱动：仅切 store 不会真正换步，
      // 必须显式同步 activeStep，否则 ?tab=generation 深链/热点一键创作
      // 会停在采集步，AIGenerationTab 不挂载、主题 draft seed 不被消费。
      const step = tabToStep(String(tab));
      if (step !== null && activeStep.value !== step) {
        activeStep.value = step;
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

// ==================== 移动端下一步按钮 ====================
const mobileNextLabels = ["开始采集", "生成内容", "开始采样", "去发布"];
const mobileNextLabel = computed(() => mobileNextLabels[activeStep.value] || "下一步");

const mobileNextStep = () => {
  if (activeStep.value < 3) {
    setStep(activeStep.value + 1);
  } else {
    ElMessage.info("已是最后一步");
  }
};

const showSamplingTip = () => {
  ElMessage.info("请在左侧面板填写品牌名和查询词，然后点击「启动 GEO 采样」");
};

const handleKeydown = (e: KeyboardEvent) => {
  if (e.ctrlKey && !e.shiftKey && !e.altKey) {
    if (e.key === "1") {
      e.preventDefault();
      setStep(0);
    } else if (e.key === "2") {
      e.preventDefault();
      setStep(1);
    } else if (e.key === "3") {
      e.preventDefault();
      setStep(2);
    } else if (e.key === "4") {
      e.preventDefault();
      setStep(3);
    }
  }
  if (e.ctrlKey && e.key === "Enter" && !e.shiftKey && !e.altKey) {
    e.preventDefault();
    // 移动端触发当前步主按钮
    mobileNextStep();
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
/*
 * 字体：Space Grotesk (display) + IBM Plex Sans (body)
 *
 * 不再 @import Google Fonts：
 * 1) index.html 已明确「移除 Google Fonts 依赖，改用系统字体栈」（国内访问慢/不可达）；
 * 2) CSP 的 style-src 未放行 fonts.googleapis.com，@import 会被拦截，
 *    导致整个 lazily-loaded stylesheet 触发 error（"Unable to preload CSS"），
 *    进而让依赖该 chunk 的页面渲染失败。
 * 下方 --geo-font-display / --geo-font-body 已带系统字体回退栈。
 */

.creation-center.geo-flow {
  /* ==================== GEO tokens → theme-contract ==================== */
  --geo-bg: var(--surface-page);
  --geo-panel: var(--surface-card);
  --geo-panel-soft: var(--surface-elevated);
  --geo-accent: var(--action-primary);
  --geo-text: var(--text-primary);
  --geo-text-muted: var(--text-secondary);
  --geo-border: var(--border-subtle);
  --geo-border-strong: var(--border-default);
  --geo-font-display: "Space Grotesk", "Helvetica Neue", sans-serif;
  --geo-font-body: "IBM Plex Sans", "Helvetica Neue", "PingFang SC", sans-serif;

  /* Light mode: follow contract / Element Plus theme; do NOT force dark EP tokens */
  --el-color-primary: var(--action-primary);
  --el-color-success: var(--status-success);
  --el-color-warning: var(--status-warning);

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
  padding: 0;

  * {
    box-sizing: border-box;
  }
}


/* Dark mode only: optional GEO Element Plus dark token forcing */
html.dark .creation-center.geo-flow,
[data-theme="dark"] .creation-center.geo-flow,
.dark .creation-center.geo-flow {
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
}

.geo-shell {
  width: 100%;
  max-width: 100%;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* ==================== 页头 ==================== */

.geo-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  text-align: left;
}

.geo-header-left {
  display: flex;
  flex-direction: column;
  gap: 4px;
  text-align: left;
}

.geo-title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0;
  font-family: var(--geo-font-display);
  font-size: 24px;
  /* A-G4：标题纵向被裁切（只剩一半）—— h1 无显式行高，继承 body 的紧凑行高时
     中文字形（含偏旁上下延展）溢出行盒被父级裁切。显式给足行高，并设 flex-shrink:0
     防 flex 收缩压扁行高。 */
  line-height: 1.4;
  flex-shrink: 0;
  font-weight: 700;
  letter-spacing: 0.3px;
  text-align: left;
}

.geo-subtitle {
  margin: 0;
  font-size: 13px;
  color: var(--geo-text-muted);
  text-align: left;
}

/* geo-header: align toward page-header contract (card + accent + ink) */
.geo-header {
  width: 100%;
  max-width: none;
  box-sizing: border-box;
  margin-left: 0;
  margin-right: 0;
  background: var(--header-bg, var(--surface-card));
  color: var(--header-fg, var(--text-strong));
  border: 1px solid var(--border-subtle);
  border-left: 3px solid var(--header-accent, var(--action-primary));
  border-radius: 12px;
  padding: 14px 16px;
}

.geo-title {
  color: var(--header-fg, var(--text-strong));
}

.geo-subtitle {
  color: var(--header-muted, var(--text-muted));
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

.geo-live-chip.is-pending .geo-live-dot {
  background: var(--geo-text-muted);
  box-shadow: none;
  animation: none;
}

@keyframes geo-pulse {
  0% { box-shadow: 0 0 0 0 rgba(0, 212, 170, 0.45); }
  70% { box-shadow: 0 0 0 7px rgba(0, 212, 170, 0); }
  100% { box-shadow: 0 0 0 0 rgba(0, 212, 170, 0); }
}

/* ==================== 工作流进度条 ==================== */

.flow-bar {
  width: 100%;
  max-width: none;
  box-sizing: border-box;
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
  width: 100%;
  max-width: none;
  box-sizing: border-box;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
}

.stat-card {
  min-height: 84px;
  padding: 12px;
  background: var(--geo-panel) !important;
  border: 1px solid var(--geo-border);
  border-radius: 10px;
  display: flex;
  align-items: center;
  gap: 10px;
  transition: border-color 0.2s ease, transform 0.2s ease;

  &:hover {
    border-color: var(--geo-border-strong);
    transform: translateY(-2px);
  }
}

.stat-value {
  color: var(--geo-text) !important;
}

.stat-label {
  color: var(--geo-text-muted) !important;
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
  width: 100%;
  max-width: none;
  box-sizing: border-box;
  display: grid;
  grid-template-columns: 1fr;
  gap: 16px;
  align-items: start;
}

.geo-main--with-side {
  grid-template-columns: 330px 1fr;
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

/* 步骤内容区 */
.step-content {
  background: var(--geo-panel);
  border: 1px solid var(--geo-border);
  border-radius: 14px;
  padding: 16px;
  /* A-G4：原来写死 min-height: 420px —— 采集步空历史时卡片被撑到 420px，
     内容只占 188px，下方留出 232px 死空白（实测 getBoundingClientRect）。
     改为由内容决定高度，卡片只保留 0 下限，不再制造空白。 */
  min-height: 0;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
  position: relative;
}

/* 采样引导空态 */
.sampling-guide {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 300px;
  gap: 16px;
  text-align: center;
  color: var(--geo-text-muted);
  padding: 24px;
}

.sampling-guide__icon {
  width: 56px;
  height: 56px;
  border-radius: 14px;
  background: var(--geo-accent-soft);
  color: var(--geo-accent);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
}

.sampling-guide__title {
  margin: 0;
  font-family: var(--geo-font-display);
  font-size: 20px;
  color: var(--geo-text);
}

.sampling-guide__desc {
  margin: 0;
  font-size: 14px;
  color: var(--geo-text-muted);
  line-height: 1.6;
}

.sampling-guide__action {
  margin-top: 8px;
}

/* 移动端下一步按钮 */
.mobile-step-actions {
  display: none;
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
    padding: 0;
  }
}

@media (max-width: 992px) {
  .geo-main,
  .geo-main--with-side {
    grid-template-columns: 1fr;
  }

  .geo-side {
    position: static;
  }

  .stats-dashboard {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .creation-center.geo-flow {
    padding: 0;
  }

  /* 采样侧栏在移动端隐藏（用户须在桌面端操作） */
  .geo-side {
    display: none;
  }

  .geo-main {
    grid-template-columns: 1fr;
  }

  /* 移动端主区域全宽（A-G4：不再用 60vh 撑高，避免小屏半屏空白） */
  .step-content {
    min-height: 0;
  }

  /* 移动端底部下一步按钮固定 */
  .mobile-step-actions {
    display: flex;
    position: fixed;
    bottom: 16px;
    left: 16px;
    right: 16px;
    z-index: 100;
    background: var(--geo-panel);
    border-radius: 12px;
    padding: 10px 16px;
    box-shadow: 0 -4px 16px rgba(0, 0, 0, 0.3);
  }

  .mobile-next-btn {
    width: 100%;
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
    /* horizontal padding owned by .page-track; keep bottom clearance for mobile CTA */
    padding: 0 0 60px;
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
