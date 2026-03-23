<template>
  <div class="cost-estimator" :class="{ 'is-loading': loading }">
    <!-- 标题栏 -->
    <div class="estimator-header">
      <h4 class="estimator-title">
        <el-icon><Coin /></el-icon>
        成本预估
      </h4>
      <el-button
        v-if="!loading"
        type="primary"
        link
        size="small"
        @click="refreshEstimate"
      >
        <el-icon><Refresh /></el-icon>
        刷新
      </el-button>
    </div>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-container">
      <el-skeleton :rows="2" animated />
    </div>

    <!-- 成本信息 -->
    <div v-else-if="costEstimate" class="cost-content">
      <!-- 总成本显示 -->
      <div class="total-cost" :class="{ 'is-free': costEstimate.isFree }">
        <div class="cost-label">预估总成本</div>
        <div class="cost-value">
          <template v-if="costEstimate.isFree">
            <el-tag type="success" size="large" effect="dark">
              <el-icon><Discount /></el-icon>
              免费
            </el-tag>
          </template>
          <template v-else>
            <span class="currency">¥</span>
            <span class="amount">{{ formatCost(costEstimate.totalCost) }}</span>
          </template>
        </div>
      </div>

      <!-- 成本警告 -->
      <el-alert
        v-if="showWarning"
        :title="warningMessage"
        type="warning"
        :closable="false"
        show-icon
        class="cost-warning"
      />

      <!-- 成本明细 -->
      <div
        v-if="costEstimate.breakdown && costEstimate.breakdown.length > 0"
        class="cost-breakdown"
      >
        <div class="breakdown-title">成本明细</div>
        <div class="breakdown-list">
          <div
            v-for="item in costEstimate.breakdown"
            :key="item.service"
            class="breakdown-item"
          >
            <div class="item-info">
              <span class="item-name">{{
                item.display_name || item.service
              }}</span>
              <span class="item-calls">{{ item.calls }} 次调用</span>
            </div>
            <div class="item-cost" :class="{ 'is-free': item.cost === 0 }">
              <template v-if="item.cost === 0">
                <el-tag type="success" size="small">免费</el-tag>
              </template>
              <template v-else> ¥{{ formatCost(item.cost) }} </template>
            </div>
          </div>
        </div>
      </div>

      <!-- 单价说明 -->
      <div v-if="showPriceInfo" class="price-info">
        <el-icon><InfoFilled /></el-icon>
        <span>{{ priceInfoText }}</span>
      </div>
    </div>

    <!-- 无数据状态 -->
    <div v-else class="no-data">
      <el-empty description="暂无成本预估数据" :image-size="60">
        <el-button type="primary" size="small" @click="refreshEstimate">
          获取预估
        </el-button>
      </el-empty>
    </div>
  </div>
</template>

<script setup>
/**
 * CostEstimator - 成本预估组件
 *
 * 功能：
 * - 显示预估总成本和各服务成本明细
 * - 免费采集方式显示"免费"标识
 * - 成本超过阈值显示警告
 * - 参数变化时自动重新计算成本
 *
 * 需求: 3.1, 3.2, 3.3, 3.4, 3.5
 */

import { createLogger } from "@/utils/logger";
const log = createLogger("CostEstimator");
import { ref, computed, watch, onMounted } from "vue";
import { Coin, Refresh, Discount, InfoFilled } from "@element-plus/icons-vue";
import api from "@/api";

/**
 * Props定义
 */
