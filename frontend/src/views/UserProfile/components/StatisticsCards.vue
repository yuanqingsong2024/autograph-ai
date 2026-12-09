<template>
  <section class="statistics-cards" role="region" aria-label="用户统计数据">
    <transition name="fade" mode="out-in">
      <div
        v-if="loading"
        key="skeleton"
        class="cards-grid"
        role="status"
        aria-label="正在加载统计数据"
      >
        <!-- Skeleton loaders with exact dimensions to prevent layout shift -->
        <div
          v-for="i in 6"
          :key="i"
          class="stat-card skeleton"
          style="min-height: 140px"
        >
          <div class="skeleton-icon" style="width: 48px; height: 48px"></div>
          <div class="skeleton-content">
            <div class="skeleton-text" style="width: 80px; height: 14px"></div>
            <div
              class="skeleton-value"
              style="width: 60px; height: 32px; margin-top: 8px"
            ></div>
          </div>
        </div>
      </div>

      <div v-else key="content" class="cards-grid">
        <article
          v-for="(stat, index) in statisticsData"
          :key="stat.key"
          class="stat-card card-hover-lift"
          :class="`card-enter-stagger-${index + 1}`"
          :style="{ animationDelay: `${index * 100}ms` }"
          role="group"
          :aria-label="`${stat.label}: ${displayValue(stat)}`"
        >
          <div class="card-icon" :style="{ background: stat.gradient }">
            <el-icon :size="24">
              <component :is="stat.icon" />
            </el-icon>
          </div>
          <div class="card-content">
            <div class="card-label">{{ stat.label }}</div>
            <div class="card-value">{{ displayValue(stat) }}</div>
            <!-- D-G4：空态（值为 0/未知）不再渲染虚假的 +N% 增长。 -->
            <div
              v-if="!isEmptyValue(stat) && stat.trend"
              class="card-trend"
              :class="stat.trend.type"
            >
              <el-icon :size="12"><component :is="stat.trend.icon" /></el-icon>
              <span>{{ stat.trend.value }}</span>
            </div>
          </div>
        </article>
      </div>
    </transition>
  </section>
</template>

<script setup>
import { computed, ref, watch, onMounted } from "vue";
import {
  DocumentAdd,
  Upload,
  Download,
  CircleCheck,
  View,
  ChatDotRound,
} from "@element-plus/icons-vue";

const props = defineProps({
  statistics: {
    type: Object,
    default: () => ({
      contentCreated: 0,
      contentPublished: 0,
      dataCollected: 0,
      successRate: 0,
      totalViews: 0,
      engagement: 0,
    }),
  },
  loading: {
    type: Boolean,
    default: false,
  },
});

// Animated values for count-up effect
const animatedValues = ref({
  contentCreated: 0,
  contentPublished: 0,
  dataCollected: 0,
  successRate: 0,
  totalViews: 0,
  engagement: 0,
});

// Animate number from current to target
const animateValue = (key, start, end, duration = 800) => {
  if (start === end) {
    animatedValues.value[key] = end;
    return;
  }

  const startTime = performance.now();
  const difference = end - start;
  let rafId = null;

  const step = (currentTime) => {
    const elapsed = currentTime - startTime;
    const progress = Math.min(elapsed / duration, 1);

    // Easing function (ease-out)
    const easeOut = 1 - Math.pow(1 - progress, 3);

    animatedValues.value[key] = Math.floor(start + difference * easeOut);

    if (progress < 1) {
      rafId = requestAnimationFrame(step);
    } else {
      animatedValues.value[key] = end;
      if (rafId) {
        cancelAnimationFrame(rafId);
      }
    }
  };

  rafId = requestAnimationFrame(step);
};

// Watch for statistics changes and animate
watch(
  () => props.statistics,
  (newStats, oldStats) => {
    if (!props.loading && newStats) {
      Object.keys(newStats).forEach((key) => {
        const oldValue = oldStats?.[key] || 0;
        const newValue = newStats[key] || 0;
        animateValue(key, oldValue, newValue);
      });
    }
  },
  { deep: true },
);

// Initialize on mount
onMounted(() => {
  if (!props.loading) {
    Object.keys(props.statistics).forEach((key) => {
      animateValue(key, 0, props.statistics[key]);
    });
  }
});

