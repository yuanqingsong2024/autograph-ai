<template>
  <div class="theme-switch-container">
    <!-- 简单切换按钮 -->
    <div v-if="mode === 'simple'" class="theme-switch-simple">
      <el-button
        :icon="currentThemeIcon"
        :type="buttonType"
        :size="size"
        :loading="isTransitioning"
        class="theme-toggle-btn"
        @click="handleSimpleToggle"
      >
        <span v-if="showLabel">{{ currentThemeLabel }}</span>
      </el-button>
    </div>

    <!-- 下拉选择器 -->
    <div v-else-if="mode === 'dropdown'" class="theme-switch-dropdown">
      <el-dropdown
        :disabled="isTransitioning"
        placement="bottom-end"
        @command="handleThemeSelect"
      >
        <el-button :type="buttonType" :size="size" class="theme-dropdown-btn">
          <el-icon class="theme-icon">
            <component :is="currentThemeIcon" />
          </el-icon>
          <span v-if="showLabel" class="theme-label">{{
            currentThemeLabel
          }}</span>
          <el-icon class="dropdown-arrow">
            <ArrowDown />
          </el-icon>
        </el-button>

        <template #dropdown>
          <el-dropdown-menu class="theme-dropdown-menu">
            <el-dropdown-item
              v-for="theme in availableThemes"
              :key="theme.value"
              :command="theme.value"
              :class="{ 'is-active': theme.value === currentTheme }"
              class="theme-dropdown-item"
            >
              <div class="theme-option">
                <el-icon class="theme-option-icon">
                  <component :is="theme.icon" />
                </el-icon>
                <span class="theme-option-label">{{ theme.label }}</span>
                <el-icon
                  v-if="theme.value === currentTheme"
                  class="theme-option-check"
                >
                  <Check />
                </el-icon>
              </div>
            </el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>

    <!-- 分段控制器 -->
    <div v-else-if="mode === 'segmented'" class="theme-switch-segmented">
      <div class="theme-segmented-control">
        <div
          v-for="theme in availableThemes"
          :key="theme.value"
          :class="[
            'theme-segment',
            { 'is-active': theme.value === currentTheme },
            { 'is-disabled': isTransitioning },
          ]"
          @click="handleThemeSelect(theme.value)"
        >
          <el-icon class="segment-icon">
            <component :is="theme.icon" />
          </el-icon>
          <span v-if="showLabel" class="segment-label">{{ theme.label }}</span>
        </div>

        <!-- 滑动指示器 -->
        <div class="segment-indicator" :style="indicatorStyle"></div>
      </div>
    </div>

    <!-- 卡片选择器 -->
    <div v-else-if="mode === 'cards'" class="theme-switch-cards">
      <div class="theme-cards-container">
        <div
          v-for="theme in availableThemes"
          :key="theme.value"
          :class="[
            'theme-card',
            { 'is-active': theme.value === currentTheme },
            { 'is-disabled': isTransitioning },
          ]"
          @click="handleThemeSelect(theme.value)"
        >
          <div class="theme-card-preview" :class="`preview-${theme.value}`">
            <div class="preview-header"></div>
            <div class="preview-content">
              <div class="preview-sidebar"></div>
              <div class="preview-main">
                <div class="preview-card"></div>
                <div class="preview-card"></div>
              </div>
            </div>
          </div>

          <div class="theme-card-info">
            <el-icon class="theme-card-icon">
              <component :is="theme.icon" />
            </el-icon>
            <span class="theme-card-label">{{ theme.label }}</span>
            <el-icon
              v-if="theme.value === currentTheme"
              class="theme-card-check"
            >
              <Check />
            </el-icon>
          </div>
        </div>
      </div>
    </div>

    <!-- 过渡效果指示器 -->
    <div
      v-if="isTransitioning && showTransition"
      class="theme-transition-indicator"
    >
      <el-icon class="transition-icon">
        <Loading />
      </el-icon>
      <span class="transition-text">切换主题中...</span>
    </div>
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("ThemeSwitch");
import { ref, computed, onMounted, onUnmounted } from "vue";
import {
  Sunny,
  Moon,
  Monitor,
  ArrowDown,
  Check,
  Loading,
} from "@element-plus/icons-vue";
import { globalThemeSystemManager, THEME_TYPES } from "@/utils/theme-system";
import { themePerformanceOptimizer } from "@/utils/theme-performance";
import { ElMessage } from "element-plus";

