<template>
  <!-- 紧凑模式 - 内联布局，限制高度 -->
  <div v-if="info && compact" class="platform-info-compact-panel">
    <div class="compact-header">
      <el-icon class="compact-icon"><InfoFilled /></el-icon>
      <span class="compact-title">{{ info.name }}</span>
    </div>
    <p class="compact-description">{{ info.description }}</p>
    <div v-if="hasAnyLink" class="compact-links">
      <a
        v-if="info.officialWebsite"
        :href="info.officialWebsite"
        target="_blank"
        rel="noopener noreferrer"
        class="compact-link"
        @click.stop
      >
        <el-icon><Link /></el-icon>
        <span>官网</span>
      </a>
      <a
        v-if="info.apiKeyUrl"
        :href="info.apiKeyUrl"
        target="_blank"
        rel="noopener noreferrer"
        class="compact-link primary"
        @click.stop
      >
        <el-icon><Key /></el-icon>
        <span>获取密钥</span>
      </a>
      <a
        v-if="info.documentationUrl"
        :href="info.documentationUrl"
        target="_blank"
        rel="noopener noreferrer"
        class="compact-link"
        @click.stop
      >
        <el-icon><Document /></el-icon>
        <span>文档</span>
      </a>
    </div>
  </div>

  <!-- 标准模式 - 可折叠面板 -->
  <el-collapse
    v-else-if="info"
    v-model="activeNames"
    class="platform-info-panel"
  >
    <el-collapse-item name="platform-info">
      <template #title>
        <div class="panel-title">
          <el-icon><InfoFilled /></el-icon>
          <span>{{ info.name }} 平台信息</span>
        </div>
      </template>

      <!-- 平台描述 -->
      <div class="info-section">
        <p class="description">{{ info.description }}</p>
      </div>

      <!-- 快速链接 -->
      <div v-if="hasAnyLink" class="info-section">
        <div class="section-title">快速链接</div>
        <div class="links-grid">
          <a
            v-if="info.officialWebsite"
            :href="info.officialWebsite"
            target="_blank"
            rel="noopener noreferrer"
            class="info-link"
            @click.stop
          >
            <el-icon><Link /></el-icon>
            <span>访问官网</span>
          </a>
          <a
            v-if="info.apiKeyUrl"
            :href="info.apiKeyUrl"
            target="_blank"
            rel="noopener noreferrer"
            class="info-link primary"
            @click.stop
          >
            <el-icon><Key /></el-icon>
            <span>获取API密钥</span>
          </a>
          <a
            v-if="info.documentationUrl"
            :href="info.documentationUrl"
            target="_blank"
            rel="noopener noreferrer"
            class="info-link"
            @click.stop
          >
            <el-icon><Document /></el-icon>
            <span>查看API文档</span>
          </a>
        </div>
      </div>

      <!-- 主要特点 -->
      <div
        v-if="info.features && info.features.length > 0"
        class="info-section"
      >
        <div class="section-title">主要特点</div>
        <ul class="features-list">
          <li v-for="(feature, index) in info.features" :key="index">
            <el-icon><Check /></el-icon>
            <span>{{ feature }}</span>
          </li>
        </ul>
      </div>
    </el-collapse-item>
  </el-collapse>
</template>

<script setup>
import { ref, computed } from "vue";
import {
  InfoFilled,
  Link,
  Key,
  Document,
  Check,
} from "@element-plus/icons-vue";
import {
  getPlatformInfo,
  defaultPlatformInfo,
} from "@/config/platformInfoConfig";

// Props definition
const props = defineProps({
  provider: {
    type: String,
    required: true,
  },
  platformInfo: {
    type: Object,
    default: null,
  },
  // 紧凑模式 - 用于弹窗内的内联显示
  compact: {
    type: Boolean,
    default: false,
  },
});

// Collapse panel state - default expanded
const activeNames = ref(["platform-info"]);

// Computed property to get platform information
const info = computed(() => {
  // Use custom platformInfo if provided, otherwise get from config
  if (props.platformInfo) {
    return props.platformInfo;
  }

  // Get platform info from config based on provider
  const platformInfo = getPlatformInfo(props.provider);

  // Return platform info or default info if not found
  return platformInfo || defaultPlatformInfo;
});

