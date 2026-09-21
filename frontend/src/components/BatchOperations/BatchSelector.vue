<template>
  <div class="batch-selector" :class="{ 'is-active': hasSelection }">
    <el-checkbox
      v-model="isAllSelected"
      :indeterminate="isIndeterminate"
      class="select-all-checkbox"
      @change="handleSelectAll"
    >
      <span class="select-label">
        {{ isAllSelected ? "取消全选" : "全选" }}
      </span>
    </el-checkbox>

    <span v-if="hasSelection" class="selection-count">
      已选中 <strong>{{ selectedCount }}</strong> 项
    </span>

    <el-button
      v-if="hasSelection"
      text
      size="small"
      class="clear-btn"
      @click="handleClearSelection"
    >
      <el-icon><Close /></el-icon>
      清空
    </el-button>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { Close } from "@element-plus/icons-vue";

const props = defineProps({
  selectedCount: {
    type: Number,
    default: 0,
  },
  totalCount: {
    type: Number,
    default: 0,
  },
  allItems: {
    type: Array,
    default: () => [],
  },
});

const emit = defineEmits(["select-all", "clear-selection"]);

// 是否有选中项
const hasSelection = computed(() => props.selectedCount > 0);

// 是否全选
const isAllSelected = computed({
  get() {
    return props.totalCount > 0 && props.selectedCount === props.totalCount;
  },
  set(value) {
    // 由handleSelectAll处理
  },
});

// 是否部分选中(indeterminate状态)
const isIndeterminate = computed(() => {
  return props.selectedCount > 0 && props.selectedCount < props.totalCount;
});

/**
 * 处理全选/取消全选
 */
function handleSelectAll(checked) {
  if (checked) {
    emit("select-all", props.allItems);
  } else {
    emit("clear-selection");
  }
}

/**
 * 清空选择
 */
function handleClearSelection() {
  emit("clear-selection");
}
</script>

<style lang="scss" scoped>
.batch-selector {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 12px 16px;
  background: #f8f9fa;
  border-radius: 8px;
  transition: all 0.3s ease;

  &.is-active {
    background: linear-gradient(135deg, #e3f2fd 0%, #f3e5f5 100%);
    border: 1px solid #90caf9;
  }

  .dark & {
    background: #1e1e1e;

    &.is-active {
      background: linear-gradient(135deg, #1a237e 0%, #4a148c 100%);
      border-color: #5c6bc0;
    }
  }
}

.select-all-checkbox {
  :deep(.el-checkbox__label) {
    font-weight: 500;
    color: #1a1a1a;

    .dark & {
      color: #e2e8f0;
    }
  }
}

.select-label {
  font-size: 14px;
}

.selection-count {
  font-size: 14px;
  color: #666;

  strong {
    color: #667eea;
    font-size: 16px;
    margin: 0 4px;
  }

  .dark & {
    color: #94a3b8;

    strong {
      color: #818cf8;
    }
  }
}

.clear-btn {
  margin-left: auto;
  color: #ef4444;

  &:hover {
    background: rgba(245, 108, 108, 0.1);
  }

  .dark & {
    color: #ef4444;

    &:hover {
      background: rgba(239, 68, 68, 0.1);
    }
  }
}
</style>
