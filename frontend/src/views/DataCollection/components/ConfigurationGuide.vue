<template>
  <el-dialog
    v-model="dialogVisible"
    title="配置采集服务"
    width="520px"
    :close-on-click-modal="true"
    class="configuration-guide-dialog"
    @close="handleClose"
  >
    <div class="guide-content">
      <!-- 图标和标题 -->
      <div class="guide-header">
        <div class="guide-icon">
          <el-icon :size="48" color="#e6a23c"><WarningFilled /></el-icon>
        </div>
        <h3 class="guide-title">未配置任何采集服务</h3>
        <p class="guide-subtitle">请先配置至少一个采集服务才能开始数据采集</p>
      </div>

      <!-- 服务状态列表 -->
      <div class="service-list">
        <div
          v-for="service in displayServices"
          :key="service.name"
          class="service-item"
          :class="{ 'service-configured': service.configured }"
        >
          <div
            class="service-icon"
            :style="{
              backgroundColor: service.configured
                ? service.color + '20'
                : 'var(--el-fill-color-light)',
              color: service.configured
                ? service.color
                : 'var(--el-text-color-secondary)',
            }"
          >
            <el-icon :size="20">
              <component :is="service.icon" />
            </el-icon>
          </div>
          <div class="service-info">
            <span class="service-name">{{ service.displayName }}</span>
            <span class="service-desc">{{ service.description }}</span>
          </div>
          <el-tag
            :type="service.configured ? 'success' : 'info'"
            size="small"
            effect="light"
          >
            <el-icon v-if="service.configured" class="status-icon"
              ><CircleCheckFilled
            /></el-icon>
            <el-icon v-else class="status-icon"><CircleCloseFilled /></el-icon>
            {{ service.configured ? "已配置" : "未配置" }}
          </el-tag>
        </div>
      </div>

      <!-- 配置统计 -->
      <div v-if="configuredCount > 0" class="config-summary">
        <el-icon><SuccessFilled /></el-icon>
        <span
          >已配置 {{ configuredCount }} 个服务，还需配置
          {{ unconfiguredCount }} 个服务</span
        >
      </div>

      <!-- 引导提示 -->
      <div class="guide-tips">
        <el-icon><InfoFilled /></el-icon>
        <span>前往设置页面配置API密钥后即可使用对应的采集服务</span>
      </div>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">稍后配置</el-button>
        <el-button type="primary" @click="goToSettings">
          <el-icon><Setting /></el-icon>
          前往配置
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
/**
 * ConfigurationGuide - 配置引导提示组件
 *
 * 当所有采集服务均未配置时显示此引导提示，
 * 引导用户前往设置页面配置API密钥。
 *
 * 需求: 1.4 - WHEN 用户未配置任何API密钥 THEN Data_Collection_System SHALL 显示配置引导提示并阻止采集操作
 *
 * 功能:
 * - 显示各服务配置状态（已配置/未配置）
 * - 提供跳转到设置页面的快捷入口
 * - 支持从父组件传入服务状态数据
 */

import { computed, watch } from "vue";
import { useRouter } from "vue-router";
import {
  WarningFilled,
  InfoFilled,
  Setting,
  Connection,
  Monitor,
  MagicStick,
  CircleCheckFilled,
  CircleCloseFilled,
  SuccessFilled,
} from "@element-plus/icons-vue";

/**
 * Props定义
 */