// Check if any link is available
const hasAnyLink = computed(() => {
  return (
    info.value.officialWebsite ||
    info.value.apiKeyUrl ||
    info.value.documentationUrl
  );
});
</script>

<style scoped>
/* ==================== 紧凑模式样式 ==================== */
.platform-info-compact-panel {
  max-height: 80px;
  overflow: hidden;
  padding: 10px 12px;
  background-color: var(--el-fill-color-light);
  border-radius: 6px;
  border: 1px solid var(--el-border-color-light);
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.compact-header {
  display: flex;
  align-items: center;
  gap: 6px;
}

.compact-icon {
  font-size: 14px;
  color: var(--el-color-primary);
  flex-shrink: 0;
}

.compact-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.compact-description {
  margin: 0;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 1;
  -webkit-box-orient: vertical;
}

.compact-links {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.compact-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  font-size: 11px;
  color: var(--el-text-color-regular);
  background-color: var(--el-fill-color-blank);
  border: 1px solid var(--el-border-color);
  border-radius: 4px;
  text-decoration: none;
  transition: all 0.2s ease;
  cursor: pointer;
}

.compact-link:hover {
  color: var(--el-color-primary);
  border-color: var(--el-color-primary);
  background-color: var(--el-color-primary-light-9);
}

.compact-link.primary {
  color: var(--el-color-white);
  background-color: var(--el-color-primary);
  border-color: var(--el-color-primary);
}

.compact-link.primary:hover {
  background-color: var(--el-color-primary-light-3);
  border-color: var(--el-color-primary-light-3);
  color: var(--el-color-white);
}

.compact-link .el-icon {
  font-size: 12px;
}

/* 暗色主题 - 紧凑模式 */
.dark .platform-info-compact-panel {
  background-color: #1f2937;
  border-color: #374151;
}

.dark .compact-title {
  color: #f3f4f6;
}

.dark .compact-description {
  color: #9ca3af;
}

.dark .compact-link {
  background-color: #374151;
  border-color: #4b5563;
  color: #e5e7eb;
}

.dark .compact-link:hover {
  background-color: rgba(102, 126, 234, 0.15);
  border-color: var(--el-color-primary);
  color: var(--el-color-primary-light-3);
}

.dark .compact-link.primary {
  background-color: var(--el-color-primary);
  border-color: var(--el-color-primary);
  color: #ffffff;
}

.dark .compact-link.primary:hover {
  background-color: var(--el-color-primary-light-3);
  border-color: var(--el-color-primary-light-3);
}

/* ==================== 基础样式 ==================== */
.platform-info-panel {
  margin: 16px 0;
  background-color: var(--el-fill-color-light);
  border-radius: 8px;
  border: 1px solid var(--el-border-color-light);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: hidden;
}

.platform-info-panel:hover {
  border-color: var(--el-color-primary-light-5);
  box-shadow: 0 2px 12px rgba(102, 126, 234, 0.08);
}

/* ==================== 面板标题 ==================== */
.panel-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
  color: var(--el-text-color-primary);
  transition: color 0.3s ease;
}

.panel-title .el-icon {
  font-size: 18px;
  color: var(--el-color-primary);
  transition: transform 0.3s cubic-bezier(0.68, -0.55, 0.265, 1.55);
}

.platform-info-panel:hover .panel-title .el-icon {
  transform: scale(1.1) rotate(5deg);
}

/* ==================== 信息区块 ==================== */
.info-section {
  margin-bottom: 16px;
  animation: fadeInUp 0.4s ease-out;
}

.info-section:last-child {
  margin-bottom: 0;
}

/* ==================== 描述区域 ==================== */
.description {
  margin: 0;
  padding: 12px 16px;
  background-color: var(--el-fill-color-lighter);
  border-radius: 6px;
  border-left: 3px solid var(--el-color-primary-light-5);
  line-height: 1.6;
  color: var(--el-text-color-regular);
  font-size: 14px;
  transition: all 0.3s ease;
}

.description:hover {
  background-color: var(--el-fill-color-light);
  border-left-color: var(--el-color-primary);
}

/* ==================== 区块标题 ==================== */
.section-title {
  font-weight: 600;
  color: var(--el-text-color-primary);
  margin-bottom: 12px;
  font-size: 14px;
  padding-left: 8px;
  border-left: 3px solid var(--el-color-primary);
  transition: all 0.3s ease;
}

