<template>
  <div
    class="service-card api-config-service-card"
    :class="{
      configured: service.configured,
      expanded: isExpanded,
      'test-success': lastTestResult === true,
      'test-failed': lastTestResult === false,
    }"
    :data-service-id="service.id"
  >
    <!-- 卡片头部 -->
    <div class="card-header" @click="$emit('toggle')">
      <div class="service-info">
        <div class="service-icon" :style="{ backgroundColor: service.color }">
          {{ service.icon }}
        </div>
        <div class="service-details">
          <h4 class="service-name">{{ service.name }}</h4>
          <p class="service-desc" :title="service.description">{{ service.description }}</p>
          <!-- 配置时间显示 - Requirements 4.2 -->
          <p
            v-if="service.configured && service.configuredAt"
            class="config-time"
          >
            <el-icon><Clock /></el-icon>
            配置于 {{ formatConfigTime(service.configuredAt) }}
          </p>
          <!-- 最后测试时间和结果 - Requirements 4.5 -->
          <p
            v-if="service.lastTestTime"
            class="test-time"
            :class="{
              success: lastTestResult === true,
              failed: lastTestResult === false,
            }"
          >
            <el-icon><Timer /></el-icon>
            {{
              lastTestResult === true
                ? "测试通过"
                : lastTestResult === false
                  ? "测试失败"
                  : "已测试"
            }}
            · {{ formatConfigTime(service.lastTestTime) }}
          </p>
        </div>
      </div>
      <div class="header-actions">
        <!-- 状态标识 - Requirements 4.2, 4.3 -->
        <div class="status-indicators">
          <el-tag
            :type="service.configured ? 'success' : 'info'"
            size="small"
            class="status-tag"
          >
            <el-icon v-if="service.configured"><CircleCheck /></el-icon>
            <el-icon v-else><Warning /></el-icon>
            {{ service.configured ? "已配置" : "未配置" }}
          </el-tag>
          <!-- 测试状态指示器 -->
          <el-tag
            v-if="service.configured && lastTestResult !== null"
            :type="lastTestResult ? 'success' : 'danger'"
            size="small"
            class="test-status-tag"
          >
            <el-icon v-if="lastTestResult"><Select /></el-icon>
            <el-icon v-else><CloseBold /></el-icon>
            {{ lastTestResult ? "连接正常" : "连接异常" }}
          </el-tag>
        </div>
        <el-icon class="expand-icon" :class="{ rotated: isExpanded }">
          <ArrowDown />
        </el-icon>
      </div>
    </div>

    <!-- 快速操作 -->
    <div v-show="!isExpanded" class="quick-actions">
      <el-tooltip
        :content="
          service.configured ? '测试API连接是否正常' : '请先保存配置后再测试'
        "
        placement="top"
        effect="light"
        :popper-class="'api-config-tooltip'"
      >
        <el-button
          type="primary"
          size="small"
          :loading="testing"
          :disabled="!service.configured"
          @click.stop="$emit('test')"
        >
          <el-icon v-if="!testing"><Connection /></el-icon>
          测试
        </el-button>
      </el-tooltip>
      <el-tooltip
        content="编辑服务配置信息"
        placement="top"
        effect="light"
        :popper-class="'api-config-tooltip'"
      >
        <el-button type="default" size="small" @click.stop="$emit('edit')">
          <el-icon><Edit /></el-icon>
          编辑
        </el-button>
      </el-tooltip>
    </div>

    <!-- 展开内容 -->
    <transition name="expand">
      <div v-show="isExpanded" class="card-content">
        <slot></slot>
      </div>
    </transition>
  </div>
</template>

<script setup>
import { computed } from "vue";
import {
  ArrowDown,
  Connection,
  Edit,
  Clock,
  Timer,
  CircleCheck,
  Warning,
  Select,
  CloseBold,
} from "@element-plus/icons-vue";
import { ElTooltip } from "element-plus";

const props = defineProps({
  service: { type: Object, required: true },
  isExpanded: { type: Boolean, default: false },
  testing: { type: Boolean, default: false },
});

