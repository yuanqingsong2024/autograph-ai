<template>
  <div class="stats-overview l-grid l-grid-cols-4 l-grid-desktop-4 l-grid-tablet-2 l-grid-mobile-1" data-testid="stats-grid">
    <!-- 骨架屏加载态 -->
    <template v-if="loading">
      <SkeletonCard v-for="i in 4" :key="i" class="stats-card-skeleton" />
    </template>

    <!-- 实际卡片内容 -->
    <template v-else>
      <!-- 数据采集卡片 -->
      <div
        class="stats-card modern-card ripple-container"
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
          <span class="number">{{
            formatNumber(animatedStats.totalCollectedData)
          }}</span>
          <span class="unit">条记录</span>
        </div>
        <div class="stats-detail">
          今日新增: {{ formatNumber(animatedStats.todayDataCollection) }}
        </div>
      </div>
    </div>

    <!-- AI生成卡片 -->
    <div
      class="stats-card modern-card ripple-container"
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
          <span class="number">{{
            formatNumber(animatedStats.totalGeneratedContent)
          }}</span>
          <span class="unit">篇内容</span>
        </div>
        <div class="stats-detail">
          成功率: {{ (stats.successRate || 0).toFixed(1) }}%
        </div>
      </div>
    </div>

    <!-- 内容发布卡片 -->
    <div
      class="stats-card modern-card ripple-container"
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
          <span class="number">{{
            formatNumber(animatedStats.totalPublishedContent)
          }}</span>
          <span class="unit">次发布</span>
        </div>
        <div class="stats-detail">
          成功率: {{ (stats.publishSuccessRate || 0).toFixed(1) }}%
        </div>
      </div>
    </div>

    <!-- 系统状态卡片：徽章读真实探针 systemHealth.status，与底部「系统健康」同源判定 -->
    <div class="stats-card modern-card ripple-container" @click="$emit('navigate', 'settings')">
    <div class="status-badge" :class="systemHealthClass">
      <el-icon>
        <CircleCheck v-if="isHealthy" />
        <Warning v-else />
      </el-icon>
      <span>{{ systemHealthLabel }}</span>
    </div>
      <div class="card-body">
        <div class="icon-wrapper">
          <div class="stats-icon platform-config">
            <el-icon><Setting /></el-icon>
          </div>
        </div>
        <h3 class="card-title">系统状态</h3>
        <div class="stats-value">
          <span class="number">{{
            formatPercentage(animatedStats.successRate / 100)
          }}</span>
          <span class="unit">整体成功率</span>
        </div>
        <div class="stats-detail">
          活跃: {{ stats.activePlatforms || 0 }} 个平台
        </div>
      </div>
    </div>
    </template>
  </div>
</template>

<script setup>
/**
 * StatsCards - 仪表板统计卡片组件
 * 
 * 优化内容：
 * - 使用骨架屏替代空白加载态
 * - 为卡片添加涟漪点击效果
 * - 卡片使用 Stagger 动画（通过 CSS 类实现）
 *
 * @component
 * @example
 * <StatsCards
 *   :stats="statsData"
 *   :loading="isLoading"
 *   @navigate="handleNavigate"
 * />
 */
import { reactive, watch, onMounted, nextTick } from "vue";
import { formatNumber as rawFormatNumber, formatPercentage } from "@/utils";
import {
  Collection,
  MagicStick,
  Share,
  ArrowUp,
  Setting,
  CircleCheck,
  Warning,
} from "@element-plus/icons-vue";
import { healthText, healthClass } from "@/utils/healthStatus";
import { useNumberAnimation } from "@/composables/useNumberAnimation";
// 导入优化组件和 Hooks
import SkeletonCard from '@/components/SkeletonCard.vue';
import { useRipple } from '@/composables/useRipple';
import { applyStaggerAnimation } from '@/composables/useStaggerAnimation';

