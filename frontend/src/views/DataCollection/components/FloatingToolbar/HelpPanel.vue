<template>
  <div class="help-panel">
    <!-- 帮助项目列表（折叠面板形式） -->
    <el-collapse v-model="activeNames" class="help-collapse">
      <!-- 数据采集使用说明 -->
      <el-collapse-item name="usage-guide">
        <template #title>
          <div class="collapse-title">
            <el-icon class="title-icon"><Document /></el-icon>
            <span>数据采集使用说明</span>
          </div>
        </template>
        <div class="collapse-content">
          <div class="help-section">
            <h4 class="section-title">基本操作</h4>
            <ul class="help-list">
              <li>选择目标平台（微博、知乎、抖音等）</li>
              <li>输入关键词或话题进行搜索</li>
              <li>设置采集数量</li>
              <li>点击"开始采集"按钮执行任务</li>
            </ul>
          </div>
        </div>
      </el-collapse-item>

      <!-- 热门话题功能 -->
      <el-collapse-item name="hot-topics">
        <template #title>
          <div class="collapse-title">
            <el-icon class="title-icon"><TrendCharts /></el-icon>
            <span>热门话题功能</span>
          </div>
        </template>
        <div class="collapse-content">
          <div class="help-section">
            <ul class="help-list">
              <li>点击工具栏"热门话题"按钮查看实时热点</li>
              <li>支持按平台筛选话题</li>
              <li>点击话题可快速填充到采集表单</li>
              <li>热度指数实时更新，把握最新趋势</li>
            </ul>
          </div>
        </div>
      </el-collapse-item>

      <!-- 常见问题解答 -->
      <el-collapse-item name="faq">
        <template #title>
          <div class="collapse-title">
            <el-icon class="title-icon"><QuestionFilled /></el-icon>
            <span>常见问题解答</span>
          </div>
        </template>
        <div class="collapse-content">
          <div class="faq-item">
            <div class="faq-question">Q: 采集失败怎么办？</div>
            <div class="faq-answer">
              A:
              请检查网络连接，确认API配置正确。可能是目标平台限制，建议稍后重试。
            </div>
          </div>
          <div class="faq-item">
            <div class="faq-question">Q: 采集的数据保存在哪里？</div>
            <div class="faq-answer">
              A:
              采集的数据会保存到内容库中，您可以在"内容库"页面查看、编辑和管理所有采集的内容。
            </div>
          </div>
          <div class="faq-item">
            <div class="faq-question">Q: 支持哪些平台？</div>
            <div class="faq-answer">
              A: 目前支持微博、知乎、抖音、IT之家、少数派、虎嗅等主流平台。
            </div>
          </div>
        </div>
      </el-collapse-item>
    </el-collapse>

    <!-- 底部链接 -->
    <div class="help-footer">
      <a href="javascript:void(0)" class="footer-link" @click="handleFeedback">
        <el-icon><ChatDotRound /></el-icon>
        <span>问题反馈</span>
      </a>
    </div>
  </div>
</template>

<script setup>
/**
 * HelpPanel - 帮助文档面板组件
 *
 * 数据采集页面浮动工具栏的帮助文档面板
 */

import { ref } from "vue";
import { ElMessage } from "element-plus";
import {
  Document,
  TrendCharts,
  QuestionFilled,
  ChatDotRound,
} from "@element-plus/icons-vue";

const emit = defineEmits(["close-panel"]);

// 当前展开的折叠面板
const activeNames = ref(["usage-guide"]);

/**
 * 处理问题反馈点击
 */
const handleFeedback = () => {
  ElMessage.info("反馈功能开发中，敬请期待");
};
</script>

<style scoped>
.help-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 折叠面板样式 */
.help-collapse {
  border: none;
  --el-collapse-header-height: auto;
}

.help-collapse :deep(.el-collapse-item) {
  margin-bottom: 8px;
  border: 1px solid rgba(0, 0, 0, 0.06);
  border-radius: 10px;
  overflow: hidden;
  background: rgba(0, 0, 0, 0.02);
  transition: all 0.2s ease;
}

.help-collapse :deep(.el-collapse-item:hover) {
  border-color: rgba(0, 0, 0, 0.1);
  background: rgba(0, 0, 0, 0.03);
}

.help-collapse :deep(.el-collapse-item.is-active) {
  border-color: rgba(64, 158, 255, 0.3);
  background: rgba(64, 158, 255, 0.04);
}

