<template>
  <div class="data-collection">
    <!-- 主内容区域容器 -->
    <div class="data-collection-container">
      <!-- 左侧主内容区域 -->
      <div class="main-content-area">
        <!-- 页面标题 -->
        <div class="enhanced-header">
          <div class="header-left">
            <div class="ai-header-icon">📊</div>
            <div class="header-info">
              <h3 class="header-title">智能数据采集</h3>
              <p class="header-subtitle">
                从各大平台采集热门内容和数据，支持多平台同步采集
              </p>
            </div>
          </div>
        </div>

        <!-- 采集配置表单 -->
        <CollectionForm
          v-model="collectionForm"
          :collecting="collecting"
          :available-platforms="availablePlatforms"
          @start-collection="handleStartCollection"
          @stop-collection="stopCollection"
          @collect-from-url="handleCollectFromUrl"
        />

        <!-- 采集进度 -->
        <CollectionProgress
          :visible="collecting"
          :progress="collectionProgress"
          :platform-label="getPlatformLabel(collectionProgress.platform)"
        />

        <!-- 采集历史 -->
        <CollectionHistory
          :data="collectionData"
          :loading="loading"
          :total="pagination.total"
          :filters="filters"
          :pagination="pagination"
          :available-platforms="availablePlatforms"
          @refresh="refreshData"
          @search="handleSearch"
          @view="viewData"
          @delete="deleteData"
          @batch-delete="handleBatchDelete"
          @filter-change="handleFilterChange"
          @page-change="handlePageChange"
        >
          <template #image="{ row }">
            <ImageDisplay
              mode="table"
              :data="row"
              @image-error="handleImageError"
              @retry-load="handleImageRetry"
            />
          </template>
        </CollectionHistory>

        <!-- 数据详情对话框 -->
        <el-dialog
          v-model="dataDetailVisible"
          title="📖 文章详情"
          width="75%"
          destroy-on-close
        >
          <div v-if="currentData" class="data-detail">
            <el-descriptions :column="2" border>
              <el-descriptions-item label="平台">{{
                getPlatformLabel(currentData.source)
              }}</el-descriptions-item>
              <el-descriptions-item label="标题">{{
                currentData.title
              }}</el-descriptions-item>
              <el-descriptions-item label="URL">
                <el-link
                  :href="currentData.source_url"
                  target="_blank"
                  type="primary"
                  >{{ currentData.source_url }}</el-link
                >
              </el-descriptions-item>
              <el-descriptions-item label="作者">{{
                currentData.author || "-"
              }}</el-descriptions-item>
              <el-descriptions-item label="采集时间" :span="2">{{
                formatDate(currentData.created_at)
              }}</el-descriptions-item>
            </el-descriptions>

            <div v-if="hasImages(currentData)" class="images-section">
              <h4>相关图片</h4>
              <ImageDisplay mode="detail" :data="currentData" />
            </div>

            <div
              v-if="currentData.content || currentData.full_content"
              class="content-section"
            >
              <h4>完整内容</h4>
              <div
                class="article-content"
                v-html="currentData.content || currentData.full_content"
              ></div>
            </div>
          </div>
        </el-dialog>
      </div>
    </div>

    <!-- 右侧浮动工具栏 -->
    <div class="floating-toolbar">
      <el-tooltip
        v-for="tool in toolbarItems"
        :key="tool.icon"
        :content="tool.label"
        placement="left"
      >
        <div class="toolbar-button" @click="tool.action">
          <el-icon><component :is="tool.icon" /></el-icon>
        </div>
      </el-tooltip>
    </div>
  </div>
</template>

<script setup>
/**
 * DataCollection - 数据采集主页面
 *
 * 使用组件化架构，将大型组件拆分为多个小型、职责单一的子组件
 */

import { ref, onMounted, onBeforeUnmount } from "vue";
import { ElMessage } from "element-plus";
import {
  TrendCharts,
  VideoPlay,
  Refresh,
  Setting,
  QuestionFilled,
} from "@element-plus/icons-vue";

// 导入子组件
import CollectionForm from "./components/CollectionForm.vue";
import CollectionProgress from "./components/CollectionProgress.vue";
import CollectionHistory from "./components/CollectionHistory.vue";
import ImageDisplay from "@/components/ImageDisplay.vue";

// 导入composable
import { useDataCollection } from "@/composables/useDataCollection";

// 使用composable获取数据采集逻辑
const {
  collecting,
  loading,
  collectionForm,
  collectionProgress,
  filters,
  pagination,
  collectionData,
  selectedData,
  startCollection,
  stopCollection,
  loadCollectionData,
  deleteData,
  batchDelete,
  collectFromUrl,
} = useDataCollection();

// 数据详情对话框
const dataDetailVisible = ref(false);
const currentData = ref(null);

// 抽屉状态
const drawerVisible = ref(false);

// 工具栏项目
const toolbarItems = [
  {
    icon: TrendCharts,
    label: "热门话题",
    action: () => (drawerVisible.value = !drawerVisible.value),
  },
  { icon: VideoPlay, label: "快速采集", action: handleStartCollection },
  { icon: Refresh, label: "刷新数据", action: refreshData },
  {
    icon: Setting,
    label: "采集设置",
    action: () => ElMessage.info("采集设置功能开发中..."),
  },
  {
    icon: QuestionFilled,
    label: "帮助文档",
    action: () => ElMessage.info("帮助文档功能开发中..."),
  },
];

