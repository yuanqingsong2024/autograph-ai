<template>
  <div class="platform-config-component">
    <!-- 统一配置头部 -->
    <div class="settings-config-header">
      <div class="config-header-left">
        <div class="config-header-icon">🌐</div>
        <div class="config-header-info">
          <h3 class="config-header-title">平台配置</h3>
          <p class="config-header-subtitle">配置各大内容发布平台的API连接</p>
        </div>
      </div>
      <div class="config-header-actions">
        <el-button type="success" :loading="saving" @click="handleSave">
          <el-icon>
            <Check />
          </el-icon>
          保存配置
        </el-button>
      </div>
    </div>

    <!-- 紧凑的平台摘要 -->
    <div class="platform-summary-inline">
      <div class="summary-item">
        <span class="summary-number">{{ summary.total }}</span>
        <span class="summary-label">总平台</span>
      </div>
      <div class="summary-item">
        <span class="summary-number">{{ summary.configured }}</span>
        <span class="summary-label">已配置</span>
      </div>
      <div class="summary-item success">
        <span class="summary-number">{{ summary.enabled }}</span>
        <span class="summary-label">已启用</span>
      </div>
      <div class="summary-item">
        <span class="summary-number"
          >{{ Math.round((summary.enabled / summary.total) * 100) }}%</span
        >
        <span class="summary-label">启用率</span>
      </div>
    </div>

    <!-- 平台配置列表 -->
    <div class="platforms-grid">
      <div
        v-for="(config, platformKey) in platformConfigs"
        :key="platformKey"
        class="platform-card"
        :class="{
          enabled: config.enabled && config.configured,
          configured: config.configured && !config.enabled,
          error: config.status === '配置错误',
          expanded: expandedPlatforms[platformKey],
        }"
      >
        <div class="platform-header" @click="togglePlatformExpand(platformKey)">
          <div class="platform-info">
            <div
              class="platform-icon"
              :style="{
                backgroundColor: config.platform_info?.color || '#666',
              }"
            >
              {{
                config.platform_info?.name?.charAt(0) ||
                platformKey.charAt(0).toUpperCase()
              }}
            </div>
            <div class="platform-details">
              <h4 class="platform-title">
                {{ config.platform_info?.name || platformKey }}
              </h4>
              <p
                v-show="expandedPlatforms[platformKey]"
                class="platform-description"
              >
                {{ config.platform_info?.description || "配置平台连接" }}
              </p>
            </div>
          </div>
          <div class="platform-header-right">
            <div class="platform-status">
              <el-tag :type="getStatusTagType(config.status)">
                {{ config.status }}
              </el-tag>
            </div>
            <el-icon
              class="expand-icon"
              :class="{ expanded: expandedPlatforms[platformKey] }"
            >
              <ArrowDown />
            </el-icon>
          </div>
        </div>

        <div v-show="expandedPlatforms[platformKey]" class="platform-config">
          <el-form label-position="top" size="small" @submit.prevent>
            <input
              type="password"
              style="display: none"
              autocomplete="new-password"
            />
            <input type="text" style="display: none" autocomplete="off" />

            <div class="form-fields-grid">
              <el-form-item
                v-for="field in config.platform_info?.required_fields || []"
                :key="`${field}-${formTimestamp}`"
                :label="getFieldLabel(config.platform_info, field)"
                class="form-field-item"
              >
                <el-input
                  :id="`input-${platformKey}-${field}-${formTimestamp}`"
                  v-model="config.config[field]"
                  :type="isPasswordField(field) ? 'password' : 'text'"
                  :placeholder="
                    getFieldPlaceholder(config.platform_info, field)
                  "
                  :show-password="isPasswordField(field)"
                  :name="`${platformKey}-${field}-${formTimestamp}`"
                  autocomplete="new-password"
                  autocorrect="off"
                  autocapitalize="off"
                  spellcheck="false"
                  data-form-type="other"
                  data-lpignore="true"
                  @input="updatePlatformStatus(platformKey)"
                />
              </el-form-item>
            </div>

            <div class="platform-actions">
              <el-button
                class="test-connection-btn"
                size="small"
                :loading="testingPlatforms[platformKey]"
                :disabled="!config.configured"
                @click="testConnection(platformKey)"
              >
                测试连接
              </el-button>
            </div>

            <div class="platform-switch-container">
              <span class="switch-label">启用平台</span>
              <el-switch
                v-model="config.enabled"
                :disabled="!config.configured"
                @change="(enabled) => handleEnabledChange(platformKey, enabled)"
              />
            </div>
          </el-form>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
