<template>
  <div class="recommendation-panel">
    <el-card class="panel-card">
      <template #header>
        <div class="unified-card-header gradient-info">
          <h3 class="header-title">
            <el-icon><TrendCharts /></el-icon>
            {{ title }}
          </h3>
          <div class="header-actions">
            <el-button
              size="small"
              :icon="Refresh"
              :loading="loading"
              @click="refreshRecommendations"
            >
              刷新
            </el-button>
          </div>
        </div>
      </template>

      <!-- 分类筛选 - 紧凑版 -->
      <div v-if="showFilters" class="filter-section filter-section-compact">
        <el-select
          v-model="selectedCategory"
          placeholder="选择分类"
          clearable
          size="small"
          style="width: 100%"
          @change="loadRecommendations"
        >
          <el-option
            v-for="cat in categories"
            :key="cat.value"
            :label="cat.label"
            :value="cat.value"
          />
        </el-select>
      </div>

      <!-- 推荐列表 -->
      <div v-loading="loading" class="recommendations-list">
        <div
          v-for="topic in topics"
          :key="topic.id"
          class="topic-item topic-item-compact"
          @click="handleTopicClick(topic)"
        >
          <!-- 标题行 - 紧凑版 -->
          <div class="topic-title-row">
            <h4 class="topic-title">
              {{ topic.title }}
              <el-tag
                v-if="topic.trend === 'up'"
                type="danger"
                size="small"
                effect="dark"
              >
                🔥
              </el-tag>
              <el-tag
                v-else-if="topic.trend === 'new'"
                type="warning"
                size="small"
              >
                ✨
              </el-tag>
            </h4>
          </div>

          <!-- 元数据行 - 紧凑版 -->
          <div class="topic-meta topic-meta-compact">
            <span class="heat-index">
              <el-icon><Sunny /></el-icon>
              {{ topic.heat_index }}
            </span>
            <span class="category">
              <el-icon><Collection /></el-icon>
              {{ topic.category }}
            </span>
          </div>

          <!-- 描述 - 紧凑版 -->
          <p
            v-if="topic.description"
            class="topic-description topic-description-compact"
          >
            {{ topic.description }}
          </p>

          <!-- 标签 - 紧凑版 -->
          <div
            v-if="topic.keywords && topic.keywords.length > 0"
            class="topic-tags topic-tags-compact"
          >
            <el-tag
              v-for="keyword in topic.keywords.slice(0, 3)"
              :key="keyword"
              size="small"
              type="info"
            >
              {{ keyword }}
            </el-tag>
          </div>

          <!-- 操作按钮 - 紧凑版 -->
          <div class="topic-actions topic-actions-compact">
            <el-button
              size="small"
              type="primary"
              @click.stop="handleUseTopic(topic)"
            >
              使用
            </el-button>
            <el-button size="small" @click.stop="handleDismiss(topic)">
              忽略
            </el-button>
          </div>
        </div>

        <!-- 空状态 -->
        <el-empty
          v-if="!loading && topics.length === 0"
          description="暂无推荐内容"
          :image-size="100"
        >
          <el-button type="primary" @click="refreshRecommendations">
            获取推荐
          </el-button>
        </el-empty>
      </div>

      <!-- 加载更多 -->
      <div v-if="topics.length > 0 && !loading" class="load-more">
        <el-button
          text
          :disabled="topics.length >= totalTopics"
          @click="loadMore"
        >
          {{ topics.length >= totalTopics ? "已加载全部" : "加载更多" }}
        </el-button>
      </div>
    </el-card>

    <!-- 使用话题对话框 -->
    <el-dialog
      v-model="useDialogVisible"
      title="使用话题"
      width="600px"
      destroy-on-close
    >
      <div v-if="selectedTopic">
        <h3>{{ selectedTopic.title }}</h3>
        <p>{{ selectedTopic.description }}</p>

        <el-divider />

        <div class="usage-options">
          <el-button
            type="primary"
            style="width: 100%; margin-bottom: 12px"
            @click="handleDirectUse"
          >
            <el-icon><Edit /></el-icon>
            直接创作内容
          </el-button>
          <el-button
            style="width: 100%; margin-bottom: 12px"
            @click="handleUseWithTemplate"
          >
            <el-icon><Document /></el-icon>
            使用模板创作
          </el-button>
          <el-button style="width: 100%" @click="handleAIGenerate">
            <el-icon><MagicStick /></el-icon>
            AI 智能生成
          </el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("RecommendationPanel");
import { ref, reactive, onMounted, onBeforeUnmount, computed } from "vue";
import { ElMessage } from "element-plus";
import {
  TrendCharts,
  Refresh,
  Sunny,
  Collection,
  InfoFilled,
  Edit,
  Document,
  MagicStick,
} from "@element-plus/icons-vue";
import { recommendationApi } from "@/api/recommendation";
import { handleApiError, showSuccess } from "@/utils/error-handler";

