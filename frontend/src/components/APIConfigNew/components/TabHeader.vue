<template>
  <el-tabs v-model="activeTab" type="card" class="config-tabs">
    <!-- API服务标签页 -->
    <el-tab-pane name="services">
      <template #label>
        <div class="tab-label">
          <span class="tab-icon">📊</span>
          <span class="tab-text">API服务</span>
          <el-badge
            :value="`${configuredCount}/${totalCount}`"
            class="tab-badge"
            :type="configuredCount === totalCount ? 'success' : 'info'"
          />
        </div>
      </template>
      <slot name="services"></slot>
    </el-tab-pane>

    <!-- 免费爬虫标签页 -->
    <el-tab-pane name="crawlers">
      <template #label>
        <div class="tab-label">
          <span class="tab-icon">🕷️</span>
          <span class="tab-text">免费爬虫</span>
          <el-badge
            :value="`${enabledCount}/${crawlerCount}`"
            class="tab-badge"
            :type="enabledCount === crawlerCount ? 'success' : 'info'"
          />
        </div>
      </template>
      <slot name="crawlers"></slot>
    </el-tab-pane>

    <!-- 使用说明标签页 -->
    <el-tab-pane name="guide">
      <template #label>
        <div class="tab-label">
          <span class="tab-icon">📖</span>
          <span class="tab-text">使用说明</span>
        </div>
      </template>
      <slot name="guide"></slot>
    </el-tab-pane>
  </el-tabs>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  modelValue: { type: String, default: "services" },
  configuredCount: { type: Number, default: 0 },
  totalCount: { type: Number, default: 0 },
  enabledCount: { type: Number, default: 0 },
  crawlerCount: { type: Number, default: 0 },
});

const emit = defineEmits(["update:modelValue"]);

const activeTab = computed({
  get: () => props.modelValue,
  set: (val) => emit("update:modelValue", val),
});
</script>

<style scoped>
.config-tabs {
  margin-top: 0;
}

/* 药丸式标签容器 */
.config-tabs :deep(.el-tabs__header) {
  margin-bottom: 8px;
  background: var(--card-bg, #ffffff);
  border-radius: 12px;
  padding: 4px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  border: 1px solid var(--border-light, #ebeef5);
}

/* 移除 el-tabs 内容区域的边框 */
.config-tabs :deep(.el-tabs__content) {
  border: none !important;
  outline: none !important;
  box-shadow: none !important;
}

.config-tabs :deep(.el-tab-pane) {
  border: none !important;
  outline: none !important;
  box-shadow: none !important;
}

/* 移除 Tab 面板内所有容器的边框 - 仅限 API 配置页面 */
.config-tabs :deep(.el-tab-pane > div) {
  border: none !important;
  outline: none !important;
  box-shadow: none !important;
}

/* 移除服务卡片 card-header 的边框 */
.config-tabs :deep(.card-header) {
  border: none !important;
  outline: none !important;
  box-shadow: none !important;
}

.config-tabs :deep(.el-tabs__nav) {
  border: none !important;
  float: none;
  display: flex;
  gap: 4px;
}

/* 移除 el-tabs 默认的边框线 */
.config-tabs :deep(.el-tabs__nav-wrap::after) {
  display: none !important;
}

.config-tabs :deep(.el-tabs__active-bar) {
  display: none !important;
}

/* 药丸式标签项 */
.config-tabs :deep(.el-tabs__item) {
  flex: 1;
  border: none;
  border-radius: 8px;
  padding: 8px 16px;
  transition: all 0.25s ease;
  height: auto;
  line-height: 1;
  text-align: center;
  font-weight: 500;
}

.config-tabs :deep(.el-tabs__item:hover) {
  background: linear-gradient(135deg, #f8f9ff 0%, #e8f0ff 100%);
  color: #667eea;
}

/* 激活状态 - 品牌渐变 */
.config-tabs :deep(.el-tabs__item.is-active) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.35);
}

.config-tabs :deep(.el-tabs__item.is-active .tab-label .tab-icon),
.config-tabs :deep(.el-tabs__item.is-active .tab-label .tab-text) {
  color: white;
}

.config-tabs :deep(.el-tabs__content) {
  padding: 0;
}

.tab-label {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.tab-icon {
  font-size: 16px;
  line-height: 1;
}

.tab-text {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-regular, #606266);
}

.config-tabs :deep(.el-tabs__item.is-active) .tab-text {
  color: white;
}

.tab-badge {
  margin-left: 4px;
}

.tab-badge :deep(.el-badge__content) {
  font-size: 10px;
  height: 18px;
  line-height: 18px;
  padding: 0 6px;
  border-radius: 9px;
  font-weight: 600;
}

/* 暗色主题 */
html.dark .config-tabs :deep(.el-tabs__header),
.dark .config-tabs :deep(.el-tabs__header),
[data-theme="dark"] .config-tabs :deep(.el-tabs__header) {
  background: #1f2937;
  border-color: #374151;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.4);
}

html.dark .config-tabs :deep(.el-tabs__item),
.dark .config-tabs :deep(.el-tabs__item),
[data-theme="dark"] .config-tabs :deep(.el-tabs__item) {
  color: #9ca3af;
}

html.dark .config-tabs :deep(.el-tabs__item:hover),
.dark .config-tabs :deep(.el-tabs__item:hover),
[data-theme="dark"] .config-tabs :deep(.el-tabs__item:hover) {
  background: linear-gradient(
    135deg,
    rgba(102, 126, 234, 0.15) 0%,
    rgba(118, 75, 162, 0.1) 100%
  );
  color: #a5b4fc;
}

html.dark .config-tabs :deep(.el-tabs__item.is-active),
.dark .config-tabs :deep(.el-tabs__item.is-active),
[data-theme="dark"] .config-tabs :deep(.el-tabs__item.is-active) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  box-shadow: 0 4px 16px rgba(102, 126, 234, 0.45);
}

html.dark .tab-text,
.dark .tab-text,
[data-theme="dark"] .tab-text {
  color: #9ca3af;
}

html.dark .config-tabs :deep(.el-tabs__item.is-active) .tab-text,
.dark .config-tabs :deep(.el-tabs__item.is-active) .tab-text,
[data-theme="dark"] .config-tabs :deep(.el-tabs__item.is-active) .tab-text {
  color: white;
}

/* 响应式 */
@media (max-width: 768px) {
  .config-tabs :deep(.el-tabs__item) {
    padding: 6px 10px;
  }

  .tab-text {
    font-size: 12px;
  }

  .tab-icon {
    font-size: 14px;
  }
}
</style>