// 数值格式化 - 对动画产生的浮点数取整
const formatNumber = (val) => rawFormatNumber(Math.round(val));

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
  /** 系统健康探针读数（顶部「系统状态」徽章的真实来源，与底部卡片同源） */
  systemHealth: {
    type: Object,
    default: () => ({}),
  },
});

/**
 * Emits定义
 */
defineEmits({
  /** 导航到指定页面 */
  navigate: (route) => typeof route === "string",
});

/**
 * 动画状态数值
 */
const animatedStats = reactive({
  totalCollectedData: 0,
  todayDataCollection: 0,
  totalGeneratedContent: 0,
  totalPublishedContent: 0,
  successRate: 0,
});

// 初始化动画Hooks
// 传 **getter** 而不是 `props.stats.x`：后者在 setup 时只会被求值一次，
// 数据异步到达后动画目标仍是 0，卡片数字就永远显示 0（A5：计数必须反映真实值）。
const totalCollectedAnim = useNumberAnimation(
  0,
  () => props.stats.totalCollectedData,
);
const todayDataAnim = useNumberAnimation(0, () => props.stats.todayDataCollection);
const totalGeneratedAnim = useNumberAnimation(
  0,
  () => props.stats.totalGeneratedContent,
);
const totalPublishedAnim = useNumberAnimation(
  0,
  () => props.stats.totalPublishedContent,
);
const successRateAnim = useNumberAnimation(0, () => props.stats.successRate || 0);

// 监听动画值更新到 reactive 对象
watch(
  totalCollectedAnim.currentVal,
  (v) => (animatedStats.totalCollectedData = v),
);
watch(todayDataAnim.currentVal, (v) => (animatedStats.todayDataCollection = v));
watch(
  totalGeneratedAnim.currentVal,
  (v) => (animatedStats.totalGeneratedContent = v),
);
watch(
  totalPublishedAnim.currentVal,
  (v) => (animatedStats.totalPublishedContent = v),
);
watch(successRateAnim.currentVal, (v) => (animatedStats.successRate = v));

// 监听props变化更新目标值 (useNumberAnimation内部已处理watch逻辑，这里无需手动更新，除非需要重启)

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

// ==================== 顶部「系统状态」徽章：与底部「系统健康」同源（R3） ====================
// 改动前徽章硬编码 getStatusClass('normal') + <span>正常</span>，从不读探针，
// 于是顶部恒「正常」、底部却「降级」。现在两处共用 healthStatus 的同一判定与文案。
/** 顶部徽章文案：读真实探针 systemHealth.status，缺省「未知」（不用「正常」顶替） */
const systemHealthLabel = computed(() => healthText(props.systemHealth?.status));
/** 顶部徽章样式类：与底部卡片同一套 healthClass 映射 */
const systemHealthClass = computed(() => healthClass(props.systemHealth?.status));
/** 是否健康：只有探针明确 healthy 才打勾，降级/异常/未配置/未知都显示警示图标 */
const isHealthy = computed(() => props.systemHealth?.status === "healthy");

// ==================== 交互动效优化 ====================

// 使用涟漪效果
const { addRipple } = useRipple();

/**
 * 应用卡片动画效果
 */
const applyCardAnimations = () => {
  nextTick(() => {
    // 为卡片添加 Stagger 动画
    applyStaggerAnimation('.stats-card', {
      type: 'scale',
      delay: 0.05,
      maxItems: 4,
    });

    // 为卡片添加涟漪效果
    const cards = document.querySelectorAll('.stats-card.ripple-container');
    cards.forEach(card => {
      card.addEventListener('click', addRipple);
    });
  });
};

// 组件挂载时应用优化
onMounted(() => {
  if (!props.loading) {
    applyCardAnimations();
  }
});

// 监听 loading 状态变化
watch(
  () => props.loading,
  (newVal) => {
    if (!newVal) {
      applyCardAnimations();
    }
  }
);
</script>

