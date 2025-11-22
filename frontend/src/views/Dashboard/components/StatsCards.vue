<template>
  <div class="stats-overview">
    <div
      class="stats-card modern-card"
      @click="$emit('navigate', 'data-collection')"
    >
      <div class="card-header">
        <div class="stats-icon data-collection">
          <el-icon><Collection /></el-icon>
        </div>
        <div class="trend-indicator" :class="getTrendClass(stats.dataGrowth)">
          <el-icon
            ><ArrowUp v-if="stats.dataGrowth >= 0" /><ArrowUp
              v-else
              style="transform: rotate(180deg)"
          /></el-icon>
          {{ Math.abs(stats.dataGrowth || 0).toFixed(1) }}%
        </div>
      </div>
      <div class="stats-content">
        <h3 class="stats-title">数据采集</h3>
        <p class="stats-number">
          {{ formatNumber(stats.totalCollectedData) }}
        </p>
        <p class="stats-label">条记录</p>
        <div class="stats-detail">
          <span>今日新增: {{ stats.todayDataCollection || 0 }}</span>
        </div>
      </div>
    </div>

    <div
      class="stats-card modern-card"
      @click="$emit('navigate', 'ai-generation')"
    >
      <div class="card-header">
        <div class="stats-icon ai-generation">
          <el-icon><MagicStick /></el-icon>
        </div>
        <div
          class="trend-indicator"
          :class="getTrendClass(stats.contentGrowth)"
        >
          <el-icon
            ><ArrowUp v-if="stats.contentGrowth >= 0" /><ArrowUp
              v-else
              style="transform: rotate(180deg)"
          /></el-icon>
          {{ Math.abs(stats.contentGrowth || 0).toFixed(1) }}%
        </div>
      </div>
      <div class="stats-content">
        <h3 class="stats-title">AI生成</h3>
        <p class="stats-number">
          {{ formatNumber(stats.totalGeneratedContent) }}
        </p>
        <p class="stats-label">篇内容</p>
        <div class="stats-detail">
          <span>成功率: {{ (stats.successRate || 0).toFixed(1) }}%</span>
        </div>
      </div>
    </div>

    <div
      class="stats-card modern-card"
      @click="$emit('navigate', 'publishing')"
    >
      <div class="card-header">
        <div class="stats-icon content-publishing">
          <el-icon><Share /></el-icon>
        </div>
        <div
          class="trend-indicator"
          :class="getTrendClass(stats.publishGrowth)"
        >
          <el-icon
            ><ArrowUp v-if="stats.publishGrowth >= 0" /><ArrowUp
              v-else
              style="transform: rotate(180deg)"
          /></el-icon>
          {{ Math.abs(stats.publishGrowth || 0).toFixed(1) }}%
        </div>
      </div>
      <div class="stats-content">
        <h3 class="stats-title">内容发布</h3>
        <p class="stats-number">
          {{ formatNumber(stats.totalPublishedContent) }}
        </p>
        <p class="stats-label">次发布</p>
        <div class="stats-detail">
          <span>成功率: {{ (stats.publishSuccessRate || 0).toFixed(1) }}%</span>
        </div>
      </div>
    </div>

    <div class="stats-card modern-card" @click="$emit('navigate', 'settings')">
      <div class="card-header">
        <div class="stats-icon platform-config">
          <el-icon><Setting /></el-icon>
        </div>
        <div class="status-badge" :class="getStatusClass('normal')">
          <el-icon><CircleCheck /></el-icon>
          <span>正常</span>
        </div>
      </div>
      <div class="stats-content">
        <h3 class="stats-title">系统状态</h3>
        <p class="stats-number">
          {{ formatPercentage(stats.successRate / 100) }}
        </p>
        <p class="stats-label">整体成功率</p>
        <div class="stats-detail">
          <span>活跃: {{ stats.activePlatforms || 3 }} 个平台</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
