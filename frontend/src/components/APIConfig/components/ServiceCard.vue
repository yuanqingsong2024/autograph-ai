<template>
  <div
    class="api-service-card"
    :class="{
      configured: service.configured,
      expanded: expanded,
    }"
  >
    <!-- 服务卡片头部 - 紧凑模式 -->
    <div class="service-header" @click="toggleExpand">
      <div class="service-info">
        <div class="service-icon" :style="{ backgroundColor: service.color }">
          {{ service.icon }}
        </div>
        <div class="service-details">
          <h4 class="service-title">{{ service.name }}</h4>
          <p class="service-description">{{ service.description }}</p>
        </div>
      </div>
      <div class="service-header-right">
        <div class="service-status">
          <el-tag :type="service.configured ? 'success' : 'info'" size="small">
            {{ service.configured ? "已配置" : "未配置" }}
          </el-tag>
        </div>
        <el-icon class="expand-icon" :class="{ expanded: expanded }">
          <ArrowDown />
        </el-icon>
      </div>
    </div>

    <!-- 快速操作按钮 - 折叠状态下显示 -->
    <div v-show="!expanded" class="quick-actions">
      <el-button
        type="primary"
        size="small"
        :loading="testing"
        :disabled="!service.configured"
        @click.stop="handleQuickTest"
      >
        <el-icon v-if="!testing"><Connection /></el-icon>
        测试
      </el-button>
      <el-button type="default" size="small" @click.stop="handleQuickEdit">
        <el-icon><Edit /></el-icon>
        编辑
      </el-button>
    </div>

    <!-- 服务配置表单 - 展开状态下显示 -->
    <transition name="expand">
      <div v-show="expanded" class="service-config">
        <ConfigForm
          :service="service"
          :config="config"
          :saving="saving"
          @save="handleSave"
        />
        <TestPanel
          :service-id="service.id"
          :configured="service.configured"
          :testing="testing"
          @test="handleTest"
        />
      </div>
    </transition>
  </div>
</template>

<script setup>
/**
 * ServiceCard - API服务配置卡片组件
 *
 * @component
 * @example
 * <ServiceCard
 *   :service="serviceData"
 *   :config="configData"
 *   :expanded="isExpanded"
 *   :testing="isTesting"
 *   :saving="isSaving"
 *   @toggle-expand="handleToggle"
 *   @save="handleSave"
 *   @test="handleTest"
 * />
 */

import { ArrowDown, Connection, Edit } from "@element-plus/icons-vue";
import ConfigForm from './ConfigForm.vue'
import TestPanel from './TestPanel.vue'

/**
 * @typedef {Object} Service
 * @property {string} id - 服务ID
 * @property {string} name - 服务名称
 * @property {string} description - 服务描述
 * @property {string} icon - 服务图标（emoji）
 * @property {string} color - 服务主题色
 * @property {Array<string>} required_fields - 必填字段列表
 * @property {Array<string>} optional_fields - 可选字段列表
 * @property {Object} field_hints - 字段提示信息
 * @property {boolean} configured - 是否已配置
 */

/**
 * Props定义
 */