/**
 * PlatformConfig - 平台配置组件
 * 
 * 优化内容：
 * - 为所有按钮添加涟漪点击效果
 *
 * @component
 * @description 管理各大内容发布平台的API连接配置
 *
 * @emits update:config - 配置更新时触发
 * @emits test:connection - 测试连接时触发
 *
 * @example
 * <PlatformConfig />
 */

import { createLogger } from "@/utils/logger";
const log = createLogger("PlatformConfig");
import { ref, reactive, computed, onMounted, nextTick } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { Check, Platform, ArrowDown } from "@element-plus/icons-vue";
import { service } from "@/api";
import { useRipple } from "@/composables/useRipple";

// 响应式数据
const saving = ref(false);
const testingPlatforms = reactive({});
const expandedPlatforms = reactive({});
const formTimestamp = ref(Date.now());

// 平台配置数据
const platformConfigs = reactive({
  wechat: {
    enabled: false,
    configured: false,
    status: "未配置",
    config: {
      appId: "",
      appSecret: "",
      token: "",
      encodingAESKey: "",
    },
    platform_info: {
      name: "微信公众号",
      description: "发布内容到微信公众号平台",
      color: "#07C160",
      required_fields: ["appId", "appSecret"],
      optional_fields: ["token", "encodingAESKey"],
      field_descriptions: {
        appId: "微信公众号AppID",
        appSecret: "微信公众号AppSecret",
        token: "微信公众号Token",
        encodingAESKey: "消息加解密密钥",
      },
    },
  },
  weibo: {
    enabled: false,
    configured: false,
    status: "未配置",
    config: {
      appKey: "",
      appSecret: "",
      accessToken: "",
      redirectUri: "",
    },
    platform_info: {
      name: "新浪微博",
      description: "发布内容到新浪微博平台",
      color: "#E6162D",
      required_fields: ["appKey", "appSecret"],
      optional_fields: ["accessToken", "redirectUri"],
      field_descriptions: {
        appKey: "微博App Key",
        appSecret: "微博App Secret",
        accessToken: "访问令牌",
        redirectUri: "回调地址",
      },
    },
  },
  zhihu: {
    enabled: false,
    configured: false,
    status: "未配置",
    config: {
      clientId: "",
      clientSecret: "",
      username: "",
      password: "",
    },
    platform_info: {
      name: "知乎",
      description: "发布内容到知乎平台",
      color: "#0084FF",
      required_fields: ["clientId", "clientSecret"],
      optional_fields: ["username", "password"],
      field_descriptions: {
        clientId: "知乎Client ID",
        clientSecret: "知乎Client Secret",
        username: "知乎用户名",
        password: "知乎密码",
      },
    },
  },
  toutiao: {
    enabled: false,
    configured: false,
    status: "未配置",
    config: {
      appId: "",
      appSecret: "",
      accessToken: "",
    },
    platform_info: {
      name: "今日头条",
      description: "发布内容到今日头条平台",
      color: "#FF6B35",
      required_fields: ["appId", "appSecret"],
      optional_fields: ["accessToken"],
      field_descriptions: {
        appId: "今日头条App ID",
        appSecret: "今日头条App Secret",
        accessToken: "访问令牌",
      },
    },
  },
  xiaohongshu: {
    enabled: false,
    configured: false,
    status: "未配置",
    config: {
      apiKey: "",
      apiSecret: "",
      userId: "",
      deviceId: "",
    },
    platform_info: {
      name: "小红书",
      description: "发布内容到小红书平台",
      color: "#FF2442",
      required_fields: ["apiKey", "apiSecret"],
      optional_fields: ["userId", "deviceId"],
      field_descriptions: {
        apiKey: "小红书API Key",
        apiSecret: "小红书API Secret",
        userId: "用户ID",
        deviceId: "设备ID",
      },
    },
  },
  douyin: {
    enabled: false,
    configured: false,
    status: "未配置",
    config: {
      clientKey: "",
      clientSecret: "",
      accessToken: "",
      openId: "",
    },
    platform_info: {
      name: "抖音",
      description: "发布内容到抖音平台",
      color: "#000000",
      required_fields: ["clientKey", "clientSecret"],
      optional_fields: ["accessToken", "openId"],
      field_descriptions: {
        clientKey: "抖音Client Key",
        clientSecret: "抖音Client Secret",
        accessToken: "访问令牌",
        openId: "用户OpenID",
      },
    },
  },
  bilibili: {
    enabled: false,
    configured: false,
    status: "未配置",
    config: {
      appKey: "",
      appSecret: "",
      accessToken: "",
      refreshToken: "",
    },
    platform_info: {
      name: "哔哩哔哩",
      description: "发布内容到哔哩哔哩平台",
      color: "#00A1D6",
      required_fields: ["appKey", "appSecret"],
      optional_fields: ["accessToken", "refreshToken"],
      field_descriptions: {
        appKey: "哔哩哔哩App Key",
        appSecret: "哔哩哔哩App Secret",
        accessToken: "访问令牌",
        refreshToken: "刷新令牌",
      },
    },
  },
  kuaishou: {
    enabled: false,
    configured: false,
    status: "未配置",
    config: {
      appId: "",
      appSecret: "",
      accessToken: "",
    },
    platform_info: {
      name: "快手",
      description: "发布内容到快手平台",
      color: "#FF6600",
      required_fields: ["appId", "appSecret"],
      optional_fields: ["accessToken"],
      field_descriptions: {
        appId: "快手App ID",
        appSecret: "快手App Secret",
        accessToken: "访问令牌",
      },
    },
  },
});