const props = defineProps({
  /** 对话框可见性 */
  visible: {
    type: Boolean,
    default: false,
  },
  /** 服务状态列表（从父组件传入） */
  serviceStatus: {
    type: Array,
    default: () => [],
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  "update:visible": (visible) => typeof visible === "boolean",
  close: () => true,
  "go-to-settings": () => true,
});

const router = useRouter();

// 对话框可见性
const dialogVisible = computed({
  get: () => props.visible,
  set: (val) => emit("update:visible", val),
});

// 默认服务列表配置
const defaultServices = [
  {
    name: "juhe",
    displayName: "聚合数据 API",
    description: "快速稳定的热搜数据采集",
    icon: Connection,
    color: "#1890ff",
    configured: false,
  },
  {
    name: "crawler",
    displayName: "爬虫采集",
    description: "免费的网页爬虫采集",
    icon: Monitor,
    color: "#fa8c16",
    configured: false,
  },
  {
    name: "jina_reader",
    displayName: "Jina Reader",
    description: "AI智能内容提取",
    icon: MagicStick,
    color: "#52c41a",
    configured: false,
  },
];

// 图标映射
const iconMap = {
  Connection: Connection,
  Monitor: Monitor,
  MagicStick: MagicStick,
};

/**
 * 合并服务状态和默认配置
 * 优先使用从父组件传入的服务状态
 */
const displayServices = computed(() => {
  if (props.serviceStatus && props.serviceStatus.length > 0) {
    // 使用传入的服务状态，合并图标配置
    return props.serviceStatus.map((service) => {
      const defaultService = defaultServices.find(
        (s) => s.name === service.name,
      );
      return {
        ...service,
        icon: defaultService?.icon || Connection,
        color: service.color || defaultService?.color || "#1890ff",
      };
    });
  }
  return defaultServices;
});

/**
 * 已配置服务数量
 */
const configuredCount = computed(() => {
  return displayServices.value.filter((s) => s.configured).length;
});

/**
 * 未配置服务数量
 */
const unconfiguredCount = computed(() => {
  return displayServices.value.filter((s) => !s.configured).length;
});

/**
 * 前往设置页面
 */
const goToSettings = () => {
  dialogVisible.value = false;
  emit("go-to-settings");
  router.push("/settings?tab=api-config");
};

/**
 * 处理关闭
 */
const handleClose = () => {
  emit("close");
  dialogVisible.value = false;
};

// 暴露方法给父组件
defineExpose({
  goToSettings,
});
</script>

<style scoped>
.configuration-guide-dialog :deep(.el-dialog__header) {
  padding: 16px 20px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.configuration-guide-dialog :deep(.el-dialog__title) {
  font-size: 16px;
  font-weight: 600;
}

.configuration-guide-dialog :deep(.el-dialog__body) {
  padding: 24px;
}

.guide-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* 引导头部 */
.guide-header {
  text-align: center;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.guide-icon {
  margin-bottom: 12px;
}

.guide-title {
  margin: 0 0 8px 0;
  font-size: 18px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.guide-subtitle {
  margin: 0;
  font-size: 14px;
  color: var(--el-text-color-secondary);
}

/* 服务列表 */
.service-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.service-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 14px;
  background: var(--el-fill-color-light);
  border-radius: 10px;
  border: 1px solid var(--el-border-color-lighter);
  transition: all 0.3s ease;
}

.service-item:hover {
  background: var(--el-fill-color);
  border-color: var(--el-border-color);
}

.service-item.service-configured {
  background: var(--el-color-success-light-9);
  border-color: var(--el-color-success-light-5);
}

.service-item.service-configured:hover {
  background: var(--el-color-success-light-8);
}

.service-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: all 0.3s ease;
}

.service-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.service-name {
  font-size: 14px;
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.service-desc {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

/* 状态标签 */
.service-item .el-tag {
  display: flex;
  align-items: center;
  gap: 4px;
}

.status-icon {
  font-size: 12px;
}

/* 配置统计 */
.config-summary {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  background: var(--el-color-success-light-9);
  border-radius: 8px;
  font-size: 13px;
  color: var(--el-color-success);
}

.config-summary .el-icon {
  font-size: 16px;
  flex-shrink: 0;
}

/* 引导提示 */
.guide-tips {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px;
  background: var(--el-color-primary-light-9);
  border-radius: 8px;
  font-size: 13px;
  color: var(--el-color-primary);
}

.guide-tips .el-icon {
  font-size: 16px;
  flex-shrink: 0;
}

/* 对话框底部 */
.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

/* 深色主题适配 */
.dark .service-item {
  background: var(--el-bg-color-overlay);
  border-color: var(--el-border-color-darker);
}

.dark .service-item:hover {
  background: var(--el-fill-color-darker);
}

.dark .service-item.service-configured {
  background: rgba(103, 194, 58, 0.1);
  border-color: rgba(103, 194, 58, 0.3);
}

.dark .service-item.service-configured:hover {
  background: rgba(103, 194, 58, 0.15);
}

.dark .guide-tips {
  background: rgba(64, 158, 255, 0.1);
}

.dark .config-summary {
  background: rgba(103, 194, 58, 0.1);
}

.dark .guide-header {
  border-bottom-color: var(--el-border-color-darker);
}
</style>