const props = defineProps({
  /** 服务配置对象 */
  service: {
    type: Object,
    required: true,
  },
  /** 配置数据 */
  config: {
    type: Object,
    required: true,
  },
  /** 是否展开 */
  expanded: {
    type: Boolean,
    default: false,
  },
  /** 是否正在测试 */
  testing: {
    type: Boolean,
    default: false,
  },
  /** 是否正在保存 */
  saving: {
    type: Boolean,
    default: false,
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 切换展开状态 */
  "toggle-expand": (serviceId) => true,
  /** 保存配置 */
  "save": (serviceId) => true,
  /** 测试连接 */
  "test": (serviceId) => true,
});

/**
 * 切换展开状态
 */
const toggleExpand = () => {
  emit("toggle-expand", props.service.id);
};

/**
 * 快速测试
 */
const handleQuickTest = () => {
  emit("test", props.service.id);
};

/**
 * 快速编辑
 */
const handleQuickEdit = () => {
  emit("toggle-expand", props.service.id);
};

/**
 * 保存配置
 */
const handleSave = () => {
  emit("save", props.service.id);
};

/**
 * 测试连接
 */
const handleTest = () => {
  emit("test", props.service.id);
};
</script>

<style scoped lang="scss">
@use "sass:color";
@use "@/styles/api-config-variables.scss" as *;

.api-service-card {
  background: $bg-white;
  border-radius: $card-border-radius;
  border: $card-border-width solid $border-light;
  padding: 0;
  transition: $transition-all;
  overflow: visible;
  position: relative;
  width: 100%;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  word-wrap: break-word;
  word-break: break-word;
  z-index: 1;

  // 展开时提升层级
  &.expanded {
    z-index: 10;
  }

  // 小屏幕优化
  @media (max-width: #{$breakpoint-md - 1px}) {
    min-height: 100px;

    .service-header {
      padding: 12px;
    }

    .quick-actions,
    .service-config {
      padding: 0 12px 12px 12px;
    }

    .service-info {
      .service-icon {
        width: 40px;
        height: 40px;
        font-size: 20px;
      }

      .service-details {
        .service-title {
          font-size: 15px;
        }

        .service-description {
          font-size: 12px;
        }
      }
    }
  }

  &.configured {
    border-color: $success-color;
    background: color.scale($success-color, $lightness: 88.95%);

    // 左侧状态指示器
    &::before {
      content: "";
      position: absolute;
      top: 0;
      left: 0;
      width: 4px;
      height: 100%;
      background: $success-color;
      border-radius: $border-radius-base 0 0 $border-radius-base;
    }
  }

  &:hover {
    box-shadow: $box-shadow-hover;
    transform: translateY(-2px);
    z-index: 5;
  }

  // 折叠状态：固定高度
  &:not(.expanded) {
    .service-header {
      padding-bottom: $element-gap;
    }
  }

  // 服务卡片头部 (紧凑模式)
  .service-header {
    @include flex-align-center;
    justify-content: space-between;
    padding: 10px;
    min-height: 50px;
    cursor: pointer;
    user-select: none;
    transition: $transition-background;

    &:hover {
      background: $bg-light;
    }

    .service-info {
      @include flex-align-center;
      gap: $element-gap;
      flex: 1;
      min-width: 0;
      overflow: hidden;

      .service-icon {
        width: 36px;
        height: 36px;
        border-radius: 6px;
        @include flex-center;
        font-size: 18px;
        color: white;
        flex-shrink: 0;
        box-shadow: $box-shadow-light;
        transition: $transition-transform;

        &:hover {
          transform: scale(1.05);
        }
      }

      .service-details {
        flex: 1;
        min-width: 0;
        overflow: hidden;

        .service-title {
          margin: 0 0 2px 0;
          font-size: $service-title-font-size;
          font-weight: $service-title-font-weight;
          color: $text-primary;
          @include text-ellipsis;
          max-width: 100%;
        }

        .service-description {
          margin: 0;
          font-size: $service-description-font-size;
          color: $service-description-color;
          line-height: $line-height-tight;
          @include text-ellipsis;
          max-width: 100%;
        }
      }
    }

    .service-header-right {
      @include flex-align-center;
      gap: 6px;
      flex-shrink: 0;

      .expand-icon {
        font-size: 18px;
        color: $text-secondary;
        transition: $transition-transform;

        &.expanded {
          transform: rotate(180deg);
        }
      }
    }
  }

  // 快速操作按钮 (紧凑模式)
  .quick-actions {
    display: flex;
    gap: 6px;
    padding: 0 10px 10px 10px;
    flex-wrap: nowrap;
    justify-content: flex-start;

    :deep(.el-button) {
      @include button-style;
      flex: 0 1 auto;
      min-width: 55px;
      max-width: 75px;
      height: 26px;
      padding: 3px 8px;
      font-size: 11px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      box-sizing: border-box;

      .el-icon {
        margin-right: 4px;
        font-size: 12px;
        flex-shrink: 0;
      }

      span {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
    }
  }

  // 服务配置表单 (紧凑模式)
  .service-config {
    padding: 0 10px 10px 10px;
    border-top: 1px solid $border-light;
    overflow: visible;
    width: 100%;
    box-sizing: border-box;
  }
}

// 展开/折叠动画
.expand-enter-active {
  transition: opacity 0.2s ease;
  overflow: visible;
}

.expand-leave-active {
  transition: opacity 0.15s ease;
  overflow: visible;
}

.expand-enter-from,
.expand-leave-to {
  opacity: 0;
}

.expand-enter-to,
.expand-leave-from {
  opacity: 1;
}
</style>
