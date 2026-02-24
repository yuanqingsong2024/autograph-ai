<template>
  <article
    :id="statId"
    class="stat-card stat-card-compact"
    :class="cardClasses"
    :role="clickable ? 'button' : 'article'"
    :aria-label="`${label}: ${displayValue}`"
    :aria-describedby="`${statId}-description`"
    :tabindex="clickable ? 0 : -1"
    :aria-busy="loading"
    :aria-disabled="loading"
    @mouseenter="isHovered = true"
    @mouseleave="isHovered = false"
    @focus="isHovered = true"
    @blur="isHovered = false"
    @click="handleClick"
    @keydown.enter="handleKeyboardActivation"
    @keydown.space.prevent="handleKeyboardActivation"
  >
    <!-- 图标区域 -->
    <div
      class="stat-icon"
      :class="[iconTypeClass, { rotating: loading }]"
      aria-hidden="true"
    >
      <el-icon>
        <component :is="icon" />
      </el-icon>
    </div>

    <!-- 内容区域 - 仅在有内容时显示 -->
    <div v-if="hasContent" class="stat-content">
      <div
        v-if="value !== undefined && value !== null && value !== ''"
        class="stat-value"
        role="status"
        :aria-live="isAnimating ? 'polite' : 'off'"
        :aria-atomic="true"
      >
        {{ displayValue }}
      </div>
      <div v-if="label" :id="`${statId}-description`" class="stat-label">
        {{ label }}
      </div>
    </div>

    <!-- 悬停效果装饰 -->
    <div class="stat-card-shine" aria-hidden="true"></div>
  </article>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from "vue";

const props = defineProps({
  value: {
    type: [String, Number],
    default: "",
  },
  label: {
    type: String,
    default: "",
  },
  icon: {
    type: [String, Object],
    required: true,
  },
  type: {
    type: String,
    default: "primary",
    validator: (value) =>
      ["primary", "success", "info", "warning", "danger"].includes(value),
  },
  animationDelay: {
    type: Number,
    default: 0,
  },
  reduceMotion: {
    type: Boolean,
    default: false,
  },
  statId: {
    type: String,
    default: () => `stat-${Math.random().toString(36).substr(2, 9)}`,
  },
  clickable: {
    type: Boolean,
    default: false,
  },
  loading: {
    type: Boolean,
    default: false,
  },
  onClick: {
    type: Function,
    default: null,
  },
});

const emit = defineEmits(["click"]);

// 点击事件处理
const handleClick = () => {
  if (!props.clickable || props.loading) {
    return;
  }

  if (props.onClick) {
    props.onClick();
  }
  emit("click");
};

// 键盘激活处理
const handleKeyboardActivation = (event) => {
  if (!props.clickable || props.loading) {
    return;
  }

  // 阻止默认行为，避免触发两次点击
  event.preventDefault();

  // 当用户按下Enter或Space键时，触发点击行为
  if (props.onClick) {
    props.onClick();
  }
  emit("click");

  // 提供视觉反馈
  isHovered.value = true;
  setTimeout(() => {
    isHovered.value = false;
  }, 200);
};

const isHovered = ref(false);
const animatedValue = ref(0);
const isAnimating = ref(false);

// 使用RAF ID来管理动画，避免内存泄漏
let rafId = null;

// 数字滚动动画 - 优化版本，使用requestAnimationFrame
const animateValue = (start, end, duration) => {
  // 取消之前的动画
  if (rafId) {
    cancelAnimationFrame(rafId);
    rafId = null;
  }

  if (props.reduceMotion) {
    animatedValue.value = end;
    return;
  }

  isAnimating.value = true;
  const startTime = performance.now();
  const difference = end - start;

  const step = (currentTime) => {
    const elapsed = currentTime - startTime;
    const progress = Math.min(elapsed / duration, 1);

    // 使用缓动函数使动画更自然
    const easeOutQuart = 1 - Math.pow(1 - progress, 4);
    animatedValue.value = Math.floor(start + difference * easeOutQuart);

    if (progress < 1) {
      rafId = requestAnimationFrame(step);
    } else {
      animatedValue.value = end;
      isAnimating.value = false;
      rafId = null;
    }
  };

  rafId = requestAnimationFrame(step);
};

