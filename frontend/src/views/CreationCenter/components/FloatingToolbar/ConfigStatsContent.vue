<template>
  <div class="config-stats-content">
    <!-- 加载状态 -->
    <div v-if="loading" class="loading-state">
      <el-icon class="loading-icon"><Loading /></el-icon>
      <span>加载中...</span>
    </div>

    <!-- 配置列表 - 增强版 (Requirements 1.2, 1.3, 7.1, 7.2) -->
    <div v-else class="config-list">
      <!-- 配置状态概览 -->
      <div v-if="hasWarnings" class="config-summary warning-summary">
        <el-icon class="summary-icon"><Warning /></el-icon>
        <span class="summary-text">{{ warningCount }} 项配置需要注意</span>
      </div>
      <div v-else class="config-summary success-summary">
        <el-icon class="summary-icon"><CircleCheck /></el-icon>
        <span class="summary-text">所有配置正常</span>
      </div>

      <!-- A-S3：就绪度接口不可用时如实告知，不显示 0/0 让人误以为「没配」 -->
      <div
        v-if="configStats.unavailable"
        class="config-unavailable"
        data-testid="config-stats-unavailable"
      >
        <el-icon><Warning /></el-icon>
        <span>配置统计读取失败（就绪度接口不可用），请稍后刷新重试</span>
      </div>

      <!-- A-S3：缺什么 / 怎么配 —— 由后端 missing[] + next_action 结构化带出 -->
      <div
        v-if="configStats.missing && configStats.missing.length"
        class="config-guidance"
        data-testid="config-guidance"
      >
        <div class="guidance-title">当前还缺：</div>
        <ul class="guidance-list">
          <li v-for="item in configStats.missing" :key="item">{{ item }}</li>
        </ul>
        <div v-if="nextActionText" class="guidance-next">
          下一步：{{ nextActionText }}
        </div>
      </div>

      <!-- AI模型配置 - Requirements 1.3 -->
      <div
        class="config-item"
        :class="{ 'has-warning': !configStats.aiModels.hasDefault }"
        @click="navigateToSettings('ai')"
      >
        <div class="config-icon ai-icon">
          <el-icon><MagicStick /></el-icon>
        </div>
        <div class="config-info">
          <div class="config-name">AI模型</div>
          <div class="config-status">
            <span class="status-value">{{ configStats.aiModels.enabled }}</span>
            <span class="status-separator">/</span>
            <span class="status-total">{{ configStats.aiModels.total }}</span>
            <span class="status-label">已启用</span>
          </div>
          <!-- 警告提示文字 - Requirements 7.3；A-S3：文案来自后端 missing/next_action -->
          <div
            v-if="!configStats.aiModels.hasDefault"
            class="config-warning-text"
          >
            <el-icon><Warning /></el-icon>
            <span>{{ aiModelWarningText }}</span>
          </div>
        </div>
        <!-- 警告指示器 - Requirements 1.4 -->
        <div v-if="!configStats.aiModels.hasDefault" class="warning-indicator">
          <el-tooltip content="未设置默认模型" placement="left">
            <el-icon><Warning /></el-icon>
          </el-tooltip>
        </div>
        <el-icon class="arrow-icon"><ArrowRight /></el-icon>
      </div>

      <!-- API服务配置 - Requirements 1.3 -->
      <div
        class="config-item"
        :class="{ 'has-warning': configStats.apiServices.configured === 0 }"
        @click="navigateToSettings('data-collection-api')"
      >
        <div class="config-icon api-icon">
          <el-icon><Connection /></el-icon>
        </div>
        <div class="config-info">
          <div class="config-name">采集服务</div>
          <div class="config-status">
            <span class="status-value">{{
              configStats.apiServices.configured
            }}</span>
            <span class="status-separator">/</span>
            <span class="status-total">{{
              configStats.apiServices.total
            }}</span>
            <span class="status-label">已配置</span>
          </div>
          <!-- 服务类型标签 -->
          <div
            v-if="
              configStats.apiServices.types &&
              configStats.apiServices.types.length > 0
            "
            class="config-tags"
          >
            <span
              v-for="type in configStats.apiServices.types.slice(0, 3)"
              :key="type"
              class="config-tag"
            >
              {{ type }}
            </span>
            <span
              v-if="configStats.apiServices.types.length > 3"
              class="config-tag more-tag"
            >
              +{{ configStats.apiServices.types.length - 3 }}
            </span>
          </div>
          <!-- 警告提示文字 - Requirements 7.3 -->
          <div
            v-if="configStats.apiServices.configured === 0"
            class="config-warning-text"
          >
            <el-icon><Warning /></el-icon>
            <span>未配置采集服务，无法进行数据采集</span>
          </div>
        </div>
        <!-- 警告指示器 - Requirements 1.4 -->
        <div
          v-if="configStats.apiServices.configured === 0"
          class="warning-indicator"
        >
          <el-tooltip content="未配置采集服务" placement="left">
            <el-icon><Warning /></el-icon>
          </el-tooltip>
        </div>
        <el-icon class="arrow-icon"><ArrowRight /></el-icon>
      </div>

      <!-- 发布平台配置 - Requirements 1.3 -->
      <div
        class="config-item"
        :class="{ 'has-warning': platformHasWarning }"
        @click="navigateToSettings('platforms')"
      >
        <div class="config-icon platform-icon">
          <el-icon><Platform /></el-icon>
        </div>
        <div class="config-info">
          <div class="config-name">发布平台</div>
          <div class="config-status">
            <span class="status-value">{{
              configStats.platforms.connected
            }}</span>
            <span class="status-separator">/</span>
            <span class="status-total">{{
              configStats.platforms.enabled
            }}</span>
            <span class="status-label">已连接</span>
          </div>
          <!-- 警告提示文字 - Requirements 7.3 -->
          <div
            v-if="configStats.platforms.enabled === 0"
            class="config-warning-text"
          >
            <el-icon><Warning /></el-icon>
            <span>未启用发布平台，请前往设置</span>
          </div>
          <div
            v-else-if="configStats.platforms.connected === 0"
            class="config-warning-text"
          >
            <el-icon><Warning /></el-icon>
            <span>有平台未连接，请完成授权</span>
          </div>
          <div
            v-else-if="
              configStats.platforms.connected < configStats.platforms.enabled
            "
            class="config-warning-text warning-partial-text"
          >
            <el-icon><Warning /></el-icon>
            <span
              >{{
                configStats.platforms.enabled - configStats.platforms.connected
              }}个平台未连接</span
            >
          </div>
        </div>
        <!-- 警告指示器 - Requirements 1.4 -->
        <div
          v-if="configStats.platforms.enabled === 0"
          class="warning-indicator"
        >
          <el-tooltip content="未启用发布平台" placement="left">
            <el-icon><Warning /></el-icon>
          </el-tooltip>
        </div>
        <div
          v-else-if="configStats.platforms.connected === 0"
          class="warning-indicator"
        >
          <el-tooltip content="有平台未连接，请完成授权" placement="left">
            <el-icon><Warning /></el-icon>
          </el-tooltip>
        </div>
        <div
          v-else-if="
            configStats.platforms.connected < configStats.platforms.enabled
          "
          class="warning-indicator warning-partial"
        >
          <el-tooltip
            :content="`${configStats.platforms.enabled - configStats.platforms.connected}个平台未连接`"
            placement="left"
          >
            <el-icon><Warning /></el-icon>
          </el-tooltip>
        </div>
        <el-icon class="arrow-icon"><ArrowRight /></el-icon>
      </div>
    </div>

    <!-- 刷新按钮 - Requirements 7.4 -->
    <div class="refresh-section">
      <button
        class="refresh-btn"
        :class="{ 'is-loading': refreshing }"
        :disabled="refreshing"
        @click="handleRefresh"
      >
        <el-icon class="refresh-icon"><Refresh /></el-icon>
        <span>{{ refreshing ? "刷新中..." : "刷新配置" }}</span>
      </button>
    </div>
  </div>
