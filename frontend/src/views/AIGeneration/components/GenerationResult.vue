<template>
  <div>
    <!-- 生成进度 -->
    <el-card
      v-if="generating"
      class="modern-card-compact theme-pink"
      shadow="hover"
    >
      <template #header>
        <div class="card-header-compact">
          <div class="header-left">
            <div class="header-icon">
              <el-icon><Loading /></el-icon>
            </div>
            <div>
              <div class="header-title">AI正在生成内容...</div>
            </div>
          </div>
        </div>
      </template>
      <div class="progress-content">
        <div class="progress-wrapper">
          <el-progress
            :percentage="progress"
            :status="status"
            :stroke-width="8"
            :format="(percentage) => `${percentage.toFixed(1)}%`"
          />
          <p class="progress-text">
            {{ progressText || "正在分析数据源并生成内容..." }}
          </p>
        </div>
        <div class="progress-animation">
          <div class="ai-thinking">
            <div class="thinking-dot"></div>
            <div class="thinking-dot"></div>
            <div class="thinking-dot"></div>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 生成结果 -->
    <el-card
      v-if="content"
      class="modern-card-compact theme-green"
      shadow="hover"
    >
      <template #header>
        <div class="card-header-compact">
          <div class="header-left">
            <div class="header-icon">
              <el-icon><Check /></el-icon>
            </div>
            <div>
              <div class="header-title">生成结果</div>
            </div>
            <el-tag type="success" size="small">生成完成</el-tag>
          </div>
          <div class="header-actions">
            <el-button type="info" plain @click="handleToggleVersion">
              <el-icon><Clock /></el-icon>
              版本历史
            </el-button>
            <el-button
              :loading="optimizing"
              type="warning"
              plain
              @click="handleOptimize"
            >
              <el-icon><Refresh /></el-icon>
              优化内容
            </el-button>
            <el-button type="success" plain @click="handleSave">
              <el-icon><Download /></el-icon>
              保存内容
            </el-button>
            <el-button type="primary" plain @click="handleCopy">
              <el-icon><CopyDocument /></el-icon>
              复制内容
            </el-button>
          </div>
        </div>
      </template>

      <div class="result-content">
        <div class="content-preview">
          <div class="content-header">
            <h3 class="content-title">{{ content.title }}</h3>
            <div class="content-meta">
              <el-tag type="info" size="small">{{ contentTypeLabel }}</el-tag>
              <el-tag type="success" size="small">{{ platformLabel }}</el-tag>
            </div>
          </div>
          <div class="content-body" v-html="content.content"></div>
          <div
            v-if="content.tags && content.tags.length > 0"
            class="content-tags"
          >
            <h4 class="tags-title">标签</h4>
            <div class="tags-container">
              <el-tag
                v-for="tag in content.tags"
                :key="tag"
                class="tag-item"
                type="primary"
                effect="plain"
              >
                {{ tag }}
              </el-tag>
            </div>
          </div>
        </div>

        <div class="content-stats">
          <div class="stats-header">
            <h4>内容统计</h4>
          </div>
          <div class="stats-grid">
            <div class="stat-item">
              <div class="stat-icon word-count">
                <el-icon><Document /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">
                  {{ content.wordCount || 0 }}
                </div>
                <div class="stat-label">字数</div>
              </div>
            </div>
            <div class="stat-item">
              <div class="stat-icon quality-score">
                <el-icon><Star /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">
                  {{ content.qualityScore || 0
                  }}<span class="stat-suffix">/100</span>
                </div>
                <div class="stat-label">质量评分</div>
              </div>
            </div>
            <div class="stat-item">
              <div class="stat-icon seo-score">
                <el-icon><TrendCharts /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">
                  {{ content.seoScore || 0
                  }}<span class="stat-suffix">/100</span>
                </div>
                <div class="stat-label">SEO评分</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
/**
 * GenerationResult - AI内容生成结果展示组件
 *
 * @component
 * @example
 * <GenerationResult
 *   :content="generatedContent"
 *   :generating="generating"
 *   :progress="progress"
 *   @save="handleSave"
 *   @copy="handleCopy"
 * />
 */
import {
  Loading,
  Check,
  Clock,
  Refresh,
  Download,
  CopyDocument,
  Document,
  Star,
  TrendCharts,
} from "@element-plus/icons-vue";

/**
 * Props定义
 */