// 格式化显示值 - 使用computed缓存计算结果
const displayValue = computed(() => {
  const value =
    typeof props.value === "number" ? animatedValue.value : props.value;

  if (typeof value === "number") {
    // 如果是大数字,添加千位分隔符
    if (value >= 1000) {
      return value.toLocaleString();
    }
  }
  return value;
});

// 使用computed缓存图标类型类名
const iconTypeClass = computed(() => props.type || "primary");

// 判断是否有内容 - 0 也是有效值
const hasContent = computed(
  () =>
    (props.value !== undefined && props.value !== null && props.value !== "") ||
    props.label,
);

// 使用computed缓存卡片类名
const cardClasses = computed(() => [
  `stat-card-${iconTypeClass.value}`,
  {
    "stat-card-hover": isHovered.value,
    "stat-card-clickable": props.clickable,
    "stat-card-loading": props.loading,
    "stat-card-icon-only": !hasContent.value,
  },
]);

// 监听值变化,触发动画
watch(
  () => props.value,
  (newValue, oldValue) => {
    if (typeof newValue === "number" && typeof oldValue === "number") {
      animateValue(oldValue, newValue, 800);
    } else if (typeof newValue === "number") {
      animateValue(0, newValue, 800);
    } else {
      animatedValue.value = newValue;
    }
  },
  { immediate: false },
);

// 初始化时的动画
onMounted(() => {
  if (typeof props.value === "number") {
    setTimeout(() => {
      animateValue(0, props.value, 1000);
    }, props.animationDelay);
  } else {
    animatedValue.value = props.value;
  }
});

// 清理动画，避免内存泄漏
onBeforeUnmount(() => {
  if (rafId) {
    cancelAnimationFrame(rafId);
    rafId = null;
  }
});
</script>

<style scoped>
/**
 * 统计卡片样式
 * 
 * 性能优化说明：
 * 1. 所有过渡仅使用 transform、opacity 和 box-shadow，避免触发重排
 * 2. 使用 will-change 提示浏览器优化关键动画属性
 * 3. 使用 requestAnimationFrame 进行流畅的数字滚动动画
 * 4. 使用 computed 缓存类名和显示值，避免不必要的重新计算
 * 5. 在组件卸载时清理动画，避免内存泄漏
 */

/* 统计卡片基础样式 */
.stat-card {
  position: relative;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: rgba(255, 255, 255, 0.8);
  backdrop-filter: blur(10px);
  border-radius: 12px;
  border: 1px solid rgba(229, 231, 235, 0.6);
  /* 性能优化：只过渡transform、opacity和box-shadow */
  transition:
    transform 0.3s cubic-bezier(0.4, 0, 0.2, 1),
    opacity 0.3s cubic-bezier(0.4, 0, 0.2, 1),
    box-shadow 0.3s cubic-bezier(0.4, 0, 0.2, 1),
    background-color 0.3s ease,
    border-color 0.3s ease;
  overflow: hidden;
  cursor: default;
  opacity: 0;
  animation: statCardFadeIn 0.5s ease-out forwards;
  /* 性能优化：提示浏览器优化这些属性 */
  will-change: transform, opacity;
}

/* 紧凑模式 */
.stat-card-compact {
  padding: 12px 16px;
  gap: 10px;
}

/* 仅图标模式 - 当没有value和label时 */
.stat-card-icon-only {
  padding: 12px;
  min-width: auto;
  width: auto;
  justify-content: center;
}

.stat-card-icon-only .stat-icon {
  margin: 0;
}

/* 悬停效果 */
.stat-card:hover {
  transform: translateY(-2px);
  background: rgba(255, 255, 255, 0.95);
  box-shadow: 0 8px 16px rgba(0, 0, 0, 0.1);
  border-color: rgba(79, 70, 229, 0.3);
}

/* 可点击状态 */
.stat-card-clickable {
  cursor: pointer;
  user-select: none;
}

.stat-card-clickable:hover {
  transform: translateY(-3px);
  box-shadow: 0 10px 20px rgba(0, 0, 0, 0.12);
}

.stat-card-clickable:active {
  transform: translateY(-1px);
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.08);
}

