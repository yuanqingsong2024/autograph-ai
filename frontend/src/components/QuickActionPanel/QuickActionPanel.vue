<template>
  <Teleport to="body">
    <div
      v-if="visible"
      class="quick-action-panel"
      :class="[`position-${position}`, { 'is-mobile': isMobile }]"
      :style="panelStyle"
    >
      <div v-if="showHeader" class="panel-header">
        <span class="panel-title">快速操作</span>
        <el-button text size="small" class="close-btn" @click="togglePanel">
          <el-icon><Close /></el-icon>
        </el-button>
      </div>

      <div class="panel-content">
        <QuickActionButton
          v-for="action in visibleActions"
          :key="action.id"
          :action="action"
          @click="handleActionClick(action.id)"
        />
      </div>

      <div v-if="showConfig" class="panel-footer">
        <el-button text size="small" @click="openConfig">
          <el-icon><Setting /></el-icon>
          配置
        </el-button>
      </div>
    </div>

    <!-- 浮动按钮触发器 -->
    <div
      v-if="position === 'floating' && !visible"
      class="quick-action-trigger"
      @click="togglePanel"
    >
      <el-icon><Grid /></el-icon>
    </div>
  </Teleport>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from "vue";
import { useWorkflowStore } from "@/stores/workflow";
import { useQuickActions } from "@/composables/useQuickActions";
import QuickActionButton from "./QuickActionButton.vue";
import { Close, Setting, Grid } from "@element-plus/icons-vue";

const props = defineProps({
  position: {
    type: String,
    default: "fixed",
    validator: (value) => ["fixed", "floating", "inline"].includes(value),
  },
  maxVisible: {
    type: Number,
    default: 8,
  },
  showHeader: {
    type: Boolean,
    default: true,
  },
  showConfig: {
    type: Boolean,
    default: true,
  },
});

const emit = defineEmits(["action-click", "config-open"]);

const workflowStore = useWorkflowStore();
const { actions, executeAction, initializeActions } = useQuickActions();

const visible = ref(props.position !== "floating");
const isMobile = ref(false);

// 可见的操作列表
const visibleActions = computed(() => {
  return actions.value.slice(0, props.maxVisible);
});

// 面板样式
const panelStyle = computed(() => {
  if (props.position === "inline") {
    return {};
  }

  // fixed 和 floating 模式的定位
  return {
    position: "fixed",
    zIndex: 1000,
  };
});

/**
 * 切换面板显示
 */
function togglePanel() {
  visible.value = !visible.value;
}

/**
 * 处理操作点击
 */
async function handleActionClick(actionId) {
  emit("action-click", actionId);
  await executeAction(actionId);

  // 移动端点击后自动收起
  if (isMobile.value && props.position === "floating") {
    visible.value = false;
  }
}

/**
 * 打开配置
 */
function openConfig() {
  emit("config-open");
}

/**
 * 检测移动设备
 */
function checkMobile() {
  isMobile.value = window.innerWidth < 768;
}

/**
 * 处理窗口大小变化
 */
function handleResize() {
  checkMobile();

  // 移动端自动切换为浮动模式
  if (isMobile.value && props.position === "fixed") {
    visible.value = false;
  }
}

/**
 * 处理键盘快捷键
 */
function handleKeyboard(event) {
  // Ctrl+K 打开快速操作面板
  if (event.ctrlKey && event.key === "k") {
    event.preventDefault();
    togglePanel();
  }

  // Esc 关闭面板
  if (event.key === "Escape" && visible.value) {
    visible.value = false;
  }
}

// 监听位置变化
watch(
  () => props.position,
  (newPosition) => {
    if (newPosition === "floating") {
      visible.value = false;
    } else {
      visible.value = true;
    }
  },
);

onMounted(() => {
  initializeActions();
  checkMobile();
  window.addEventListener("resize", handleResize);
  window.addEventListener("keydown", handleKeyboard);
});

onUnmounted(() => {
  window.removeEventListener("resize", handleResize);
  window.removeEventListener("keydown", handleKeyboard);
});
</script>

<style lang="scss" scoped>
.quick-action-panel {
  background: rgba(255, 255, 255, 0.98);
  backdrop-filter: blur(10px);
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.12);
  border: 1px solid rgba(0, 0, 0, 0.08);
  overflow: hidden;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);

  &.position-fixed {
    top: 80px;
    right: 20px;
    width: 280px;
  }

  &.position-floating {
    bottom: 80px;
    right: 20px;
    width: 320px;
    animation: slideIn 0.3s ease-out;
  }

  &.position-inline {
    width: 100%;
    box-shadow: none;
    border: none;
    background: transparent;
  }

  &.is-mobile {
    width: calc(100vw - 40px);
    max-width: 400px;

    &.position-fixed,
    &.position-floating {
      right: 20px;
      left: 20px;
    }
  }

  .dark & {
    background: rgba(30, 30, 30, 0.98);
    border-color: rgba(255, 255, 255, 0.1);
  }
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);

  .dark & {
    border-bottom-color: rgba(255, 255, 255, 0.06);
  }

  .panel-title {
    font-size: 14px;
    font-weight: 600;
    color: #1a1a1a;

    .dark & {
      color: #e2e8f0;
    }
  }

  .close-btn {
    padding: 4px;

    &:hover {
      background: rgba(0, 0, 0, 0.05);

      .dark & {
        background: rgba(255, 255, 255, 0.05);
      }
    }
  }
}

.panel-content {
  padding: 12px;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(80px, 1fr));
  gap: 8px;

  .position-inline & {
    grid-template-columns: repeat(auto-fill, minmax(100px, 1fr));
    gap: 12px;
  }
}

.panel-footer {
  padding: 8px 16px;
  border-top: 1px solid rgba(0, 0, 0, 0.06);
  display: flex;
  justify-content: center;

  .dark & {
    border-top-color: rgba(255, 255, 255, 0.06);
  }
}

.quick-action-trigger {
  position: fixed;
  bottom: 20px;
  right: 20px;
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 4px 16px rgba(102, 126, 234, 0.4);
  transition: all 0.3s ease;
  z-index: 999;

  &:hover {
    transform: scale(1.1);
    box-shadow: 0 6px 24px rgba(102, 126, 234, 0.5);
  }

  &:active {
    transform: scale(0.95);
  }

  .el-icon {
    font-size: 24px;
  }
}

@keyframes slideIn {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

// 响应式设计
@media (max-width: 768px) {
  .quick-action-panel {
    &.position-fixed {
      top: auto;
      bottom: 20px;
    }
  }

  .panel-content {
    grid-template-columns: repeat(4, 1fr);
  }
}
</style>
