<template>
  <div class="batch-actions">
    <div class="batch-info">
      <span class="selected-count">已选择 {{ selectedCount }} 项</span>
      <el-button type="primary" link @click="handleClear"> 取消选择 </el-button>
    </div>
    <div class="batch-buttons">
      <el-button @click="handleExport">
        <el-icon><Download /></el-icon>
        导出
      </el-button>
      <el-button type="success" @click="handlePublish">
        <el-icon><Share /></el-icon>
        批量发布
      </el-button>
      <el-button @click="handleMove">
        <el-icon><MagicStick /></el-icon>
        发送到生成
      </el-button>
      <el-button type="danger" @click="handleDelete">
        <el-icon><Delete /></el-icon>
        删除
      </el-button>
    </div>
  </div>
</template>

<script setup>
/**
 * BatchActions - 批量操作栏组件
 * 显示选中数量和批量操作按钮
 *
 * @component
 */
import { Download, Delete, MagicStick, Share } from "@element-plus/icons-vue";

defineProps({
  selectedCount: {
    type: Number,
    default: 0,
  },
});

const emit = defineEmits(["delete", "export", "move", "clear", "publish"]);

const handleDelete = () => emit("delete");
const handleExport = () => emit("export");
const handleMove = () => emit("move");
const handleClear = () => emit("clear");
const handlePublish = () => emit("publish");
</script>

<style lang="scss" scoped>
.batch-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: var(--el-color-primary-light-9);
  border: 1px solid var(--el-color-primary-light-5);
  border-radius: 8px;

  .dark & {
    background: rgba(64, 158, 255, 0.1);
    border-color: rgba(64, 158, 255, 0.3);
  }
}

.batch-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.selected-count {
  font-size: 14px;
  font-weight: 500;
  color: var(--el-color-primary);
}

.batch-buttons {
  display: flex;
  gap: 8px;
}

/* 响应式 */
@media (max-width: 768px) {
  .batch-actions {
    flex-direction: column;
    gap: 12px;
  }

  .batch-buttons {
    width: 100%;
    justify-content: flex-end;
  }
}
</style>