// Props 定义
const props = defineProps({
  // 显示模式：simple, dropdown, segmented, cards
  mode: {
    type: String,
    default: "dropdown",
    validator: (value) =>
      ["simple", "dropdown", "segmented", "cards"].includes(value),
  },

  // 按钮类型
  buttonType: {
    type: String,
    default: "default",
  },

  // 按钮大小
  size: {
    type: String,
    default: "default",
  },

  // 是否显示标签
  showLabel: {
    type: Boolean,
    default: true,
  },

  // 是否显示过渡效果
  showTransition: {
    type: Boolean,
    default: false,
  },

  // 可用主题列表（如果不提供则使用所有主题）
  themes: {
    type: Array,
    default: () => null,
  },
});

// Emits 定义
const emit = defineEmits([
  "theme-change",
  "theme-transition-start",
  "theme-transition-end",
]);

// 响应式数据
const currentTheme = ref(globalThemeSystemManager.getCurrentTheme());
const isTransitioning = ref(false);
const segmentedContainer = ref(null);
const performanceStats = ref(null);

// 主题配置
const themeConfigs = {
  [THEME_TYPES.LIGHT]: {
    value: THEME_TYPES.LIGHT,
    label: "浅色",
    icon: "Sunny",
  },
  [THEME_TYPES.DARK]: {
    value: THEME_TYPES.DARK,
    label: "深色",
    icon: "Moon",
  },
  [THEME_TYPES.AUTO]: {
    value: THEME_TYPES.AUTO,
    label: "跟随系统",
    icon: "Monitor",
  },
};

// 可用主题列表
const availableThemes = computed(() => {
  if (props.themes) {
    return props.themes.map((theme) => {
      if (typeof theme === "string") {
        return (
          themeConfigs[theme] || { value: theme, label: theme, icon: "Sunny" }
        );
      }
      return theme;
    });
  }

  return Object.values(themeConfigs);
});

// 当前主题配置
const currentThemeConfig = computed(() => {
  return (
    availableThemes.value.find((theme) => theme.value === currentTheme.value) ||
    availableThemes.value[0]
  );
});

// 当前主题图标
const currentThemeIcon = computed(() => {
  return currentThemeConfig.value.icon;
});

// 当前主题标签
const currentThemeLabel = computed(() => {
  return currentThemeConfig.value.label;
});

// 分段控制器指示器样式
const indicatorStyle = computed(() => {
  if (props.mode !== "segmented" || !availableThemes.value.length) {
    return {};
  }

  const activeIndex = availableThemes.value.findIndex(
    (theme) => theme.value === currentTheme.value,
  );
  const width = 100 / availableThemes.value.length;
  const left = activeIndex * width;

  return {
    width: `${width}%`,
    left: `${left}%`,
    transition: isTransitioning.value ? "none" : "all 0.3s ease",
  };
});

// 主题变化监听器
let themeListener = null;

// 简单切换处理
const handleSimpleToggle = () => {
  if (isTransitioning.value) return;

  const currentIndex = availableThemes.value.findIndex(
    (theme) => theme.value === currentTheme.value,
  );
  const nextIndex = (currentIndex + 1) % availableThemes.value.length;
  const nextTheme = availableThemes.value[nextIndex];

  handleThemeSelect(nextTheme.value);
};