.help-collapse :deep(.el-collapse-item__header) {
  padding: 12px 14px;
  background: transparent;
  border-bottom: none;
  height: auto;
  line-height: 1.4;
  font-size: 13px;
}

.help-collapse :deep(.el-collapse-item__header.is-active) {
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);
}

.help-collapse :deep(.el-collapse-item__wrap) {
  background: transparent;
  border-top: none;
}

.help-collapse :deep(.el-collapse-item__content) {
  padding: 0;
}

.help-collapse :deep(.el-collapse-item__arrow) {
  color: var(--color-text-secondary, #909399);
  font-size: 12px;
}

/* 折叠面板标题 */
.collapse-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
  color: var(--color-text-primary, #303133);
}

.title-icon {
  font-size: 15px;
  color: var(--el-color-primary, #409eff);
}

/* 折叠面板内容 */
.collapse-content {
  padding: 12px 14px;
}

/* 帮助区块 */
.help-section {
  margin-bottom: 12px;
}

.help-section:last-child {
  margin-bottom: 0;
}

.section-title {
  margin: 0 0 8px;
  font-size: 12px;
  font-weight: 600;
  color: var(--color-text-primary, #303133);
}

/* 帮助列表 */
.help-list {
  margin: 0;
  padding-left: 16px;
  font-size: 12px;
  color: var(--color-text-secondary, #606266);
  line-height: 1.8;
}

.help-list li {
  margin-bottom: 4px;
}

.help-list li:last-child {
  margin-bottom: 0;
}

/* FAQ 样式 */
.faq-item {
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px dashed rgba(0, 0, 0, 0.06);
}

.faq-item:last-child {
  margin-bottom: 0;
  padding-bottom: 0;
  border-bottom: none;
}

.faq-question {
  font-size: 12px;
  font-weight: 600;
  color: var(--el-color-primary, #409eff);
  margin-bottom: 6px;
}

.faq-answer {
  font-size: 12px;
  color: var(--color-text-secondary, #606266);
  line-height: 1.6;
}

/* 底部链接 */
.help-footer {
  padding-top: 12px;
  border-top: 1px solid rgba(0, 0, 0, 0.06);
  text-align: center;
}

.footer-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  background: rgba(64, 158, 255, 0.08);
  border: 1px solid rgba(64, 158, 255, 0.2);
  border-radius: 8px;
  color: var(--el-color-primary, #409eff);
  font-size: 12px;
  font-weight: 500;
  text-decoration: none;
  cursor: pointer;
  transition: all 0.2s ease;
}

.footer-link:hover {
  background: rgba(64, 158, 255, 0.12);
  border-color: rgba(64, 158, 255, 0.3);
}

.footer-link .el-icon {
  font-size: 14px;
}

/* ==================== 暗色主题 ==================== */

:global(.dark) .help-collapse :deep(.el-collapse-item) {
  background: rgba(255, 255, 255, 0.03);
  border-color: rgba(255, 255, 255, 0.08);
}

:global(.dark) .help-collapse :deep(.el-collapse-item:hover) {
  background: rgba(255, 255, 255, 0.05);
  border-color: rgba(255, 255, 255, 0.12);
}

:global(.dark) .help-collapse :deep(.el-collapse-item.is-active) {
  background: rgba(64, 158, 255, 0.08);
  border-color: rgba(64, 158, 255, 0.35);
}

:global(.dark) .help-collapse :deep(.el-collapse-item__header.is-active) {
  border-bottom-color: rgba(255, 255, 255, 0.08);
}

:global(.dark) .help-collapse :deep(.el-collapse-item__arrow) {
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .collapse-title {
  color: var(--color-text-primary, #e5eaf3);
}

:global(.dark) .section-title {
  color: var(--color-text-primary, #e5eaf3);
}

:global(.dark) .help-list {
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .faq-item {
  border-bottom-color: rgba(255, 255, 255, 0.08);
}

:global(.dark) .faq-answer {
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .help-footer {
  border-top-color: rgba(255, 255, 255, 0.08);
}

:global(.dark) .footer-link {
  background: rgba(64, 158, 255, 0.12);
  border-color: rgba(64, 158, 255, 0.25);
}

:global(.dark) .footer-link:hover {
  background: rgba(64, 158, 255, 0.18);
  border-color: rgba(64, 158, 255, 0.35);
}
</style>