// 计算属性 - 平台摘要
const summary = computed(() => {
  const platforms = Object.values(platformConfigs);
  const total = platforms.length;
  const enabled = platforms.filter((p) => p.enabled && p.configured).length;
  const configured = platforms.filter((p) => p.configured).length;

  return {
    total,
    enabled,
    configured,
    unconfigured: total - configured,
  };
});

// 方法
const getStatusTagType = (status) => {
  const typeMap = {
    已启用: "success",
    已禁用: "warning",
    未配置: "info",
    配置错误: "danger",
  };
  return typeMap[status] || "info";
};

const getFieldLabel = (platformInfo, field) => {
  return platformInfo.field_descriptions?.[field] || field;
};

const getFieldPlaceholder = (platformInfo, field) => {
  const label = getFieldLabel(platformInfo, field);
  return `请输入${label}`;
};

const isPasswordField = (field) => {
  const passwordFields = [
    "appSecret",
    "clientSecret",
    "apiSecret",
    "password",
    "token",
    "accessToken",
    "encodingAESKey",
  ];
  return passwordFields.some((pf) =>
    field.toLowerCase().includes(pf.toLowerCase()),
  );
};

const togglePlatformExpand = (platformKey) => {
  expandedPlatforms[platformKey] = !expandedPlatforms[platformKey];
};

const updatePlatformStatus = (platformKey) => {
  const config = platformConfigs[platformKey];
  const requiredFields = config.platform_info?.required_fields || [];

  const isConfigured = requiredFields.every(
    (field) => config.config[field] && config.config[field].trim() !== "",
  );

  config.configured = isConfigured;

  if (!isConfigured) {
    config.status = "未配置";
  } else if (config.enabled) {
    config.status = "已启用";
  } else {
    config.status = "已禁用";
  }
};

