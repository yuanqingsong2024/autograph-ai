<template>
  <div class="settings-panel">
    <!-- 默认平台选择 - Requirements 2.2 -->
    <div class="settings-section">
      <div class="section-label">
        <el-icon><Platform /></el-icon>
        <span>默认平台</span>
      </div>
      <el-select
        v-model="localSettings.defaultPlatform"
        placeholder="选择默认平台"
        size="small"
        class="settings-select"
        @change="handleSettingChange('defaultPlatform', $event)"
      >
        <el-option
          v-for="platform in platforms"
          :key="platform.value"
          :label="platform.label"
          :value="platform.value"
        >
          <span class="platform-option">
            <span
              class="platform-dot"
              :style="{ background: platform.color }"
            ></span>
            {{ platform.label }}
          </span>
        </el-option>
      </el-select>
    </div>

    <!-- 默认采集数量 - Requirements 2.2 -->
    <div class="settings-section">
      <div class="section-label">
        <el-icon><Collection /></el-icon>
        <span>默认采集数量</span>
      </div>
      <el-input-number
        v-model="localSettings.defaultCount"
        :min="1"
        :max="100"
        :step="5"
        size="small"
        class="settings-input-number"
        @change="handleSettingChange('defaultCount', $event)"
      />
    </div>

    <!-- 采集方式偏好 - Requirements 2.2 -->
    <div class="settings-section">
      <div class="section-label">
        <el-icon><Operation /></el-icon>
        <span>采集方式偏好</span>
      </div>
      <el-select
        v-model="localSettings.preferredMethod"
        placeholder="选择采集方式"
        size="small"
        class="settings-select"
        @change="handleSettingChange('preferredMethod', $event)"
      >
        <el-option
          v-for="method in collectionMethods"
          :key="method.value"
          :label="method.label"
          :value="method.value"
        >
          <span class="method-option">
            <el-icon :style="{ color: method.color }"
              ><component :is="method.icon"
            /></el-icon>
            <span>{{ method.label }}</span>
          </span>
        </el-option>
      </el-select>
    </div>

    <!-- 分隔线 -->
    <div class="settings-divider"></div>

    <!-- 前往完整设置链接 - Requirements 2.4 -->
    <div class="settings-footer">
      <button class="full-settings-link" @click="handleGoToFullSettings">
        <el-icon><Setting /></el-icon>
        <span>前往完整设置</span>
        <el-icon class="arrow-icon"><ArrowRight /></el-icon>
      </button>
    </div>

    <!-- 底部提示 -->
    <div class="footer-tip">
      <span class="tip-text">设置变更将自动保存并应用</span>
    </div>
  </div>
</template>

<script setup>
/**
 * SettingsPanel - 采集设置面板组件
 *
 * 数据采集页面浮动工具栏的采集设置面板
 * - 实现默认平台选择
 * - 实现默认采集数量设置
 * - 实现采集方式偏好设置
 * - 实现"前往完整设置"链接
 *
 * Requirements: 2.2, 2.4
 */

import { ref, reactive, onMounted, watch } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import {
  Setting,
  ArrowRight,
  Connection,
  Monitor,
  MagicStick,
} from "@element-plus/icons-vue";
import { useCollectionPreferences } from "@/composables/useCollectionPreferences";

// 自定义图标组件（使用 Element Plus 图标作为替代）
const Platform = Connection;
const Collection = Monitor;
const Operation = MagicStick;

const emit = defineEmits([
  "update:settings",
  "go-to-full-settings",
  "close-panel",
]);

const router = useRouter();

// 使用采集偏好 composable
const { preferences, savePreference, getPreferenceValue, loadPreferences } =
  useCollectionPreferences();

// 本地设置状态
const localSettings = reactive({
  defaultPlatform: "weibo",
  defaultCount: 20,
  preferredMethod: "auto",
});

