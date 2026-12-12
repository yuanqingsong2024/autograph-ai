<template>
  <div class="content-section">
    <div class="content-row">
      <!-- 最近活动 -->
      <el-card class="activity-card" shadow="hover">
        <template #header>
          <div class="unified-card-header gradient-info compact">
            <h3 class="header-title">
              <el-icon><Clock /></el-icon>
              最近活动
            </h3>
            <div class="header-actions">
              <el-tooltip
                content="重新拉取最近活动"
                :disabled="refreshing"
                placement="top"
              >
                <el-button
                  size="small"
                  class="header-action-button"
                  :loading="refreshing"
                  :disabled="refreshing"
                  @click="$emit('refresh')"
                >
                  <el-icon><Refresh /></el-icon>
                  刷新
                </el-button>
              </el-tooltip>
              <!-- A-G3：按钮置灰时必须**旁边**有可见原因。
                   改前只在 tooltip 里写「重新拉取最近活动」，而且刷新进行中连 tooltip
                   都被 :disabled 关掉了 ⇒ 按钮变灰却没有任何解释。
                   这里补一条可见文字，不依赖 hover。 -->
              <span v-if="refreshing" class="refresh-reason" role="status">刷新中，请稍候</span>
            </div>
          </div>
        </template>
        <div class="activity-list">
          <div v-if="activities.length === 0" class="empty-state">
            <el-icon><Collection /></el-icon>
            <p>暂无最近活动</p>
          </div>
          <div v-else>
            <div
              v-for="activity in activities"
              :key="activity.id"
              class="activity-item"
            >
              <div
                class="activity-icon"
                :class="getActivityIconClass(activity.type)"
              >
                <el-icon>
                  <Collection v-if="activity.type === 'data_collection'" />
                  <MagicStick v-else-if="activity.type === 'ai_generation'" />
                  <Share v-else-if="activity.type === 'publishing'" />
                  <Setting v-else-if="activity.type === 'config'" />
                  <TrendCharts v-else />
                </el-icon>
              </div>
              <div class="activity-content">
                <p class="activity-title">{{ activity.title }}</p>
                <p class="activity-desc">{{ activity.description }}</p>
                <p class="activity-time">
                  {{ formatRelativeTime(activity.time) }}
                </p>
              </div>
              <div class="activity-status" :class="activity.status">
                {{ getStatusText(activity.status) }}
              </div>
            </div>
          </div>
        </div>
      </el-card>

      <!-- 系统健康：真实探针 /monitoring/health。加载中显示骨架屏，绝不闪现「未知/—」 -->
      <el-card class="status-card" shadow="hover">
        <template #header>
          <div class="unified-card-header gradient-success compact">
            <h3 class="header-title">
              <el-icon><Monitor /></el-icon>
              系统健康
            </h3>
            <div class="header-actions">
              <!-- 加载中间态：骨架徽章占位，不渲染任何结论字样 -->
              <div
                v-if="loading"
                class="status-indicator-horizontal status-loading"
                data-testid="health-loading-badge"
              >
                <el-skeleton-item variant="text" style="width: 48px; height: 14px" />
              </div>
              <!-- 探针就绪/失败：渲染真实结论（含「未知」表示探针不可用） -->
              <div
                v-else
                class="status-indicator-horizontal"
                :class="healthClass"
              >
                <el-icon><TrendCharts /></el-icon>
                <span>{{ healthLabel }}</span>
              </div>
            </div>
          </div>
        </template>
        <!-- 加载中间态：整块骨架屏占位 -->
        <div v-if="loading" class="status-list" data-testid="system-health-loading">
          <div v-for="row in 4" :key="row" class="status-item">
            <div class="status-info">
              <el-skeleton-item variant="text" style="width: 64px; height: 14px" />
              <el-skeleton-item variant="text" style="width: 56px; height: 14px" />
            </div>
            <div class="status-detail">
              <el-skeleton-item variant="text" style="width: 96px; height: 12px" />
            </div>
          </div>
        </div>
        <!-- 探针已返回（成功或失败）：渲染真实读数 -->
        <div v-else class="status-list" data-testid="system-health-list">
          <div class="status-item">
            <div class="status-info">
              <span class="status-label">服务状态</span>
              <div class="status-value" :class="healthClass">
                <el-icon><TrendCharts /></el-icon>
                {{ healthLabel }}
              </div>
            </div>
            <div class="status-detail">
              响应时间:
              {{ unitValue(systemHealth.responseTime, "ms") }}
            </div>
          </div>

          <div class="status-item">
            <div class="status-info">
              <span class="status-label">数据库</span>
              <div class="status-value" :class="serviceClass(systemHealth.database)">
                <el-icon><TrendCharts /></el-icon>
                {{ serviceText(systemHealth.database) }}
              </div>
            </div>
            <div class="status-detail">
              对象存储: {{ serviceText(systemHealth.minio) }}{{ minioOptionalSuffix }}
            </div>
          </div>

          <div class="status-item">
            <div class="status-info">
              <span class="status-label">CPU 使用率</span>
              <div class="status-value">
                {{ percentText(systemHealth.cpuPercent) }}
              </div>
            </div>
            <div class="status-detail">
              内存使用率: {{ percentText(systemHealth.memoryPercent) }}
            </div>
          </div>

          <div class="status-item">
            <div class="status-info">
              <span class="status-label">磁盘已用</span>
              <div class="status-value">
                {{ percentText(systemHealth.diskPercent) }}
              </div>
            </div>
            <div class="status-detail">可用空间: {{ diskFreeText }}</div>
          </div>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup>
