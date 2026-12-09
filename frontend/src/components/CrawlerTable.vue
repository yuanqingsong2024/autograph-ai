<template>
  <div class="crawler-table-container">
    <!-- 批量操作栏 -->
    <div
      v-if="showBatchActions && selectedCrawlers.length > 0"
      class="batch-action-bar"
    >
      <span class="selected-count"
        >已选择 {{ selectedCrawlers.length }} 项</span
      >
      <div class="batch-buttons">
        <el-button size="small" type="success" @click="handleBatchEnable">
          <el-icon><Check /></el-icon>
          批量启用
        </el-button>
        <el-button size="small" type="warning" @click="handleBatchDisable">
          <el-icon><Close /></el-icon>
          批量禁用
        </el-button>
        <el-button size="small" type="primary" @click="handleBatchTest">
          <el-icon><Connection /></el-icon>
          批量测试
        </el-button>
      </div>
    </div>

    <!-- 爬虫表格 -->
    <el-table
      ref="tableRef"
      :data="crawlers"
      stripe
      style="width: 100%"
      :max-height="450"
      class="crawler-table"
      @selection-change="handleSelectionChange"
    >
      <!-- 选择列 -->
      <el-table-column v-if="showBatchActions" type="selection" width="50" />

      <!-- 平台列 -->
      <el-table-column label="平台" min-width="180">
        <template #default="{ row }">
          <div class="platform-cell">
            <div class="platform-icon" :style="{ backgroundColor: row.color }">
              {{ row.icon }}
            </div>
            <div class="platform-info">
              <div class="platform-name">
                {{ row.name }}
                <el-tag
                  v-if="row.integrated === false"
                  size="small"
                  type="info"
                  class="platform-tag"
                  >未接入</el-tag
                >
              </div>
              <div class="platform-desc">{{ row.description }}</div>
            </div>
          </div>
        </template>
      </el-table-column>

      <!-- 状态列（D-G1）：开关 + 文字「已启用/已禁用」，未接入显示「未接入」。 -->
      <el-table-column label="状态" width="100" align="center">
        <template #default="{ row }">
          <el-switch
            v-model="row.enabled"
            size="default"
            :disabled="row.integrated === false"
            @change="handleToggle(row.id, row.enabled)"
          />
          <div class="status-text" :class="{ off: !row.enabled }">
            {{ row.integrated === false ? '未接入' : (row.enabled ? '已启用' : '已禁用') }}
          </div>
        </template>
      </el-table-column>

      <!-- 今日采集列 -->
      <el-table-column label="今日采集" width="100" align="center">
        <template #default="{ row }">
          <div class="stat-cell">
            <span :style="statValueStyle">
              {{ row.stats?.today_count ? row.stats.today_count + ' 次' : '暂无' }}
            </span>
            <!-- R2：降级（占位）次数>0 时显式标注，让用户知道这些采集不是真实数据 -->
            <el-tooltip
              v-if="(row.stats?.fallback_count || 0) > 0"
              content="其中含降级（占位）数据，降级不计入成功率"
              placement="top"
            >
              <el-tag size="small" type="warning" class="fallback-tag">
                降级 {{ row.stats.fallback_count }}
              </el-tag>
            </el-tooltip>
          </div>
        </template>
      </el-table-column>

      <!-- 成功率列（D-G1）：未测过显示「—」而非 0.0%，避免红色误导。 -->
      <el-table-column label="成功率" width="100" align="center">
        <template #default="{ row }">
          <span :style="getSuccessRateStyle(row.stats?.success_rate)">
            {{ formatSuccessRate(row.stats?.success_rate) }}
          </span>
        </template>
      </el-table-column>

      <!-- 响应时间列（D-G1）：未测过显示「—」而非 0ms。 -->
      <el-table-column label="响应时间" width="100" align="center">
        <template #default="{ row }">
          <span :style="statValueStyle">
            {{ formatResponseTime(row.stats?.avg_response_time) }}
          </span>
        </template>
      </el-table-column>

      <!-- 操作列 - 固定在右侧 -->
      <el-table-column label="操作" width="140" align="center" fixed="right">
        <template #default="{ row }">
          <div class="action-btn-group">
            <el-button
              type="primary"
              size="small"
              class="action-btn"
              :loading="testingStates[row.id]"
              :disabled="!row.enabled || row.integrated === false"
              :title="
                row.integrated === false
                  ? '该平台尚未接入后端爬虫适配器'
                  : '测试连通性'
              "
              @click="handleTest(row.id)"
            >
              测试
            </el-button>
            <el-button
              size="small"
              class="action-btn"
              :disabled="!row.enabled || row.integrated === false"
              @click="handleConfig(row.id)"
            >
              配置
            </el-button>
          </div>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted } from "vue";
