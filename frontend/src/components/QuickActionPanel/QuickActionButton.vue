<template>
  <div
    class="quick-action-button"
    :class="{
      'is-disabled': isDisabled,
      'has-badge': hasBadge,
    }"
    role="button"
    :tabindex="isDisabled ? -1 : 0"
    :aria-label="action.label"
    :aria-disabled="isDisabled"
    @click="handleClick"
    @mouseenter="showTooltip"
    @mouseleave="hideTooltip"
  >
    <div class="button-icon">
      <el-icon>
        <component :is="iconComponent" />
      </el-icon>
      <span v-if="hasBadge" class="badge">{{ badgeText }}</span>
    </div>
    <span class="button-label">{{ action.label }}</span>

    <!-- Tooltip -->
    <Transition name="tooltip-fade">
      <div
        v-if="tooltipVisible && action.tooltip"
        class="action-tooltip"
        :style="tooltipStyle"
      >
        {{ action.tooltip }}
      </div>
    </Transition>
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("QuickActionButton");
import { ref, computed, onMounted } from "vue";
import * as ElementPlusIcons from "@element-plus/icons-vue";

const props = defineProps({
  action: {
    type: Object,
    required: true,
    validator: (value) => {
      return value.id && value.label && value.icon;
    },
  },
});

const emit = defineEmits(["click"]);

const tooltipVisible = ref(false);
const tooltipTimer = ref(null);
const clickTime = ref(0);

// 图标组件
const iconComponent = computed(() => {
  return ElementPlusIcons[props.action.icon] || ElementPlusIcons.QuestionFilled;
});

// 是否禁用
const isDisabled = computed(() => {
  if (typeof props.action.disabled === "boolean") {
    return props.action.disabled;
  }
  if (
    props.action.disabled &&
    typeof props.action.disabled.value === "boolean"
  ) {
    return props.action.disabled.value;
  }
  return false;
});

// 是否有徽章
const hasBadge = computed(() => {
  return props.action.badge !== undefined && props.action.badge !== null;
});

// 徽章文本
const badgeText = computed(() => {
  const badge = props.action.badge;
  if (typeof badge === "number") {
    return badge > 99 ? "99+" : badge.toString();
  }
  return badge;
});

// Tooltip 样式
const tooltipStyle = computed(() => {
  return {
    // 可以根据需要调整位置
  };
});

/**
 * 显示 Tooltip
 */
function showTooltip() {
  if (!props.action.tooltip || isDisabled.value) {
    return;
  }

  // 100ms 延迟显示(需求要求)
  tooltipTimer.value = setTimeout(() => {
    tooltipVisible.value = true;
  }, 100);
}

/**
 * 隐藏 Tooltip
 */
function hideTooltip() {
  if (tooltipTimer.value) {
    clearTimeout(tooltipTimer.value);
    tooltipTimer.value = null;
  }
  tooltipVisible.value = false;
}

/**
 * 处理点击
 */
function handleClick() {
  if (isDisabled.value) {
    return;
  }

  const startTime = Date.now();
  clickTime.value = startTime;

  emit("click");

  // 检查响应时间(需求: 500ms内完成)
  setTimeout(() => {
    const duration = Date.now() - startTime;
    if (duration > 500) {
      log.warn(`操作 ${props.action.id} 响应时间: ${duration}ms`);
    }
  }, 0);

  // 隐藏 tooltip
  hideTooltip();
}

onMounted(() => {
  // 组件挂载时的初始化
});
</script>

<style lang="scss" scoped>
.quick-action-button {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 12px 8px;
  border-radius: 8px;
  background: transparent;
  cursor: pointer;
  transition: all 0.2s ease;
  user-select: none;

  &:hover:not(.is-disabled) {
    background: rgba(102, 126, 234, 0.08);
    transform: translateY(-2px);

    .dark & {
      background: rgba(102, 126, 234, 0.12);
    }
  }

  &:active:not(.is-disabled) {
    transform: translateY(0);
  }

  &.is-disabled {
    opacity: 0.4;
    cursor: not-allowed;
  }

  &:focus-visible {
    outline: 2px solid #667eea;
    outline-offset: 2px;
  }
}

.button-icon {
  position: relative;
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  margin-bottom: 6px;
  transition: all 0.2s ease;

  .quick-action-button:hover:not(.is-disabled) & {
    transform: scale(1.1);
    box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
  }

  .el-icon {
    font-size: 20px;
  }

  .badge {
    position: absolute;
    top: -4px;
    right: -4px;
    min-width: 18px;
    height: 18px;
    padding: 0 4px;
    border-radius: 9px;
    background: #f56c6c;
    color: white;
    font-size: 11px;
    font-weight: 600;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
  }
}

.button-label {
  font-size: 12px;
  color: #1a1a1a;
  text-align: center;
  line-height: 1.2;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;

  .dark & {
    color: #e2e8f0;
  }

  .is-disabled & {
    color: #999;
  }
}

.action-tooltip {
  position: absolute;
  bottom: 100%;
  left: 50%;
  transform: translateX(-50%);
  margin-bottom: 8px;
  padding: 6px 12px;
  background: rgba(0, 0, 0, 0.9);
  color: white;
  font-size: 12px;
  border-radius: 6px;
  white-space: nowrap;
  pointer-events: none;
  z-index: 1001;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);

  &::after {
    content: "";
    position: absolute;
    top: 100%;
    left: 50%;
    transform: translateX(-50%);
    border: 4px solid transparent;
    border-top-color: rgba(0, 0, 0, 0.9);
  }
}

.tooltip-fade-enter-active,
.tooltip-fade-leave-active {
  transition: opacity 0.2s ease;
}

.tooltip-fade-enter-from,
.tooltip-fade-leave-to {
  opacity: 0;
}
</style>