defineEmits(["toggle", "test", "edit"]);

// 计算最后测试结果 - Requirements 4.5
const lastTestResult = computed(() => {
  if (
    props.service.lastTestResult === undefined ||
    props.service.lastTestResult === null
  ) {
    return null;
  }
  return props.service.lastTestResult;
});

// 格式化配置时间 - Requirements 4.2
function formatConfigTime(timeStr) {
  if (!timeStr) return "";

  try {
    const date = new Date(timeStr);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMins < 1) return "刚刚";
    if (diffMins < 60) return `${diffMins}分钟前`;
    if (diffHours < 24) return `${diffHours}小时前`;
    if (diffDays < 7) return `${diffDays}天前`;

    // 超过7天显示具体日期
    return date.toLocaleDateString("zh-CN", {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return timeStr;
  }
}
</script>

<style scoped>
/* 现代化卡片样式 - API配置专用，使用唯一类名避免冲突 */
/* Requirements 3.3: 使用 contain 属性确保卡片布局独立，动画不影响其他卡片 */
.api-config-service-card.service-card {
  background: var(--card-bg, #ffffff);
  border-radius: 16px;
  border: none;
  outline: none;
  box-shadow: none;
  transition:
    box-shadow 0.35s cubic-bezier(0.4, 0, 0.2, 1),
    transform 0.35s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: hidden;
  position: relative;
  contain: layout style; /* 布局隔离，防止展开动画影响其他卡片 */
}

/* 增强 hover 效果 */
.api-config-service-card.service-card:hover {
  box-shadow: none;
  transform: translateY(-2px);
}

/* 配置状态指示器 - 渐变左边框 */
.api-config-service-card.service-card.configured {
  background: linear-gradient(135deg, #fafff8 0%, #f0f9eb 100%);
  position: relative;
}

.service-card.configured::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  width: 5px;
  height: 100%;
  background: linear-gradient(180deg, #52c41a 0%, #389e0d 100%);
  box-shadow: 0 0 12px rgba(82, 196, 26, 0.5);
}

/* 配置成功徽章 */
.service-card.configured::after {
  content: "✓";
  position: absolute;
  top: 12px;
  right: 12px;
  width: 24px;
  height: 24px;
  background: linear-gradient(135deg, #52c41a 0%, #389e0d 100%);
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: bold;
  box-shadow: 0 2px 8px rgba(82, 196, 26, 0.4);
  z-index: 5;
}

.api-config-service-card.service-card.configured:hover {
  box-shadow: none;
}

/* Requirements 3.1, 3.2: 展开状态使用 will-change 优化动画性能 */
.api-config-service-card.service-card.expanded {
  z-index: 10;
  box-shadow: none;
  will-change: auto; /* 展开后重置 will-change 以释放资源 */
}

/* 卡片头部 */
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px;
  cursor: pointer;
  user-select: none;
  transition: background 0.2s ease;
}

.card-header:hover {
  background: rgba(102, 126, 234, 0.04);
}

.service-info {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  min-width: 0;
}

.service-icon {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  color: white;
  flex-shrink: 0;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  transition:
    transform 0.3s ease,
    box-shadow 0.3s ease;
}

.service-icon:hover {
  transform: scale(1.08) rotate(3deg);
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.2);
}

.service-details {
  flex: 1;
  min-width: 0;
}

.service-name {
  margin: 0 0 2px 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary, #2c3e50);
  line-height: 1.3;
}

.service-desc {
  margin: 0;
  font-size: 12px;
  color: var(--text-secondary, #7f8c8d);
  line-height: 1.4;
  /* D-M1：描述不再单行截断成「提供微博、知…」，改两行完整展示 + title 悬停兜底全文 */
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow: hidden;
  white-space: normal;
  word-break: break-word;
}

/* 配置时间显示 - Requirements 4.2 */
.config-time,
.test-time {
  margin: 4px 0 0 0;
  font-size: 11px;
  color: var(--text-muted, #909399);
  display: flex;
  align-items: center;
  gap: 4px;
  line-height: 1.3;
}

.config-time .el-icon,
.test-time .el-icon {
  font-size: 12px;
}

.test-time.success {
  color: #10b981;
}

.test-time.failed {
  color: #ef4444;
}

/* 状态指示器容器 */
.status-indicators {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
}

/* 测试状态标签 */
.test-status-tag {
  font-size: 10px;
  font-weight: 500;
  padding: 2px 8px;
  height: 18px;
  line-height: 14px;
  border-radius: 9px;
  display: flex;
  align-items: center;
  gap: 3px;
}

.test-status-tag .el-icon {
  font-size: 10px;
}

.test-status-tag.el-tag--success {
  background: linear-gradient(
    135deg,
    rgba(103, 194, 58, 0.15) 0%,
    rgba(82, 196, 26, 0.1) 100%
  );
  border: 1px solid rgba(103, 194, 58, 0.3);
  color: #10b981;
}

.test-status-tag.el-tag--danger {
  background: linear-gradient(
    135deg,
    rgba(245, 108, 108, 0.15) 0%,
    rgba(238, 90, 90, 0.1) 100%
  );
  border: 1px solid rgba(245, 108, 108, 0.3);
  color: #ef4444;
}

/* 测试成功/失败状态的卡片样式 */
.service-card.test-success.configured::before {
  background: linear-gradient(180deg, #52c41a 0%, #389e0d 100%);
}

.service-card.test-failed.configured::before {
  background: linear-gradient(180deg, #ef4444 0%, #ee5a5a 100%);
  box-shadow: 0 0 12px rgba(245, 108, 108, 0.5);
}

.service-card.test-failed.configured::after {
  content: "!";
  background: linear-gradient(135deg, #ef4444 0%, #ee5a5a 100%);
  box-shadow: 0 2px 8px rgba(245, 108, 108, 0.4);
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

/* 改进配置状态指示器 - Requirements 2.2, 2.3 */
.status-tag {
  font-size: 11px;
  font-weight: 600;
  padding: 3px 10px;
  height: 22px;
  line-height: 16px;
  border-radius: 11px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.08);
  transition: all 0.3s ease;
}

.status-tag.el-tag--success {
  background: linear-gradient(135deg, #10b981 0%, #52c41a 100%);
  border: none;
  color: white;
}

/* 浅色主题下的未配置状态 - 使用浅色背景和深色文字 */
.status-tag.el-tag--info {
  background: linear-gradient(135deg, #f4f4f5 0%, #e9e9eb 100%);
  border: 1px solid #dcdfe6;
  color: #606266;
}

.expand-icon {
  font-size: 16px;
  color: var(--text-muted, #909399);
  transition: transform 0.3s ease;
}

.expand-icon.rotated {
  transform: rotate(180deg);
}

/* 快速操作 */
.quick-actions {
  display: flex;
  gap: 8px;
  padding: 0 14px 12px 14px;
}

.quick-actions :deep(.el-button) {
  min-width: 72px;
  height: 28px;
  font-size: 12px;
  font-weight: 500;
  border-radius: 6px;
  transition: all 0.25s ease;
}

/* D-S5：可用态才画主色渐变；禁用态交给全局 `.el-button:disabled` 统一置灰。
   此前这里无条件写 `background: linear-gradient(...)`，简写会连 background-image
   一起写入，导致全局只覆盖 background-color 的禁用规则失效，禁用「测试」仍是实色紫。 */
.quick-actions :deep(.el-button--primary:not(:disabled):not(.is-disabled)) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
}

.quick-actions :deep(.el-button--primary:hover:not(:disabled)) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.quick-actions :deep(.el-button--default) {
  background: var(--card-bg, #ffffff);
  border: 1px solid var(--border-color, #dcdfe6);
  color: var(--text-regular, #606266);
}

.quick-actions :deep(.el-button--default:hover) {
  border-color: #667eea;
  color: #667eea;
  background: rgba(102, 126, 234, 0.05);
}

/* 展开内容 */
.card-content {
  padding: 0 14px 12px 14px;
  border-top: 1px solid var(--border-light, #f0f2f5);
  overflow: hidden;
  box-sizing: border-box;
}

/* 优化展开/折叠动画 - Requirements 3.1, 3.2, 3.3 */
/* 使用 transform 和 opacity 实现平滑动画，避免布局偏移 */
.card-content {
  will-change: transform, opacity;
  transform-origin: top center;
  contain: layout style; /* 防止动画影响其他卡片 */
}

.expand-enter-active {
  transition:
    opacity 0.28s cubic-bezier(0.4, 0, 0.2, 1),
    transform 0.28s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: hidden;
}

.expand-leave-active {
  transition:
    opacity 0.22s cubic-bezier(0.4, 0, 1, 1),
    transform 0.22s cubic-bezier(0.4, 0, 1, 1);
  overflow: hidden;
}

.expand-enter-from {
  opacity: 0;
  transform: scaleY(0.9) translateY(-8px);
}

.expand-leave-to {
  opacity: 0;
  transform: scaleY(0.95) translateY(-4px);
}

.expand-enter-to,
.expand-leave-from {
  opacity: 1;
  transform: scaleY(1) translateY(0);
}

/* 暗色主题 */
html.dark .api-config-service-card.service-card,
.dark .api-config-service-card.service-card,
[data-theme="dark"] .api-config-service-card.service-card {
  background: #1f2937;
  box-shadow: none;
}

html.dark .api-config-service-card.service-card:hover,
.dark .api-config-service-card.service-card:hover,
[data-theme="dark"] .api-config-service-card.service-card:hover {
  box-shadow: none;
}

html.dark .api-config-service-card.service-card.configured,
.dark .api-config-service-card.service-card.configured,
[data-theme="dark"] .api-config-service-card.service-card.configured {
  background: linear-gradient(
    135deg,
    rgba(82, 196, 26, 0.15) 0%,
    rgba(56, 158, 13, 0.1) 100%
  );
}

html.dark .service-card.configured::before,
.dark .service-card.configured::before,
[data-theme="dark"] .service-card.configured::before {
  box-shadow: 0 0 16px rgba(82, 196, 26, 0.7);
}

html.dark .service-card.configured::after,
.dark .service-card.configured::after,
[data-theme="dark"] .service-card.configured::after {
  box-shadow: 0 2px 12px rgba(82, 196, 26, 0.6);
}

html.dark .api-config-service-card.service-card.expanded,
.dark .api-config-service-card.service-card.expanded,
[data-theme="dark"] .api-config-service-card.service-card.expanded {
  box-shadow: none;
}

html.dark .card-header:hover,
.dark .card-header:hover,
[data-theme="dark"] .card-header:hover {
  background: rgba(102, 126, 234, 0.08);
}

html.dark .service-name,
.dark .service-name,
[data-theme="dark"] .service-name {
  color: #f3f4f6;
}

html.dark .service-desc,
.dark .service-desc,
[data-theme="dark"] .service-desc {
  color: #9ca3af;
}

html.dark .config-time,
.dark .config-time,
[data-theme="dark"] .config-time,
html.dark .test-time,
.dark .test-time,
[data-theme="dark"] .test-time {
  color: #6b7280;
}

html.dark .test-time.success,
.dark .test-time.success,
[data-theme="dark"] .test-time.success {
  color: #86efac;
}

html.dark .test-time.failed,
.dark .test-time.failed,
[data-theme="dark"] .test-time.failed {
  color: #fca5a5;
}

html.dark .test-status-tag.el-tag--success,
.dark .test-status-tag.el-tag--success,
[data-theme="dark"] .test-status-tag.el-tag--success {
  background: linear-gradient(
    135deg,
    rgba(103, 194, 58, 0.2) 0%,
    rgba(82, 196, 26, 0.15) 100%
  );
  border-color: rgba(103, 194, 58, 0.4);
  color: #86efac;
}

html.dark .test-status-tag.el-tag--danger,
.dark .test-status-tag.el-tag--danger,
[data-theme="dark"] .test-status-tag.el-tag--danger {
  background: linear-gradient(
    135deg,
    rgba(245, 108, 108, 0.2) 0%,
    rgba(238, 90, 90, 0.15) 100%
  );
  border-color: rgba(245, 108, 108, 0.4);
  color: #fca5a5;
}

/* 暗色主题下的未配置状态标签 */
html.dark .status-tag.el-tag--info,
.dark .status-tag.el-tag--info,
[data-theme="dark"] .status-tag.el-tag--info {
  background: linear-gradient(135deg, #4b5563 0%, #374151 100%);
  border: 1px solid #6b7280;
  color: #d1d5db;
}

html.dark .expand-icon,
.dark .expand-icon,
[data-theme="dark"] .expand-icon {
  color: #6b7280;
}

html.dark .card-content,
.dark .card-content,
[data-theme="dark"] .card-content {
  border-top-color: #374151;
}

html.dark .quick-actions :deep(.el-button--default),
.dark .quick-actions :deep(.el-button--default),
[data-theme="dark"] .quick-actions :deep(.el-button--default) {
  background: #374151;
  border-color: #4b5563;
  color: #e5e7eb;
}

html.dark .quick-actions :deep(.el-button--default:hover),
.dark .quick-actions :deep(.el-button--default:hover),
[data-theme="dark"] .quick-actions :deep(.el-button--default:hover) {
  background: #4b5563;
  border-color: #667eea;
  color: #a5b4fc;
}

html.dark .quick-actions :deep(.el-button--primary),
.dark .quick-actions :deep(.el-button--primary),
[data-theme="dark"] .quick-actions :deep(.el-button--primary) {
  box-shadow: 0 2px 10px rgba(102, 126, 234, 0.4);
}

html.dark .quick-actions :deep(.el-button--primary:hover),
.dark .quick-actions :deep(.el-button--primary:hover),
[data-theme="dark"] .quick-actions :deep(.el-button--primary:hover) {
  box-shadow: 0 4px 16px rgba(102, 126, 234, 0.5);
}

/* 减少动画偏好支持 - 无障碍访问 */
@media (prefers-reduced-motion: reduce) {
  .api-config-service-card.service-card,
  .card-content,
  .expand-icon,
  .service-icon,
  .status-tag,
  .quick-actions :deep(.el-button) {
    transition: none !important;
  }

  .expand-enter-active,
  .expand-leave-active {
    transition: opacity 0.1s ease !important;
  }

  .expand-enter-from,
  .expand-leave-to {
    transform: none !important;
  }
}
</style>

<!-- 全局样式：修复浅色主题下 tooltip 的显示问题 -->
<style>
/* API配置区域专用 tooltip 样式 - 浅色主题 */
.api-config-tooltip.el-popper.is-light,
.el-popper.api-config-tooltip.is-light {
  background: #ffffff !important;
  border: 1px solid #e4e7ed !important;
  color: #303133 !important;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1) !important;
  font-size: 12px;
  padding: 8px 12px;
  border-radius: 6px;
}

.api-config-tooltip.el-popper.is-light .el-popper__arrow::before,
.el-popper.api-config-tooltip.is-light .el-popper__arrow::before {
  background: #ffffff !important;
  border-color: #e4e7ed !important;
}

/* 确保箭头颜色正确 */
.api-config-tooltip .el-popper__arrow::before {
  background: #ffffff !important;
  border: 1px solid #e4e7ed !important;
}

/* 暗色主题下的 tooltip */
html.dark .api-config-tooltip.el-popper.is-light,
html.dark .el-popper.api-config-tooltip.is-light,
.dark .api-config-tooltip.el-popper.is-light,
.dark .el-popper.api-config-tooltip.is-light,
[data-theme="dark"] .api-config-tooltip.el-popper.is-light,
[data-theme="dark"] .el-popper.api-config-tooltip.is-light {
  background: #374151 !important;
  border-color: #4b5563 !important;
  color: #f3f4f6 !important;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3) !important;
}

html.dark .api-config-tooltip .el-popper__arrow::before,
.dark .api-config-tooltip .el-popper__arrow::before,
[data-theme="dark"] .api-config-tooltip .el-popper__arrow::before {
  background: #374151 !important;
  border-color: #4b5563 !important;
}
</style>