/* ==================== 链接网格 ==================== */
.links-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

/* ==================== 链接按钮 ==================== */
.info-link {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 10px 16px;
  background-color: var(--el-fill-color-blank);
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  color: var(--el-text-color-regular);
  text-decoration: none;
  font-size: 14px;
  font-weight: 500;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  overflow: hidden;
}

/* 链接按钮悬停效果 */
.info-link::before {
  content: "";
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(
    90deg,
    transparent,
    rgba(102, 126, 234, 0.1),
    transparent
  );
  transition: left 0.5s ease;
}

.info-link:hover::before {
  left: 100%;
}

.info-link:hover {
  background-color: var(--el-color-primary-light-9);
  border-color: var(--el-color-primary);
  color: var(--el-color-primary);
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.2);
}

.info-link:active {
  transform: translateY(0);
  box-shadow: 0 2px 6px rgba(102, 126, 234, 0.15);
}

/* 主要链接按钮样式 */
.info-link.primary {
  background: linear-gradient(
    135deg,
    var(--el-color-primary) 0%,
    var(--el-color-primary-dark-2) 100%
  );
  border-color: var(--el-color-primary);
  color: #ffffff;
  font-weight: 600;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.25);
}

.info-link.primary::before {
  background: linear-gradient(
    90deg,
    transparent,
    rgba(255, 255, 255, 0.2),
    transparent
  );
}

.info-link.primary:hover {
  background: linear-gradient(
    135deg,
    var(--el-color-primary-light-3) 0%,
    var(--el-color-primary) 100%
  );
  border-color: var(--el-color-primary-light-3);
  color: #ffffff;
  box-shadow: 0 6px 16px rgba(102, 126, 234, 0.35);
  transform: translateY(-3px);
}

.info-link.primary:active {
  transform: translateY(-1px);
  box-shadow: 0 3px 10px rgba(102, 126, 234, 0.3);
}

.info-link .el-icon {
  font-size: 16px;
  transition: transform 0.3s ease;
}

.info-link:hover .el-icon {
  transform: scale(1.15);
}

/* ==================== 特点列表 ==================== */
.features-list {
  list-style: none;
  padding: 0;
  margin: 0;
}

.features-list li {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 0;
  color: var(--el-text-color-regular);
  font-size: 14px;
  transition: all 0.3s ease;
  animation: fadeInLeft 0.4s ease-out;
  animation-fill-mode: both;
}

.features-list li:nth-child(1) {
  animation-delay: 0.1s;
}
.features-list li:nth-child(2) {
  animation-delay: 0.2s;
}
.features-list li:nth-child(3) {
  animation-delay: 0.3s;
}
.features-list li:nth-child(4) {
  animation-delay: 0.4s;
}

.features-list li:hover {
  padding-left: 4px;
  color: var(--el-text-color-primary);
}

.features-list li .el-icon {
  font-size: 16px;
  color: var(--el-color-success);
  flex-shrink: 0;
  transition: transform 0.3s cubic-bezier(0.68, -0.55, 0.265, 1.55);
}

.features-list li:hover .el-icon {
  transform: scale(1.2) rotate(360deg);
}

/* ==================== 折叠面板样式 ==================== */
:deep(.el-collapse-item__header) {
  background-color: transparent;
  border-bottom: 1px solid var(--el-border-color-light);
  padding: 16px;
  transition: all 0.3s ease;
}

:deep(.el-collapse-item__header:hover) {
  background-color: var(--el-fill-color-lighter);
}

