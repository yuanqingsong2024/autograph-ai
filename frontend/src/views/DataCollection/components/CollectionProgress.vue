<template>
  <el-card
    v-if="visible"
    class="collection-progress modern-card"
    shadow="hover"
  >
    <template #header>
      <div class="card-header-enhanced">
        <div class="header-left">
          <div class="header-icon animated">
            <el-icon><Loading /></el-icon>
          </div>
          <div class="header-info">
            <h3 class="header-title">采集进度</h3>
            <p class="header-subtitle">正在从 {{ platformLabel }} 采集数据</p>
          </div>
        </div>
      </div>
    </template>

    <div class="progress-content-enhanced">
      <el-progress
        :percentage="progress.percentage"
        :status="progress.status"
        :stroke-width="12"
        :format="formatPercentage"
      />
      <div class="progress-info-enhanced">
        <div class="progress-stat">
          <span class="stat-label">已完成</span>
          <span class="stat-value">
            {{ progress.current }} / {{ progress.total }}
          </span>
        </div>
        <div class="progress-stat">
          <span class="stat-label">当前平台</span>
          <span class="stat-value">{{ platformLabel }}</span>
        </div>
      </div>
    </div>
  </el-card>
</template>

<script setup>
/**
 * CollectionProgress - 数据采集进度显示组件
 *
 * @component
 * @example
 * <CollectionProgress
 *   :visible="collecting"
 *   :progress="progressData"
 *   :platform-label="currentPlatform"
 * />
 */

import { computed } from "vue";
import { Loading } from "@element-plus/icons-vue";

/**
 * Props定义
 */
const props = defineProps({
  /** 是否显示进度卡片 */
  visible: {
    type: Boolean,
    default: false,
  },
  /** 进度数据对象 */
  progress: {
    type: Object,
    required: true,
    validator: (value) => {
      return (
        typeof value.percentage === "number" &&
        typeof value.current === "number" &&
        typeof value.total === "number"
      );
    },
  },
  /** 当前平台标签 */
  platformLabel: {
    type: String,
    default: "未知平台",
  },
});

/**
 * 格式化百分比显示
 * @param {number} percentage - 百分比值
 * @returns {string} 格式化后的百分比文本
 */
const formatPercentage = (percentage) => {
  return `${percentage.toFixed(1)}%`;
};
</script>

<style scoped>
.collection-progress {
  margin-bottom: 20px;
}

.header-icon.animated {
  animation: rotate 2s linear infinite;
}

@keyframes rotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

.progress-content-enhanced {
  padding: 20px 0;
}

.progress-info-enhanced {
  display: flex;
  justify-content: space-around;
  margin-top: 20px;
}

.progress-stat {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.stat-label {
  font-size: 14px;
  color: var(--el-text-color-secondary);
}

.stat-value {
  font-size: 18px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}
</style>