/**
 * RecentActivity - 最近活动列表组件
 * 
 * 优化内容：
 * - 为活动列表项添加 Stagger 渐入动画
 * - 为刷新按钮添加涟漪效果
 *
 * @component
 * @example
 * <RecentActivity
 *   :activities="recentActivities"
 *   :system-health="systemHealth"
 *   @refresh="handleRefresh"
 * />
 */
import { computed, onMounted, nextTick, watch } from "vue";
import {
  Collection,
  MagicStick,
  Share,
  TrendCharts,
  Refresh,
  Setting,
  Monitor,
  Clock,
} from "@element-plus/icons-vue";
import { applyStaggerAnimation } from '@/composables/useStaggerAnimation';
import { useRipple } from '@/composables/useRipple';
import { healthText, healthClass as healthClassOf } from '@/utils/healthStatus';

/**
 * Props定义
 */
const props = defineProps({
  /** 活动列表 */
  activities: {
    type: Array,
    required: true,
    default: () => [],
  },
  /** 系统健康（真实探针读数；字段缺失时组件一律显示「—」） */
  systemHealth: {
    type: Object,
    required: true,
    default: () => ({}),
  },
  /**
   * 探针是否仍在加载（OBS-3）。
   * true ⇒ 渲染骨架屏占位，绝不闪现「未知 / —」等看似结论的字样；
   * false ⇒ 探针已返回（成功或失败），渲染真实结论。
   * 仅控制呈现，不影响健康判定口径（顶/底一致性 R3）。
   */
  loading: {
    type: Boolean,
    default: false,
  },
  /**
   * A-G3：手动刷新进行中。true ⇒ 「刷新」按钮转圈并置灰，
   * 避免点「刷新」毫无反馈、也避免并发重复点击。
   */
  refreshing: {
    type: Boolean,
    default: false,
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 刷新活动列表 */
  refresh: () => true,
});

/**
 * 格式化相对时间
 * @param {Date} date - 日期对象
 * @returns {string} 相对时间字符串
 */
const formatRelativeTime = (date) => {
  const now = new Date();
  const diff = now - date;
  const minutes = Math.floor(diff / 60000);
  const hours = Math.floor(diff / 3600000);
  const days = Math.floor(diff / 86400000);

  if (days > 0) return `${days}天前`;
  if (hours > 0) return `${hours}小时前`;
  if (minutes > 0) return `${minutes}分钟前`;
  return "刚刚";
};

/**
 * 获取状态文本
 * @param {string} status - 状态值
 * @returns {string} 状态文本
 */
const getStatusText = (status) => {
  switch (status) {
    case "success":
      return "成功";
    case "warning":
      return "警告";
    case "error":
      return "错误";
    case "pending":
      return "处理中";
    case "normal":
      return "正常";
    default:
      return "未知";
  }
};

/** 健康状态 → 样式类 */
const healthClass = computed(() => serviceClass(props.systemHealth?.status));

/** 健康状态 → 中文文案：缺省「未知」，不用「正常」顶替 */
const healthLabel = computed(() =>
  serviceText(props.systemHealth?.status),
);

/** 单个服务状态 → 中文文案：与顶部卡片同源（healthStatus.healthText），四态含「未启用」 */
const serviceText = (status) => healthText(status);

/** 单个服务状态 → 样式类：与顶部卡片同源（healthStatus.healthClass，别名 healthClassOf） */
const serviceClass = (status) => healthClassOf(status);

/**
 * 对象存储「可选」消歧后缀（OBS-3 · PM 裁决候选 2）。
 *
 * Why：对象存储是可选组件，`MINIO_ENABLED=false` 时「未启用」属预期而非故障，
 * 但单看「未启用」用户不知道该组件是否必需，易把总体「正常」误读为「每项都已启用」。
 * 仅在**关闭态**（disabled）于明细追加「（可选）」解释其可选性：
 * - 状态词本身仍从 healthStatus.healthText 取（顶底同源，不另造第二套映射）；
 * - 已启用/异常/未知态不加后缀（不稀释真实故障与正常读数）；
 * - 总体结论（顶部徽章 / 底部服务状态行）不加任何后缀（PM 裁决「保持不变」）；
 * - 不改探针、不改 deriveOverallStatus 聚合规则、不改上传代码。
 */
const minioOptionalSuffix = computed(() =>
  props.systemHealth?.minio === "disabled" ? "（可选）" : "",
);

/** 带单位的数值：接口缺失时显示「—」（不再伪造 45ms 之类的示例值） */
const unitValue = (value, unit) =>
  value === null || value === undefined ? "—" : `${value}${unit}`;

/** 百分比：接口缺失时显示「—」 */
const percentText = (value) =>
  value === null || value === undefined ? "—" : `${Number(value).toFixed(1)}%`;

/** 可用磁盘空间（GB） */
const diskFreeText = computed(() => {
  const free = props.systemHealth?.diskFreeGb;
  return free === null || free === undefined ? "—" : `${Number(free).toFixed(1)} GB`;
});

/**
 * 获取活动图标样式类
 * @param {string} type - 活动类型
 * @returns {string} CSS类名
 */
const getActivityIconClass = (type) => {
  return `activity-${type}`;
};

// ==================== 交互动效优化 ====================

// 使用涟漪效果
const { addRipple } = useRipple();

/**
 * 应用活动列表动画
 */
const applyActivityAnimations = () => {
  nextTick(() => {
    if (props.activities.length > 0) {
      // 为活动项添加 Stagger 动画
      applyStaggerAnimation('.activity-item', {
        type: 'fade',
        delay: 0.04,
        maxItems: 10,
      });
    }

    // 为按钮添加涟漪效果
    const buttons = document.querySelectorAll('.activity-card .el-button, .status-card .el-button');
    buttons.forEach(button => {
      if (!button.classList.contains('ripple-container')) {
        button.classList.add('ripple-container');
        button.addEventListener('click', addRipple);
      }
    });
  });
};

// 组件挂载时应用优化
onMounted(() => {
  applyActivityAnimations();
});

// 监听活动数据变化
watch(
  () => props.activities,
  () => {
    applyActivityAnimations();
  },
  { deep: false }
);
</script>

<style lang="scss" scoped>
/* 内容区域 - 内边距由父容器 .dashboard 统一控制 (Requirements 1.5, 2.1) */
.content-section {
  padding: 0;
  margin: 0 !important; /* 间距由父容器统一控制 */
  margin-bottom: 0 !important;

  .content-row {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 24px;
    margin-bottom: 0 !important; /* 移除下边距 */

    /* 移除所有卡片的下边距 - 间距由 grid gap 统一控制 */
    > .activity-card,
    > .status-card {
      margin-bottom: 0 !important;
    }
  }

  .activity-card,
  .status-card {
    border-radius: 16px;
    overflow: hidden;
    backdrop-filter: blur(10px);
    transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);

    /* === 颜色属性 - 浅色主题 === */
    background: rgba(255, 255, 255, 0.8);
    border: 1px solid rgba(229, 231, 235, 0.6);
    box-shadow:
      0 4px 6px -1px rgba(0, 0, 0, 0.05),
      0 2px 4px -1px rgba(0, 0, 0, 0.03);

    &:hover {
      transform: translateY(-2px);
      background: rgba(255, 255, 255, 0.95);
      box-shadow:
        0 20px 25px -5px rgba(0, 0, 0, 0.1),
        0 10px 10px -5px rgba(0, 0, 0, 0.04);
      border-color: rgba(79, 70, 229, 0.3);
    }

    /* === 深色主题 === */
    .dark & {
      background: rgba(30, 41, 59, 0.7);
      border-color: rgba(71, 85, 105, 0.4);
      box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.2);

      &:hover {
        background: rgba(30, 41, 59, 0.9);
        border-color: rgba(96, 165, 250, 0.4);
        box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.3);
      }
    }

    margin-bottom: 0 !important; /* 移除下边距 */

    :deep(.el-card__header) {
      padding: 0;
      border-bottom: 1px solid rgba(0, 0, 0, 0.05);
      background: rgba(255, 255, 255, 0.5);

      .dark & {
        border-bottom-color: rgba(255, 255, 255, 0.05);
        background: rgba(30, 41, 59, 0.5);
      }
    }

    :deep(.el-card__body) {
      padding: 24px;
      background: transparent;
    }
  }
}