/* 加载状态 */
.stat-card-loading {
  cursor: wait;
  opacity: 0.7;
  pointer-events: none;
}

.stat-card-loading:hover {
  transform: translateY(0);
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.08);
}

/* 图标容器 */
.stat-icon {
  flex-shrink: 0;
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 10px;
  font-size: 24px;
  /* 性能优化：只过渡transform */
  transition: transform 0.3s ease;
  /* 性能优化：提示浏览器优化transform */
  will-change: transform;
}

.stat-card-compact .stat-icon {
  width: 40px;
  height: 40px;
  font-size: 20px;
}

/* 图标类型样式 - 使用更鲜艳的渐变 */
.stat-icon.primary {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: white;
  box-shadow: 0 4px 10px rgba(79, 172, 254, 0.3);
}

.stat-icon.success {
  background: linear-gradient(135deg, #4ecdc4 0%, #44a08d 100%);
  color: white;
  box-shadow: 0 4px 10px rgba(78, 205, 196, 0.3);
}

.stat-icon.info {
  background: linear-gradient(135deg, #89f7fe 0%, #66a6ff 100%);
  color: white;
  box-shadow: 0 4px 10px rgba(102, 166, 255, 0.3);
}

.stat-icon.warning {
  background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%);
  color: #92400e;
  box-shadow: 0 4px 10px rgba(252, 182, 159, 0.3);
}

.stat-icon.danger {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
  box-shadow: 0 4px 10px rgba(240, 147, 251, 0.3);
}

/* 悬停时图标旋转效果 */
.stat-card:hover .stat-icon {
  transform: rotate(5deg) scale(1.05);
}

/* 加载动画 - 旋转图标 */
.stat-icon.rotating {
  animation: iconRotate 1s linear infinite;
}

@keyframes iconRotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

/* 加载状态下禁用悬停旋转 */
.stat-card-loading .stat-icon.rotating:hover {
  transform: rotate(0deg);
  animation: iconRotate 1s linear infinite;
}

/* 内容区域 */
.stat-content {
  flex: 1;
  min-width: 0;
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: #1a1a1a;
  line-height: 1.2;
  margin-bottom: 4px;
  /* 性能优化：只过渡color和opacity */
  transition:
    color 0.3s ease,
    opacity 0.3s ease;
  /* 性能优化：提示浏览器优化opacity */
  will-change: opacity;
}

.stat-card-compact .stat-value {
  font-size: 20px;
}

.stat-label {
  font-size: 13px;
  color: #6b7280;
  font-weight: 500;
  /* 性能优化：只过渡color */
  transition: color 0.3s ease;
}

.stat-card-compact .stat-label {
  font-size: 12px;
}

/* 悬停时文字颜色变化 */
.stat-card:hover .stat-value {
  color: #4facfe;
}

.stat-card:hover .stat-label {
  color: #374151;
}

/* 光泽效果 */
.stat-card-shine {
  position: absolute;
  top: -50%;
  left: -50%;
  width: 200%;
  height: 200%;
  background: linear-gradient(
    45deg,
    transparent 30%,
    rgba(255, 255, 255, 0.4) 50%,
    transparent 70%
  );
  transform: translateX(-100%);
  /* 性能优化：只过渡transform */
  transition: transform 0.6s ease;
  pointer-events: none;
  /* 性能优化：提示浏览器优化transform */
  will-change: transform;
}

.stat-card:hover .stat-card-shine {
  transform: translateX(100%);
}

/* 深色主题适配 */
.dark .stat-card {
  background: rgba(30, 41, 59, 0.7);
  border-color: rgba(71, 85, 105, 0.4);
}

.dark .stat-card:hover {
  background: rgba(30, 41, 59, 0.9);
  border-color: rgba(96, 165, 250, 0.4);
  box-shadow: 0 8px 16px rgba(0, 0, 0, 0.3);
}

.dark .stat-card-clickable:hover {
  background: rgba(30, 41, 59, 0.95);
  box-shadow: 0 10px 20px rgba(0, 0, 0, 0.4);
}

.dark .stat-card-clickable:active {
  background: rgba(15, 23, 42, 0.9);
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.25);
}

.dark .stat-card-loading {
  background: rgba(30, 41, 59, 0.5);
}