const statisticsData = computed(() => [
  {
    key: "contentCreated",
    label: "创建内容",
    value: animatedValues.value.contentCreated,
    icon: DocumentAdd,
    gradient: "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
    isPercent: false,
    tooltip: "您已创建的内容总数",
  },
  {
    key: "contentPublished",
    label: "发布内容",
    value: animatedValues.value.contentPublished,
    icon: Upload,
    gradient: "linear-gradient(135deg, #22c55e 0%, #16a34a 100%)",
    isPercent: false,
    tooltip: "已成功发布到平台的内容数量",
  },
  {
    key: "dataCollected",
    label: "收集数据",
    value: animatedValues.value.dataCollected,
    icon: Download,
    gradient: "linear-gradient(135deg, #3b82f6 0%, #2563eb 100%)",
    isPercent: false,
    tooltip: "从各平台收集的数据条目数",
  },
  {
    key: "successRate",
    label: "成功率",
    value: animatedValues.value.successRate,
    icon: CircleCheck,
    gradient: "linear-gradient(135deg, #f59e0b 0%, #d97706 100%)",
    isPercent: true, // D-G4：成功率补百分号
    tooltip: "内容发布和数据收集的成功率",
  },
  {
    key: "totalViews",
    label: "总浏览量",
    value: animatedValues.value.totalViews,
    icon: View,
    gradient: "linear-gradient(135deg, #8b5cf6 0%, #7c3aed 100%)",
    isPercent: false,
    tooltip: "您的内容获得的总浏览次数",
  },
  {
    key: "engagement",
    label: "互动数",
    value: animatedValues.value.engagement,
    icon: ChatDotRound,
    gradient: "linear-gradient(135deg, #ec4899 0%, #db2777 100%)",
    isPercent: false,
    tooltip: "用户与您内容的互动总数（点赞、评论等）",
  },
]);

// D-G4：空态判定——数值为 0 或非数字视为「暂无数据」。
const isEmptyValue = (stat) =>
  stat.value === null ||
  stat.value === undefined ||
  !Number.isFinite(Number(stat.value)) ||
  Number(stat.value) === 0;

// D-G4：显示值——空态用「—」，成功率补百分号，其余按千分位。
const displayValue = (stat) => {
  if (isEmptyValue(stat)) return "—";
  const n = Number(stat.value);
  const base = n.toLocaleString("zh-CN");
  return stat.isPercent ? `${base}%` : base;
};

const formatNumber = (num) => {
  if (typeof num !== "number") return "0";
  return num.toLocaleString("zh-CN");
};
</script>

<style scoped>
/* profile.css is @deprecated/not imported; keep styles in this SFC. */

.statistics-cards {
  margin-bottom: var(--spacing-6, 24px);
}

.cards-grid {
  display: grid;
  /* Keep stat cards compact instead of stretching across the full page. */
  grid-template-columns: repeat(3, minmax(220px, 280px));
  gap: var(--spacing-card-gap, 16px);
  justify-content: start;
}

@media (min-width: 1280px) {
  .cards-grid {
    grid-template-columns: repeat(4, minmax(220px, 280px));
  }
}

.stat-card {
  background: var(
    --gradient-card,
    linear-gradient(135deg, #ffffff 0%, #f8fafc 100%)
  );
  border-radius: var(--border-radius-xl, 12px);
  padding: var(--spacing-5, 20px);
  box-shadow: var(--shadow-card, 0 8px 32px rgba(0, 0, 0, 0.08));
  display: flex;
  align-items: center;
  gap: var(--spacing-4, 16px);
  border: 1px solid transparent;
}

.card-icon {
  width: 56px;
  height: 56px;
  border-radius: var(--border-radius-lg, 8px);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  color: white;
  flex-shrink: 0;
}

.card-content {
  flex: 1;
  min-width: 0;
}

.card-label {
  font-size: var(--font-size-sm, 14px);
  color: var(--color-gray-600, #4b5563);
  margin-bottom: var(--spacing-1, 4px);
}

.card-value {
  font-size: var(--font-size-2xl, 24px);
  font-weight: var(--font-weight-bold, 700);
  color: var(--color-gray-900, #111827);
  line-height: 1.2;
}

.card-trend {
  display: flex;
  align-items: center;
  gap: var(--spacing-1, 4px);
  font-size: var(--font-size-xs, 12px);
  margin-top: var(--spacing-1, 4px);
}

.card-trend.up {
  color: var(--color-success, #22c55e);
}

.card-trend.down {
  color: var(--color-error, #ef4444);
}

/* Fade transition */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* Skeleton loader */
.stat-card.skeleton {
  pointer-events: none;
}

.skeleton-icon {
  width: 56px;
  height: 56px;
  border-radius: var(--border-radius-lg, 8px);
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s infinite;
  flex-shrink: 0;
}

.skeleton-content {
  flex: 1;
  min-width: 0;
}

.skeleton-text {
  width: 60%;
  height: 14px;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s infinite;
  border-radius: 4px;
  margin-bottom: var(--spacing-2, 8px);
}

.skeleton-value {
  width: 80%;
  height: 24px;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s infinite;
  border-radius: 4px;
}

@keyframes skeleton-loading {
  0% {
    background-position: 200% 0;
  }
  100% {
    background-position: -200% 0;
  }
}

/* Responsive */
@media (max-width: 1024px) {
  .cards-grid {
    grid-template-columns: repeat(2, minmax(220px, 280px));
  }
}

@media (max-width: 640px) {
  .cards-grid {
    grid-template-columns: 1fr;
  }

  .stat-card {
    padding: var(--spacing-4, 16px);
  }

  .card-icon {
    width: 48px;
    height: 48px;
    font-size: 20px;
  }

  .card-value {
    font-size: var(--font-size-xl, 20px);
  }
}
</style>