/* 头部操作按钮 */
.header-action-button {
  /* A-G3：原为半透明白 `rgba(255,255,255,0.6)`，压在深色渐变头部上会被染成灰调，
     看起来像"禁用态"，QA 复验记为「刷新置灰且无原因」。
     这里改成实心白底 + 深色字，与 `.unified-card-header .header-actions .el-button`
     的共享口径一致：正常态就是可点的实心按钮，只有刷新中才变灰并给出可见原因。 */
  background: #ffffff !important;
  backdrop-filter: blur(4px);
  color: #1f2937 !important;
  border: 1px solid #ffffff !important;
  font-weight: 600 !important;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05) !important;

  &:hover {
    background: #f8f9ff !important;
    color: var(--action-primary) !important;
    border-color: #f8f9ff !important;
    box-shadow: 0 4px 8px color-mix(in srgb, var(--action-primary) 20%, transparent) !important;
    transform: translateY(-1px);
  }

  :deep(.el-icon) {
    color: inherit !important;
  }
}

/* A-G3：置灰时的可见原因（放在按钮旁边，⛔ 不靠 tooltip） */
.refresh-reason {
  font-size: 12px;
  line-height: 1.2;
  color: #ffffff;
  opacity: 0.92;
  white-space: nowrap;
}

/* 深色主题下的头部操作按钮 */
html.dark .header-action-button,
.dark .header-action-button {
  background: rgba(51, 65, 85, 0.6) !important;
  color: #f1f5f9 !important;
  border: 1px solid rgba(148, 163, 184, 0.4) !important;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.3) !important;

  &:hover {
    background: rgba(71, 85, 105, 0.9) !important;
    color: #60a5fa !important;
    border-color: #60a5fa !important;
    box-shadow: 0 4px 8px rgba(96, 165, 250, 0.3) !important;
  }

  :deep(.el-icon) {
    color: inherit !important;
  }

  :deep(span) {
    color: inherit !important;
  }
}