// 平台配置 - 专注于文章内容平台
const platforms = [
  { value: "weibo", label: "微博", color: "#ff8200" },
  { value: "zhihu", label: "知乎", color: "#0084ff" },
  { value: "baidu", label: "百度", color: "#2932e1" },
  { value: "36kr", label: "36氪", color: "#0078ff" },
  { value: "huxiu", label: "虎嗅", color: "#ff6600" },
  { value: "sspai", label: "少数派", color: "#da282a" },
  { value: "ithome", label: "IT之家", color: "#d32f2f" },
  { value: "wallstreetcn", label: "华尔街见闻", color: "#1a73e8" },
  { value: "cls", label: "财联社", color: "#c41230" },
];

// 采集方式选项
const collectionMethods = [
  {
    value: "auto",
    label: "自动选择",
    icon: MagicStick,
    color: "#52c41a",
  },
  {
    value: "api",
    label: "API采集",
    icon: Connection,
    color: "#1890ff",
  },
  {
    value: "crawler",
    label: "爬虫采集",
    icon: Monitor,
    color: "#fa8c16",
  },
  {
    value: "ai",
    label: "AI智能采集",
    icon: MagicStick,
    color: "#722ed1",
  },
];

/**
 * 处理设置变更 - Requirements 2.3
 * 设置变更时保存到 LocalStorage 并同步应用到采集表单
 * @param {string} key - 设置键名
 * @param {any} value - 设置值
 */
const handleSettingChange = (key, value) => {
  // 更新本地状态
  localSettings[key] = value;

  // 保存到 LocalStorage
  saveSettingToStorage(key, value);

  // 发出事件通知父组件同步到采集表单
  emit("update:settings", { ...localSettings });

  // 显示保存成功提示
  ElMessage.success("设置已保存");
};

/**
 * 保存设置到 LocalStorage - Requirements 2.3
 * @param {string} key - 设置键名
 * @param {any} value - 设置值
 */
const saveSettingToStorage = (key, value) => {
  // 映射到 useCollectionPreferences 的键名
  const keyMap = {
    defaultPlatform: "defaultPlatforms",
    defaultCount: "defaultCount",
    preferredMethod: "defaultStrategy",
  };

  const preferenceKey = keyMap[key];
  if (preferenceKey) {
    // 特殊处理：defaultPlatform 需要转换为数组
    if (key === "defaultPlatform") {
      savePreference(preferenceKey, [value]);
    } else {
      savePreference(preferenceKey, value);
    }
  }
};

/**
 * 从 LocalStorage 加载设置
 */
const loadSettingsFromStorage = () => {
  // 加载偏好设置
  loadPreferences();

  // 获取默认平台（从数组取第一个）
  const defaultPlatforms = getPreferenceValue("defaultPlatforms", ["weibo"]);
  localSettings.defaultPlatform = Array.isArray(defaultPlatforms)
    ? defaultPlatforms[0] || "weibo"
    : defaultPlatforms || "weibo";

  // 获取默认采集数量
  localSettings.defaultCount = getPreferenceValue("defaultCount", 20);

  // 获取采集方式偏好
  localSettings.preferredMethod = getPreferenceValue("defaultStrategy", "auto");
};

/**
 * 处理前往完整设置 - Requirements 2.4
 */
const handleGoToFullSettings = () => {
  // 导航到系统设置页面的数据采集配置区域
  // tab 必须用 Settings 页识别的键（data-collection-api），否则落不到对应设置区
  router.push("/settings?tab=data-collection-api");

  // 关闭面板
  emit("close-panel");
  emit("go-to-full-settings");
};

// 组件挂载时加载设置
onMounted(() => {
  loadSettingsFromStorage();
});

// 监听 preferences 变化，同步更新本地状态
watch(
  () => preferences,
  () => {
    loadSettingsFromStorage();
  },
  { deep: true },
);
</script>

<style scoped>
/**
 * SettingsPanel 样式
 * 
 * 数据采集页面浮动工具栏采集设置面板样式
 * Requirements: 2.2, 2.4, 5.1, 5.4
 */

.settings-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 设置区块 */
.settings-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.section-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 500;
  color: var(--color-text-primary, #303133);
}