</template>

<script setup>
/**
 * ConfigStatsContent - 配置统计面板内容组件 (增强版)
 *
 * 显示系统配置状态概览，用于浮动工具栏弹出面板
 * 整合了原 ConfigStatsPanel 的完整功能
 *
 * 功能特性:
 * - AI模型数量和启用状态 (Requirements 1.3)
 * - API服务数量和配置状态 (Requirements 1.3)
 * - 发布平台数量和连接状态 (Requirements 1.3)
 * - 警告指示器和徽章 (Requirements 1.4)
 * - 直接跳转到设置页面 (Requirements 7.2)
 * - 问题描述和解决建议 (Requirements 7.3)
 * - 自动刷新配置状态 (Requirements 7.4)
 *
 * @component
 */

import { ref, computed, onMounted } from "vue";
import { useRouter } from "vue-router";
import {
  MagicStick,
  Connection,
  Platform,
  ArrowRight,
  Warning,
  Refresh,
  Loading,
  CircleCheck,
} from "@element-plus/icons-vue";
import { useConfigIntegration } from "../../composables/useConfigIntegration";

const router = useRouter();

// 使用配置整合 composable
const { configStats, loading, loadAllConfigs, refreshConfigs } =
  useConfigIntegration();

// 刷新状态
const refreshing = ref(false);