const props = defineProps({
  /** 选中的平台列表 */
  platforms: {
    type: Array,
    default: () => [],
  },
  /** 采集数量 */
  count: {
    type: Number,
    default: 10,
  },
  /** 采集方式 */
  method: {
    type: String,
    default: "auto",
  },
  /** 是否使用AI优化 */
  useAIOptimization: {
    type: Boolean,
    default: false,
  },
  /** 成本警告阈值（元） */
  warningThreshold: {
    type: Number,
    default: 10,
  },
  /** 是否自动加载 */
  autoLoad: {
    type: Boolean,
    default: true,
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  update: (estimate) => true,
  warning: (message) => true,
});

// 状态
const loading = ref(false);
const costEstimate = ref(null);
const error = ref(null);

// 防抖定时器
let debounceTimer = null;

/**
 * 格式化成本显示
 * @param {number} cost - 成本金额
 * @returns {string} 格式化后的金额
 */
const formatCost = (cost) => {
  if (cost === 0) return "0.00";
  if (cost < 0.01) return "< 0.01";
  return cost.toFixed(2);
};

/**
 * 是否显示成本警告
 */
const showWarning = computed(() => {
  if (!costEstimate.value) return false;
  return costEstimate.value.totalCost > props.warningThreshold;
});

/**
 * 警告消息
 */
const warningMessage = computed(() => {
  if (!costEstimate.value) return "";
  return (
    costEstimate.value.warning ||
    `预估成本较高（¥${formatCost(costEstimate.value.totalCost)}），请确认是否继续`
  );
});

/**
 * 是否显示单价信息
 */
const showPriceInfo = computed(() => {
  return (
    costEstimate.value &&
    !costEstimate.value.isFree &&
    costEstimate.value.breakdown?.length > 0
  );
});

/**
 * 单价说明文本
 */
const priceInfoText = computed(() => {
  if (!costEstimate.value?.breakdown) return "";

  const paidServices = costEstimate.value.breakdown.filter(
    (item) => item.unit_price > 0,
  );
  if (paidServices.length === 0) return "";

  const priceTexts = paidServices.map(
    (item) => `${item.display_name || item.service}: ¥${item.unit_price}/次`,
  );
  return priceTexts.join("，");
});

/**
 * 获取成本预估
 */
const fetchCostEstimate = async () => {
  // 验证参数
  if (!props.platforms || props.platforms.length === 0) {
    costEstimate.value = null;
    return;
  }

  loading.value = true;
  error.value = null;

  try {
    const response = await api.dataCollection.estimateCost({
      platforms: props.platforms,
      count: props.count,
      method: props.method,
      use_ai_optimization: props.useAIOptimization,
    });

    if (response.data?.status === "success" && response.data?.data) {
      costEstimate.value = response.data.data;
      emit("update", costEstimate.value);

      // 触发警告事件
      if (showWarning.value) {
        emit("warning", warningMessage.value);
      }
    } else {
      throw new Error(response.data?.message || "获取成本预估失败");
    }
  } catch (err) {
    log.error("获取成本预估失败:", err);
    error.value = err.message || "获取成本预估失败";
    costEstimate.value = null;
  } finally {
    loading.value = false;
  }
};

/**
 * 刷新成本预估
 */
const refreshEstimate = () => {
  fetchCostEstimate();
};

/**
 * 防抖获取成本预估
 * 需求: 3.3 - 参数变化时自动重新计算成本
 */
const debouncedFetch = () => {
  if (debounceTimer) {
    clearTimeout(debounceTimer);
  }
  debounceTimer = setTimeout(() => {
    fetchCostEstimate();
  }, 300);
};

// 监听参数变化，自动重新计算成本
// 需求: 3.3
watch(
  () => [props.platforms, props.count, props.method, props.useAIOptimization],
  () => {
    if (props.autoLoad) {
      debouncedFetch();
    }
  },
  { deep: true },
);

// 组件挂载时自动加载
onMounted(() => {
  if (props.autoLoad && props.platforms.length > 0) {
    fetchCostEstimate();
  }
});

// 暴露方法给父组件
defineExpose({
  refreshEstimate,
  costEstimate,
  loading,
});
</script>

<style scoped>
.cost-estimator {
  background: var(--el-bg-color);
  border-radius: 12px;
  padding: 16px;
  border: 1px solid var(--el-border-color-lighter);
}

.cost-estimator.is-loading {
  min-height: 120px;
}

.estimator-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.estimator-title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  display: flex;
  align-items: center;
  gap: 8px;
}

.loading-container {
  padding: 8px 0;
}

/* 成本内容 */
.cost-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 总成本显示 */
.total-cost {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px;
  background: linear-gradient(
    135deg,
    var(--el-color-primary-light-9) 0%,
    var(--el-color-primary-light-8) 100%
  );
  border-radius: 10px;
  border: 1px solid var(--el-color-primary-light-7);
}

.total-cost.is-free {
  background: linear-gradient(
    135deg,
    var(--el-color-success-light-9) 0%,
    var(--el-color-success-light-8) 100%
  );
  border-color: var(--el-color-success-light-7);
}

.cost-label {
  font-size: 14px;
  color: var(--el-text-color-secondary);
}

.cost-value {
  display: flex;
  align-items: baseline;
  gap: 2px;
}

.cost-value .currency {
  font-size: 16px;
  font-weight: 500;
  color: var(--el-color-primary);
}

.cost-value .amount {
  font-size: 28px;
  font-weight: 700;
  color: var(--el-color-primary);
  line-height: 1;
}

.total-cost.is-free .cost-value :deep(.el-tag) {
  font-size: 16px;
  padding: 8px 16px;
}

.total-cost.is-free .cost-value :deep(.el-icon) {
  margin-right: 4px;
}

/* 成本警告 */
.cost-warning {
  margin: 0;
}

/* 成本明细 */
.cost-breakdown {
  padding-top: 12px;
  border-top: 1px solid var(--el-border-color-lighter);
}

.breakdown-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--el-text-color-secondary);
  margin-bottom: 10px;
}

.breakdown-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.breakdown-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
}

.item-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.item-name {
  font-size: 14px;
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.item-calls {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.item-cost {
  font-size: 15px;
  font-weight: 600;
  color: var(--el-color-primary);
}

.item-cost.is-free {
  color: var(--el-color-success);
}

/* 单价说明 */
.price-info {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  padding: 8px 12px;
  background: var(--el-fill-color-lighter);
  border-radius: 6px;
}

.price-info .el-icon {
  font-size: 14px;
  color: var(--el-color-info);
}

/* 无数据状态 */
.no-data {
  padding: 16px 0;
}

/* 深色主题适配 */
.dark .cost-estimator {
  background: var(--el-bg-color-overlay);
  border-color: var(--el-border-color-darker);
}

.dark .total-cost {
  background: linear-gradient(
    135deg,
    rgba(64, 158, 255, 0.15) 0%,
    rgba(64, 158, 255, 0.1) 100%
  );
  border-color: rgba(64, 158, 255, 0.3);
}

.dark .total-cost.is-free {
  background: linear-gradient(
    135deg,
    rgba(103, 194, 58, 0.15) 0%,
    rgba(103, 194, 58, 0.1) 100%
  );
  border-color: rgba(103, 194, 58, 0.3);
}

.dark .breakdown-item {
  background: var(--el-fill-color-darker);
}

.dark .price-info {
  background: var(--el-fill-color-darker);
}

/* 响应式适配 */
@media (max-width: 480px) {
  .total-cost {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }

  .cost-value .amount {
    font-size: 24px;
  }
}
</style>