:deep(.el-collapse-item__arrow) {
  transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

:deep(.el-collapse-item__wrap) {
  background-color: transparent;
  border-bottom: none;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

:deep(.el-collapse-item__content) {
  padding: 16px;
}

/* ==================== 动画定义 ==================== */
@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes fadeInLeft {
  from {
    opacity: 0;
    transform: translateX(-10px);
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
}

/* ==================== 响应式设计 ==================== */
@media (max-width: 768px) {
  .links-grid {
    grid-template-columns: 1fr;
  }

  .info-link {
    padding: 12px 16px;
  }

  .description {
    font-size: 13px;
    padding: 10px 14px;
  }

  .features-list li {
    font-size: 13px;
  }

  .platform-info-panel {
    margin: 12px 0;
  }
}

/* ==================== 暗色主题适配 ==================== */

/* 使用媒体查询检测系统主题 */
@media (prefers-color-scheme: dark) {
  .platform-info-panel {
    background-color: #1f2937;
    border-color: #374151;
  }

  .platform-info-panel:hover {
    border-color: var(--el-color-primary);
    box-shadow: 0 2px 12px rgba(102, 126, 234, 0.15);
  }

  .description {
    background-color: #374151;
    border-left-color: var(--el-color-primary-light-3);
    color: #e5e7eb;
  }

  .description:hover {
    background-color: #4b5563;
  }

  .section-title {
    color: #f3f4f6;
  }

  .info-link {
    background-color: #374151;
    border-color: #4b5563;
    color: #e5e7eb;
  }

  .info-link:hover {
    background-color: rgba(102, 126, 234, 0.15);
    border-color: var(--el-color-primary);
    color: var(--el-color-primary-light-3);
    box-shadow: 0 4px 12px rgba(102, 126, 234, 0.25);
  }

  .info-link.primary {
    background: linear-gradient(
      135deg,
      var(--el-color-primary) 0%,
      var(--el-color-primary-dark-2) 100%
    );
    color: #ffffff;
    box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
  }

  .info-link.primary:hover {
    box-shadow: 0 6px 16px rgba(102, 126, 234, 0.4);
  }

  .features-list li {
    color: #e5e7eb;
  }

  .features-list li:hover {
    color: #f3f4f6;
  }

  :deep(.el-collapse-item__header) {
    border-bottom-color: #374151;
  }

  :deep(.el-collapse-item__header:hover) {
    background-color: #374151;
  }
}

/* 显式暗色主题类支持 */
.dark .platform-info-panel {
  background-color: #1f2937 !important;
  border-color: #374151 !important;
}

.dark .platform-info-panel:hover {
  border-color: var(--el-color-primary) !important;
  box-shadow: 0 2px 12px rgba(102, 126, 234, 0.15) !important;
}

.dark .description {
  background-color: #374151 !important;
  border-left-color: var(--el-color-primary-light-3) !important;
  color: #e5e7eb !important;
}

.dark .description:hover {
  background-color: #4b5563 !important;
}

.dark .section-title {
  color: #f3f4f6 !important;
}

.dark .panel-title {
  color: #f3f4f6 !important;
}

.dark .info-link {
  background-color: #374151 !important;
  border-color: #4b5563 !important;
  color: #e5e7eb !important;
}

.dark .info-link:hover {
  background-color: rgba(102, 126, 234, 0.15) !important;
  border-color: var(--el-color-primary) !important;
  color: var(--el-color-primary-light-3) !important;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.25) !important;
}

.dark .info-link.primary {
  background: linear-gradient(
    135deg,
    var(--el-color-primary) 0%,
    var(--el-color-primary-dark-2) 100%
  ) !important;
  color: #ffffff !important;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3) !important;
}

.dark .info-link.primary:hover {
  background: linear-gradient(
    135deg,
    var(--el-color-primary-light-3) 0%,
    var(--el-color-primary) 100%
  ) !important;
  box-shadow: 0 6px 16px rgba(102, 126, 234, 0.4) !important;
}

.dark .features-list li {
  color: #e5e7eb !important;
}

.dark .features-list li:hover {
  color: #f3f4f6 !important;
}

.dark :deep(.el-collapse-item__header) {
  border-bottom-color: #374151 !important;
  color: #f3f4f6 !important;
}

.dark :deep(.el-collapse-item__header:hover) {
  background-color: #374151 !important;
}

.dark :deep(.el-collapse-item__content) {
  color: #e5e7eb !important;
}

/* ==================== 打印样式 ==================== */
@media print {
  .platform-info-panel {
    box-shadow: none;
    border: 1px solid #ddd;
  }

  .info-link {
    color: #000 !important;
    text-decoration: underline;
  }

  .info-link::before {
    display: none;
  }
}

/* ==================== 无障碍优化 ==================== */
.info-link:focus-visible {
  outline: 2px solid var(--el-color-primary);
  outline-offset: 2px;
}

.dark .info-link:focus-visible {
  outline-color: var(--el-color-primary-light-3);
}

/* ==================== 性能优化 ==================== */
.platform-info-panel,
.info-link,
.description,
.features-list li {
  will-change: transform;
}

/* 减少动画以提升性能 */
@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}
</style>