const props = defineProps({
  title: {
    type: String,
    default: "推荐主题",
  },
  type: {
    type: String,
    default: "personalized", // personalized, trending
    validator: (value) => ["personalized", "trending"].includes(value),
  },
  limit: {
    type: Number,
    default: 10,
  },
  showFilters: {
    type: Boolean,
    default: true,
  },
});

const emit = defineEmits(["use-topic", "topic-click"]);

// 状态
const loading = ref(false);
const topics = ref([]);
const categories = ref([]);
const selectedCategory = ref(null);
const totalTopics = ref(0);
const useDialogVisible = ref(false);
const selectedTopic = ref(null);

// 加载推荐
const loadRecommendations = async (refresh = false) => {
  loading.value = true;
  try {
    const params = {
      limit: props.limit,
      category: selectedCategory.value,
      refresh: refresh,
    };

    let response;
    const recommendationType =
      props.type === "trending" ? "热门话题" : "个性化推荐";

    if (props.type === "trending") {
      response = await recommendationApi.getTrendingTopics(params);
    } else {
      response = await recommendationApi.getRecommendedTopics(params);
    }

    if (response.success) {
      topics.value = response.data.topics;
      totalTopics.value = response.data.total;
    } else {
      throw new Error(response.message || `获取${recommendationType}失败`);
    }
  } catch (error) {
    const recommendationType =
      props.type === "trending" ? "热门话题" : "个性化推荐";
    handleApiError(error, `加载${recommendationType}`, () =>
      loadRecommendations(refresh),
    );
  } finally {
    loading.value = false;
  }
};

// 刷新推荐
const refreshRecommendations = () => {
  loadRecommendations(true);
};

// 加载更多
const loadMore = async () => {
  // 简化版：重新加载更多数量
  const newLimit = topics.value.length + 10;
  loading.value = true;
  try {
    const params = {
      limit: newLimit,
      category: selectedCategory.value,
    };

    let response;
    const recommendationType =
      props.type === "trending" ? "热门话题" : "推荐内容";

    if (props.type === "trending") {
      response = await recommendationApi.getTrendingTopics(params);
    } else {
      response = await recommendationApi.getRecommendedTopics(params);
    }

    if (response.success) {
      topics.value = response.data.topics;
      totalTopics.value = response.data.total;
    } else {
      throw new Error(response.message || `加载更多${recommendationType}失败`);
    }
  } catch (error) {
    const recommendationType =
      props.type === "trending" ? "热门话题" : "推荐内容";
    handleApiError(error, `加载更多${recommendationType}`, loadMore);
  } finally {
    loading.value = false;
  }
};

// 加载分类
const loadCategories = async () => {
  try {
    const response = await recommendationApi.getCategories();
    if (response.success) {
      categories.value = response.data;
    } else {
      throw new Error(response.message || "获取话题分类失败");
    }
  } catch (error) {
    handleApiError(error, "加载话题分类", loadCategories);
  }
};

// 处理话题点击
const handleTopicClick = (topic) => {
  emit("topic-click", topic);

  // 记录点击反馈
  if (topic.recommendation_id) {
    recommendationApi
      .recordFeedback({
        recommendation_id: topic.recommendation_id,
        action: "click",
      })
      .catch((err) => log.error("记录反馈失败:", err));
  }
};

// 使用话题
const handleUseTopic = (topic) => {
  selectedTopic.value = topic;
  useDialogVisible.value = true;
};

// 直接使用
const handleDirectUse = () => {
  useDialogVisible.value = false;
  emit("use-topic", {
    topic: selectedTopic.value,
    mode: "direct",
  });

  // 记录使用
  recordUsage(selectedTopic.value, "direct");
};

// 使用模板
const handleUseWithTemplate = () => {
  useDialogVisible.value = false;
  emit("use-topic", {
    topic: selectedTopic.value,
    mode: "template",
  });

  recordUsage(selectedTopic.value, "template");
};

// AI 生成
const handleAIGenerate = () => {
  useDialogVisible.value = false;
  emit("use-topic", {
    topic: selectedTopic.value,
    mode: "ai",
  });

  recordUsage(selectedTopic.value, "ai_generation");
};

// 记录使用
const recordUsage = async (topic, usageType) => {
  try {
    await recommendationApi.recordTopicUsage({
      topic_id: topic.id,
      usage_type: usageType,
      success: true,
    });

    if (topic.recommendation_id) {
      await recommendationApi.recordFeedback({
        recommendation_id: topic.recommendation_id,
        action: "use",
      });
    }
  } catch (error) {
    // 静默失败，不影响用户体验
    log.error("记录使用失败:", error);
  }
};

