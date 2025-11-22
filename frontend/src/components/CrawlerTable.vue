<template>
  <div class="crawler-table-container">
    <!-- 批量操作工具栏 -->
    <div v-if="showBatchActions" class="batch-actions-toolbar">
      <div class="toolbar-left">
        <span class="selected-count"
          >已选择 {{ selectedPlatforms.length }} 个平台</span
        >
      </div>
      <div class="toolbar-right">
        <el-button
          type="success"
          size="small"
          :disabled="selectedPlatforms.length === 0"
          @click="handleBatchEnable"
        >
          <el-icon><Check /></el-icon>
          批量启用
        </el-button>
        <el-button
          type="warning"
          size="small"
          :disabled="selectedPlatforms.length === 0"
          @click="handleBatchDisable"
        >
          <el-icon><Close /></el-icon>
          批量禁用
        </el-button>
        <el-button
          type="primary"
          size="small"
          :disabled="selectedPlatforms.length === 0"
          :loading="batchTesting"
          @click="handleBatchTest"
        >
          <el-icon v-if="!batchTesting"><Connection /></el-icon>
          批量测试
        </el-button>
      </div>
    </div>

    <!-- 爬虫表格 -->
    <el-table
      :data="crawlers"
      stripe
      style="width: 100%"
      :max-height="400"
      class="crawler-table"
      @selection-change="handleSelectionChange"
    >
      <!-- 选择列 -->
      <el-table-column v-if="showBatchActions" type="selection" width="55" />

      <!-- 平台列 -->
      <el-table-column label="平台" width="200">
        <template #default="{ row }">
          <div class="platform-cell">
            <div class="platform-icon" :style="{ backgroundColor: row.color }">
              {{ row.icon }}
            </div>
            <div class="platform-info">
              <div class="platform-name">{{ row.name }}</div>
              <div class="platform-desc">{{ row.description }}</div>
            </div>
          </div>
        </template>
      </el-table-column>

      <!-- 状态列 -->
      <el-table-column label="状态" width="100" align="center">
        <template #default="{ row }">
          <el-switch
            v-model="row.enabled"
            size="default"
            @change="handleToggle(row.id, row.enabled)"
          />
        </template>
      </el-table-column>

      <!-- 今日采集列 -->
      <el-table-column label="今日采集" width="120" align="center">
        <template #default="{ row }">
          <span class="stat-value"> {{ row.stats?.today_count || 0 }} 次 </span>
        </template>
      </el-table-column>

      <!-- 成功率列 -->
      <el-table-column label="成功率" width="120" align="center">
        <template #default="{ row }">
          <span
            class="stat-value"
            :class="getSuccessRateClass(row.stats?.success_rate)"
          >
            {{ formatSuccessRate(row.stats?.success_rate) }}
          </span>
        </template>
      </el-table-column>

      <!-- 响应时间列 -->
      <el-table-column label="响应时间" width="120" align="center">
        <template #default="{ row }">
          <span class="stat-value">
            {{ formatResponseTime(row.stats?.avg_response_time) }}
          </span>
        </template>
      </el-table-column>

      <!-- 操作列 -->
      <el-table-column label="操作" align="center" min-width="180">
        <template #default="{ row }">
          <div class="action-buttons">
            <el-button
              type="primary"
              size="small"
              :loading="testingStates[row.id]"
              :disabled="!row.enabled"
              @click="handleTest(row.id)"
            >
              <el-icon v-if="!testingStates[row.id]"><Connection /></el-icon>
              测试
            </el-button>
            <el-button
              type="default"
              size="small"
              :disabled="!row.enabled"
              @click="handleConfig(row.id)"
            >
              <el-icon><Setting /></el-icon>
              配置
            </el-button>
          </div>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { ref, reactive, computed } from "vue";
import { Check, Close, Connection, Setting } from "@element-plus/icons-vue";

// Props
const props = defineProps({
  crawlers: {
    type: Array,
    required: true,
    default: () => [],
  },
  showBatchActions: {
    type: Boolean,
    default: false,
  },
});

// Emits
const emit = defineEmits([
  "toggle",
  "test",
  "config",
  "batch-enable",
  "batch-disable",
  "batch-test",
]);

// 选中的平台
const selectedPlatforms = ref([]);

// 测试状态
const testingStates = reactive({});

// 批量测试状态
const batchTesting = ref(false);

// 处理选择变化
const handleSelectionChange = (selection) => {
  selectedPlatforms.value = selection;
};

// 处理切换
const handleToggle = (platformId, enabled) => {
  emit("toggle", platformId, enabled);
};