/**
 * A-S3：AI 模型缺失原因 —— 优先用后端 missing[] 的第一条（它区分「未添加供应商」与
 * 「有模型但没设默认」），接口不可用时退回通用说明。
 */
const aiModelWarningText = computed(() => {
  const missing = configStats.value.aiModels?.missing || [];
  if (missing.length) return missing[0];
  return "未设置默认模型，请前往设置";
});

/** A-S3：下一步去哪配 —— 由后端 next_action 直接给出，前端不自行编造路径 */
const nextActionText = computed(() => {
  const actions = [
    configStats.value.aiModels?.nextAction,
    configStats.value.platforms?.nextAction,
    configStats.value.apiServices?.nextAction,
  ].filter(Boolean);
  return actions.length ? actions.join("；") : "";
});

/**
 * 计算平台是否有警告 - Requirements 1.4
 */
const platformHasWarning = computed(() => {
  return (
    configStats.value.platforms.enabled === 0 ||
    (configStats.value.platforms.enabled > 0 &&
      configStats.value.platforms.connected === 0)
  );
});

/**
 * 计算警告数量 - Requirements 1.4
 * 用于在浮动工具栏按钮上显示徽章
 */
const warningCount = computed(() => {
  let count = 0;
  if (!configStats.value.aiModels.hasDefault) count++;
  if (configStats.value.apiServices.configured === 0) count++;
  if (configStats.value.platforms.connected === 0) count++;
  return count;
});

/**
 * 是否有警告 - Requirements 1.4
 */
const hasWarnings = computed(() => warningCount.value > 0);

/**
 * 跳转到设置页面 - Requirements 7.2
 * @param {string} section - 设置页面的区块
 */
const navigateToSettings = (section) => {
  router.push({
    path: "/settings",
    query: { section },
  });
};

/**
 * 刷新配置数据 - Requirements 7.4
 */
const handleRefresh = async () => {
  if (refreshing.value) return;

  refreshing.value = true;
  try {
    await refreshConfigs();
  } finally {
    refreshing.value = false;
  }
};

// 组件挂载时加载配置
onMounted(() => {
  loadAllConfigs();
});

// 暴露警告数量供父组件使用
defineExpose({
  warningCount,
  hasWarnings,
});
</script>