.dark .stat-value {
  color: #e2e8f0;
}

.dark .stat-label {
  color: #94a3b8;
}

.dark .stat-card:hover .stat-value {
  color: #60a5fa;
}

.dark .stat-card:hover .stat-label {
  color: #cbd5e1;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .stat-card {
    padding: 12px;
    gap: 8px;
  }

  .stat-icon {
    width: 36px;
    height: 36px;
    font-size: 18px;
  }

  .stat-value {
    font-size: 18px;
  }

  .stat-label {
    font-size: 11px;
  }
}

/* 卡片淡入动画 */
@keyframes statCardFadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* 减少动画偏好设置支持 */
@media (prefers-reduced-motion: reduce) {
  .stat-card {
    animation: none;
    opacity: 1;
    transition: none;
  }

  .stat-icon,
  .stat-value,
  .stat-label,
  .stat-card-shine {
    transition: none;
  }

  .stat-card:hover {
    transform: none;
  }

  .stat-card:hover .stat-icon {
    transform: none;
  }

  .stat-card-shine {
    display: none;
  }

  .stat-icon.rotating {
    animation: none;
  }
}

/* 通过类名控制减少动画 */
.reduce-motion .stat-card {
  animation: none;
  opacity: 1;
  transition: none;
}

.reduce-motion .stat-icon,
.reduce-motion .stat-value,
.reduce-motion .stat-label,
.reduce-motion .stat-card-shine {
  transition: none;
}

.reduce-motion .stat-card:hover {
  transform: none;
}

.reduce-motion .stat-card:hover .stat-icon {
  transform: none;
}

.reduce-motion .stat-card-shine {
  display: none;
}

.reduce-motion .stat-icon.rotating {
  animation: none;
}

/* ==================== 可访问性增强 ==================== */

/* 键盘焦点样式 */
.stat-card:focus {
  outline: 3px solid #667eea;
  outline-offset: 2px;
  box-shadow: 0 0 0 4px rgba(102, 126, 234, 0.2);
}

.stat-card:focus-visible {
  outline: 3px solid #667eea;
  outline-offset: 2px;
  box-shadow: 0 0 0 4px rgba(102, 126, 234, 0.2);
}

/* 可点击卡片的焦点样式增强 */
.stat-card-clickable:focus {
  outline: 3px solid #667eea;
  outline-offset: 2px;
  box-shadow: 0 0 0 4px rgba(102, 126, 234, 0.3);
}

.stat-card-clickable:focus-visible {
  outline: 3px solid #667eea;
  outline-offset: 2px;
  box-shadow: 0 0 0 4px rgba(102, 126, 234, 0.3);
}

/* 深色主题焦点样式 */
.dark .stat-card:focus,
.dark .stat-card:focus-visible {
  outline-color: #8b9cff;
  box-shadow: 0 0 0 4px rgba(139, 156, 255, 0.2);
}

/* 高对比度模式支持 */
@media (prefers-contrast: high) {
  .stat-card {
    border: 2px solid currentColor;
    background: #000 !important;
  }

  .stat-value {
    color: #fff !important;
    font-weight: 900;
  }

  .stat-label {
    color: #fff !important;
    font-weight: 700;
  }

  .stat-icon {
    border: 2px solid currentColor;
  }

  .stat-card-shine {
    display: none;
  }

  .stat-card:focus {
    outline: 4px solid #fff;
    outline-offset: 2px;
  }
}

/* 高对比度模式 - 类名控制 */
.high-contrast .stat-card {
  border: 2px solid currentColor;
  background: #000 !important;
}

.high-contrast .stat-value {
  color: #fff !important;
  font-weight: 900;
}

.high-contrast .stat-label {
  color: #fff !important;
  font-weight: 700;
}

.high-contrast .stat-icon {
  border: 2px solid currentColor;
}

.high-contrast .stat-card-shine {
  display: none;
}

.high-contrast .stat-card:focus {
  outline: 4px solid #fff;
  outline-offset: 2px;
}

/* 键盘激活反馈 */
.stat-card:active {
  transform: scale(0.98);
}

.reduce-motion .stat-card:active {
  transform: none;
}

/* 屏幕阅读器辅助文本 */
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border-width: 0;
}
</style>