const handleSave = async () => {
  saving.value = true;
  try {
    const configsToSave = {};
    let hasChanges = false;

    Object.keys(platformConfigs).forEach((platformKey) => {
      const platformConfig = platformConfigs[platformKey];
      const configData = JSON.parse(
        JSON.stringify(platformConfig.config || {}),
      );

      const hasAnyInput = Object.keys(configData).some(
        (key) => configData[key] && configData[key].toString().trim() !== "",
      );

      if (!hasAnyInput) {
        return;
      }

      const requiredFields =
        platformConfig.platform_info?.required_fields || [];
      const missingFields = requiredFields.filter(
        (field) =>
          !configData[field] || configData[field].toString().trim() === "",
      );

      const isConfigured = missingFields.length === 0;
      const isEnabled = isConfigured && platformConfig.enabled;

      if (!isConfigured) {
        platformConfig.configured = false;
        platformConfig.enabled = false;
        platformConfig.status = "配置错误";

        const fieldLabels = missingFields
          .map(
            (field) =>
              platformConfig.platform_info?.field_descriptions?.[field] ||
              field,
          )
          .join(", ");

        ElMessage.warning(
          `${platformConfig.platform_info?.name || platformKey}: 缺少必需字段 ${fieldLabels}`,
        );
        return;
      }

      hasChanges = true;

      platformConfig.configured = isConfigured;
      platformConfig.enabled = isEnabled;
      platformConfig.status = isEnabled
        ? "已启用"
        : isConfigured
          ? "已配置"
          : "未配置";

      configsToSave[platformKey] = {
        enabled: isEnabled,
        configured: isConfigured,
        status: platformConfig.status,
        config: configData,
        platform_info: platformConfig.platform_info,
      };
    });

    if (!hasChanges) {
      ElMessage.info("没有需要保存的配置更改");
      return;
    }

    const response = await service.post("/configs/platform", configsToSave);

    if (response && response.data) {
      const savedCount = Object.keys(configsToSave).filter(
        (k) => configsToSave[k].configured,
      ).length;
      ElMessage.success(`平台配置保存成功: ${savedCount}个平台已配置`);
      await loadPlatformConfigs();
    }
  } catch (error) {
    log.error("保存平台配置失败:", error);
    ElMessage.error(
      "保存平台配置失败: " + (error.response?.data?.detail || error.message),
    );
  } finally {
    saving.value = false;
  }
};

const testConnection = async (platformKey) => {
  const platformConfig = platformConfigs[platformKey];
  if (!platformConfig) {
    ElMessage.error("平台配置不存在");
    return;
  }

  const configData = platformConfig.config || {};
  const requiredFields = platformConfig.platform_info?.required_fields || [];
  const missingFields = requiredFields.filter(
    (field) => !configData[field] || configData[field].toString().trim() === "",
  );

  if (missingFields.length > 0) {
    const fieldLabels = missingFields
      .map(
        (field) =>
          platformConfig.platform_info?.field_descriptions?.[field] || field,
      )
      .join(", ");

    ElMessage.warning(`请先配置必需字段: ${fieldLabels}`);
    return;
  }

  testingPlatforms[platformKey] = true;
  try {
    const testConfig = {
      enabled: true,
      ...configData,
    };

    const response = await service.post(
      `/configs/platform/${platformKey}/test`,
      testConfig,
    );

    if (response && response.data) {
      const data = response.data;
      const platformName = platformConfig.platform_info?.name || platformKey;

      if (data.success) {
        ElMessage.success(
          `${platformName}: ${data.message}` +
            (data.response_time ? ` (响应时间: ${data.response_time})` : ""),
        );

        platformConfig.configured = true;
        platformConfig.status = platformConfig.enabled ? "已启用" : "已配置";
      } else {
        if (data.warning) {
          ElMessage.warning(`${platformName}: ${data.message}`);
        } else {
          ElMessage.error(`${platformName}: ${data.message}`);
        }
      }
    }
  } catch (error) {
    const platformName =
      platformConfigs[platformKey]?.platform_info?.name || platformKey;
    log.error(`${platformKey}平台连接测试失败:`, error);
    ElMessage.error(
      `${platformName}: 连接测试失败 - ${error.response?.data?.detail || error.message}`,
    );
  } finally {
    testingPlatforms[platformKey] = false;
  }
};

const handleEnabledChange = async (platformKey, enabled) => {
  const platformConfig = platformConfigs[platformKey];
  if (!platformConfig) return;

  if (enabled) {
    const configData = platformConfig.config || {};
    const requiredFields = platformConfig.platform_info?.required_fields || [];
    const missingFields = requiredFields.filter(
      (field) =>
        !configData[field] || configData[field].toString().trim() === "",
    );

    if (missingFields.length > 0) {
      const fieldLabels = missingFields
        .map(
          (field) =>
            platformConfig.platform_info?.field_descriptions?.[field] || field,
        )
        .join(", ");

      ElMessage.warning(
        `请先配置 ${platformConfig.platform_info?.name || platformKey} 的必需字段: ${fieldLabels}`,
      );

      setTimeout(() => {
        platformConfig.enabled = false;
      }, 100);
      return;
    }

    try {
      await ElMessageBox.confirm(
        `启用前需要先测试连接，是否立即测试 ${platformConfig.platform_info?.name || platformKey} 的连接？`,
        "确认启用",
        {
          confirmButtonText: "测试连接",
          cancelButtonText: "取消",
          type: "warning",
        },
      );

      testingPlatforms[platformKey] = true;
      try {
        const testConfig = {
          enabled: true,
          ...configData,
        };

        const response = await service.post(
          `/configs/platform/${platformKey}/test`,
          testConfig,
        );

        if (response && response.data && response.data.success) {
          platformConfig.enabled = true;
          platformConfig.configured = true;
          platformConfig.status = "已启用";
          ElMessage.success(
            `${platformConfig.platform_info?.name || platformKey}: 测试成功，已启用`,
          );
        } else {
          platformConfig.enabled = false;
          ElMessage.error(
            `${platformConfig.platform_info?.name || platformKey}: ${response?.data?.message || "测试失败，无法启用"}`,
          );
        }
      } catch (error) {
        platformConfig.enabled = false;
        ElMessage.error(
          `${platformConfig.platform_info?.name || platformKey}: 连接测试失败，无法启用`,
        );
      } finally {
        testingPlatforms[platformKey] = false;
      }
    } catch {
      setTimeout(() => {
        platformConfig.enabled = false;
      }, 100);
    }
  } else {
    platformConfig.enabled = false;
    platformConfig.status = platformConfig.configured ? "已配置" : "未配置";
  }
};