<style scoped>
/**
 * ConfigStatsContent 样式 (增强版)
 * 
 * 为浮动工具栏弹出面板优化的配置统计样式
 * 整合了原 ConfigStatsPanel 的完整功能
 * 
 * Requirements: 1.2, 1.3, 1.4, 7.1, 7.2, 7.3, 7.4
 */

.config-stats-content {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

/* 加载状态 */
.loading-state {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 24px;
  color: var(--color-text-secondary, #909399);
  font-size: 13px;
}

.loading-icon {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

/* 配置列表 */
.config-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

/* 配置状态概览 - Requirements 7.3 */
.config-summary {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 8px;
  font-size: 12px;
  font-weight: 500;
  margin-bottom: 2px;
}

.config-summary.warning-summary {
  background: rgba(251, 191, 36, 0.1);
  color: #b45309;
  border: 1px solid rgba(251, 191, 36, 0.2);
}

.config-summary.success-summary {
  background: rgba(16, 185, 129, 0.1);
  color: #047857;
  border: 1px solid rgba(16, 185, 129, 0.2);
}

/* A-S3：就绪度接口不可用时的如实提示（不显示 0/0） */
.config-unavailable {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  margin-bottom: 6px;
  border-radius: 8px;
  font-size: 12px;
  background: rgba(239, 68, 68, 0.08);
  color: #b91c1c;
  border: 1px solid rgba(239, 68, 68, 0.2);
}

/* A-S3：缺什么 / 怎么配 */
.config-guidance {
  padding: 10px 12px;
  margin-bottom: 8px;
  border-radius: 8px;
  background: rgba(251, 191, 36, 0.08);
  border: 1px solid rgba(251, 191, 36, 0.25);
  font-size: 12px;
  line-height: 1.6;
  color: var(--el-text-color-primary);

  .guidance-title {
    font-weight: 600;
    margin-bottom: 4px;
  }

  .guidance-list {
    margin: 0;
    padding-left: 18px;
  }

  .guidance-next {
    margin-top: 6px;
    color: var(--el-text-color-secondary);
  }
}

.summary-icon {
  font-size: 16px;
}

.summary-text {
  flex: 1;
}

/* 配置项 */
.config-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px;
  background: rgba(0, 0, 0, 0.02);
  border: 1px solid rgba(0, 0, 0, 0.04);
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s ease;
  position: relative;
}

.config-item:hover {
  background: rgba(0, 0, 0, 0.04);
  border-color: rgba(0, 0, 0, 0.08);
  transform: translateX(-2px);
}

.config-item:hover .arrow-icon {
  opacity: 1;
  transform: translateX(0);
}

/* 警告状态 */
.config-item.has-warning {
  background: rgba(251, 191, 36, 0.08);
  border-color: rgba(251, 191, 36, 0.2);
}

.config-item.has-warning:hover {
  background: rgba(251, 191, 36, 0.12);
  border-color: rgba(251, 191, 36, 0.3);
}

/* 配置图标 */
.config-icon {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  color: white;
  flex-shrink: 0;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.12);
}

.config-icon.ai-icon {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.config-icon.api-icon {
  background: linear-gradient(135deg, #10b981 0%, #059669 100%);
}

.config-icon.platform-icon {
  background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
}

/* 配置信息 */
.config-info {
  flex: 1;
  min-width: 0;
}

.config-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--color-text-primary, #303133);
  line-height: 1.3;
  margin-bottom: 4px;
}

.config-status {
  display: flex;
  align-items: center;
  gap: 2px;
  font-size: 13px;
}

.status-value {
  font-weight: 700;
  font-size: 16px;
  color: var(--el-color-primary);
}

.status-separator {
  color: var(--color-text-secondary, #909399);
  margin: 0 2px;
}

.status-total {
  color: var(--color-text-secondary, #909399);
  font-weight: 500;
}

.status-label {
  color: var(--color-text-secondary, #909399);
  margin-left: 6px;
  font-size: 12px;
}

/* 配置标签 - Requirements 1.3 */
.config-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 6px;
}

.config-tag {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  background: rgba(64, 158, 255, 0.1);
  color: var(--el-color-primary);
  font-size: 11px;
  font-weight: 500;
  border-radius: 4px;
}

.config-tag.more-tag {
  background: rgba(0, 0, 0, 0.05);
  color: var(--color-text-secondary, #909399);
}

/* 警告提示文字 - Requirements 7.3 */
.config-warning-text {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 6px;
  font-size: 11px;
  color: #b45309;
}

.config-warning-text .el-icon {
  font-size: 12px;
}

.config-warning-text.warning-partial-text {
  color: #c2410c;
}

/* 警告指示器 - Requirements 1.4 */
.warning-indicator {
  color: #f59e0b;
  font-size: 18px;
  flex-shrink: 0;
  margin-top: 2px;
}

.warning-indicator.warning-partial {
  color: #fb923c;
}

/* 箭头图标 */
.arrow-icon {
  color: var(--color-text-secondary, #909399);
  font-size: 14px;
  opacity: 0;
  transform: translateX(-4px);
  transition: all 0.2s ease;
  flex-shrink: 0;
  margin-top: 4px;
}

/* 刷新区域 - Requirements 7.4 */
.refresh-section {
  padding-top: 10px;
  border-top: 1px solid rgba(0, 0, 0, 0.06);
}

.refresh-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  width: 100%;
  padding: 8px 14px;
  background: transparent;
  border: 1px solid rgba(0, 0, 0, 0.08);
  border-radius: 8px;
  color: var(--color-text-secondary, #606266);
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.refresh-btn:hover:not(:disabled) {
  background: rgba(0, 0, 0, 0.02);
  border-color: var(--el-color-primary);
  color: var(--el-color-primary);
}

.refresh-btn:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.refresh-btn.is-loading .refresh-icon {
  animation: spin 1s linear infinite;
}

/* ==================== 暗色主题 ==================== */

:global(.dark) .config-summary.warning-summary {
  background: rgba(251, 191, 36, 0.15);
  color: #fbbf24;
  border-color: rgba(251, 191, 36, 0.3);
}

:global(.dark) .config-summary.success-summary {
  background: rgba(16, 185, 129, 0.15);
  color: #34d399;
  border-color: rgba(16, 185, 129, 0.3);
}

:global(.dark) .config-item {
  background: rgba(255, 255, 255, 0.03);
  border-color: rgba(255, 255, 255, 0.06);
}

:global(.dark) .config-item:hover {
  background: rgba(255, 255, 255, 0.06);
  border-color: rgba(255, 255, 255, 0.1);
}

:global(.dark) .config-item.has-warning {
  background: rgba(251, 191, 36, 0.1);
  border-color: rgba(251, 191, 36, 0.25);
}

:global(.dark) .config-item.has-warning:hover {
  background: rgba(251, 191, 36, 0.15);
  border-color: rgba(251, 191, 36, 0.35);
}

:global(.dark) .config-name {
  color: var(--color-text-primary, #e5eaf3);
}

:global(.dark) .status-value {
  color: var(--el-color-primary);
}

:global(.dark) .status-separator,
:global(.dark) .status-total,
:global(.dark) .status-label {
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .config-tag {
  background: rgba(64, 158, 255, 0.15);
}

:global(.dark) .config-tag.more-tag {
  background: rgba(255, 255, 255, 0.08);
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .config-warning-text {
  color: #fbbf24;
}

:global(.dark) .config-warning-text.warning-partial-text {
  color: #fb923c;
}

:global(.dark) .arrow-icon {
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .refresh-section {
  border-top-color: rgba(255, 255, 255, 0.08);
}

:global(.dark) .refresh-btn {
  border-color: rgba(255, 255, 255, 0.1);
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .refresh-btn:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.04);
  border-color: var(--el-color-primary);
  color: var(--el-color-primary);
}

:global(.dark) .loading-state {
  color: var(--color-text-secondary, #a3a6ad);
}
</style>
