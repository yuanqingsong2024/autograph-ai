<template>
  <Teleport to="body">
    <div
      v-if="agentStore.visible || showButton"
      class="agent-launcher"
      :class="{ 'has-suggestions': hasSuggestions }"
    >
      <!-- 悬浮按钮 -->
      <el-tooltip
        :content="tooltipContent"
        placement="left"
        :disabled="agentStore.visible"
      >
        <button
          class="launcher-btn"
          data-testid="agent-launcher-btn"
          :class="{ 'is-active': agentStore.visible, 'is-loading': agentStore.sending }"
          :aria-label="agentStore.visible ? '关闭 Agent 智能助手' : '打开 Agent 智能助手'"
          @click="handleClick"
        >
          <!-- 关闭图标 -->
          <el-icon v-if="agentStore.visible" :size="24"><Close /></el-icon>
          <!-- 启动图标 -->
          <el-icon v-else :size="24"><MagicStick /></el-icon>

          <!-- 提示点 -->
          <span v-if="hasSuggestions && !agentStore.visible" class="suggestion-dot"></span>
        </button>
      </el-tooltip>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
/**
 * Agent 悬浮入口组件
 * 位置：右下角，固定定位
 *
 * FIX-R4：几何不再写在本组件内联样式里，改由全局令牌
 * `--agent-launcher-size` / `--agent-launcher-offset`（见
 * styles/components/agent-launcher-safe-area.css）提供。
 * 原因：浮球是固定浮层，必须与页面内容共享同一份「安全区」来源 ——
 * 否则浮球尺寸/位置一改，页面右下角的主操作按钮就会被它压住，
 * 且任何页面都无从得知需要避让多少。
 */
import { computed } from 'vue'
import { Close, MagicStick } from '@element-plus/icons-vue'
import { useAgentStore } from '@/stores/agent'

// Store
const agentStore = useAgentStore()

// Props
interface Props {
  showButton?: boolean
}
const props = withDefaults(defineProps<Props>(), {
  showButton: true,
})

// 是否有待处理建议
const hasSuggestions = computed(() => {
  // 检查是否有未读建议（简化版本）
  return false
})

// 工具提示内容
const tooltipContent = computed(() => {
  if (agentStore.quotaExceeded) {
    return 'AI 配额已用完'
  }
  return 'Agent 智能助手'
})

// 点击处理
function handleClick() {
  if (agentStore.sending) return
  agentStore.togglePanel()
}
</script>

<style scoped>
/* FIX-R4：几何统一取自全局令牌（styles/components/agent-launcher-safe-area.css），
   页面外壳据此预留 --app-content-bottom-gutter，两侧永不失联。 */
.agent-launcher {
  position: fixed;
  bottom: var(--agent-launcher-offset, 24px);
  right: var(--agent-launcher-offset, 24px);
  z-index: 2000;
}

.launcher-btn {
  width: var(--agent-launcher-size, 56px);
  height: var(--agent-launcher-size, 56px);
  border-radius: 50%;
  border: none;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #ffffff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow:
    0 4px 16px rgba(102, 126, 234, 0.3),
    0 2px 8px rgba(0, 0, 0, 0.1);
  transition: all 0.2s ease;
  position: relative;
}

.launcher-btn:hover {
  transform: scale(1.05);
  box-shadow:
    0 6px 20px rgba(102, 126, 234, 0.4),
    0 3px 10px rgba(0, 0, 0, 0.15);
}

.launcher-btn:active {
  transform: scale(0.98);
}

.launcher-btn:focus-visible {
  outline: 2px solid #667eea;
  outline-offset: 2px;
}

.launcher-btn.is-active {
  background: #f5f5f5;
  color: #667eea;
}

.launcher-btn.is-loading {
  pointer-events: none;
  opacity: 0.8;
}

.launcher-btn.is-loading .el-icon {
  animation: pulse 1s ease-in-out infinite;
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}

/* 提示点 */
.suggestion-dot {
  position: absolute;
  top: 4px;
  right: 4px;
  width: 10px;
  height: 10px;
  background: #667eea;
  border-radius: 50%;
  border: 2px solid #ffffff;
}

/* 配额耗尽的提示点 */
.agent-launcher.has-suggestions .suggestion-dot {
  background: #f59e0b;
}

/* 深色主题 */
:deep(.dark) .launcher-btn.is-active {
  background: #2b3648;
  color: #667eea;
}
</style>