<style lang="scss" scoped>
/* ============================================================================
   统计卡片网格 - 使用CSS变量确保布局一致性
   需求: 3.1, 3.2, 3.3 - 主题切换时布局保持不变
   ============================================================================ */
.stats-overview {
  display: grid;
  /* QA R2 BUG-018: 列数由 l-grid / l-grid-{desktop,tablet,mobile}-N 类决定，此处不再覆盖 grid-template-columns */
  gap: var(--spacing-card-gap, 12px);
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
  padding: var(--stats-card-padding, 12px 16px);
  border-radius: var(--stats-card-border-radius, 12px);
  height: 100%;
  min-height: var(--stats-card-min-height, 140px); /* 稍微增加高度 */
  display: flex;
  flex-direction: column;
  position: relative;
  overflow: hidden;
  cursor: pointer;
  backdrop-filter: blur(10px);

  /* === 颜色属性 - 浅色主题默认值 === */
  background: var(--stats-card-bg, rgba(255, 255, 255, 0.8));
  border: 1px solid var(--stats-card-border, rgba(229, 231, 235, 0.6));
  box-shadow:
    0 4px 6px -1px rgba(0, 0, 0, 0.05),
    0 2px 4px -1px rgba(0, 0, 0, 0.03);

  /* === 过渡效果 === */
  transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);

  &:hover {
    transform: translateY(-5px) scale(1.02);
    background: var(--stats-card-bg-hover, rgba(255, 255, 255, 0.95));
    box-shadow:
      0 20px 25px -5px rgba(0, 0, 0, 0.1),
      0 10px 10px -5px rgba(0, 0, 0, 0.04);
    border-color: var(--stats-card-border-hover, rgba(79, 70, 229, 0.3));

    /* Hover时不显示彩条，而是整个卡片微发光 */
    &::before {
      opacity: 0.8;
      height: 6px;
    }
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
    transition: all 0.3s ease;
    z-index: 1;
  }

  /* 添加微光效果 */
  &::after {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: linear-gradient(
      135deg,
      rgba(255, 255, 255, 0.4) 0%,
      rgba(255, 255, 255, 0) 60%
    );
    opacity: 0;
    transition: opacity 0.3s ease;
    pointer-events: none;
  }

  &:hover::after {
    opacity: 1;
  }

  /* === 深色主题 - 仅修改颜色属性 === */
  .dark & {
    --stats-card-bg: rgba(30, 41, 59, 0.7);
    --stats-card-bg-hover: rgba(30, 41, 59, 0.9);
    --stats-card-border: rgba(71, 85, 105, 0.4);
    --stats-card-border-hover: rgba(96, 165, 250, 0.4);

    &::after {
      background: linear-gradient(
        135deg,
        rgba(255, 255, 255, 0.05) 0%,
        rgba(255, 255, 255, 0) 40%
      );
    }
  }

  /* 趋势徽章 - 右上角绝对定位 */
  .trend-badge {
    /* === 布局属性 - 主题无关 === */
    position: absolute;
    right: 16px;
    top: 16px;
    display: inline-flex;
    align-items: center;
    gap: 3px;
    padding: 4px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 700;
    z-index: 10;
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);

    .el-icon {
      font-size: 11px;
    }

    /* === 颜色属性 - 浅色主题 === */
    &.trend-up {
      background: var(--trend-up-bg, #d1fae5);
      color: var(--trend-up-color, #047857);
    }

    &.trend-down {
      background: var(--trend-down-bg, #fee2e2);
      color: var(--trend-down-color, #b91c1c);
    }

    &.trend-neutral {
      background: var(--trend-neutral-bg, #f3f4f6);
      color: var(--trend-neutral-color, #4b5563);
    }

    /* === 深色主题 - 仅修改颜色变量 === */
    .dark & {
      box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);

      &.trend-up {
        --trend-up-bg: rgba(6, 95, 70, 0.5);
        --trend-up-color: #34d399;
      }
      &.trend-down {
        --trend-down-bg: rgba(153, 27, 27, 0.5);
        --trend-down-color: #f87171;
      }
      &.trend-neutral {
        --trend-neutral-bg: rgba(55, 65, 81, 0.5);
        --trend-neutral-color: #9ca3af;
      }
    }
  }

  /* 状态徽章 - 右上角绝对定位 */
  .status-badge {
    /* === 布局属性 - 主题无关 === */
    position: absolute;
    right: 16px;
    top: 16px;
    padding: 4px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    z-index: 10;
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);

    /* === 颜色属性 - 浅色主题 === */
    &.status-normal {
      background: var(--status-normal-bg, #d1fae5);
      color: var(--status-normal-color, #047857);
      border: 1px solid var(--status-normal-border, transparent);

      .el-icon {
        color: var(--status-normal-color, #047857);
        font-size: 12px;
      }
    }

    &.status-warning {
      background: var(--status-warning-bg, #fef3c7);
      color: var(--status-warning-color, #b45309);
      border: 1px solid var(--status-warning-border, transparent);

      .el-icon {
        color: var(--status-warning-color, #b45309);
        font-size: 11px;
      }
    }

    &.status-error {
      background: var(--status-error-bg, #fee2e2);
      color: var(--status-error-color, #b91c1c);
      border: 1px solid var(--status-error-border, transparent);

      .el-icon {
        color: var(--status-error-color, #b91c1c);
        font-size: 11px;
      }
    }

    /* === 深色主题 - 仅修改颜色变量 === */
    .dark & {
      box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);

      &.status-normal {
        --status-normal-bg: rgba(6, 95, 70, 0.5);
        --status-normal-color: #34d399;
      }
      &.status-warning {
        --status-warning-bg: rgba(146, 64, 14, 0.5);
        --status-warning-color: #fbbf24;
      }
      &.status-error {
        --status-error-bg: rgba(153, 27, 27, 0.5);
        --status-error-color: #f87171;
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
    padding: var(--stats-card-body-padding, 4px 12px 12px 12px) !important;
    min-height: 0;
    margin-top: 16px; /* 为顶部徽章留出空间 */
    z-index: 2;
  }

  /* 图标容器 - 居中，使用CSS变量定义尺寸 */
  .icon-wrapper {
    /* === 布局属性 - 主题无关 === */
    display: flex;
    align-items: center;
    justify-content: center;
    margin-bottom: var(--stats-card-icon-margin-bottom, 12px);
    height: var(--stats-icon-size, 44px) !important;
    min-height: var(--stats-icon-size, 44px) !important;
    max-height: var(--stats-icon-size, 44px) !important;
    flex-shrink: 0 !important;
  }

  .stats-icon {
    /* === 布局属性 - 主题无关，使用CSS变量 === */
    width: var(--stats-icon-size, 44px) !important;
    height: var(--stats-icon-size, 44px) !important;
    min-width: var(--stats-icon-size, 44px) !important;
    min-height: var(--stats-icon-size, 44px) !important;
    border-radius: var(--stats-icon-border-radius, 12px);
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    flex-shrink: 0 !important;
    transition: transform 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);

    /* === 颜色属性 === */
    color: var(--stats-icon-color, white);
    box-shadow: var(--stats-icon-shadow, 0 8px 16px rgba(0, 0, 0, 0.1));

    .stats-card:hover & {
      transform: scale(1.1) rotate(5deg);
    }

    .el-icon {
      font-size: var(--stats-icon-font-size, 24px);
      color: var(--stats-icon-color, white);
      width: var(--stats-icon-font-size, 24px) !important;
      height: var(--stats-icon-font-size, 24px) !important;
    }
  }

  /* 卡片标题 */
  .card-title {
    /* === 布局属性 - 主题无关 === */
    margin: 0 0 var(--stats-card-title-margin-bottom, 4px) 0;
    font-size: 14px;
    font-weight: 600;
    line-height: 1.3;
    opacity: 0.9;

    /* === 颜色属性 === */
    color: var(--stats-card-title-color, #4b5563);

    .dark & {
      --stats-card-title-color: #cbd5e1;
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
      font-size: 28px;
      font-weight: 700;
      line-height: 1;
      letter-spacing: -1px;

      /* === 颜色属性 === */
      background: var(--card-gradient);
      -webkit-background-clip: text;
      background-clip: text;
      -webkit-text-fill-color: transparent;

      /* 降级处理 */
      color: var(--stats-value-number-color, #111827);

      .dark & {
        --stats-value-number-color: #f8fafc;
        text-shadow: 0 2px 10px rgba(0, 0, 0, 0.3);
      }
    }

    .unit {
      /* === 布局属性 === */
      font-size: 13px;
      font-weight: 500;

      /* === 颜色属性 === */
      color: var(--stats-value-unit-color, #9ca3af);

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
    padding-top: 8px;
    margin-top: auto;
    width: 100%;

    /* === 颜色属性 === */
    color: var(--stats-detail-color, #6b7280);
    border-top: 1px solid var(--stats-detail-border-color, rgba(0, 0, 0, 0.04));

    .dark & {
      --stats-detail-color: #94a3b8;
      --stats-detail-border-color: rgba(255, 255, 255, 0.06);
    }
  }
}

/* 统一卡片渐变色方案 - 与 ChartsSection 保持一致 */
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
  /* 使用更现代的橙黄色系，替代旧的浅色系 */
  --card-gradient: linear-gradient(135deg, #fad961 0%, #f76b1c 100%);
  .stats-icon {
    background: linear-gradient(135deg, #fad961 0%, #f76b1c 100%);
    color: white;
    .el-icon {
      color: white;
    }
  }
}

/* ============================================================================
   响应式设计 - 使用CSS变量确保布局一致性
   需求: 3.1, 3.2, 3.3 - 布局属性通过CSS变量在:root中定义
   ============================================================================ */
@media (max-width: 640px) {

  .stats-card {
    min-height: auto;
    flex-direction: row;
    align-items: center;
    padding: 16px;

    /* 移动端取消 hover 动效 */
    &:hover {
      transform: none;
    }

    &::before {
      width: 4px;
      height: 100%;
      top: 0;
      left: 0;
      right: auto;
      border-radius: 12px 0 0 12px;
    }

    .trend-badge,
    .status-badge {
      position: relative;
      right: auto;
      top: auto;
      order: 3;
      margin-left: auto;
      padding: 2px 8px;
    }

    .card-body {
      flex-direction: row;
      align-items: center;
      gap: 12px;
      padding: 0 !important;
      text-align: left;
      margin-top: 0;
    }

    .icon-wrapper {
      margin-bottom: 0;
    }

    .stats-icon {
      width: 44px !important;
      height: 44px !important;
      min-width: 44px !important;
      min-height: 44px !important;

      .el-icon {
        font-size: 20px;
      }
    }

    .card-title {
      margin: 0;
      font-size: 14px;
    }

    .stats-value {
      flex-direction: row;
      gap: 6px;
      margin-bottom: 0;
      align-items: baseline;

      .number {
        font-size: 24px;
      }

      .unit {
        font-size: 12px;
        display: none; /* 移动端隐藏单位，节省空间 */
      }
    }

    .stats-detail {
      display: none; /* 移动端隐藏详情，保持简洁 */
    }
  }
}

/* ==================== 交互动效优化 ==================== */

/* 卡片涟漪效果容器 */
.stats-card.ripple-container {
  position: relative;
  overflow: hidden;
}

/* 骨架屏卡片样式 */
.stats-card-skeleton {
  height: 200px;
  border-radius: 16px;
}

@media (max-width: 768px) {
  .stats-card-skeleton {
    height: 120px;
  }
}
</style>