import { Connection, Setting, Check, Close } from "@element-plus/icons-vue";

// 主题状态
const themeState = ref(false);

// 检测是否为暗色主题
const checkDarkTheme = () => {
  return (
    document.documentElement.classList.contains("dark") ||
    document.documentElement.getAttribute("data-theme") === "dark"
  );
};

const isDarkTheme = computed(() => themeState.value);

// 监听主题变化
let observer = null;
onMounted(() => {
  themeState.value = checkDarkTheme();

  // 使用 MutationObserver 监听主题变化
  observer = new MutationObserver(() => {
    themeState.value = checkDarkTheme();
  });

  observer.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["class", "data-theme"],
  });
});

onUnmounted(() => {
  if (observer) {
    observer.disconnect();
  }
});

// 统计数值的内联样式 - 确保浅色主题下可见
const statValueStyle = computed(() => ({
  fontSize: "14px",
  fontWeight: "600",
  color: isDarkTheme.value ? "#e5eaf3" : "#1e293b",
}));

// 根据成功率获取样式（D-G1）：未测过/0 显示中性色，不给红色。
const getSuccessRateStyle = (rate) => {
  const baseStyle = {
    fontSize: "14px",
    fontWeight: "600",
  };

  if (rate === null || rate === undefined || rate === 0) {
    return { ...baseStyle, color: isDarkTheme.value ? "#9ca3af" : "#6b7280" };
  }

  if (rate >= 90) {
    return { ...baseStyle, color: isDarkTheme.value ? "#4ade80" : "#16a34a" };
  }
  if (rate >= 70) {
    return { ...baseStyle, color: isDarkTheme.value ? "#fbbf24" : "#d97706" };
  }
  return { ...baseStyle, color: isDarkTheme.value ? "#f87171" : "#dc2626" };
};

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

// Refs
const tableRef = ref(null);
const selectedCrawlers = ref([]);

// 处理选择变化
const handleSelectionChange = (selection) => {
  selectedCrawlers.value = selection.map((item) => item.id);
};

// 批量启用
const handleBatchEnable = () => {
  emit("batch-enable", selectedCrawlers.value);
};

// 批量禁用
const handleBatchDisable = () => {
  emit("batch-disable", selectedCrawlers.value);
};

// 批量测试
const handleBatchTest = () => {
  emit("batch-test", selectedCrawlers.value);
};

// 测试状态
const testingStates = reactive({});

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

// 格式化成功率（D-G1）：未测过（null/undefined/0）显示「—」而非 0.0%，
// 避免新平台未跑过任何采集就显示红色 0.0% 误导用户。
const formatSuccessRate = (rate) => {
  if (rate === null || rate === undefined || rate === 0) return "—";
  return `${rate.toFixed(1)}%`;
};

// 获取成功率样式类
const getSuccessRateClass = (rate) => {
  if (rate === null || rate === undefined || rate === 0) return "";
  if (rate >= 90) return "success";
  if (rate >= 70) return "warning";
  return "danger";
};

// 格式化响应时间（D-G1）：未测过显示「—」而非 0ms。
const formatResponseTime = (time) => {
  if (time === null || time === undefined || time === 0) return "—";
  if (time < 1) return `${(time * 1000).toFixed(0)}ms`;
  return `${time.toFixed(2)}s`;
};
</script>

