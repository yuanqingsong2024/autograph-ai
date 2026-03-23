<template>
  <div class="api-service-status">
    <div class="status-header">
      <h4 class="status-title">
        <el-icon><Connection /></el-icon>
        采集服务状态
      </h4>
      <el-button
        type="primary"
        link
        size="small"
        :loading="loading"
        @click="refreshStatus"
      >
        <el-icon><Refresh /></el-icon>
        刷新
      </el-button>
    </div>

    <!-- 加载状态 -->
    <div v-if="loading && services.length === 0" class="loading-container">
      <el-skeleton :rows="2" animated />
    </div>

    <!-- 服务卡片列表 -->
    <div v-else class="service-cards">
      <div
        v-for="service in services"
        :key="service.name"
        class="service-card"
        :class="{
          'is-configured': service.configured,
          'is-disabled': !service.enabled,
        }"
      >
        <!-- 状态指示器 -->
        <div class="status-indicator" :class="getStatusClass(service)">
          <span class="indicator-dot"></span>
        </div>

        <!-- 服务信息 -->
        <div class="service-info">
          <div class="service-header">
            <div
              class="service-icon"
              :style="{
                backgroundColor: service.color + '15',
                color: service.color,
              }"
            >
              <el-icon :size="18">
                <component :is="getServiceIcon(service.icon)" />
              </el-icon>
            </div>
            <div class="service-meta">
              <span class="service-name">{{ service.displayName }}</span>
              <span class="service-status-text">
                {{ service.configured ? "已配置" : "未配置" }}
              </span>
            </div>
          </div>

          <p class="service-description">{{ service.description }}</p>

          <!-- 统计信息 -->
          <div v-if="service.configured" class="service-stats">
            <span class="stat-item">
              <el-icon><DataLine /></el-icon>
              {{ service.totalCalls }} 次调用
            </span>
            <span v-if="service.totalCost > 0" class="stat-item cost">
              <el-icon><Coin /></el-icon>
              ¥{{ service.totalCost.toFixed(2) }}
            </span>
            <span v-else class="stat-item free">
              <el-icon><Discount /></el-icon>
              免费
            </span>
          </div>
        </div>

        <!-- 操作按钮 -->
        <div class="service-actions">
          <el-tooltip
            v-if="service.configured"
            content="测试连接"
            placement="top"
          >
            <el-button
              type="primary"
              size="small"
              circle
              :loading="testingService === service.name"
              @click.stop="handleTestConnection(service)"
            >
              <el-icon><Connection /></el-icon>
            </el-button>
          </el-tooltip>

          <el-tooltip
            :content="service.configured ? '修改配置' : '前往配置'"
            placement="top"
          >
            <el-button
              :type="service.configured ? 'default' : 'primary'"
              size="small"
              circle
              @click.stop="handleConfigure(service)"
            >
              <el-icon><Setting /></el-icon>
            </el-button>
          </el-tooltip>
        </div>

        <!-- 测试结果提示 -->
        <transition name="fade">
          <div
            v-if="testResults[service.name]"
            class="test-result"
            :class="testResults[service.name].success ? 'success' : 'error'"
          >
            <el-icon>
              <CircleCheck v-if="testResults[service.name].success" />
              <CircleClose v-else />
            </el-icon>
            <span>{{ testResults[service.name].message }}</span>
            <span
              v-if="testResults[service.name].responseTime"
              class="response-time"
            >
              {{ testResults[service.name].responseTime }}ms
            </span>
          </div>
        </transition>
      </div>
    </div>

    <!-- 无服务提示 -->
    <el-empty
      v-if="!loading && services.length === 0"
      description="暂无可用的采集服务"
      :image-size="80"
    >
      <el-button type="primary" @click="goToSettings"> 前往配置 </el-button>
    </el-empty>
  </div>
</template>

<script setup>
/**
 * APIServiceStatus - API服务状态组件
 *
 * 功能：
 * - 显示各API服务的配置状态卡片
 * - 已配置显示绿色指示器，未配置显示灰色指示器
 * - 提供测试连接和配置跳转按钮
 * - 监听配置变化，自动刷新状态
 *
 * 需求: 2.1, 2.2, 2.3, 2.4, 2.5
 */

import { createLogger } from "@/utils/logger";
const log = createLogger("APIServiceStatus");
import { ref, watch, onMounted, onUnmounted } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import {
  Connection,
  Refresh,
  Setting,
  DataLine,
  Coin,
  Discount,
  CircleCheck,
  CircleClose,
  Link,
  Reading,
  MagicStick,
  Monitor,
} from "@element-plus/icons-vue";
import api from "@/api";

/**
 * Props定义
 */