/* 横向状态指示器 */
.status-indicator-horizontal {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  border-radius: 20px;
  font-size: 13px;
  font-weight: 600;
  transition: all 0.3s ease;
  height: 32px;
  line-height: 1;
  background: rgba(255, 255, 255, 0.5);
  border: 1px solid transparent;
  backdrop-filter: blur(4px);

  .dark & {
    background: rgba(30, 41, 59, 0.5);
  }

  /* 加载中间态：骨架徽章，保持与结论徽章同尺寸，不闪结论字样 */
  &.status-loading {
    cursor: default;
  }

  &.status-normal {
    color: #16a34a;
    border-color: rgba(22, 163, 74, 0.2);
    background: rgba(220, 252, 231, 0.4);

    .el-icon {
      color: #16a34a;
    }

    .dark & {
      color: #34d399;
      border-color: rgba(52, 211, 153, 0.2);
      background: rgba(6, 95, 70, 0.3);

      .el-icon {
        color: #34d399;
      }
    }
  }

  &.status-warning {
    color: #d97706;
    border-color: rgba(217, 119, 6, 0.2);
    background: rgba(254, 243, 199, 0.4);

    .el-icon {
      color: #d97706;
    }

    .dark & {
      color: #fbbf24;
      border-color: rgba(251, 191, 36, 0.2);
      background: rgba(146, 64, 14, 0.3);

      .el-icon {
        color: #fbbf24;
      }
    }
  }

  &.status-error {
    color: #dc2626;
    border-color: rgba(220, 38, 38, 0.2);
    background: rgba(254, 226, 226, 0.4);

    .el-icon {
      color: #dc2626;
    }

    .dark & {
      color: #f87171;
      border-color: rgba(248, 113, 113, 0.2);
      background: rgba(153, 27, 27, 0.3);

      .el-icon {
        color: #f87171;
      }
    }
  }

  &:hover {
    transform: translateY(-1px);
    opacity: 1;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.05);
  }

  span {
    font-weight: 700;
    letter-spacing: 0.3px;
    position: relative;
    top: 1px;
  }
}