<style scoped lang="scss">
.crawler-table-container {
  .batch-action-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 12px 16px;
    background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
    border-radius: 10px 10px 0 0;
    border: 1px solid #bae6fd;
    border-bottom: none;

    .selected-count {
      font-size: 14px;
      font-weight: 500;
      color: #0369a1;
    }

    .batch-buttons {
      display: flex;
      gap: 8px;

      :deep(.el-button) {
        font-size: 13px;
        height: 32px;
        padding: 0 12px;
        border-radius: 6px;

        .el-icon {
          margin-right: 4px;
        }
      }
    }
  }

  .crawler-table {
    border-radius: 0 !important; // 移除圆角，让它与外层容器边缘重合
    overflow: hidden;
    border: none !important; // 移除边框，使用外层容器的边框

    &::before,
    &::after {
      display: none !important;
    }

    :deep(.el-table__header) {
      th {
        background: var(--el-fill-color-light, #f5f7fa);
        color: var(--el-text-color-primary, #303133);
        font-weight: 600;
        font-size: 14px;
        padding: 14px 0;
      }
    }

    :deep(.el-table__body) {
      tr {
        transition: background 0.2s ease;

        td {
          padding: 12px 0;
        }

        &:hover {
          background: var(--el-fill-color-lighter, #fafafa);
        }

        &.el-table__row--striped {
          background: var(--el-fill-color-blank, #ffffff);

          &:hover {
            background: var(--el-fill-color-lighter, #fafafa);
          }
        }
      }
    }

    // 固定列样式优化
    :deep(.el-table__fixed-right) {
      box-shadow: -4px 0 8px rgba(0, 0, 0, 0.06);

      .el-table__fixed-body-wrapper {
        background: var(--el-bg-color, #ffffff);
      }
    }

    .platform-cell {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 0 8px;

      .platform-icon {
        width: 36px;
        height: 36px;
        border-radius: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 18px;
        color: white;
        flex-shrink: 0;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.1);
      }

      .platform-info {
        flex: 1;
        min-width: 0;

        .platform-name {
          font-size: 14px;
          font-weight: 600;
          color: var(--el-text-color-primary, #303133);
          margin-bottom: 3px;
          line-height: 1.4;
          display: flex;
          align-items: center;
          gap: 6px;
        }

        .platform-tag {
          font-weight: 400;
          flex-shrink: 0;
        }

        .platform-desc {
          font-size: 12px;
          color: var(--el-text-color-secondary, #909399);
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
          line-height: 1.4;
        }
      }
    }

    .stat-value,
    .stat-value-dark {
      font-size: 14px;
      font-weight: 600;
      color: #1e293b; // 默认深色，确保浅色主题下可见

      &.success {
        color: #16a34a !important;
      }

      &.warning {
        color: #d97706 !important;
      }

      &.danger {
        color: #dc2626 !important;
      }
    }

    // R2：今日采集单元格——主数值 + 降级标注上下排列
    .stat-cell {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 2px;

      .fallback-tag {
        transform: scale(0.9); // 略微缩小，避免撑高行
      }
    }

    // D-G1：状态文字（已启用/已禁用/未接入），与开关上下排列
    .status-text {
      font-size: 12px;
      color: #16a34a;
      font-weight: 500;
      margin-top: 2px;
      line-height: 1.2;

      &.off {
        color: #909399;
      }
    }

    .action-buttons {
      display: flex;
      gap: 8px;
      justify-content: center;
      align-items: center;
      flex-wrap: nowrap;

      :deep(.el-button) {
        padding: 5px 12px;
        font-size: 12px;
        height: 28px;
        min-width: auto;
        flex-shrink: 0;

        .el-icon {
          margin-right: 4px;
          font-size: 12px;
        }

        &.el-button--primary {
          color: #ffffff;
        }
      }
    }

    // 操作按钮组 - 确保两个按钮完全对齐
    .action-btn-group {
      display: flex !important;
      gap: 4px !important;
      justify-content: center !important;
      align-items: center !important;
      flex-wrap: nowrap !important;

      .action-btn {
        width: 56px !important;
        min-width: 56px !important;
        max-width: 56px !important;
        padding: 0 !important;
        font-size: 12px !important;
        height: 28px !important;
        flex-shrink: 0 !important;
        flex-grow: 0 !important;
      }
    }
  }
}

// 浅色主题优化 - 增强对比度和可读性
html:not(.dark),
:root:not([data-theme="dark"]) {
  .crawler-table-container {
    .batch-action-bar {
      background: linear-gradient(135deg, #e0f2fe 0%, #bae6fd 100%);
      border-color: #7dd3fc;

      .selected-count {
        color: #0369a1;
        font-weight: 600;
      }
    }

    .crawler-table {
      border-color: #d1d5db;
      background: #ffffff;

      :deep(.el-table__header) {
        th {
          background: #f8fafc !important;
          color: #1e293b !important;
          font-weight: 600;
          border-bottom: 2px solid #e2e8f0;
        }
      }

      :deep(.el-table__body) {
        tr {
          background: #ffffff;

          td {
            color: #374151;
            border-bottom: 1px solid #f1f5f9;
          }

          &:hover > td {
            background: #f8fafc !important;
          }

          &.el-table__row--striped td {
            background: #fafbfc;
          }

          &.el-table__row--striped:hover > td {
            background: #f1f5f9 !important;
          }
        }
      }

      :deep(.el-table__fixed-right) {
        box-shadow: -4px 0 12px rgba(0, 0, 0, 0.08);

        .el-table__fixed-body-wrapper {
          background: #ffffff;
        }
      }

      .platform-cell {
        .platform-info {
          .platform-name {
            color: #1e293b;
            font-weight: 600;
          }

          .platform-desc {
            color: #64748b;
          }
        }
      }

      .stat-value {
        color: #374151;
        font-weight: 500;
      }

      .action-buttons {
        :deep(.el-button) {
          &.el-button--primary {
            background-color: #3b82f6;
            border-color: #3b82f6;
            color: #ffffff !important;

            &:hover {
              background-color: #2563eb;
              border-color: #2563eb;
            }

            &:disabled {
              background-color: #93c5fd;
              border-color: #93c5fd;
            }
          }

          &.el-button--default {
            background-color: #ffffff;
            border-color: #d1d5db;
            color: #374151 !important;

            &:hover {
              background-color: #f8fafc;
              border-color: #9ca3af;
              color: #1e293b !important;
            }

            &:disabled {
              background-color: #f9fafb;
              border-color: #e5e7eb;
              color: #9ca3af !important;
            }
          }
        }
      }
    }
  }
}

// 暗色主题适配
:root[data-theme="dark"],
.dark {
  .crawler-table-container {
    .batch-action-bar {
      background: linear-gradient(
        135deg,
        rgba(14, 165, 233, 0.15) 0%,
        rgba(56, 189, 248, 0.1) 100%
      );
      border-color: rgba(56, 189, 248, 0.3);

      .selected-count {
        color: #7dd3fc;
      }
    }

    .crawler-table {
      border-color: var(--el-border-color-darker, #414243);

      :deep(.el-table__header) {
        th {
          background: var(--el-fill-color-darker, #262727);
          color: var(--el-text-color-primary, #e5eaf3);
        }
      }

      :deep(.el-table__body) {
        tr {
          &:hover {
            background: var(--el-fill-color-dark, #363637);
          }

          &.el-table__row--striped {
            background: var(--el-fill-color-darker, #262727);

            &:hover {
              background: var(--el-fill-color-dark, #363637);
            }
          }
        }
      }

      :deep(.el-table__fixed-right) {
        box-shadow: -4px 0 8px rgba(0, 0, 0, 0.2);

        .el-table__fixed-body-wrapper {
          background: var(--el-bg-color, #1d1e1f);
        }
      }

      .platform-cell {
        .platform-info {
          .platform-name {
            color: var(--el-text-color-primary, #e5eaf3);
          }

          .platform-desc {
            color: var(--el-text-color-secondary, #a3a6ad);
          }
        }
      }

      .stat-value,
      .stat-value-dark {
        color: #e5eaf3 !important;

        &.success {
          color: #4ade80 !important;
        }

        &.warning {
          color: #fbbf24 !important;
        }

        &.danger {
          color: #f87171 !important;
        }
      }
    }
  }
}
</style>