const props = defineProps({
  /** 生成的内容 */
  content: {
    type: Object,
    default: null,
  },
  /** 是否正在生成 */
  generating: {
    type: Boolean,
    default: false,
  },
  /** 是否正在优化 */
  optimizing: {
    type: Boolean,
    default: false,
  },
  /** 生成进度 */
  progress: {
    type: Number,
    default: 0,
  },
  /** 进度状态 */
  status: {
    type: String,
    default: "",
  },
  /** 进度文本 */
  progressText: {
    type: String,
    default: "",
  },
  /** 内容类型标签 */
  contentTypeLabel: {
    type: String,
    default: "",
  },
  /** 平台标签 */
  platformLabel: {
    type: String,
    default: "",
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 保存内容 */
  save: () => true,
  /** 复制内容 */
  copy: () => true,
  /** 优化内容 */
  optimize: () => true,
  /** 切换版本历史 */
  "toggle-version": () => true,
});

/**
 * 处理保存
 */
const handleSave = () => {
  emit("save");
};

/**
 * 处理复制
 */
const handleCopy = () => {
  emit("copy");
};

/**
 * 处理优化
 */
const handleOptimize = () => {
  emit("optimize");
};

/**
 * 处理切换版本历史
 */
const handleToggleVersion = () => {
  emit("toggle-version");
};
</script>

<style scoped>
.progress-content {
  display: flex;
  align-items: center;
  gap: 40px;
  padding: 20px;
}

.progress-wrapper {
  flex: 1;
}

.progress-text {
  margin-top: 16px;
  text-align: center;
  color: var(--el-text-color-secondary);
  font-size: 14px;
}

.progress-animation {
  display: flex;
  justify-content: center;
  align-items: center;
}

.ai-thinking {
  display: flex;
  gap: 8px;
}

.thinking-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: var(--el-color-primary);
  animation: thinking 1.4s infinite ease-in-out both;
}

.thinking-dot:nth-child(1) {
  animation-delay: -0.32s;
}

.thinking-dot:nth-child(2) {
  animation-delay: -0.16s;
}

@keyframes thinking {
  0%,
  80%,
  100% {
    transform: scale(0);
    opacity: 0.5;
  }
  40% {
    transform: scale(1);
    opacity: 1;
  }
}

.result-content {
  display: grid;
  grid-template-columns: 1fr 300px;
  gap: 24px;
}

.content-preview {
  min-height: 400px;
}

.content-header {
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--el-border-color-light);
}

.content-title {
  margin: 0 0 12px 0;
  font-size: 24px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.content-meta {
  display: flex;
  gap: 8px;
}

.content-body {
  line-height: 1.8;
  color: var(--el-text-color-regular);
  font-size: 15px;
}

.content-body :deep(h2) {
  margin: 24px 0 16px 0;
  font-size: 20px;
  font-weight: 600;
}

.content-body :deep(h3) {
  margin: 20px 0 12px 0;
  font-size: 18px;
  font-weight: 600;
}

.content-body :deep(p) {
  margin: 12px 0;
}

.content-body :deep(ul),
.content-body :deep(ol) {
  margin: 12px 0;
  padding-left: 24px;
}

.content-body :deep(li) {
  margin: 8px 0;
}

.content-tags {
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid var(--el-border-color-light);
}

.tags-title {
  margin: 0 0 12px 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.tags-container {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.tag-item {
  cursor: default;
}

.content-stats {
  background: var(--el-fill-color-light);
  border-radius: 8px;
  padding: 20px;
}

.stats-header h4 {
  margin: 0 0 16px 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.stats-grid {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: var(--el-bg-color);
  border-radius: 8px;
  transition: all 0.3s ease;
}

.stat-item:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.stat-icon {
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  font-size: 24px;
}

.stat-icon.word-count {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.stat-icon.quality-score {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
}

.stat-icon.seo-score {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: white;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: var(--el-text-color-primary);
  line-height: 1;
  margin-bottom: 4px;
}

.stat-suffix {
  font-size: 14px;
  font-weight: 400;
  color: var(--el-text-color-secondary);
}

.stat-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

@media (max-width: 1200px) {
  .result-content {
    grid-template-columns: 1fr;
  }

  .content-stats {
    order: -1;
  }

  .stats-grid {
    flex-direction: row;
    flex-wrap: wrap;
  }

  .stat-item {
    flex: 1;
    min-width: 150px;
  }
}
</style>