/* 活动列表 */
.activity-list {
  .empty-state {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 40px 20px;
    color: #4a4a4a;
    transition: all 0.3s;

    .dark & {
      color: #94a3b8;
    }

    .el-icon {
      font-size: 48px;
      margin-bottom: 12px;
      opacity: 0.5;
    }

    p {
      margin: 0;
      font-size: 14px;
      opacity: 0.8;
    }

    &:hover {
      transform: scale(1.02);
      .el-icon {
        opacity: 0.8;
        color: var(--action-primary);
      }
    }
  }

  .activity-item {
    display: flex;
    align-items: flex-start;
    gap: 16px;
    padding: 16px 12px;
    border-radius: 12px;
    border-bottom: 1px solid transparent; /* 占位预留 */
    transition: all 0.3s ease;
    cursor: default;

    /* 列表项分隔线 */
    &:not(:last-child) {
      border-bottom-color: rgba(0, 0, 0, 0.03);
      .dark & {
        border-bottom-color: rgba(255, 255, 255, 0.03);
      }
    }

    &:hover {
      background: rgba(0, 0, 0, 0.02);
      transform: translateX(4px);
      .dark & {
        background: rgba(255, 255, 255, 0.03);
      }

      .activity-icon {
        transform: scale(1.1) rotate(5deg);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
      }
    }

    .activity-icon {
      width: 40px;
      height: 40px;
      border-radius: 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 16px;
      color: white;
      flex-shrink: 0;
      transition: all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
      box-shadow: 0 2px 6px rgba(0, 0, 0, 0.05);

      &.activity-data_collection {
        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
      }

      &.activity-ai_generation {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
      }

      &.activity-publishing {
        background: linear-gradient(135deg, #4ecdc4 0%, #44a08d 100%);
      }

      &.activity-config {
        background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%);
        color: #8b4513;
      }
    }

    .activity-content {
      flex: 1;

      .activity-title {
        margin: 0 0 4px 0;
        color: #1f2937;
        font-size: 14px;
        font-weight: 600;
        .dark & {
          color: #e2e8f0;
        }
      }

      .activity-desc {
        margin: 0 0 8px 0;
        color: #6b7280;
        font-size: 13px;
        line-height: 1.4;
        font-weight: 500;
        .dark & {
          color: #94a3b8;
        }
      }

      .activity-time {
        margin: 0;
        color: #9ca3af;
        font-size: 12px;
        font-weight: 500;
      }
    }

    .activity-status {
      padding: 4px 10px;
      border-radius: 20px;
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.5px;

      &.success {
        background: rgba(220, 252, 231, 0.5);
        color: #16a34a;
        .dark & {
          background: rgba(6, 95, 70, 0.3);
          color: #34d399;
        }
      }

      &.warning {
        background: rgba(254, 243, 199, 0.5);
        color: #d97706;
        .dark & {
          background: rgba(146, 64, 14, 0.3);
          color: #fbbf24;
        }
      }

      &.error {
        background: rgba(254, 226, 226, 0.5);
        color: #dc2626;
        .dark & {
          background: rgba(153, 27, 27, 0.3);
          color: #f87171;
        }
      }

      &.pending {
        background: rgba(224, 242, 254, 0.5);
        color: #0284c7;
        .dark & {
          background: rgba(12, 74, 110, 0.3);
          color: #38bdf8;
        }
      }
    }
  }
}

