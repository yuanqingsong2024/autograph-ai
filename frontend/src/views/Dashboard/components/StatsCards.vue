<template>
  <div class="stats-overview">
    <!-- 数据采集卡片 -->
    <div
      class="stats-card modern-card"
      @click="$emit('navigate', 'data-collection')"
    >
      <div class="trend-badge" :class="getTrendClass(stats.dataGrowth)">
        <el-icon>
          <ArrowUp v-if="stats.dataGrowth >= 0" />
          <ArrowUp v-else style="transform: rotate(180deg)" />
        </el-icon>
        {{ Math.abs(stats.dataGrowth || 0).toFixed(1) }}%
      </div>
      <div class="card-body">
        <div class="icon-wrapper">
          <div class="stats-icon data-collection">
            <el-icon><Collection /></el-icon>
          </div>
        </div>
        <h3 class="card-title">数据采集</h3>
        <div class="stats-value">
          <span class="number">{{ formatNumber(stats.totalCollectedData) }}</span>
          <span class="unit">条记录</span>
        </div>
        <div class="stats-detail">今日新增: {{ stats.todayDataCollection || 0 }}</div>
      </div>
    </div>

    <!-- AI生成卡片 -->
    <div
      class="stats-card modern-card"
      @click="$emit('navigate', 'ai-generation')"
    >
      <div class="trend-badge" :class="getTrendClass(stats.contentGrowth)">
        <el-icon>
          <ArrowUp v-if="stats.contentGrowth >= 0" />
          <ArrowUp v-else style="transform: rotate(180deg)" />
        </el-icon>
        {{ Math.abs(stats.contentGrowth || 0).toFixed(1) }}%
      </div>
      <div class="card-body">
        <div class="icon-wrapper">
          <div class="stats-icon ai-generation">
            <el-icon><MagicStick /></el-icon>
          </div>
        </div>
        <h3 class="card-title">AI生成</h3>
        <div class="stats-value">
          <span class="number">{{ formatNumber(stats.totalGeneratedContent) }}</span>
          <span class="unit">篇内容</span>
        </div>
        <div class="stats-detail">成功率: {{ (stats.successRate || 0).toFixed(1) }}%</div>
      </div>
    </div>

    <!-- 内容发布卡片 -->
    <div
      class="stats-card modern-card"
      @click="$emit('navigate', 'publishing')"
    >
      <div class="trend-badge" :class="getTrendClass(stats.publishGrowth)">
        <el-icon>
          <ArrowUp v-if="stats.publishGrowth >= 0" />
          <ArrowUp v-else style="transform: rotate(180deg)" />
        </el-icon>
        {{ Math.abs(stats.publishGrowth || 0).toFixed(1) }}%
      </div>
      <div class="card-body">
        <div class="icon-wrapper">
          <div class="stats-icon content-publishing">
            <el-icon><Share /></el-icon>
          </div>
        </div>
        <h3 class="card-title">内容发布</h3>
        <div class="stats-value">
          <span class="number">{{ formatNumber(stats.totalPublishedContent) }}</span>
          <span class="unit">次发布</span>
        </div>
        <div class="stats-detail">成功率: {{ (stats.publishSuccessRate || 0).toFixed(1) }}%</div>
      </div>
    </div>

    <!-- 系统状态卡片 -->
    <div class="stats-card modern-card" @click="$emit('navigate', 'settings')">
      <div class="status-badge" :class="getStatusClass('normal')">
        <el-icon><CircleCheck /></el-icon>
        <span>正常</span>
      </div>
      <div class="card-body">
        <div class="icon-wrapper">
          <div class="stats-icon platform-config">
            <el-icon><Setting /></el-icon>
          </div>
        </div>
        <h3 class="card-title">系统状态</h3>
        <div class="stats-value">
          <span class="number">{{ formatPercentage(stats.successRate / 100) }}</span>
          <span class="unit">整体成功率</span>
        </div>
        <div class="stats-detail">活跃: {{ stats.activePlatforms || 3 }} 个平台</div>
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
/* ============================================================================
   统计卡片网格 - 使用CSS变量确保布局一致性
   需求: 3.1, 3.2, 3.3 - 主题切换时布局保持不变
   ============================================================================ */