// 忽略话题
const handleDismiss = async (topic) => {
  try {
    if (topic.recommendation_id) {
      await recommendationApi.recordFeedback({
        recommendation_id: topic.recommendation_id,
        action: "dismiss",
        feedback: "dislike",
      });
    }

    // 从列表中移除
    const index = topics.value.findIndex((t) => t.id === topic.id);
    if (index > -1) {
      topics.value.splice(index, 1);
    }

    showSuccess(`已忽略话题"${topic.title || topic.name}"`);
  } catch (error) {
    handleApiError(error, `忽略话题"${topic.title || topic.name}"`, () =>
      handleDismiss(topic),
    );
  }
};

// 获取推荐理由标签
const getReasonLabel = (reason) => {
  if (!reason || !reason.type) return "";

  const labels = {
    trending: "热门话题",
    personalized: "个性化推荐",
    collaborative: "相似用户喜欢",
    featured: "编辑推荐",
  };

  return labels[reason.type] || "推荐";
};

// 获取推荐理由详情
const getReasonText = (reason) => {
  if (!reason) return "";

  const parts = [];
  if (reason.heat_index) {
    parts.push(`热度: ${reason.heat_index}`);
  }
  if (reason.history) {
    parts.push(`历史匹配度: ${reason.history}%`);
  }
  if (reason.trending) {
    parts.push(`热点分数: ${reason.trending}%`);
  }

  return parts.join(" | ") || "系统推荐";
};

// Cleanup: Cancel pending requests
let abortController = null;

// 初始化
onMounted(() => {
  loadCategories();
  loadRecommendations();
});

onBeforeUnmount(() => {
  // Cancel any pending API requests
  if (abortController) {
    abortController.abort();
    abortController = null;
  }

  // Clear component references
  topics.value = [];
  categories.value = [];
  selectedTopic.value = null;
});
</script>

<style scoped>
.recommendation-panel {
  height: 100%;
}

.panel-card {
  height: 100%;
  display: flex;
  flex-direction: column;
  border: none !important;
  box-shadow: none !important;
}

.panel-card :deep(.el-card__header) {
  border-bottom: none !important;
  padding: 0 !important;
  background: transparent !important;
  display: none !important;
}

.card-header {
  display: none;
}

.card-header .title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
}

.filter-section {
  margin-bottom: 16px;
}

/* 紧凑版筛选区域 */
.filter-section-compact {
  margin-bottom: 12px;
  padding: 8px;
  background: transparent;
}

.recommendations-list {
  flex: 1;
  overflow-y: auto;
  min-height: 300px;
}

.topic-item {
  padding: 16px;
  margin-bottom: 12px;
  background: #f5f7fa;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
  position: relative;
}

/* 紧凑版列表项 */
.topic-item-compact {
  padding: 12px;
  margin-bottom: 10px;
  border-radius: 10px;
}

.topic-item:hover {
  background: #e8edf3;
  transform: translateY(-2px);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.topic-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 8px;
}

/* 紧凑版标题行 */
.topic-title-row {
  margin-bottom: 6px;
}

.topic-title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 8px;
  line-height: 1.4;
}

/* 紧凑版标题 */
.topic-item-compact .topic-title {
  font-size: 14px;
  font-weight: 600;
}

.topic-meta {
  display: flex;
  gap: 12px;
  font-size: 13px;
  color: #909399;
}

/* 紧凑版元数据 */
.topic-meta-compact {
  margin-bottom: 6px;
  font-size: 12px;
  gap: 10px;
}

.topic-meta span {
  display: flex;
  align-items: center;
  gap: 4px;
}

.heat-index {
  color: #f56c6c;
  font-weight: 600;
}

.topic-description {
  margin: 8px 0;
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
}

/* 紧凑版描述 */
.topic-description-compact {
  margin: 6px 0;
  font-size: 13px;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
}

.topic-tags {
  margin: 8px 0;
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

/* 紧凑版标签 */
.topic-tags-compact {
  margin: 6px 0;
  gap: 4px;
}

.topic-tags-compact .el-tag {
  font-size: 11px;
  padding: 0 6px;
  height: 20px;
  line-height: 20px;
}

.topic-actions {
  margin-top: 12px;
  display: flex;
  gap: 8px;
}

/* 紧凑版操作按钮 */
.topic-actions-compact {
  margin-top: 8px;
  gap: 6px;
}

.topic-actions-compact .el-button {
  padding: 4px 12px;
  font-size: 12px;
}

.recommendation-reason {
  position: absolute;
  top: 12px;
  right: 12px;
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #909399;
}

.reason-icon {
  font-size: 14px;
}

.load-more {
  text-align: center;
  padding: 16px 0;
  border-top: none;
  margin-top: 8px;
}

.usage-options {
  margin-top: 20px;
}

/* 响应式 */
@media (max-width: 768px) {
  .topic-header {
    flex-direction: column;
    gap: 8px;
  }

  .topic-actions {
    flex-direction: column;
  }

  .topic-actions .el-button {
    width: 100%;
  }
}
</style>