const loadPlatformConfigs = async () => {
  try {
    const response = await service.get("/configs/platform");

    if (response && response.data) {
      const data = response.data;

      if (data.platforms) {
        Object.keys(platformConfigs).forEach((key) => {
          if (data.platforms[key]) {
            const apiData = data.platforms[key];

            platformConfigs[key].enabled = apiData.enabled || false;
            platformConfigs[key].configured = apiData.configured || false;
            platformConfigs[key].status = apiData.status || "未配置";

            if (apiData.config && typeof apiData.config === "object") {
              Object.assign(platformConfigs[key].config, apiData.config);
            }

            if (
              apiData.platform_info &&
              typeof apiData.platform_info === "object"
            ) {
              Object.assign(
                platformConfigs[key].platform_info,
                apiData.platform_info,
              );
            }
          }
        });
      }
    }
  } catch (error) {
    log.error("加载平台配置失败:", error);
    ElMessage.error("加载配置失败，请刷新页面重试");
  }
};

// 生命周期
onMounted(() => {
  loadPlatformConfigs();

  // 应用涟漪效果到所有按钮
  const { addRipple } = useRipple();
  nextTick(() => {
    const buttons = document.querySelectorAll('.platform-config-component .el-button');
    buttons.forEach(button => {
      if (!button.classList.contains('ripple-container')) {
        button.classList.add('ripple-container');
        button.addEventListener('click', addRipple);
      }
    });
  });
});
</script>

<style scoped>
.platform-config-component {
  width: 100%;
}

/* 紧凑的内联摘要区域 */
.platform-summary-inline {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin: 0 0 8px 0;
  padding: 14px 16px;
  background: linear-gradient(135deg, var(--surface-card) 0%, var(--surface-sunken) 100%);
  border-radius: var(--radius-sm, 8px);
  border: 1px solid var(--el-border-color-lighter);
}

.platform-summary-inline .summary-item {
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 4px 10px;
  background: rgba(255, 255, 255, 0.7);
  border-radius: var(--radius-xs, 4px);
}

.platform-summary-inline .summary-item.success {
  background: rgba(82, 196, 26, 0.1);
}

.platform-summary-inline .summary-item.success .summary-number {
  color: var(--el-color-success);
}

.platform-summary-inline .summary-number {
  font-size: 15px;
  font-weight: 700;
  color: var(--action-primary);
}

.platform-summary-inline .summary-label {
  font-size: 12px;
  color: #7f8c8d;
}

/* 多列网格布局 */
.platforms-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  /* D-G9：默认 stretch 会把同一行的卡片拉到「最高的那张展开卡」的高度 ⇒
     展开微信后，同行其他平台卡片出现大片空白。改为顶部对齐，各卡按自身内容收缩。 */
  align-items: start;
}

@media (max-width: 1200px) {
  .platforms-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .platforms-grid {
    grid-template-columns: 1fr;
  }
}

/* 紧凑的平台卡片 */
.platform-card {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: var(--radius-md, 10px);
  overflow: hidden;
  transition: all 0.25s ease;
  background: var(--el-bg-color);
}

.platform-card:hover {
  box-shadow: var(--shadow-md);
  transform: translateY(-1px);
}