.section-label .el-icon {
  font-size: 14px;
  color: var(--el-color-primary);
}

/* 选择器样式 */
.settings-select {
  width: 100%;
}

.settings-select :deep(.el-input__wrapper) {
  border-radius: 8px;
  background: rgba(0, 0, 0, 0.02);
  box-shadow: none;
  border: 1px solid rgba(0, 0, 0, 0.06);
}

.settings-select :deep(.el-input__wrapper:hover) {
  border-color: rgba(0, 0, 0, 0.12);
}

.settings-select :deep(.el-input__wrapper.is-focus) {
  border-color: var(--el-color-primary);
}

/* 平台选项 */
.platform-option {
  display: flex;
  align-items: center;
  gap: 8px;
}

.platform-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

/* 采集方式选项 */
.method-option {
  display: flex;
  align-items: center;
  gap: 8px;
}

.method-option .el-icon {
  font-size: 14px;
}

/* 数字输入框 */
.settings-input-number {
  width: 100%;
}

.settings-input-number :deep(.el-input__wrapper) {
  border-radius: 8px;
  background: rgba(0, 0, 0, 0.02);
  box-shadow: none;
  border: 1px solid rgba(0, 0, 0, 0.06);
}

.settings-input-number :deep(.el-input__wrapper:hover) {
  border-color: rgba(0, 0, 0, 0.12);
}

/* 分隔线 */
.settings-divider {
  height: 1px;
  background: rgba(0, 0, 0, 0.06);
  margin: 4px 0;
}

/* 底部区域 */
.settings-footer {
  padding-top: 4px;
}

/* 前往完整设置链接 - Requirements 2.4 */
.full-settings-link {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 10px 12px;
  background: rgba(64, 158, 255, 0.08);
  border: 1px solid rgba(64, 158, 255, 0.2);
  border-radius: 8px;
  color: var(--el-color-primary);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s ease;
}

.full-settings-link:hover {
  background: rgba(64, 158, 255, 0.12);
  border-color: rgba(64, 158, 255, 0.3);
}

.full-settings-link .el-icon {
  font-size: 14px;
}

.full-settings-link .arrow-icon {
  margin-left: auto;
  font-size: 12px;
  opacity: 0.7;
  transition: transform 0.2s ease;
}

.full-settings-link:hover .arrow-icon {
  transform: translateX(2px);
  opacity: 1;
}

/* 底部提示 */
.footer-tip {
  text-align: center;
}

.tip-text {
  font-size: 11px;
  color: var(--color-text-secondary, #909399);
}

/* ==================== 暗色主题 - Requirements 5.4 ==================== */

:global(.dark) .section-label {
  color: var(--color-text-primary, #e5eaf3);
}

:global(.dark) .section-label .el-icon {
  color: var(--el-color-primary);
}

:global(.dark) .settings-select :deep(.el-input__wrapper) {
  background: rgba(255, 255, 255, 0.03);
  border-color: rgba(255, 255, 255, 0.08);
}

:global(.dark) .settings-select :deep(.el-input__wrapper:hover) {
  border-color: rgba(255, 255, 255, 0.15);
}

:global(.dark) .settings-input-number :deep(.el-input__wrapper) {
  background: rgba(255, 255, 255, 0.03);
  border-color: rgba(255, 255, 255, 0.08);
}

:global(.dark) .settings-input-number :deep(.el-input__wrapper:hover) {
  border-color: rgba(255, 255, 255, 0.15);
}

:global(.dark) .settings-divider {
  background: rgba(255, 255, 255, 0.08);
}

:global(.dark) .full-settings-link {
  background: rgba(64, 158, 255, 0.12);
  border-color: rgba(64, 158, 255, 0.25);
}

:global(.dark) .full-settings-link:hover {
  background: rgba(64, 158, 255, 0.18);
  border-color: rgba(64, 158, 255, 0.35);
}

:global(.dark) .tip-text {
  color: var(--color-text-secondary, #a3a6ad);
}
</style>