// 可用平台
const availablePlatforms = ref([
  { label: "微博", value: "weibo", icon: "weibo" },
  { label: "知乎", value: "zhihu", icon: "zhihu" },
  { label: "百度", value: "baidu", icon: "baidu" },
  { label: "今日头条", value: "toutiao", icon: "toutiao" },
  { label: "小红书", value: "xiaohongshu", icon: "xiaohongshu" },
  { label: "抖音", value: "douyin", icon: "douyin" },
  { label: "B站", value: "bilibili", icon: "bilibili" },
  { label: "快手", value: "kuaishou", icon: "kuaishou" },
  { label: "微信公众号", value: "wechat", icon: "wechat" },
  { label: "豆瓣", value: "douban", icon: "douban" },
]);

/**
 * 获取平台标签
 */
const getPlatformLabel = (platformValue) => {
  if (!platformValue) return "未知平台";

  const platform = availablePlatforms.value.find(
    (p) => p.value === platformValue,
  );
  if (platform) return platform.label;

  const labelMap = {
    weibo: "微博",
    zhihu: "知乎",
    baidu: "百度",
    toutiao: "今日头条",
    douyin: "抖音",
    xiaohongshu: "小红书",
  };

  return labelMap[platformValue] || platformValue || "未知平台";
};

/**
 * 格式化日期
 */
const formatDate = (dateString) => {
  if (!dateString) return "-";
  const date = new Date(dateString);
  return date.toLocaleString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
};

/**
 * 判断是否有图片
 */
const hasImages = (data) => {
  if (!data) return false;
  return (
    (data.featured_image && data.featured_image.url) ||
    (data.images && data.images.length > 0)
  );
};

/**
 * 处理开始采集
 */
const handleStartCollection = async () => {
  try {
    await startCollection();
  } catch (error) {
    console.error("采集失败:", error);
  }
};

/**
 * 处理从URL采集
 */
const handleCollectFromUrl = async (urls) => {
  try {
    await collectFromUrl(urls);
  } catch (error) {
    console.error("URL采集失败:", error);
  }
};

/**
 * 刷新数据
 */
const refreshData = async () => {
  await loadCollectionData();
};

/**
 * 处理搜索
 */
const handleSearch = () => {
  pagination.currentPage = 1;
  loadCollectionData();
};

/**
 * 查看数据详情
 */
const viewData = async (row) => {
  currentData.value = row;
  dataDetailVisible.value = true;
};

/**
 * 处理批量删除
 */
const handleBatchDelete = async (ids) => {
  await batchDelete(ids);
};

/**
 * 处理筛选条件变化
 */
const handleFilterChange = (newFilters) => {
  Object.assign(filters.value, newFilters);
};

/**
 * 处理分页变化
 */
const handlePageChange = (newPagination) => {
  Object.assign(pagination.value, newPagination);
  loadCollectionData();
};

/**
 * 图片错误处理
 */
const handleImageError = (event) => {
  console.warn("图片加载失败:", event);
};

/**
 * 图片重试处理
 */
const handleImageRetry = () => {
  ElMessage.info("正在重新加载图片...");
};

// 生命周期钩子
onMounted(() => {
  refreshData();
});

onBeforeUnmount(() => {
  if (collecting.value) {
    stopCollection();
  }
});
</script>

<style scoped>
.data-collection {
  padding: 0;
  width: 100%;
  position: relative;
}
.data-collection-container {
  display: flex;
  gap: 20px;
}
.main-content-area {
  flex: 1;
  min-width: 0;
}
.enhanced-header {
  margin-bottom: 20px;
  padding: 20px;
  background: var(--el-bg-color);
  border-radius: 8px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
}
.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}
.ai-header-icon {
  font-size: 48px;
}
.header-info {
  flex: 1;
}
.header-title {
  margin: 0 0 8px 0;
  font-size: 24px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}
.header-subtitle {
  margin: 0;
  font-size: 14px;
  color: var(--el-text-color-secondary);
}
.floating-toolbar {
  position: fixed;
  right: 20px;
  top: 50%;
  transform: translateY(-50%);
  display: flex;
  flex-direction: column;
  gap: 12px;
  z-index: 100;
}
.toolbar-button {
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--el-color-primary);
  color: white;
  border-radius: 50%;
  cursor: pointer;
  transition: all 0.3s;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
}
.toolbar-button:hover {
  transform: scale(1.1);
  box-shadow: 0 4px 16px 0 rgba(0, 0, 0, 0.2);
}
.data-detail {
  padding: 20px 0;
}
.images-section,
.content-section {
  margin-top: 20px;
}
.images-section h4,
.content-section h4 {
  margin-bottom: 12px;
  font-size: 16px;
  font-weight: 600;
}
.article-content {
  padding: 16px;
  background: var(--el-fill-color-light);
  border-radius: 4px;
  line-height: 1.8;
}
</style>