// 主题选择处理 - 集成ThemePerformanceOptimizer优化
// 需求: 1.1, 4.1, 4.4
const handleThemeSelect = async (themeValue) => {
  if (isTransitioning.value || themeValue === currentTheme.value) return;

  const startTime = performance.now();
  isTransitioning.value = true;

  // 发送开始事件
  emit("theme-transition-start", themeValue);

  try {
    // 需求4.1: 在切换前调用prepareTransition，添加will-change属性
    themePerformanceOptimizer.prepareTransition();

    // 获取过渡配置以确定清理延迟时间
    const transitionConfig = themePerformanceOptimizer.getTransitionConfig();

    // 切换主题
    globalThemeSystemManager.switchTheme(themeValue);
    currentTheme.value = themeValue;

    // 保存到本地存储
    localStorage.setItem("theme", themeValue);

    // 发送变化事件
    emit("theme-change", {
      theme: themeValue,
      config: globalThemeSystemManager.getThemeConfig(themeValue),
    });

    // 需求4.4: 在切换后调用cleanupTransition，移除will-change属性
    // 使用过渡配置中的duration来延迟清理
    setTimeout(() => {
      themePerformanceOptimizer.cleanupTransition();
      isTransitioning.value = false;

      // 发送结束事件
      emit("theme-transition-end", themeValue);

      // 显示切换完成消息
      const themeConfig = availableThemes.value.find(
        (t) => t.value === themeValue,
      );
      if (themeConfig) {
        const switchTime = Math.round(performance.now() - startTime);
        ElMessage.success(`已切换到${themeConfig.label}主题 (${switchTime}ms)`);
      }
    }, transitionConfig.duration);
  } catch (error) {
    log.error("Theme switch failed:", error);
    // 确保清理过渡状态
    themePerformanceOptimizer.cleanupTransition();
    isTransitioning.value = false;
    ElMessage.error("主题切换失败，请重试");
  }
};

// 设置主题监听器
const setupThemeListener = () => {
  themeListener = globalThemeSystemManager.addListener(
    "themeChanged",
    (event, data) => {
      currentTheme.value = data.theme;
    },
  );
};

// 更新性能统计
const updatePerformanceStats = () => {
  try {
    // 可以在这里添加性能统计逻辑
    log.debug("Theme performance updated");
  } catch (error) {
    log.warn("Failed to get performance stats:", error);
  }
};

// 应用性能降级类
// 需求4.5: 检测低性能设备，简化或禁用过渡效果
const applyPerformanceDegradation = () => {
  const performanceLevel = themePerformanceOptimizer.detectDevicePerformance();
  const html = document.documentElement;

  // 移除所有性能相关类
  html.classList.remove("theme-reduced-motion", "theme-medium-performance");

  // 根据性能级别添加相应的类
  if (performanceLevel === "low") {
    html.classList.add("theme-reduced-motion");
    log.debug("🔋 低性能设备检测：已禁用主题过渡动画");
  } else if (performanceLevel === "medium") {
    html.classList.add("theme-medium-performance");
    log.debug("⚡ 中等性能设备检测：已简化主题过渡效果");
  } else {
    log.debug("🚀 高性能设备检测：启用完整主题过渡效果");
  }

  return performanceLevel;
};

// 组件挂载
onMounted(() => {
  setupThemeListener();

  // 同步当前主题状态
  currentTheme.value = globalThemeSystemManager.getCurrentTheme();

  // 需求4.5: 检测设备性能并应用降级策略
  applyPerformanceDegradation();

  log.debug("✅ ThemeSwitch 组件初始化成功");
});

// 组件卸载
onUnmounted(() => {
  if (themeListener) {
    globalThemeSystemManager.removeListener("themeChanged", themeListener);
  }
});
</script>

<style scoped>
.theme-switch-container {
  position: relative;
}

/* 简单切换按钮样式 */
.theme-switch-simple {
  display: inline-block;
}

.theme-toggle-btn {
  transition: all 0.3s ease;
}

.theme-toggle-btn:hover {
  transform: translateY(-1px);
}

/* 下拉选择器样式 */
.theme-switch-dropdown {
  display: inline-block;
}

.theme-dropdown-btn {
  display: flex;
  align-items: center;
  gap: 8px;
}

.theme-icon {
  font-size: 16px;
}

.theme-label {
  font-size: 14px;
}

.dropdown-arrow {
  font-size: 12px;
  transition: transform 0.3s ease;
}

.theme-dropdown-menu {
  min-width: 160px;
}

.theme-dropdown-item {
  padding: 0;
}

.theme-option {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 16px;
  width: 100%;
}

.theme-option-icon {
  font-size: 16px;
  color: var(--theme-text-secondary);
}

.theme-option-label {
  flex: 1;
  font-size: 14px;
}

