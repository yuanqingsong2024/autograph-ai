<template>
  <div class="tab-navigation">
    <div class="tab-list" role="tablist">
      <button
        v-for="tab in tabs"
        :key="tab.key"
        :class="[
          'tab-item',
          {
            active: activeTab === tab.key,
            highlighted: highlightedTab === tab.key && activeTab !== tab.key,
          },
        ]"
        :aria-selected="activeTab === tab.key"
        role="tab"
        @click="handleTabClick(tab.key)"
      >
        <el-icon class="tab-icon">
          <component :is="tab.icon" />
        </el-icon>
        <span class="tab-label">{{ tab.label }}</span>
        <el-badge
          v-if="showBadges && tab.badge > 0"
          :value="tab.badge"
          :max="99"
          class="tab-badge"
        />
        <!-- 需求 8.4: 高亮提示指示器 -->
        <span
          v-if="highlightedTab === tab.key && activeTab !== tab.key"
          class="highlight-indicator"
        >
          <span class="highlight-dot"></span>
        </span>
      </button>
    </div>
  </div>
</template>

<script setup>
/**
 * TabNavigation - 标签页导航组件
 * 支持键盘快捷键 Ctrl+1/2/3
 *
 * @component
 */
const props = defineProps({
  activeTab: {
    type: String,
    required: true,
  },
  tabs: {
    type: Array,
    required: true,
  },
  showBadges: {
    type: Boolean,
    default: true,
  },
  // 需求 8.4: 高亮的Tab（用于工作流引导）
  highlightedTab: {
    type: String,
    default: null,
  },
});

const emit = defineEmits(["tab-change"]);

/**
 * 处理标签页点击
 */
const handleTabClick = (tabKey) => {
  emit("tab-change", tabKey);
};
</script>

<style lang="scss" scoped>
.tab-navigation {
  background: var(--el-bg-color);
  border-radius: 8px;
  padding: 4px;

  .dark & {
    background: rgba(31, 41, 55, 0.6);
  }
}

.tab-list {
  display: flex;
  gap: 4px;
}

.tab-item {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 12px 16px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--el-text-color-regular);
  cursor: pointer;
  transition: all 0.2s ease;
  position: relative;

  // 深色主题下确保文字可见
  .dark & {
    color: #e5eaf3;
  }

  &:hover {
    background: var(--el-fill-color-light);

    .dark & {
      background: rgba(255, 255, 255, 0.08);
    }
  }

  &.active {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: #ffffff !important;
    box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);

    .tab-icon {
      color: #ffffff !important;
    }

    .tab-label {
      color: #ffffff !important;
      text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
    }

    .tab-shortcut {
      color: rgba(255, 255, 255, 0.7);
    }

    // 选中状态下的徽章样式
    :deep(.el-badge__content) {
      background-color: rgba(255, 255, 255, 0.25);
      color: #ffffff;
      border: none;
      font-weight: 600;
    }
  }

  // 需求 8.4: 高亮状态样式（工作流引导）
  &.highlighted {
    background: var(--el-color-primary-light-9);
    border: 2px solid var(--el-color-primary);
    animation: tab-highlight-pulse 2s infinite;

    .tab-icon {
      color: var(--el-color-primary);
    }

    .tab-label {
      color: var(--el-color-primary);
      font-weight: 600;
    }
  }
}

// 需求 8.4: 高亮指示器
.highlight-indicator {
  position: absolute;
  top: 4px;
  right: 4px;
}

.highlight-dot {
  display: block;
  width: 8px;
  height: 8px;
  background: var(--el-color-primary);
  border-radius: 50%;
  animation: dot-pulse 1.5s infinite;
}

// 需求 8.4: Tab高亮脉冲动画
@keyframes tab-highlight-pulse {
  0% {
    box-shadow: 0 0 0 0 rgba(var(--el-color-primary-rgb), 0.4);
  }
  50% {
    box-shadow: 0 0 0 4px rgba(var(--el-color-primary-rgb), 0.2);
  }
  100% {
    box-shadow: 0 0 0 0 rgba(var(--el-color-primary-rgb), 0);
  }
}

@keyframes dot-pulse {
  0%,
  100% {
    transform: scale(1);
    opacity: 1;
  }
  50% {
    transform: scale(1.2);
    opacity: 0.7;
  }
}

.tab-icon {
  font-size: 18px;
  color: inherit;
}

.tab-label {
  font-size: 14px;
  font-weight: 500;
  color: inherit;
}

.tab-badge {
  margin-left: 4px;
}

/* 响应式布局 - 需求 1.5 */
@media (max-width: 1200px) {
  .tab-item {
    padding: 10px 12px;
    gap: 6px;
  }

  .tab-icon {
    font-size: 16px;
  }

  .tab-label {
    font-size: 13px;
  }
}

@media (max-width: 768px) {
  .tab-navigation {
    padding: 3px;
  }

  .tab-list {
    gap: 2px;
  }

  .tab-item {
    padding: 8px 10px;
    gap: 4px;
  }

  .tab-label {
    font-size: 12px;
  }

  .tab-icon {
    font-size: 14px;
  }
}

@media (max-width: 480px) {
  .tab-label {
    display: none;
  }

  .tab-item {
    padding: 10px;
    justify-content: center;
  }

  .tab-icon {
    font-size: 18px;
  }
}
</style>
