<template>
  <Transition name="slide-down">
    <div v-if="visible" class="batch-action-bar">
      <div class="action-bar-content">
        <div class="action-info">
          <el-icon class="info-icon"><InfoFilled /></el-icon>
          <span class="info-text">
            已选中 <strong>{{ selectedCount }}</strong> 项
          </span>
        </div>

        <div class="action-buttons">
          <el-button
            v-for="action in availableActions"
            :key="action.id"
            :type="action.type || 'default'"
            :icon="action.icon"
            :disabled="action.disabled"
            :loading="action.loading"
            size="default"
            @click="handleAction(action.id)"
          >
            {{ action.label }}
          </el-button>

          <el-button text class="close-btn" @click="handleClose">
            <el-icon><Close /></el-icon>
          </el-button>
        </div>
      </div>
    </div>
  </Transition>
</template>

<script setup>
import { computed } from "vue";
import {
  InfoFilled,
  Close,
  Delete,
  Share,
  Edit,
  Download,
} from "@element-plus/icons-vue";

const props = defineProps({
  selectedCount: {
    type: Number,
    default: 0,
  },
  actions: {
    type: Array,
    default: () => [],
  },
  executing: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits(["action", "close"]);

// 是否显示操作栏
const visible = computed(() => props.selectedCount > 0);

// 默认操作列表
const defaultActions = [
  {
    id: "delete",
    label: "批量删除",
    icon: Delete,
    type: "danger",
    disabled: false,
  },
  {
    id: "publish",
    label: "批量发布",
    icon: Share,
    type: "primary",
    disabled: false,
  },
  {
    id: "edit",
    label: "批量编辑",
    icon: Edit,
    type: "default",
    disabled: false,
  },
  {
    id: "export",
    label: "导出",
    icon: Download,
    type: "default",
    disabled: false,
  },
];

// 可用的操作列表
const availableActions = computed(() => {
  if (props.actions && props.actions.length > 0) {
    return props.actions.map((action) => ({
      ...action,
      loading: props.executing && action.loading,
    }));
  }
  return defaultActions;
});

/**
 * 处理操作点击
 */
function handleAction(actionId) {
  emit("action", actionId);
}

/**
 * 关闭操作栏
 */
function handleClose() {
  emit("close");
}
</script>

<style lang="scss" scoped>
.batch-action-bar {
  position: fixed;
  bottom: 20px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 1000;
  max-width: 800px;
  width: calc(100% - 40px);
}

.action-bar-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 16px 24px;
  background: rgba(255, 255, 255, 0.98);
  backdrop-filter: blur(10px);
  border-radius: 16px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.15);
  border: 1px solid rgba(0, 0, 0, 0.08);

  .dark & {
    background: rgba(30, 30, 30, 0.98);
    border-color: rgba(255, 255, 255, 0.1);
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.5);
  }
}

.action-info {
  display: flex;
  align-items: center;
  gap: 8px;

  .info-icon {
    font-size: 20px;
    color: #667eea;

    .dark & {
      color: #818cf8;
    }
  }

  .info-text {
    font-size: 14px;
    color: #1a1a1a;

    strong {
      color: #667eea;
      font-size: 16px;
      margin: 0 4px;
    }

    .dark & {
      color: #e2e8f0;

      strong {
        color: #818cf8;
      }
    }
  }
}

.action-buttons {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;

  .el-button {
    min-width: 100px;
  }

  .close-btn {
    padding: 8px;
    color: #999;

    &:hover {
      background: rgba(0, 0, 0, 0.05);
      color: #666;

      .dark & {
        background: rgba(255, 255, 255, 0.05);
        color: #cbd5e1;
      }
    }
  }
}

// 动画
.slide-down-enter-active,
.slide-down-leave-active {
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.slide-down-enter-from {
  opacity: 0;
  transform: translateX(-50%) translateY(20px);
}

.slide-down-leave-to {
  opacity: 0;
  transform: translateX(-50%) translateY(20px);
}

// 响应式设计
@media (max-width: 768px) {
  .batch-action-bar {
    bottom: 10px;
    width: calc(100% - 20px);
  }

  .action-bar-content {
    flex-direction: column;
    gap: 12px;
    padding: 12px 16px;
  }

  .action-buttons {
    width: 100%;
    justify-content: center;

    .el-button {
      flex: 1;
      min-width: auto;
    }
  }
}
</style>