.theme-option-check {
  font-size: 14px;
  color: var(--theme-primary);
}

.theme-dropdown-item.is-active .theme-option-icon {
  color: var(--theme-primary);
}

.theme-dropdown-item.is-active .theme-option-label {
  color: var(--theme-primary);
  font-weight: 500;
}

/* 分段控制器样式 */
.theme-switch-segmented {
  display: inline-block;
}

.theme-segmented-control {
  position: relative;
  display: flex;
  background: var(--theme-bg-secondary);
  border-radius: 8px;
  padding: 4px;
  border: 1px solid var(--theme-border-primary);
}

.theme-segment {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 8px 16px;
  cursor: pointer;
  border-radius: 6px;
  transition: all 0.3s ease;
  z-index: 2;
  min-width: 80px;
}

.theme-segment:hover:not(.is-disabled) {
  background: var(--theme-bg-tertiary);
}

.theme-segment.is-active {
  color: var(--theme-primary);
}

.theme-segment.is-disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.segment-icon {
  font-size: 16px;
}

.segment-label {
  font-size: 12px;
  font-weight: 500;
}

.segment-indicator {
  position: absolute;
  top: 4px;
  bottom: 4px;
  background: var(--theme-bg-primary);
  border-radius: 6px;
  box-shadow: 0 2px 8px var(--theme-shadow-light);
  z-index: 1;
  transition: all 0.3s ease;
}

/* 卡片选择器样式 */
.theme-switch-cards {
  display: block;
}

.theme-cards-container {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
}

.theme-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  padding: 16px;
  border: 2px solid var(--theme-border-primary);
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.3s ease;
  background: var(--theme-bg-primary);
  min-width: 120px;
}

.theme-card:hover:not(.is-disabled) {
  border-color: var(--theme-primary);
  box-shadow: 0 4px 16px var(--theme-shadow-medium);
  transform: translateY(-2px);
}

.theme-card.is-active {
  border-color: var(--theme-primary);
  box-shadow: 0 0 0 1px var(--theme-primary);
}

.theme-card.is-disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.theme-card-preview {
  width: 80px;
  height: 60px;
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid var(--theme-border-secondary);
}

.preview-light {
  background: var(--color-white);
}

.preview-dark {
  background: var(--color-gray-800);
}

.preview-auto {
  background: linear-gradient(45deg, #ffffff 50%, #1f2937 50%);
}

.preview-header {
  height: 12px;
  background: var(--theme-bg-secondary);
  border-bottom: 1px solid var(--theme-border-secondary);
}

.preview-content {
  display: flex;
  height: 47px;
  padding: 4px;
  gap: 4px;
}

.preview-sidebar {
  width: 16px;
  background: var(--theme-bg-tertiary);
  border-radius: 2px;
}

.preview-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.preview-card {
  flex: 1;
  background: var(--theme-bg-secondary);
  border-radius: 2px;
}

.theme-card-info {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.theme-card-icon {
  font-size: 20px;
  color: var(--theme-text-secondary);
}

.theme-card.is-active .theme-card-icon {
  color: var(--theme-primary);
}

.theme-card-label {
  font-size: 12px;
  font-weight: 500;
  color: var(--theme-text-primary);
}

.theme-card-check {
  font-size: 16px;
  color: var(--theme-primary);
}

/* 过渡指示器样式 */
.theme-transition-indicator {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  background: var(--theme-bg-card);
  border: 1px solid var(--theme-border-primary);
  border-radius: 8px;
  box-shadow: 0 8px 24px var(--theme-shadow-heavy);
  z-index: 1000;
}

.transition-icon {
  font-size: 16px;
  color: var(--theme-primary);
  animation: spin 1s linear infinite;
}

.transition-text {
  font-size: 12px;
  color: var(--theme-text-secondary);
}

@keyframes spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

/* 响应式设计 */
@media (max-width: 768px) {
  .theme-cards-container {
    justify-content: center;
  }

  .theme-card {
    min-width: 100px;
  }

  .theme-card-preview {
    width: 60px;
    height: 45px;
  }

  .theme-segmented-control {
    width: 100%;
  }

  .theme-segment {
    flex: 1;
    min-width: auto;
  }
}
</style>