/**
 * StatsCards - 仪表板统计卡片组件
 *
 * @component
 * @example
 * <StatsCards
 *   :stats="statsData"
 *   :loading="isLoading"
 *   @navigate="handleNavigate"
 * />
 */
import { formatNumber, formatPercentage } from "@/utils";
import {
  Collection,
  MagicStick,
  Share,
  ArrowUp,
  Setting,
  CircleCheck,
} from "@element-plus/icons-vue";

/**
 * Props定义
 */
const props = defineProps({
  /** 统计数据对象 */
  stats: {
    type: Object,
    required: true,
    default: () => ({
      totalCollectedData: 0,
      totalGeneratedContent: 0,
      totalPublishedContent: 0,
      successRate: 0,
      dataGrowth: 0,
      contentGrowth: 0,
      publishGrowth: 0,
      todayDataCollection: 0,
      publishSuccessRate: 0,
      activePlatforms: 3,
    }),
  },
  /** 是否正在加载 */
  loading: {
    type: Boolean,
    default: false,
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 导航到指定页面 */
  navigate: (route) => typeof route === "string",
});

/**
 * 获取趋势样式类
 * @param {number} trend - 趋势值
 * @returns {string} CSS类名
 */
const getTrendClass = (trend) => {
  if (trend > 0) return "trend-up";
  if (trend < 0) return "trend-down";
  return "trend-neutral";
};

/**
 * 获取状态样式类
 * @param {string} status - 状态值
 * @returns {string} CSS类名
 */
const getStatusClass = (status) => {
  switch (status) {
    case "normal":
      return "status-normal";
    case "warning":
      return "status-warning";
    case "error":
      return "status-error";
    default:
      return "status-unknown";
  }
};
</script>

<style lang="scss" scoped>
/* 统计卡片网格 */
.stats-overview {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 24px;
  padding: 0 20px;
  margin-bottom: 32px;
}

/* 统计卡片 */
.stats-card {
  background: white;
  border-radius: 16px;
  padding: 24px;
  border: 1px solid #e5e7eb;
  cursor: pointer;
  transition: all 0.3s ease;
  position: relative;
  overflow: visible;
  display: flex;
  flex-direction: column;
  justify-content: space-between;

  &:hover {
    transform: translateY(-4px) scale(1.01);
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
    border-color: rgba(102, 126, 234, 0.3);
  }

  &::before {
    content: "";
    position: absolute;
    top: -1px;
    left: -1px;
    right: -1px;
    height: 7px;
    background: var(--card-gradient);
    transition: all 0.3s ease;
    border-radius: 17px 17px 0 0;
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.12);
    z-index: 1;
  }

  &:hover::before {
    height: 9px;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.18);
  }

  &::after {
    content: "";
    position: absolute;
    top: -50%;
    left: -50%;
    width: 200%;
    height: 200%;
    background: radial-gradient(
      circle,
      rgba(255, 255, 255, 0.3) 0%,
      transparent 70%
    );
    opacity: 0;
    transition: opacity 0.3s ease;
  }

  &:hover::after {
    opacity: 1;
  }

  .dark & {
    background: rgba(30, 41, 59, 0.95);
    border-color: rgba(71, 85, 105, 0.5);

    &:hover {
      border-color: rgba(102, 126, 234, 0.5);
    }
  }

  .card-header {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 12px;
    margin-bottom: 16px;

    .stats-icon {
      width: 56px;
      height: 56px;
      border-radius: 16px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 26px;
      color: white;
      box-shadow: 0 6px 16px rgba(0, 0, 0, 0.2);
      position: relative;
      transition: all 0.3s ease;

      &::before {
        content: "";
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        border-radius: 18px;
        background: linear-gradient(
          135deg,
          rgba(255, 255, 255, 0.3) 0%,
          transparent 100%
        );
        opacity: 0;
        transition: opacity 0.3s ease;
      }

      .stats-card:hover & {
        transform: scale(1.1) rotate(5deg);

        &::before {
          opacity: 1;
        }
      }
    }

    .trend-indicator {
      display: inline-flex;
      align-items: center;
      gap: 3px;
      padding: 4px 10px;
      border-radius: 20px;
      font-size: 11px;
      font-weight: 600;
      position: absolute;
      top: 12px;
      right: 12px;

      &.trend-up {
        background: #f0f9ff;
        color: #0ea5e9;
      }

      &.trend-down {
        background: #fef2f2;
        color: #ef4444;
      }

      &.trend-neutral {
        background: #f9fafb;
        color: #1a1a1a;
      }
    }

    .status-badge {
      padding: 6px 14px;
      border-radius: 20px;
      font-size: 11px;
      font-weight: 700;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      box-shadow: 0 3px 10px rgba(0, 0, 0, 0.12);
      transition: all 0.3s ease;
      letter-spacing: 0.3px;
      position: absolute;
      top: 12px;
      right: 12px;

      &.status-normal {
        background: linear-gradient(135deg, #d1fae5 0%, #a7f3d0 100%);
        color: #065f46;
        border: 2px solid #6ee7b7;

        .el-icon {
          color: #059669;
          font-size: 16px;
          font-weight: bold;
        }
      }

      &.status-warning {
        background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%);
        color: #92400e;
        border: 2px solid #fcd34d;

        .el-icon {
          color: #d97706;
          font-size: 16px;
          font-weight: bold;
        }
      }

      &.status-error {
        background: linear-gradient(135deg, #fecaca 0%, #fca5a5 100%);
        color: #991b1b;
        border: 2px solid #f87171;

        .el-icon {
          color: #dc2626;
          font-size: 16px;
          font-weight: bold;
        }
      }

      &:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(0, 0, 0, 0.18);
      }

      span {
        font-weight: 700;
      }
    }
  }

  .stats-content {
    min-width: 0;
    max-width: 100%;
    overflow: hidden;
    text-align: center;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
    flex: 1;

    .stats-title {
      margin: 0;
      font-size: 13px !important;
      font-weight: 600;
      color: #1f2937;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      width: 100%;
      height: 18px;
      line-height: 18px;
    }

    .stats-number {
      margin: 0;
      font-size: 32px !important;
      font-weight: 700;
      line-height: 1.2;
      height: 38px;
      color: #111827;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      width: 100%;
    }

    .stats-label {
      margin: 0;
      color: #6b7280;
      font-size: 11px !important;
      font-weight: 500;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      width: 100%;
      height: 16px;
      line-height: 16px;
    }

    .stats-detail {
      font-size: 11px !important;
      color: #4a5568;
      font-weight: 500;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      width: 100%;
      height: 16px;
      line-height: 16px;
      margin-top: 4px;
      padding-top: 8px;
      border-top: 1px solid rgba(0, 0, 0, 0.06);
    }
  }
}

/* 卡片渐变色 */
.stats-card:nth-child(1) {
  --card-gradient: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);

  .stats-icon {
    background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  }
}

.stats-card:nth-child(2) {
  --card-gradient: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);

  .stats-icon {
    background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  }
}

.stats-card:nth-child(3) {
  --card-gradient: linear-gradient(135deg, #4ecdc4 0%, #44a08d 100%);

  .stats-icon {
    background: linear-gradient(135deg, #4ecdc4 0%, #44a08d 100%);
  }
}

.stats-card:nth-child(4) {
  --card-gradient: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%);

  .stats-icon {
    background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%);
    color: #8b4513;
  }
}

// 响应式设计
@media (max-width: 768px) {
  .stats-overview {
    grid-template-columns: repeat(2, 1fr);
    padding: 0 16px;
  }
}

@media (max-width: 480px) {
  .stats-overview {
    grid-template-columns: 1fr;
    padding: 0 12px;
  }

  .stats-card {
    padding: 20px;

    .card-header {
      flex-direction: column;
      align-items: flex-start;
      gap: 12px;
    }

    .stats-content .stats-number {
      font-size: 28px;
    }
  }
}
</style>
