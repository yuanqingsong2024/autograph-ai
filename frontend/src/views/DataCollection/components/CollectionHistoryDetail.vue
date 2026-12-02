<template>
  <el-dialog
    :model-value="visible"
    :title="detailTitle"
    width="70%"
    destroy-on-close
    append-to-body
    align-center
    class="detail-dialog"
    @update:model-value="$emit('update:visible', $event)"
  >
    <div v-if="item" class="detail-content">
      <!-- 头部信息卡片 -->
      <el-card class="detail-header-card" shadow="never">
        <div class="detail-header">
          <div class="header-left">
            <el-tag
              :type="getPlatformTagType(item.source)"
              size="large"
              class="platform-tag-large"
            >
              {{ getPlatformLabel(item.source) }}
            </el-tag>
            <el-tag
              :type="getStatusTagType(item.status)"
              size="large"
            >
              {{ getStatusLabel(item.status) }}
            </el-tag>
          </div>
          <div class="header-right">
            <el-button
              type="primary"
              @click="exportSingleItem(item)"
            >
              导出
            </el-button>
            <el-button
              v-if="item.source_url"
              type="success"
              @click="openSourceUrl(item.source_url)"
            >
              <el-icon><Link /></el-icon>
              访问原文
            </el-button>
          </div>
        </div>
      </el-card>

      <!-- 基本信息 -->
      <el-card class="detail-section" shadow="never">
        <template #header>
          <div class="section-header">
            <el-icon><InfoFilled /></el-icon>
            <span>基本信息</span>
          </div>
        </template>
        <el-descriptions :column="2" border>
          <el-descriptions-item label="标题" :span="2">
            <div class="detail-title">{{ item.title }}</div>
          </el-descriptions-item>
          <el-descriptions-item label="作者">
            {{ item.author || "-" }}
          </el-descriptions-item>
          <el-descriptions-item label="采集时间">
            {{ formatDate(item.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="来源链接" :span="2">
            <el-link
              v-if="item.source_url"
              :href="item.source_url"
              target="_blank"
              type="primary"
              :underline="false"
            >
              {{ item.source_url }}
              <el-icon><TopRight /></el-icon>
            </el-link>
            <span v-else>-</span>
          </el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 元数据 -->
      <el-card
        v-if="hasMetadata(item)"
        class="detail-section"
        shadow="never"
      >
        <template #header>
          <div class="section-header">
            <el-icon><DataAnalysis /></el-icon>
            <span>元数据</span>
          </div>
        </template>
        <el-descriptions :column="2" border>
          <el-descriptions-item
            v-if="item.strategy"
            label="采集策略"
          >
            <el-tag type="info" size="small">
              {{ getStrategyLabel(item.strategy) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item
            v-if="item.ai_optimized"
            label="AI优化"
          >
            <el-tag type="success" size="small">
              <el-icon><MagicStick /></el-icon>
              已启用
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item
            v-if="item.cost"
            label="采集成本"
          >
            <span class="cost-value">¥{{ item.cost.toFixed(4) }}</span>
          </el-descriptions-item>
          <el-descriptions-item
            v-if="item.keywords && item.keywords.length > 0"
            label="采集关键词"
            :span="2"
          >
            <div class="keywords-display">
              <el-tag
                v-for="keyword in item.keywords"
                :key="keyword"
                size="small"
                effect="plain"
                class="keyword-tag"
              >
                {{ keyword }}
              </el-tag>
            </div>
          </el-descriptions-item>
          
          <el-descriptions-item label="素材标签" :span="2">
            <div class="keywords-display" style="align-items: center;">
              <template v-if="item.tags && item.tags.length > 0">
                <el-tag
                  v-for="tag in item.tags"
                  :key="tag"
                  size="small"
                  type="success"
                  class="keyword-tag"
                >
                  <el-icon><CollectionTag /></el-icon>
                  {{ tag }}
                </el-tag>
              </template>
              <span v-else class="no-data" style="margin-right: 8px;">无标签</span>
              <el-button size="small" type="primary" link @click="editTags">
                <el-icon><Edit /></el-icon> 编辑标签
              </el-button>
            </div>
          </el-descriptions-item>
          <el-descriptions-item
            v-if="item.summary"
            label="摘要"
            :span="2"
          >
            <div class="summary-display">
              {{ item.summary }}
            </div>
          </el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 关键词匹配信息 -->
      <el-card
        v-if="hasKeywordMatchInfo(item)"
        class="detail-section"
        shadow="never"
      >
        <template #header>
          <div class="section-header">
            <el-icon><Search /></el-icon>
            <span>关键词匹配</span>
            <el-tag
              v-if="item.relevance_score"
              size="small"
              :type="getRelevanceTagType(item.relevance_score)"
              class="relevance-score-tag"
            >
              相关度: {{ formatRelevanceScore(item.relevance_score) }}
            </el-tag>
          </div>
        </template>
        <div class="keyword-match-content">
          <div
            v-if="getMatchedKeywords(item).length > 0"
            class="matched-keywords-section"
          >
            <div class="match-label">匹配的关键词：</div>
            <div class="matched-keywords-list">
              <el-tag
                v-for="keyword in getMatchedKeywords(item)"
                :key="keyword"
                type="success"
                size="small"
                effect="light"
                class="matched-keyword-tag"
              >
                <el-icon><CircleCheck /></el-icon>
                {{ keyword }}
              </el-tag>
            </div>
          </div>
          <div
            v-if="getUnmatchedKeywords(item).length > 0"
            class="unmatched-keywords-section"
          >
            <div class="match-label">未匹配的关键词：</div>
            <div class="unmatched-keywords-list">
              <el-tag
                v-for="keyword in getUnmatchedKeywords(item)"
                :key="keyword"
                type="info"
                size="small"
                effect="plain"
                class="unmatched-keyword-tag"
              >
                {{ keyword }}
              </el-tag>
            </div>
          </div>
          <el-alert
            v-if="isFallbackMethod(item)"
            type="warning"
            :closable="false"
            show-icon
            class="fallback-alert"
          >
            <template #title>
              <span>⚠️ 降级采集提示</span>
            </template>
            <template #default>
              <p>当前显示的是热门话题，非关键词搜索结果。</p>
              <p
                v-if="item.fallback_reason || item.metadata?.fallback_reason"
              >
                原因: {{ item.fallback_reason || item.metadata?.fallback_reason }}
              </p>
            </template>
          </el-alert>
        </div>
      </el-card>

      <!-- 图片预览 -->
      <el-card
        v-if="hasDetailImages(item)"
        class="detail-section"
        shadow="never"
      >
        <template #header>
          <div class="section-header">
            <el-icon><Picture /></el-icon>
            <span>图片预览</span>
            <el-tag size="small" type="info" class="image-count">
              {{ getImageCount(item) }} 张
            </el-tag>
          </div>
        </template>
        <div class="images-grid">
          <div
            v-if="item.featured_image && item.featured_image.url"
            class="image-item featured"
          >
            <el-image
              :src="item.featured_image.url"
              :preview-src-list="getAllImageUrls(item)"
              fit="cover"
              class="detail-image"
              lazy
            >
              <template #error>
                <div class="image-error">
                  <el-icon><PictureFilled /></el-icon>
                  <span>加载失败</span>
                </div>
              </template>
            </el-image>
            <div class="image-label">特色图片</div>
          </div>
          <div
            v-for="(image, index) in item.images"
            :key="index"
            class="image-item"
          >
            <el-image
              :src="image.url"
              :preview-src-list="getAllImageUrls(item)"
              :initial-index="index + (item.featured_image ? 1 : 0)"
              fit="cover"
              class="detail-image"
              lazy
            >
              <template #error>
                <div class="image-error">
                  <el-icon><PictureFilled /></el-icon>
                  <span>加载失败</span>
                </div>
              </template>
            </el-image>
            <div v-if="image.alt" class="image-label">{{ image.alt }}</div>
          </div>
        </div>
      </el-card>

      <!-- 完整内容 -->
      <el-card
        v-if="item.content || item.full_content"
        class="detail-section"
        shadow="never"
      >
        <template #header>
          <div class="section-header">
            <el-icon><Document /></el-icon>
            <span>完整内容</span>
            <el-button
              type="primary"
              text
              size="small"
              @click="copyContent(item.content || item.full_content)"
            >
              <el-icon><CopyDocument /></el-icon>
              复制内容
            </el-button>
          </div>
        </template>
        <div
          class="content-display"
          v-html="getHighlightedContent(item)"
        ></div>
      </el-card>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="close">关闭</el-button>
        <el-button type="danger" @click="deleteItem">
          <el-icon><Delete /></el-icon>
          删除此记录
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { computed } from "vue";
import { ElMessage } from "element-plus";
import { availablePlatforms } from "@/config/platforms";

const props = defineProps({
  visible: {
    type: Boolean,
    default: false,
  },
  item: {
    type: Object,
    default: null,
  },
});

const emit = defineEmits([
  "update:visible",
  "delete",
  "edit-tags",
]);

const detailTitle = computed(() => {
  if (!props.item) return "详情";
  return `详情 - ${props.item.title || ""}`;
});

// 平台标签
function getPlatformLabel(platform) {
  const p = availablePlatforms.find((p) => p.value === platform);
  return p ? p.label : platform || "未知";
}

function getPlatformTagType(platform) {
  const p = availablePlatforms.find((p) => p.value === platform);
  return p ? p.badgeType : "info";
}

// 状态标签
function getStatusTagType(status) {
  const typeMap = {
    completed: "success",
    success: "success",
    failed: "danger",
    error: "danger",
    running: "warning",
    processing: "warning",
    pending: "info",
  };
  return typeMap[status] || "info";
}

function getStatusLabel(status) {
  const labelMap = {
    completed: "已完成",
    success: "成功",
    failed: "失败",
    error: "错误",
    running: "进行中",
    processing: "处理中",
    pending: "待处理",
  };
  return labelMap[status] || status;
}

// 采集策略
function getStrategyLabel(strategy) {
  const labels = {
    auto: "自动",
    api_only: "API",
    ai_only: "AI",
    hybrid: "混合",
  };
  return labels[strategy] || strategy;
}

// 日期格式化
function formatDate(dateString) {
  if (!dateString) return "-";
  const date = new Date(dateString);
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  const hours = String(date.getHours()).padStart(2, "0");
  const minutes = String(date.getMinutes()).padStart(2, "0");
  return `${year}-${month}-${day} ${hours}:${minutes}`;
}

// 元数据检查
function hasMetadata(item) {
  return (
    item.strategy ||
    item.ai_optimized ||
    item.cost ||
    (item.keywords && item.keywords.length > 0) ||
    item.summary
  );
}

// 图片相关
function hasDetailImages(item) {
  return (
    (item.featured_image && item.featured_image.url) ||
    (item.images && item.images.length > 0)
  );
}

function getImageCount(item) {
  let count = 0;
  if (item.featured_image && item.featured_image.url) count++;
  if (item.images && item.images.length > 0) count += item.images.length;
  return count;
}

function getAllImageUrls(item) {
  const urls = [];
  if (item.featured_image && item.featured_image.url) {
    urls.push(item.featured_image.url);
  }
  if (item.images && item.images.length > 0) {
    urls.push(...item.images.map((img) => img.url));
  }
  return urls;
}

// 关键词匹配
function isFallbackMethod(row) {
  if (row.source_type === "fallback") return true;
  if (row.metadata?.is_fallback) return true;
  if (row.is_fallback) return true;
  return false;
}

function hasKeywordMatchInfo(item) {
  if (!item) return false;
  return Boolean(
    (item.matched_keywords && item.matched_keywords.length > 0) ||
      (item.keywords && item.keywords.length > 0) ||
      (item.relevance_score !== undefined && item.relevance_score !== null) ||
      isFallbackMethod(item),
  );
}

function getMatchedKeywords(item) {
  if (!item) return [];
  if (item.matched_keywords && item.matched_keywords.length > 0) {
    return item.matched_keywords;
  }
  if (item.keywords && item.keywords.length > 0) {
    const title = (item.title || "").toLowerCase();
    const content = (item.content || "").toLowerCase();
    return item.keywords.filter((keyword) => {
      const normalized = keyword.toLowerCase();
      return title.includes(normalized) || content.includes(normalized);
    });
  }
  return [];
}

function getUnmatchedKeywords(item) {
  if (!item?.keywords?.length) return [];
  const matched = new Set(getMatchedKeywords(item).map((keyword) => keyword.toLowerCase()));
  return item.keywords.filter((keyword) => !matched.has(keyword.toLowerCase()));
}

function getRelevanceTagType(score) {
  if (score >= 0.8) return "success";
  if (score >= 0.5) return "warning";
  return "info";
}

function formatRelevanceScore(score) {
  if (score === undefined || score === null) return "-";
  return `${Math.round(score * 100)}%`;
}

function getHighlightedContent(item) {
  let content = item.content || item.full_content || "";
  for (const keyword of getMatchedKeywords(item)) {
    const escaped = keyword.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    content = content.replace(
      new RegExp(escaped, "gi"),
      (match) => `<mark>${match}</mark>`,
    );
  }
  return content;
}

// 操作
function openSourceUrl(url) {
  window.open(url, "_blank");
}

async function copyContent(content) {
  try {
    const text = content.replace(/<[^>]*>/g, "");
    await navigator.clipboard.writeText(text);
    ElMessage.success("内容已复制到剪贴板");
  } catch (error) {
    ElMessage.error("复制失败，请手动复制");
  }
}

function exportSingleItem(item) {
  const exportData = [
    {
      平台: getPlatformLabel(item.source),
      标题: item.title,
      内容: item.content || "",
      作者: item.author || "",
      链接: item.source_url || "",
      关键词: item.keywords ? item.keywords.join(", ") : "",
      采集时间: formatDate(item.created_at),
      状态: getStatusLabel(item.status),
    },
  ];

  const headers = Object.keys(exportData[0]);
  const csvContent = [
    headers.join(","),
    headers
      .map((header) => {
        const value = exportData[0][header] || "";
        return `"${String(value).replace(/"/g, '""')}"`;
      })
      .join(","),
  ].join("\n");

  const BOM = "\uFEFF";
  const blob = new Blob([BOM + csvContent], {
    type: "text/csv;charset=utf-8;",
  });
  const link = document.createElement("a");
  const url = URL.createObjectURL(blob);
  link.setAttribute("href", url);
  link.setAttribute("download", `${item.title}_${new Date().getTime()}.csv`);
  link.style.visibility = "hidden";
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
  ElMessage.success("导出成功");
}

// 事件
function close() {
  emit("update:visible", false);
}

function deleteItem() {
  emit("delete", props.item);
  close();
}

function editTags() {
  emit("edit-tags", props.item);
}
</script>

<style scoped>
.detail-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
  max-height: 70vh;
  overflow-y: auto;
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}

.header-left,
.header-right {
  display: flex;
  gap: 8px;
  align-items: center;
}

.detail-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.keywords-display {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.keyword-tag {
  margin: 2px;
}

.summary-display {
  line-height: 1.6;
  color: var(--el-text-color-regular);
}

.images-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 12px;
}

.image-item {
  position: relative;
  border-radius: 8px;
  overflow: hidden;
}

.detail-image {
  width: 100%;
  height: 200px;
  object-fit: cover;
  border-radius: 8px;
}

.image-label {
  text-align: center;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-top: 4px;
}

.image-error {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 200px;
  background: var(--el-fill-color-light);
  color: var(--el-text-color-placeholder);
  gap: 8px;
}

.content-display {
  line-height: 1.8;
  white-space: pre-wrap;
  word-break: break-word;
}

.matched-keywords-section,
.unmatched-keywords-section {
  margin-bottom: 12px;
}

.match-label {
  font-weight: 500;
  margin-bottom: 8px;
  color: var(--el-text-color-primary);
}

.matched-keywords-list,
.unmatched-keywords-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.fallback-alert {
  margin-top: 12px;
}

.cost-value {
  font-family: monospace;
  font-weight: 600;
  color: var(--el-color-warning);
}

.relevance-score-tag {
  margin-left: 8px;
}

.no-data {
  color: var(--el-text-color-placeholder);
  font-size: 12px;
}
</style>