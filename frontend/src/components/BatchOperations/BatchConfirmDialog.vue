<template>
  <el-dialog
    v-model="dialogVisible"
    :title="title"
    width="500px"
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    class="batch-confirm-dialog"
  >
    <div class="dialog-content">
      <div class="warning-icon">
        <el-icon><WarningFilled /></el-icon>
      </div>

      <div class="message-content">
        <p class="main-message">{{ message }}</p>

        <div v-if="details" class="details">
          <p
            v-for="(detail, index) in detailsList"
            :key="index"
            class="detail-item"
          >
            {{ detail }}
          </p>
        </div>

        <div v-if="showWarning" class="warning-message">
          <el-icon><InfoFilled /></el-icon>
          <span>{{ warningMessage }}</span>
        </div>
      </div>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button :disabled="loading" @click="handleCancel"> 取消 </el-button>
        <el-button
          :type="confirmType"
          :loading="loading"
          @click="handleConfirm"
        >
          {{ confirmText }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from "vue";
import { WarningFilled, InfoFilled } from "@element-plus/icons-vue";

const props = defineProps({
  visible: {
    type: Boolean,
    default: false,
  },
  title: {
    type: String,
    default: "确认操作",
  },
  message: {
    type: String,
    required: true,
  },
  details: {
    type: [String, Array],
    default: null,
  },
  confirmText: {
    type: String,
    default: "确定",
  },
  confirmType: {
    type: String,
    default: "primary",
    validator: (value) =>
      ["primary", "success", "warning", "danger", "info"].includes(value),
  },
  showWarning: {
    type: Boolean,
    default: false,
  },
  warningMessage: {
    type: String,
    default: "此操作不可撤销,请谨慎操作",
  },
  loading: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits(["confirm", "cancel", "update:visible"]);

const dialogVisible = computed({
  get() {
    return props.visible;
  },
  set(value) {
    emit("update:visible", value);
  },
});

// 详情列表
const detailsList = computed(() => {
  if (!props.details) return [];
  if (Array.isArray(props.details)) return props.details;
  return [props.details];
});

/**
 * 确认操作
 */
function handleConfirm() {
  emit("confirm");
}

/**
 * 取消操作
 */
function handleCancel() {
  if (!props.loading) {
    emit("cancel");
    dialogVisible.value = false;
  }
}
</script>

<style lang="scss" scoped>
.batch-confirm-dialog {
  :deep(.el-dialog__header) {
    padding: 20px 24px;
    border-bottom: 1px solid #e5e7eb;

    .dark & {
      border-bottom-color: #374151;
    }
  }

  :deep(.el-dialog__body) {
    padding: 24px;
  }

  :deep(.el-dialog__footer) {
    padding: 16px 24px;
    border-top: 1px solid #e5e7eb;

    .dark & {
      border-top-color: #374151;
    }
  }
}

.dialog-content {
  display: flex;
  gap: 16px;
}

.warning-icon {
  flex-shrink: 0;
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: #fef3c7;

  .el-icon {
    font-size: 28px;
    color: #f59e0b;
  }

  .dark & {
    background: rgba(245, 158, 11, 0.2);
  }
}

.message-content {
  flex: 1;
}

.main-message {
  font-size: 16px;
  font-weight: 500;
  color: #1a1a1a;
  margin: 0 0 12px 0;
  line-height: 1.5;

  .dark & {
    color: #e2e8f0;
  }
}

.details {
  margin: 12px 0;
  padding: 12px;
  background: #f8f9fa;
  border-radius: 8px;

  .dark & {
    background: #1e1e1e;
  }
}

.detail-item {
  font-size: 14px;
  color: #666;
  margin: 4px 0;
  line-height: 1.6;

  .dark & {
    color: #94a3b8;
  }

  &:first-child {
    margin-top: 0;
  }

  &:last-child {
    margin-bottom: 0;
  }
}

.warning-message {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 16px;
  padding: 12px;
  background: #fef3c7;
  border-radius: 8px;
  border-left: 3px solid #f59e0b;

  .el-icon {
    font-size: 18px;
    color: #f59e0b;
    flex-shrink: 0;
  }

  span {
    font-size: 13px;
    color: #92400e;
    line-height: 1.5;
  }

  .dark & {
    background: rgba(245, 158, 11, 0.1);
    border-left-color: #fbbf24;

    span {
      color: #fbbf24;
    }
  }
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}
</style>