.platform-card.enabled {
  border-color: #52c41a;
  border-left: 3px solid #52c41a;
}

.platform-card.configured {
  border-color: #1890ff;
  border-left: 3px solid #1890ff;
}

.platform-card.error {
  border-color: #ff4d4f;
  border-left: 3px solid #ff4d4f;
}

/* 紧凑的卡片头部 */
.platform-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 14px;
  cursor: pointer;
  background: rgba(255, 255, 255, 0.95);
  transition: background 0.2s ease;
  min-height: 56px;
}

.platform-header:hover {
  background: rgba(248, 249, 255, 0.95);
}

.platform-info {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  min-width: 0;
}

.platform-icon {
  width: 32px;
  height: 32px;
  border-radius: var(--radius-xs, 6px);
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-weight: 600;
  font-size: 14px;
  flex-shrink: 0;
}

.platform-details {
  flex: 1;
  min-width: 0;
}

.platform-title {
  font-size: 14px;
  font-weight: 600;
  margin: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.platform-description {
  font-size: 11px;
  color: #7f8c8d;
  margin: 2px 0 0 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.platform-header-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.platform-status :deep(.el-tag) {
  font-size: 11px;
  padding: 0 6px;
  height: 20px;
  line-height: 18px;
}

.expand-icon {
  transition: transform 0.25s ease;
  font-size: 12px;
  color: var(--el-text-color-placeholder);
}

.expand-icon.expanded {
  transform: rotate(180deg);
}

/* 展开的配置区域 */
.platform-config {
  padding: 14px;
  background: var(--el-fill-color-lighter);
  border-top: 1px solid var(--el-border-color-lighter);
  animation: slideDown 0.25s ease;
}

@keyframes slideDown {
  from {
    opacity: 0;
    transform: translateY(-8px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.form-fields-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 10px;
  margin-bottom: 12px;
}

.form-field-item {
  margin-bottom: 0;
}

.form-field-item :deep(.el-form-item__label) {
  font-size: 12px;
  padding-bottom: 4px;
}

.form-field-item :deep(.el-input__inner) {
  font-size: 13px;
}

.platform-actions {
  margin-bottom: 10px;
}

.test-connection-btn {
  width: 100%;
  font-size: 12px;
}

.platform-switch-container {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px;
  background: var(--el-bg-color);
  border-radius: var(--radius-xs, 6px);
}

.switch-label {
  font-size: 13px;
  font-weight: 500;
}

/* 暗色主题适配 */
:root[data-theme="dark"] .platform-card {
  background: var(--el-bg-color);
  border-color: var(--el-border-color);
}

:root[data-theme="dark"] .platform-header {
  background: var(--el-bg-color);
}

:root[data-theme="dark"] .platform-header:hover {
  background: var(--el-fill-color-light);
}

:root[data-theme="dark"] .platform-config {
  background: var(--el-fill-color-lighter);
}

:root[data-theme="dark"] .platform-switch-container {
  background: var(--el-bg-color);
}

:root[data-theme="dark"] .platform-summary-inline,
.dark .platform-summary-inline,
html.dark .platform-summary-inline {
  background: linear-gradient(
    135deg,
    rgba(30, 41, 59, 0.95),
    rgba(51, 65, 85, 0.9)
  );
  border-color: rgba(71, 85, 105, 0.5);
}

:root[data-theme="dark"] .platform-summary-inline .summary-item,
.dark .platform-summary-inline .summary-item,
html.dark .platform-summary-inline .summary-item {
  background: rgba(51, 65, 85, 0.6);
}

:root[data-theme="dark"] .platform-summary-inline .summary-item.success,
.dark .platform-summary-inline .summary-item.success,
html.dark .platform-summary-inline .summary-item.success {
  background: rgba(82, 196, 26, 0.2);
}

:root[data-theme="dark"] .platform-summary-inline .summary-number,
.dark .platform-summary-inline .summary-number,
html.dark .platform-summary-inline .summary-number {
  color: #818cf8;
}

:root[data-theme="dark"] .platform-summary-inline .summary-label,
.dark .platform-summary-inline .summary-label,
html.dark .platform-summary-inline .summary-label {
  color: #94a3b8;
}

/* ==================== 交互动效优化 ==================== */

/* 按钮涟漪效果容器 */
.el-button.ripple-container {
  position: relative;
  overflow: hidden;
}
</style>