/* 系统状态 */
.status-list {
  .status-item {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 16px 12px;
    border-radius: 12px;
    border-bottom: 1px solid transparent;
    transition: all 0.3s ease;

    &:not(:last-child) {
      border-bottom-color: rgba(0, 0, 0, 0.03);
      .dark & {
        border-bottom-color: rgba(255, 255, 255, 0.03);
      }
    }

    &:hover {
      background: rgba(0, 0, 0, 0.02);
      transform: scale(1.01);
      .dark & {
        background: rgba(255, 255, 255, 0.03);
      }
    }

    .status-info {
      display: flex;
      justify-content: space-between;
      align-items: center;

      .status-label {
        color: #374151;
        font-size: 14px;
        font-weight: 600;
        .dark & {
          color: #cbd5e1;
        }
      }

      .status-value {
        display: flex;
        align-items: center;
        gap: 6px;
        font-size: 14px;
        font-weight: 600;

        &.online {
          color: #16a34a;
          .dark & {
            color: #34d399;
          }
        }

        &.offline {
          color: #dc2626;
          .dark & {
            color: #f87171;
          }
        }

        /* 真实探针状态：status-normal / warning / error / unknown（对应 serviceClass） */
        &.status-normal {
          color: #16a34a;
          .dark & {
            color: #34d399;
          }
        }

        &.status-warning {
          color: #d97706;
          .dark & {
            color: #fbbf24;
          }
        }

        &.status-error {
          color: #dc2626;
          .dark & {
            color: #f87171;
          }
        }

        &.status-unknown {
          color: #9ca3af;
          .dark & {
            color: #94a3b8;
          }
        }
      }
    }

    .status-detail {
      color: #6b7280;
      font-size: 12px;
      text-align: right;
      font-weight: 500;
      .dark & {
        color: #94a3b8;
      }
    }
  }
}

// 响应式设计
@media (max-width: 1024px) {
  .content-section .content-row {
    grid-template-columns: 1fr;
  }
}

/* 响应式断点 - 内边距由父容器 .dashboard 统一控制 (Requirements 1.5, 2.3) */
@media (max-width: 768px) {
  .content-section {
    padding: 0;
  }
}

@media (max-width: 480px) {
  .content-section {
    padding: 0;
  }
}

/* ==================== 交互动效优化 ==================== */

/* 按钮涟漪效果容器 */
.el-button.ripple-container {
  position: relative;
  overflow: hidden;
}
</style>