const props = defineProps({
  /** 服务状态列表（外部传入） */
  services: {
    type: Array,
    default: () => [],
  },
  /** 加载状态 */
  loading: {
    type: Boolean,
    default: false,
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  test: (serviceName) => typeof serviceName === "string",
  configure: (serviceName) => typeof serviceName === "string",
  refresh: () => true,
  "update:services": (services) => Array.isArray(services),
});

const router = useRouter();

// 内部状态
const internalServices = ref([]);
const internalLoading = ref(false);
const testingService = ref(null);
const testResults = ref({});

// 配置变化监听器
let configChangeListener = null;
let visibilityChangeListener = null;
let refreshInterval = null;

// 配置变化事件名称
const CONFIG_CHANGE_EVENT = "api-config-updated";
const REFRESH_INTERVAL_MS = 60000; // 每分钟自动刷新一次

/**
 * 获取实际使用的服务列表
 */
const services =
  props.services.length > 0 ? props.services : internalServices.value;

/**
 * 获取实际使用的加载状态
 */
const loading = props.loading || internalLoading.value;

/**
 * 获取服务图标组件
 * @param {string} iconName - 图标名称
 * @returns {Component} 图标组件
 */
const getServiceIcon = (iconName) => {
  const iconMap = {
    api: Link,
    read: Reading,
    robot: MagicStick,
    bug: Monitor,
  };
  return iconMap[iconName] || Connection;
};

/**
 * 获取状态样式类
 * @param {Object} service - 服务对象
 * @returns {string} 样式类名
 */
const getStatusClass = (service) => {
  if (!service.configured) return "status-unconfigured";
  if (!service.enabled) return "status-disabled";
  return "status-configured";
};

/**
 * 刷新服务状态
 */
const refreshStatus = async () => {
  emit("refresh");

  // 如果没有外部传入服务列表，则内部加载
  if (props.services.length === 0) {
    await loadServicesStatus();
  }

  // 记录最后刷新时间
  localStorage.setItem(
    "api-service-status-last-refresh",
    Date.now().toString(),
  );
};

/**
 * 内部加载服务状态
 */
const loadServicesStatus = async () => {
  internalLoading.value = true;
  try {
    const response = await api.dataCollection.getServicesStatus();
    if (response.data?.data) {
      internalServices.value = response.data.data;
      emit("update:services", internalServices.value);
    }
  } catch (error) {
    log.error("加载服务状态失败:", error);
    ElMessage.error("加载服务状态失败");
  } finally {
    internalLoading.value = false;
  }
};

/**
 * 测试服务连接
 * @param {Object} service - 服务对象
 */
const handleTestConnection = async (service) => {
  testingService.value = service.name;
  testResults.value[service.name] = null;

  emit("test", service.name);

  try {
    const response = await api.dataCollection.health();
    const healthData = response.data?.data;

    if (healthData?.services) {
      const serviceHealth = healthData.services.find(
        (s) => s.name === service.name,
      );

      if (serviceHealth) {
        testResults.value[service.name] = {
          success: serviceHealth.connected,
          message: serviceHealth.connected
            ? "连接成功"
            : serviceHealth.error || "连接失败",
          responseTime: serviceHealth.response_time_ms,
        };

        if (serviceHealth.connected) {
          ElMessage.success(`${service.displayName} 连接成功`);
        } else {
          ElMessage.error(
            `${service.displayName} 连接失败: ${serviceHealth.error || "未知错误"}`,
          );
        }
      }
    }
  } catch (error) {
    log.error("测试连接失败:", error);
    testResults.value[service.name] = {
      success: false,
      message: error.message || "测试失败",
    };
    ElMessage.error(`测试连接失败: ${error.message}`);
  } finally {
    testingService.value = null;

    // 5秒后清除测试结果
    setTimeout(() => {
      testResults.value[service.name] = null;
    }, 5000);
  }
};

/**
 * 跳转到配置页面
 * @param {Object} service - 服务对象
 */
const handleConfigure = (service) => {
  emit("configure", service.name);
  goToSettings();
};

/**
 * 跳转到设置页面
 */
const goToSettings = () => {
  router.push("/settings?tab=api-config");
};

/**
 * 设置配置变化监听
 * 需求: 2.5 - 监听配置变化，自动刷新状态
 */
const setupConfigChangeListener = () => {
  // 1. 监听 localStorage 变化（跨标签页同步）
  configChangeListener = (event) => {
    if (event.key === CONFIG_CHANGE_EVENT) {
      refreshStatus();
    }
  };
  window.addEventListener("storage", configChangeListener);

  // 2. 监听自定义事件（同标签页内的配置变化）
  window.addEventListener(CONFIG_CHANGE_EVENT, handleConfigChange);

  // 3. 监听页面可见性变化（用户切换回页面时刷新）
  visibilityChangeListener = () => {
    if (document.visibilityState === "visible") {
      // 页面变为可见时，检查是否需要刷新
      const lastUpdate = localStorage.getItem("api-config-last-update");
      const lastRefresh = localStorage.getItem(
        "api-service-status-last-refresh",
      );

      if (
        lastUpdate &&
        (!lastRefresh || parseInt(lastUpdate) > parseInt(lastRefresh))
      ) {
        refreshStatus();
      }
    }
  };
  document.addEventListener("visibilitychange", visibilityChangeListener);

  // 4. 设置定时刷新（每分钟自动刷新一次）
  refreshInterval = setInterval(() => {
    if (document.visibilityState === "visible") {
      refreshStatus();
    }
  }, REFRESH_INTERVAL_MS);
};

/**
 * 处理配置变化事件
 */
const handleConfigChange = () => {
  refreshStatus();
};

/**
 * 触发配置变化通知（供外部调用）
 */
const notifyConfigChange = () => {
  // 更新时间戳
  localStorage.setItem("api-config-last-update", Date.now().toString());
  // 触发 storage 事件（跨标签页）
  localStorage.setItem(CONFIG_CHANGE_EVENT, Date.now().toString());
  // 触发自定义事件（同标签页）
  window.dispatchEvent(new CustomEvent(CONFIG_CHANGE_EVENT));
};

/**
 * 清理配置变化监听
 */
const cleanupConfigChangeListener = () => {
  if (configChangeListener) {
    window.removeEventListener("storage", configChangeListener);
    configChangeListener = null;
  }

  window.removeEventListener(CONFIG_CHANGE_EVENT, handleConfigChange);

  if (visibilityChangeListener) {
    document.removeEventListener("visibilitychange", visibilityChangeListener);
    visibilityChangeListener = null;
  }

  if (refreshInterval) {
    clearInterval(refreshInterval);
    refreshInterval = null;
  }
};

// 监听外部服务列表变化
watch(
  () => props.services,
  (newServices) => {
    if (newServices.length > 0) {
      internalServices.value = newServices;
    }
  },
  { deep: true },
);

// 生命周期
onMounted(() => {
  // 如果没有外部传入服务列表，则内部加载
  if (props.services.length === 0) {
    loadServicesStatus();
  }
  setupConfigChangeListener();
});

onUnmounted(() => {
  cleanupConfigChangeListener();
});

// 暴露方法给父组件
defineExpose({
  refreshStatus,
  testResults,
  notifyConfigChange,
});
</script>

<style scoped>
.api-service-status {
  background: var(--el-bg-color);
  border-radius: 12px;
  padding: 16px;
  border: 1px solid var(--el-border-color-lighter);
}

.status-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.status-title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  display: flex;
  align-items: center;
  gap: 8px;
}

