<template>
  <el-form label-position="top" size="default" @submit.prevent>
    <!-- 假的输入框用于欺骗密码管理器 -->
    <input type="password" style="display: none" autocomplete="new-password" />
    <input type="text" style="display: none" autocomplete="off" />

    <div class="form-fields">
      <!-- 必填字段 -->
      <el-form-item
        v-for="field in service.required_fields"
        :key="`${service.id}-${field}`"
        :label="getFieldLabel(field)"
        class="form-field-item"
      >
        <el-input
          :model-value="config[field]"
          :type="isPasswordField(field) ? 'password' : 'text'"
          :placeholder="getFieldPlaceholder(field)"
          :show-password="isPasswordField(field)"
          clearable
          autocomplete="new-password"
          data-form-type="other"
          data-lpignore="true"
          @update:model-value="updateField(field, $event)"
        />
        <div
          v-if="field === 'api_key' && service.configured && !config[field]"
          class="field-hint"
          style="color: #67c23a"
        >
          ✓ API密钥已安全保存，留空表示保持原密钥不变
        </div>
        <div
          v-else-if="service.field_hints && service.field_hints[field]"
          class="field-hint"
        >
          {{ service.field_hints[field] }}
        </div>
      </el-form-item>

      <!-- 可选字段 -->
      <el-form-item
        v-for="field in service.optional_fields"
        :key="`${service.id}-${field}-optional`"
        :label="getFieldLabel(field)"
        class="form-field-item optional-field"
      >
        <el-input
          :model-value="config[field]"
          :type="isPasswordField(field) ? 'password' : 'text'"
          :placeholder="getFieldPlaceholder(field)"
          :show-password="isPasswordField(field)"
          clearable
          autocomplete="new-password"
          data-form-type="other"
          data-lpignore="true"
          @update:model-value="updateField(field, $event)"
        />
        <div
          v-if="service.field_hints && service.field_hints[field]"
          class="field-hint"
        >
          {{ service.field_hints[field] }}
        </div>
      </el-form-item>
    </div>

    <!-- 操作按钮 -->
    <div class="service-actions">
      <el-button
        type="success"
        :loading="saving"
        :disabled="!canSave"
        @click="handleSave"
      >
        <el-icon v-if="!saving"><Check /></el-icon>
        保存配置
      </el-button>
    </div>
  </el-form>
</template>

<script setup>
/**
 * ConfigForm - API配置表单组件
 *
 * @component
 * @example
 * <ConfigForm
 *   :service="serviceData"
 *   :config="configData"
 *   :testing="isTesting"
 *   :saving="isSaving"
 *   @update:config="handleConfigUpdate"
 *   @test="handleTest"
 *   @save="handleSave"
 * />
 */

import { computed } from "vue";
import { Check } from "@element-plus/icons-vue";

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
  /** 保存配置 */
  save: () => true,
});

/**
 * 判断是否为密码字段
 */
const isPasswordField = (field) => {
  return (
    field.toLowerCase().includes("key") ||
    field.toLowerCase().includes("secret") ||
    field.toLowerCase().includes("password")
  );
};

/**
 * 获取字段标签
 */
const getFieldLabel = (field) => {
  const labels = {
    api_key: "API密钥",
    api_secret: "API密钥",
    agent_id: "智能体ID",
    base_url: "API基础URL",
  };
  return labels[field] || field;
};

/**
 * 获取字段占位符
 */
const getFieldPlaceholder = (field) => {
  // 如果是API密钥字段且服务已配置，显示特殊占位符
  if (
    (field === "api_key" || field === "api_secret") &&
    props.service.configured
  ) {
    return "密钥已安全保存，如需修改请输入新密钥";
  }

  const placeholders = {
    api_key: `请输入${props.service.name}的API密钥`,
    api_secret: `请输入${props.service.name}的API密钥`,
    agent_id: "请输入智能体ID（可选）",
    base_url: "请输入API基础URL（可选）",
  };
  return placeholders[field] || `请输入${field}`;
};

/**
 * 更新字段值
 * Note: Since config is reactive from parent, we directly modify it
 */
const updateField = (field, value) => {
  props.config[field] = value;
};

/**
 * 判断是否可以保存
 */
const canSave = computed(() => {
  // Jina Reader 特殊处理：允许空配置
  if (props.service.id === "jina") {
    return !props.saving;
  }

  // 其他服务：检查必填字段
  if (props.service.configured && !props.config.api_key) {
    // 已配置且密钥为空，检查是否有其他字段需要更新
    const hasOtherFields = props.config.agent_id || props.config.base_url;
    return hasOtherFields && !props.saving;
  }

  // 新配置：必须填写必填项
  for (const field of props.service.required_fields) {
    if (!props.config[field]) {
      return false;
    }
  }

  return !props.saving;
});

/**
 * 处理保存
 */
const handleSave = () => {
  emit("save");
};
</script>

<style scoped lang="scss">
@use "sass:color";
@use "@/styles/api-config-variables.scss" as *;

// 表单样式优化 - 紧凑模式
:deep(.el-form) {
  width: 100%;

  .el-form-item {
    margin-bottom: $element-gap;
    width: 100%;
    box-sizing: border-box;

    .el-form-item__label {
      font-size: $font-size-small;
      font-weight: $font-weight-medium;
      color: $text-regular;
      padding-bottom: 4px;
      line-height: $line-height-tight;
      word-break: break-word;
    }

    .el-form-item__content {
      width: 100%;
    }

    .el-input {
      font-size: $font-size-base;
      width: 100%;

      .el-input__inner {
        height: $input-height-default;
        line-height: $input-height-default;
        width: 100%;
        box-sizing: border-box;
      }
    }

    .el-input__wrapper {
      box-shadow: 0 0 0 1px $border-base inset;
      transition: $transition-fast;
      padding: $input-padding;
      width: 100%;
      box-sizing: border-box;

      &:hover {
        box-shadow: 0 0 0 1px color.scale($border-base, $lightness: -11.33%)
          inset;
      }
    }

    .el-input.is-focus .el-input__wrapper {
      box-shadow: 0 0 0 1px $primary-color inset;
    }
  }
}

.form-fields {
  margin-top: $card-padding;

  .form-field-item {
    margin-bottom: $form-item-margin;

    &.optional-field {
      :deep(.el-form-item__label) {
        &::after {
          content: "（可选）";
          color: $text-secondary;
          font-size: $font-size-mini;
          margin-left: 4px;
        }
      }
    }

    .field-hint {
      margin-top: 6px;
      font-size: $font-size-extra-small;
      color: $text-secondary;
      line-height: $line-height-base;
      padding-left: 2px;
    }
  }
}

.service-actions {
  display: flex;
  gap: 6px;
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid $border-light;
  flex-wrap: nowrap;
  justify-content: flex-start;

  :deep(.el-button) {
    flex: 0 1 auto;
    min-width: 75px;
    max-width: 100px;
    height: 30px;
    padding: 5px 10px;
    font-size: 12px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    box-sizing: border-box;

    .el-icon {
      margin-right: 3px;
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
</style>
