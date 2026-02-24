<template>
  <div class="keyword-match-badge" :class="{ 'is-fallback': isFallback }">
    <!-- 关键词匹配标签 -->
    <template v-if="hasMatchedKeywords">
      <el-tag
        v-for="keyword in displayedKeywords"
        :key="keyword"
        size="small"
        type="success"
        effect="light"
        class="keyword-tag"
      >
        <el-icon class="tag-icon"><Search /></el-icon>
        {{ keyword }}
      </el-tag>
      <el-tag
        v-if="remainingCount > 0"
        size="small"
        type="info"
        effect="light"
        class="keyword-tag more-tag"
      >
        +{{ remainingCount }}
      </el-tag>
    </template>

    <!-- 热门话题标签（降级结果） -->
    <template v-else-if="isFallback">
      <el-tag
        size="small"
        type="warning"
        effect="light"
        class="keyword-tag fallback-tag"
      >
        <el-icon class="tag-icon"><TrendCharts /></el-icon>
        热门话题
      </el-tag>
      <el-tooltip
        v-if="fallbackReason"
        :content="fallbackReason"
        placement="top"
      >
        <el-icon class="info-icon"><InfoFilled /></el-icon>
      </el-tooltip>
    </template>

    <!-- 相关度评分 -->
    <div
      v-if="showRelevanceScore && relevanceScore > 0"
      class="relevance-score"
    >
      <el-tooltip
        :content="`相关度: ${Math.round(relevanceScore * 100)}%`"
        placement="top"
      >
        <div class="score-bar">
          <div
            class="score-fill"
            :style="{ width: `${relevanceScore * 100}%` }"
            :class="scoreClass"
          ></div>
        </div>
      </el-tooltip>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { Search, TrendCharts, InfoFilled } from "@element-plus/icons-vue";

/**
 * KeywordMatchBadge - 关键词匹配标签组件
 *
 * 显示采集结果与关键词的匹配情况：
 * - 如果结果与搜索关键词匹配，显示匹配的关键词标签
 * - 如果不匹配（降级结果），显示"热门话题"标签
 * - 支持显示相关度评分
 *
 * Requirements: 1.2, 1.3
 */
const props = defineProps({
  /** 搜索的关键词列表 */
  keywords: {
    type: Array,
    default: () => [],
  },
  /** 匹配到的关键词列表 */
  matchedKeywords: {
    type: Array,
    default: () => [],
  },
  /** 是否为降级结果（热门话题） */
  isFallback: {
    type: Boolean,
    default: false,
  },
  /** 降级原因 */
  fallbackReason: {
    type: String,
    default: "",
  },
  /** 相关度评分 (0-1) */
  relevanceScore: {
    type: Number,
    default: 0,
  },
  /** 是否显示相关度评分 */
  showRelevanceScore: {
    type: Boolean,
    default: true,
  },
  /** 最大显示的关键词数量 */
  maxDisplayKeywords: {
    type: Number,
    default: 3,
  },
});

// 是否有匹配的关键词
const hasMatchedKeywords = computed(() => {
  return props.matchedKeywords && props.matchedKeywords.length > 0;
});

// 显示的关键词（限制数量）
const displayedKeywords = computed(() => {
  if (!props.matchedKeywords) return [];
  return props.matchedKeywords.slice(0, props.maxDisplayKeywords);
});

// 剩余未显示的关键词数量
const remainingCount = computed(() => {
  if (!props.matchedKeywords) return 0;
  return Math.max(0, props.matchedKeywords.length - props.maxDisplayKeywords);
});

// 相关度评分样式类
const scoreClass = computed(() => {
  if (props.relevanceScore >= 0.7) return "high";
  if (props.relevanceScore >= 0.4) return "medium";
  return "low";
});
</script>

<style scoped>
.keyword-match-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
}

.keyword-tag {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  font-size: 12px;
  border-radius: 4px;
}

.tag-icon {
  font-size: 12px;
}

.more-tag {
  cursor: default;
}

.fallback-tag {
  background-color: var(--el-color-warning-light-9);
  border-color: var(--el-color-warning-light-5);
  color: var(--el-color-warning);
}

.info-icon {
  font-size: 14px;
  color: var(--el-color-info);
  cursor: help;
  margin-left: 2px;
}

.relevance-score {
  margin-left: 8px;
}

.score-bar {
  width: 40px;
  height: 4px;
  background-color: var(--el-fill-color-light);
  border-radius: 2px;
  overflow: hidden;
}

.score-fill {
  height: 100%;
  border-radius: 2px;
  transition: width 0.3s ease;
}

.score-fill.high {
  background-color: var(--el-color-success);
}

.score-fill.medium {
  background-color: var(--el-color-warning);
}

.score-fill.low {
  background-color: var(--el-color-danger);
}

/* 暗色主题适配 */
:root[data-theme="dark"] .keyword-match-badge {
  .keyword-tag {
    background-color: var(--el-fill-color-darker);
  }

  .fallback-tag {
    background-color: rgba(230, 162, 60, 0.1);
    border-color: rgba(230, 162, 60, 0.3);
  }

  .score-bar {
    background-color: var(--el-fill-color-darker);
  }
}
</style>