// 处理测试
const handleTest = (platformId) => {
  testingStates[platformId] = true;
  emit("test", platformId);

  // 模拟测试完成后重置状态
  setTimeout(() => {
    testingStates[platformId] = false;
  }, 3000);
};

// 处理配置
const handleConfig = (platformId) => {
  emit("config", platformId);
};

// 批量启用
const handleBatchEnable = () => {
  const platformIds = selectedPlatforms.value.map((p) => p.id);
  emit("batch-enable", platformIds);
};

// 批量禁用
const handleBatchDisable = () => {
  const platformIds = selectedPlatforms.value.map((p) => p.id);
  emit("batch-disable", platformIds);
};

// 批量测试
const handleBatchTest = async () => {
  batchTesting.value = true;
  const platformIds = selectedPlatforms.value.map((p) => p.id);
  emit("batch-test", platformIds);

  // 模拟测试完成后重置状态
  setTimeout(() => {
    batchTesting.value = false;
  }, 5000);
};

// 格式化成功率
const formatSuccessRate = (rate) => {
  if (rate === null || rate === undefined) return "-";
  return `${rate.toFixed(1)}%`;
};

// 获取成功率样式类
const getSuccessRateClass = (rate) => {
  if (rate === null || rate === undefined) return "";
  if (rate >= 90) return "success";
  if (rate >= 70) return "warning";
  return "danger";
};

// 格式化响应时间
const formatResponseTime = (time) => {
  if (time === null || time === undefined) return "-";
  if (time < 1) return `${(time * 1000).toFixed(0)}ms`;
  return `${time.toFixed(2)}s`;
};

// 暴露方法
defineExpose({
  clearSelection: () => {
    selectedPlatforms.value = [];
  },
});
</script>

<style scoped lang="scss">
@use "@/styles/api-config-variables.scss" as *;
@import "@/styles/api-config-animations.css";
@import "@/styles/api-config-responsive.css";

.crawler-table-container {
  .batch-actions-toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 12px 16px;
    margin-bottom: 16px;
    background: #f5f7fa;
    border-radius: 8px;
    border: 1px solid #e4e7ed;

    .toolbar-left {
      .selected-count {
        font-size: 14px;
        color: #606266;
        font-weight: 500;
      }
    }

    .toolbar-right {
      display: flex;
      gap: 8px;

      // 优化按钮文字颜色,确保与背景有足够对比度
      :deep(.el-button) {
        font-weight: 500;

        &.el-button--success {
          color: #ffffff !important;

          .el-icon {
            color: #ffffff !important;
          }
        }

        &.el-button--warning {
          color: #ffffff !important;
          background-color: #e6a23c;
          border-color: #e6a23c;

          .el-icon {
            color: #ffffff !important;
          }

          &:hover {
            background-color: #ebb563;
            border-color: #ebb563;
          }
        }

        &.el-button--primary {
          color: #ffffff !important;

          .el-icon {
            color: #ffffff !important;
          }
        }
      }
    }
  }

  .crawler-table {
    border-radius: 8px;
    overflow: hidden;

    :deep(.el-table__header) {
      th {
        background: #f5f7fa;
        color: #606266;
        font-weight: 600;
        font-size: 14px;
      }
    }

    :deep(.el-table__body) {
      tr {
        transition: background 0.3s ease;

        &:hover {
          background: #f5f7fa;
        }

        &.el-table__row--striped {
          background: #fafafa;

          &:hover {
            background: #f5f7fa;
          }
        }
      }
    }

    .platform-cell {
      display: flex;
      align-items: center;
      gap: 12px;

      .platform-icon {
        width: 40px;
        height: 40px;
        border-radius: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 20px;
        color: white;
        flex-shrink: 0;
      }

      .platform-info {
        flex: 1;
        min-width: 0;

        .platform-name {
          font-size: 14px;
          font-weight: 600;
          color: #303133;
          margin-bottom: 2px;
        }

        .platform-desc {
          font-size: 12px;
          color: #909399;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
      }
    }

    .stat-value {
      font-size: 14px;
      font-weight: 500;
      color: #303133;

      &.success {
        color: #67c23a;
      }

      &.warning {
        color: #e6a23c;
      }

      &.danger {
        color: #f56c6c;
      }
    }

    .action-buttons {
      display: flex;
      gap: 8px;
      justify-content: center;
      align-items: center;

      :deep(.el-button) {
        min-width: 80px; // 设置最小宽度确保按钮对齐

        .el-icon {
          margin-right: 4px;
        }
      }
    }
  }
}
</style>