.loading-container {
  padding: 16px 0;
}

/* 服务卡片网格 */
.service-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 12px;
}

.service-card {
  position: relative;
  padding: 14px;
  background: var(--el-fill-color-light);
  border-radius: 10px;
  border: 1px solid var(--el-border-color-lighter);
  transition: all 0.3s ease;
}

.service-card:hover {
  border-color: var(--el-color-primary-light-5);
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
}

.service-card.is-configured {
  border-left: 3px solid var(--el-color-success);
}

.service-card:not(.is-configured) {
  border-left: 3px solid var(--el-color-info-light-5);
  opacity: 0.85;
}

.service-card.is-disabled {
  opacity: 0.6;
}

/* 状态指示器 */
.status-indicator {
  position: absolute;
  top: 14px;
  right: 14px;
}

.indicator-dot {
  display: block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  animation: pulse 2s infinite;
}

.status-configured .indicator-dot {
  background: var(--el-color-success);
  box-shadow: 0 0 0 2px rgba(103, 194, 58, 0.2);
}

.status-unconfigured .indicator-dot {
  background: var(--el-color-info-light-3);
  box-shadow: 0 0 0 2px rgba(144, 147, 153, 0.2);
  animation: none;
}

.status-disabled .indicator-dot {
  background: var(--el-color-warning);
  box-shadow: 0 0 0 2px rgba(230, 162, 60, 0.2);
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.6;
  }
}

/* 服务信息 */
.service-info {
  padding-right: 20px;
}

.service-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.service-icon {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.service-meta {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.service-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.service-status-text {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.service-card.is-configured .service-status-text {
  color: var(--el-color-success);
}

.service-description {
  margin: 0 0 10px 0;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* 统计信息 */
.service-stats {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

.stat-item.cost {
  color: var(--el-color-warning);
}

.stat-item.free {
  color: var(--el-color-success);
}

/* 操作按钮 */
.service-actions {
  display: flex;
  gap: 8px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--el-border-color-lighter);
}

/* 测试结果 */
.test-result {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 10px;
  padding: 8px 10px;
  border-radius: 6px;
  font-size: 12px;
}

.test-result.success {
  background: var(--el-color-success-light-9);
  color: var(--el-color-success);
}

.test-result.error {
  background: var(--el-color-danger-light-9);
  color: var(--el-color-danger);
}

.response-time {
  margin-left: auto;
  font-weight: 500;
}

/* 过渡动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* 深色主题适配 */
.dark .api-service-status {
  background: var(--el-bg-color-overlay);
  border-color: var(--el-border-color-darker);
}

.dark .service-card {
  background: var(--el-fill-color-darker);
  border-color: var(--el-border-color-darker);
}

.dark .service-card:hover {
  border-color: var(--el-color-primary-light-3);
}

/* 响应式适配 */
@media (max-width: 768px) {
  .service-cards {
    grid-template-columns: 1fr;
  }

  .service-actions {
    justify-content: flex-end;
  }
}
</style>
