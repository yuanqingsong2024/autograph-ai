<template>
  <div class="crawler-section">
    <!-- 区域头部 -->
    <div class="section-header">
      <div class="header-left">
        <div class="section-icon">🕷️</div>
        <div class="header-info">
          <h3 class="section-title">免费爬虫</h3>
          <p class="section-subtitle">无需API密钥，免费采集微博 / 知乎热搜数据</p>
        </div>
      </div>
    </div>

    <!-- 爬虫表格容器 -->
    <div class="crawler-table-wrapper">
      <slot></slot>
    </div>
  </div>
</template>

<script setup>
// 组件无需额外 props 和 emits
</script>

<style scoped>
.crawler-section {
  margin-top: 0;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  padding: 14px 18px;
  min-height: 56px;
  /* D-S6：亮绿渐变（#38ef7d 端）压白字对比不足，改深绿渐变保证白字 ≥4.5:1。 */
  background: linear-gradient(135deg, #0f766e 0%, #0d9488 100%);
  border-radius: 10px;
  color: white;
  box-shadow: 0 3px 12px rgba(17, 153, 142, 0.25);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.section-icon {
  font-size: 28px;
  line-height: 1;
  filter: drop-shadow(0 1px 3px rgba(0, 0, 0, 0.2));
}

.header-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.section-title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
  color: white;
}

.section-subtitle {
  margin: 0;
  font-size: 12px;
  opacity: 0.9;
  color: rgba(255, 255, 255, 0.9);
}

/* 爬虫表格容器 */
.crawler-table-wrapper {
  background: #ffffff;
  border-radius: 10px;
  border: 1px solid #d1d5db;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

/* 确保内部表格与容器边缘对齐 */
.crawler-table-wrapper :deep(.crawler-table-container) {
  margin: 0;
  padding: 0;
}

.crawler-table-wrapper :deep(.el-table) {
  border: none !important;
  border-radius: 0 !important;
}

.crawler-table-wrapper :deep(.el-table::before),
.crawler-table-wrapper :deep(.el-table--border::after) {
  display: none !important;
}

.crawler-table-wrapper :deep(.el-table__inner-wrapper::before) {
  display: none !important;
}

/* 浅色主题优化 - 增强对比度 */
html:not(.dark) .crawler-table-wrapper,
:root:not([data-theme="dark"]) .crawler-table-wrapper {
  background: #ffffff;
  border: 1px solid #d1d5db;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

/* 浅色主题下表格内部样式增强 */
html:not(.dark) .crawler-table-wrapper :deep(.el-table),
:root:not([data-theme="dark"]) .crawler-table-wrapper :deep(.el-table) {
  --el-table-bg-color: #ffffff;
  --el-table-header-bg-color: #f8fafc;
  --el-table-tr-bg-color: #ffffff;
  --el-table-row-hover-bg-color: #f8fafc;
  --el-table-border-color: #e2e8f0;
  --el-table-text-color: #374151;
  --el-table-header-text-color: #1e293b;
}

html:not(.dark) .crawler-table-wrapper :deep(.el-table th),
:root:not([data-theme="dark"]) .crawler-table-wrapper :deep(.el-table th) {
  background-color: #f8fafc !important;
  color: #1e293b !important;
  font-weight: 600;
}

html:not(.dark) .crawler-table-wrapper :deep(.el-table td),
:root:not([data-theme="dark"]) .crawler-table-wrapper :deep(.el-table td) {
  color: #374151 !important;
}

html:not(.dark) .crawler-table-wrapper :deep(.el-table__row:hover > td),
:root:not([data-theme="dark"])
  .crawler-table-wrapper
  :deep(.el-table__row:hover > td) {
  background-color: #f1f5f9 !important;
}

/* 响应式 */
@media (max-width: 768px) {
  .section-header {
    flex-direction: column;
    gap: 16px;
    text-align: center;
    padding: 18px;
  }

  .header-left {
    flex-direction: column;
    gap: 12px;
  }

  .header-actions {
    width: 100%;
  }

  .header-actions .test-all-btn {
    width: 100%;
  }
}

/* 暗色主题 */
html.dark .section-header,
.dark .section-header,
[data-theme="dark"] .section-header {
  box-shadow: 0 4px 20px rgba(17, 153, 142, 0.4);
}

html.dark .crawler-table-wrapper,
.dark .crawler-table-wrapper,
[data-theme="dark"] .crawler-table-wrapper {
  background: #1f2937;
  border-color: #374151;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
}
</style>