.stats-overview {
  display: grid;
  /* 使用CSS变量定义网格布局 - 主题无关 */
  grid-template-columns: var(--stats-grid-columns, repeat(4, 1fr));
  gap: var(--stats-gap, 16px);
  padding: 0;
  margin: 0 !important;
}

/* 移除所有卡片的下边距 - 间距由 grid gap 统一控制 */
.stats-overview > .stats-card {
  margin-bottom: 0 !important;
}

/* ============================================================================
   统计卡片 - 布局属性与颜色属性分离
   需求: 3.4, 3.5 - 深色主题只修改颜色相关属性
   ============================================================================ */
.stats-card {
  /* === 布局属性 - 主题无关，使用CSS变量 === */
  padding: var(--stats-card-padding, 16px);
  border-radius: var(--stats-card-border-radius, 14px);
  min-height: var(--stats-card-min-height, 160px);
  max-height: var(--stats-card-max-height, 200px);
  display: flex;
  flex-direction: column;
  position: relative;
  overflow: hidden;
  cursor: pointer;
  
  /* === 颜色属性 - 浅色主题默认值 === */
  background: var(--stats-card-bg, white);
  border: 1px solid var(--stats-card-border, #e5e7eb);
  
  /* === 过渡效果 === */
  transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease, background-color 0.25s ease;

  &:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 20px var(--stats-card-shadow-hover, rgba(0, 0, 0, 0.1));
    border-color: var(--stats-card-border-hover, rgba(102, 126, 234, 0.3));
  }

  /* 卡片顶部彩条 - 高度使用CSS变量 */
  &::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: var(--stats-card-top-bar-height, 4px);
    background: var(--card-gradient);
    border-radius: var(--stats-card-border-radius, 14px) var(--stats-card-border-radius, 14px) 0 0;
  }

  /* === 深色主题 - 仅修改颜色属性 === */
  .dark & {
    --stats-card-bg: rgba(30, 41, 59, 0.95);
    --stats-card-border: rgba(71, 85, 105, 0.5);
    --stats-card-border-hover: rgba(102, 126, 234, 0.5);
    --stats-card-shadow-hover: rgba(0, 0, 0, 0.3);
  }

  /* 趋势徽章 - 右上角绝对定位 */
  .trend-badge {
    /* === 布局属性 - 主题无关 === */
    position: absolute;
    right: 12px;
    top: 12px;
    display: inline-flex;
    align-items: center;
    gap: 3px;
    padding: 4px 8px;
    border-radius: 10px;
    font-size: 11px;
    font-weight: 600;
    z-index: 10;

    .el-icon {
      font-size: 11px;
    }

    /* === 颜色属性 - 浅色主题 === */
    &.trend-up {
      background: var(--trend-up-bg, #ecfdf5);
      color: var(--trend-up-color, #059669);
    }

    &.trend-down {
      background: var(--trend-down-bg, #fef2f2);
      color: var(--trend-down-color, #dc2626);
    }

    &.trend-neutral {
      background: var(--trend-neutral-bg, #f3f4f6);
      color: var(--trend-neutral-color, #6b7280);
    }

    /* === 深色主题 - 仅修改颜色变量 === */
    .dark & {
      &.trend-up {
        --trend-up-bg: rgba(5, 150, 105, 0.15);
        --trend-up-color: #34d399;
      }
      &.trend-down {
        --trend-down-bg: rgba(220, 38, 38, 0.15);
        --trend-down-color: #f87171;
      }
      &.trend-neutral {
        --trend-neutral-bg: rgba(107, 114, 128, 0.15);
        --trend-neutral-color: #9ca3af;
      }
    }
  }

  /* 状态徽章 - 右上角绝对定位 */
  .status-badge {
    /* === 布局属性 - 主题无关 === */
    position: absolute;
    right: 12px;
    top: 12px;
    padding: 4px 8px;
    border-radius: 10px;
    font-size: 11px;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    gap: 3px;
    z-index: 10;

    /* === 颜色属性 - 浅色主题 === */
    &.status-normal {
      background: var(--status-normal-bg, #ecfdf5);
      color: var(--status-normal-color, #059669);
      border: 1px solid var(--status-normal-border, #a7f3d0);

      .el-icon {
        color: var(--status-normal-color, #059669);
        font-size: 11px;
      }
    }

    &.status-warning {
      background: var(--status-warning-bg, #fffbeb);
      color: var(--status-warning-color, #d97706);
      border: 1px solid var(--status-warning-border, #fcd34d);

      .el-icon {
        color: var(--status-warning-color, #d97706);
        font-size: 11px;
      }
    }

    &.status-error {
      background: var(--status-error-bg, #fef2f2);
      color: var(--status-error-color, #dc2626);
      border: 1px solid var(--status-error-border, #fca5a5);

      .el-icon {
        color: var(--status-error-color, #dc2626);
        font-size: 11px;
      }
    }

    /* === 深色主题 - 仅修改颜色变量 === */
    .dark & {
      &.status-normal {
        --status-normal-bg: rgba(5, 150, 105, 0.15);
        --status-normal-color: #34d399;
        --status-normal-border: rgba(52, 211, 153, 0.3);
      }
      &.status-warning {
        --status-warning-bg: rgba(251, 191, 36, 0.15);
        --status-warning-color: #fbbf24;
        --status-warning-border: rgba(251, 191, 36, 0.3);
      }
      &.status-error {
        --status-error-bg: rgba(220, 38, 38, 0.15);
        --status-error-color: #f87171;
        --status-error-border: rgba(248, 113, 113, 0.3);
      }
    }
  }

  /* 卡片主体 - 垂直居中布局 */
  .card-body {
    /* === 布局属性 - 主题无关，使用CSS变量 === */
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
    justify-content: center !important;
    flex: 1 !important;
    text-align: center;
    padding: var(--stats-card-body-padding, 16px) !important;
    min-height: 0;
    margin-top: 0 !important;
  }

  /* 图标容器 - 居中，使用CSS变量定义尺寸 */
  .icon-wrapper {
    /* === 布局属性 - 主题无关 === */
    display: flex;
    align-items: center;
    justify-content: center;
    margin-bottom: var(--stats-card-icon-margin-bottom, 10px);
    height: var(--stats-icon-size, 48px) !important;
    min-height: var(--stats-icon-size, 48px) !important;
    max-height: var(--stats-icon-size, 48px) !important;
    flex-shrink: 0 !important;
  }

  .stats-icon {
    /* === 布局属性 - 主题无关，使用CSS变量 === */
    width: var(--stats-icon-size, 48px) !important;
    height: var(--stats-icon-size, 48px) !important;
    min-width: var(--stats-icon-size, 48px) !important;
    min-height: var(--stats-icon-size, 48px) !important;
    max-width: var(--stats-icon-size, 48px) !important;
    max-height: var(--stats-icon-size, 48px) !important;
    border-radius: var(--stats-icon-border-radius, 12px);
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    flex-shrink: 0 !important;
    
    /* === 颜色属性 === */
    color: var(--stats-icon-color, white);
    box-shadow: var(--stats-icon-shadow, 0 4px 12px rgba(0, 0, 0, 0.15));

    .el-icon {
      font-size: var(--stats-icon-font-size, 22px);
      color: var(--stats-icon-color, white);
      width: var(--stats-icon-font-size, 22px) !important;
      height: var(--stats-icon-font-size, 22px) !important;
    }
  }

  /* 卡片标题 */
  .card-title {
    /* === 布局属性 - 主题无关 === */
    margin: 0 0 var(--stats-card-title-margin-bottom, 12px) 0;
    font-size: 14px;
    font-weight: 600;
    line-height: 1.3;
    
    /* === 颜色属性 === */
    color: var(--stats-card-title-color, #374151);

    .dark & {
      --stats-card-title-color: #e2e8f0;
    }
  }

  /* 数值区域 */
  .stats-value {
    /* === 布局属性 - 主题无关 === */
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 2px;
    margin-bottom: var(--stats-card-value-margin-bottom, 8px);

    .number {
      /* === 布局属性 === */
      font-size: 32px;
      font-weight: 700;
      line-height: 1.1;
      letter-spacing: -0.5px;
      
      /* === 颜色属性 === */
      color: var(--stats-value-number-color, #111827);

      .dark & {
        --stats-value-number-color: #f8fafc;
      }
    }

    .unit {
      /* === 布局属性 === */
      font-size: 13px;
      font-weight: 500;
      
      /* === 颜色属性 === */
      color: var(--stats-value-unit-color, #6b7280);

      .dark & {
        --stats-value-unit-color: #94a3b8;
      }
    }
  }

  /* 详情区域 */
  .stats-detail {
    /* === 布局属性 - 主题无关 === */
    font-size: 12px;
    font-weight: 500;
    padding-top: 6px;
    margin-top: 0;
    width: 100%;
    
    /* === 颜色属性 === */
    color: var(--stats-detail-color, #9ca3af);
    border-top: 1px dashed var(--stats-detail-border-color, rgba(0, 0, 0, 0.06));

    .dark & {
      --stats-detail-color: #64748b;
      --stats-detail-border-color: rgba(255, 255, 255, 0.08);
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
    color: #92400e;

    .el-icon {
      color: #92400e;
    }
  }
}

/* ============================================================================
   响应式设计 - 使用CSS变量确保布局一致性
   需求: 3.1, 3.2, 3.3 - 布局属性通过CSS变量在:root中定义
   ============================================================================ */
@media (max-width: 1024px) {
  .stats-overview {
    /* 使用CSS变量，值在variables.css中定义 */
    grid-template-columns: var(--stats-grid-columns);
    gap: var(--stats-gap);
    margin-bottom: 0;
  }

  .stats-card {
    min-height: var(--stats-card-min-height);
  }
}

@media (max-width: 640px) {
  .stats-overview {
    /* 使用CSS变量，值在variables.css中定义 */
    grid-template-columns: var(--stats-grid-columns);
    gap: var(--stats-gap);
    padding: 0;
    margin-bottom: 0;
  }

  .stats-card {
    min-height: var(--stats-card-min-height, auto);
    flex-direction: row;
    align-items: center;
    padding: var(--stats-card-padding, 14px 16px);

    &::before {
      width: var(--stats-card-top-bar-height, 4px);
      height: 100%;
      top: 0;
      left: 0;
      right: auto;
      border-radius: var(--stats-card-border-radius, 14px) 0 0 var(--stats-card-border-radius, 14px);
    }

    .trend-badge,
    .status-badge {
      position: relative;
      right: auto;
      top: auto;
      order: 3;
      margin-left: auto;
    }

    .card-body {
      flex-direction: row;
      align-items: center;
      gap: 12px;
      padding-top: 0;
      text-align: left;
    }

    .icon-wrapper {
      margin-bottom: 0;
    }

    .stats-icon {
      width: 40px;
      height: 40px;

      .el-icon {
        font-size: 18px;
      }
    }

    .card-title {
      margin: 0;
      font-size: 13px;
    }

    .stats-value {
      flex-direction: row;
      gap: 4px;
      margin-bottom: 0;
      align-items: baseline;

      .number {
        font-size: 24px;
      }

      .unit {
        font-size: 12px;
      }
    }

    .stats-detail {
      display: none;
    }
  }
}
</style>
