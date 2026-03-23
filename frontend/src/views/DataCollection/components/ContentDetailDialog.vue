<template>
  <el-dialog
    v-model="dialogVisible"
    :title="dialogTitle"
    width="70%"
    destroy-on-close
    append-to-body
    align-center
    class="content-detail-dialog"
    @close="handleClose"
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
            <el-tag :type="getStatusTagType(item.status)" size="large">
              {{ getStatusLabel(item.status) }}
            </el-tag>
          </div>
          <div class="header-right">
            <el-button
              v-if="item.source_url"
              type="primary"
              @click="handleVisitSource"
            >
              <el-icon><Link /></el-icon>
              访问原文
            </el-button>
          </div>
        </div>
      </el-card>

      <!-- 操作按钮区域 - Requirements: 4.1, 4.2, 4.3 -->
      <el-card class="action-buttons-card" shadow="never">
        <div class="action-buttons">
          <el-button type="primary" @click="handleSendToAI">
            <el-icon><MagicStick /></el-icon>
            发送到AI生成
          </el-button>
          <el-dropdown trigger="click" @command="handleExport">
            <el-button type="success">
              <el-icon><Download /></el-icon>
              导出
              <el-icon class="el-icon--right"><ArrowDown /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="json">
                  <el-icon><Document /></el-icon>
                  导出为 JSON
                </el-dropdown-item>
                <el-dropdown-item command="txt">
                  <el-icon><Tickets /></el-icon>
                  导出为 TXT
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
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

      <!-- 图片预览 - Requirements: 2.3, 2.4, 2.5 -->
      <el-card v-if="hasImages" class="detail-section" shadow="never">
        <template #header>
          <div class="section-header">
            <el-icon><Picture /></el-icon>
            <span>图片预览</span>
            <el-tag size="small" type="info" class="image-count">
              {{ imageCount }} 张
            </el-tag>
          </div>
        </template>
        <div class="images-grid">
          <!-- 特色图片 -->
          <div
            v-if="item.featured_image && item.featured_image.url"
            class="image-item featured"
            @click="handleImageClick(0)"
          >
            <el-image
              :src="item.featured_image.url"
              :preview-src-list="allImageUrls"
              :initial-index="0"
              fit="cover"
              class="detail-image"
              lazy
              preview-teleported
              :hide-on-click-modal="true"
            >
              <template #placeholder>
                <div class="image-loading">
                  <el-icon class="is-loading"><Loading /></el-icon>
                  <span>加载中...</span>
                </div>
              </template>
              <template #error>
                <div class="image-error">
                  <el-icon><PictureFilled /></el-icon>
                  <span>加载失败</span>
                </div>
              </template>
            </el-image>
            <div class="image-label">特色图片</div>
            <div class="image-overlay">
              <el-icon><ZoomIn /></el-icon>
              <span>点击预览</span>
            </div>
          </div>
          <!-- 其他图片 -->
          <div
            v-for="(image, index) in item.images"
            :key="index"
            class="image-item"
            @click="handleImageClick(index + (item.featured_image ? 1 : 0))"
          >
            <el-image
              :src="image.url"
              :preview-src-list="allImageUrls"
              :initial-index="index + (item.featured_image ? 1 : 0)"
              fit="cover"
              class="detail-image"
              lazy
              preview-teleported
              :hide-on-click-modal="true"
            >
              <template #placeholder>
                <div class="image-loading">
                  <el-icon class="is-loading"><Loading /></el-icon>
                  <span>加载中...</span>
                </div>
              </template>
              <template #error>
                <div class="image-error">
                  <el-icon><PictureFilled /></el-icon>
                  <span>加载失败</span>
                </div>
              </template>
            </el-image>
            <div v-if="image.alt" class="image-label">{{ image.alt }}</div>
            <div class="image-overlay">
              <el-icon><ZoomIn /></el-icon>
              <span>点击预览</span>
            </div>
          </div>
        </div>
      </el-card>

      <!-- 完整内容 - Requirements: 2.2 -->
      <el-card
        v-if="item.content || item.full_content"
        class="detail-section"
        shadow="never"
      >
        <template #header>
          <div class="section-header">
            <el-icon><Document /></el-icon>
            <span>完整内容</span>
            <el-button type="primary" text size="small" @click="copyContent">
              <el-icon><CopyDocument /></el-icon>
              复制内容
            </el-button>
          </div>
        </template>
        <div class="content-display">
          {{ item.content || item.full_content }}
        </div>
      </el-card>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose"> 关闭 </el-button>
        <el-popconfirm
          title="确定要删除此记录吗？"
          confirm-button-text="确定删除"
          cancel-button-text="取消"
          confirm-button-type="danger"
          @confirm="handleDelete"
        >
          <template #reference>
            <el-button type="danger" plain>
              <el-icon><Delete /></el-icon>
              删除此记录
            </el-button>
          </template>
        </el-popconfirm>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
/**
 * ContentDetailDialog - 内容详情弹窗组件
 *
 * 展示采集内容的完整信息，包括标题、内容、来源链接、采集时间和图片预览
 * 支持发送到AI生成、导出为JSON/TXT、删除等操作
 *
 * Requirements: 2.2, 2.3, 2.4, 2.5, 4.1, 4.2, 4.3
 */
import { createLogger } from "@/utils/logger";
const log = createLogger("ContentDetailDialog");
import { computed } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import {
  Link,
  TopRight,
  InfoFilled,
  Picture,
  PictureFilled,
  Document,
  CopyDocument,
  Delete,
  MagicStick,
  Download,
  ArrowDown,
  Tickets,
  ZoomIn,
  Loading,
} from "@element-plus/icons-vue";

const router = useRouter();

const props = defineProps({
  /**
   * 控制弹窗显示/隐藏
   */
  visible: {
    type: Boolean,
    default: false,
  },
  /**
   * 采集内容项数据
   */
  item: {
    type: Object,
    default: null,
  },
});

const emit = defineEmits([
  "update:visible",
  "delete",
  "visit-source",
  "send-to-ai",
  "export",
]);

// 双向绑定 visible
const dialogVisible = computed({
  get: () => props.visible,
  set: (val) => emit("update:visible", val),
});

// 弹窗标题
const dialogTitle = computed(() => {
  if (!props.item) return "内容详情";
  return `内容详情 - ${props.item.title?.substring(0, 30) || "未知标题"}${props.item.title?.length > 30 ? "..." : ""}`;
});

/**
 * 检查是否有图片 - Requirements: 2.4
 * @returns {boolean}
 */
const hasImages = computed(() => {
  if (!props.item) return false;
  const hasFeatured =
    props.item.featured_image && props.item.featured_image.url;
  const hasOtherImages = props.item.images && props.item.images.length > 0;
  return hasFeatured || hasOtherImages;
});

/**
 * 获取图片数量
 * @returns {number}
 */
const imageCount = computed(() => {
  if (!props.item) return 0;
  let count = 0;
  if (props.item.featured_image && props.item.featured_image.url) {
    count++;
  }
  if (props.item.images && props.item.images.length > 0) {
    count += props.item.images.length;
  }
  return count;
});

/**
 * 获取所有图片URL列表（用于预览）
 * @returns {string[]}
 */
const allImageUrls = computed(() => {
  if (!props.item) return [];
  const urls = [];
  if (props.item.featured_image && props.item.featured_image.url) {
    urls.push(props.item.featured_image.url);
  }
  if (props.item.images && props.item.images.length > 0) {
    urls.push(...props.item.images.map((img) => img.url));
  }
  return urls;
});

/**
 * 获取平台标签类型
 * @param {string} source - 平台标识
 * @returns {string}
 */
const getPlatformTagType = (source) => {
  const typeMap = {
    weibo: "danger",
    zhihu: "primary",
    baidu: "",
    toutiao: "warning",
    douyin: "info",
    xiaohongshu: "danger",
    bilibili: "primary",
    kuaishou: "warning",
  };
  return typeMap[source] || "info";
};

/**
 * 获取平台标签文本
 * @param {string} source - 平台标识
 * @returns {string}
 */
const getPlatformLabel = (source) => {
  const labelMap = {
    weibo: "微博",
    zhihu: "知乎",
    baidu: "百度",
    toutiao: "今日头条",
    douyin: "抖音",
    xiaohongshu: "小红书",
    bilibili: "B站",
    kuaishou: "快手",
  };
  return labelMap[source] || source || "未知平台";
};

/**
 * 获取状态标签类型
 * @param {string} status - 状态
 * @returns {string}
 */
const getStatusTagType = (status) => {
  const typeMap = {
    success: "success",
    failed: "danger",
    running: "warning",
    pending: "info",
  };
  return typeMap[status] || "info";
};

/**
 * 获取状态标签文本
 * @param {string} status - 状态
 * @returns {string}
 */
const getStatusLabel = (status) => {
  const labelMap = {
    success: "成功",
    failed: "失败",
    running: "进行中",
    pending: "等待中",
  };
  return labelMap[status] || status || "未知";
};

/**
 * 格式化日期
 * @param {string} dateStr - 日期字符串
 * @returns {string}
 */
const formatDate = (dateStr) => {
  if (!dateStr) return "-";
  try {
    const date = new Date(dateStr);
    return date.toLocaleString("zh-CN", {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });
  } catch {
    return dateStr;
  }
};

/**
 * 访问原文 - Requirements: 2.3
 */
const handleVisitSource = () => {
  if (props.item?.source_url) {
    window.open(props.item.source_url, "_blank");
    emit("visit-source", props.item.source_url);
  }
};

/**
 * 复制内容
 */
const copyContent = async () => {
  const content = props.item?.content || props.item?.full_content;
  if (!content) {
    ElMessage.warning("没有可复制的内容");
    return;
  }
  try {
    await navigator.clipboard.writeText(content);
    ElMessage.success("内容已复制到剪贴板");
  } catch {
    ElMessage.error("复制失败，请手动复制");
  }
};

/**
 * 关闭弹窗
 */
const handleClose = () => {
  emit("update:visible", false);
};

/**
 * 删除记录
 */
const handleDelete = () => {
  if (props.item) {
    emit("delete", props.item);
  }
};

/**
 * 发送到AI生成 - Requirements: 4.1
 */
const handleSendToAI = () => {
  if (!props.item) {
    ElMessage.warning("没有可发送的内容");
    return;
  }

  // 存储内容到 sessionStorage 以便 AI 生成页面使用
  const contentData = {
    title: props.item.title,
    content: props.item.content || props.item.full_content,
    source: props.item.source,
    source_url: props.item.source_url,
    author: props.item.author,
    images: props.item.images || [],
  };
  sessionStorage.setItem("ai_generation_source", JSON.stringify(contentData));

  emit("send-to-ai", props.item);
  ElMessage.success("正在跳转到AI生成页面...");

  // 关闭弹窗并跳转
  handleClose();
  router.push("/ai-generation");
};

/**
 * 导出内容 - Requirements: 4.3
 * @param {string} format - 导出格式 'json' | 'txt'
 */
const handleExport = (format) => {
  if (!props.item) {
    ElMessage.warning("没有可导出的内容");
    return;
  }

  let content = "";
  let filename = "";
  let mimeType = "";

  const safeTitle = (props.item.title || "未命名内容")
    .replace(/[\\/:*?"<>|]/g, "_")
    .substring(0, 50);

  if (format === "json") {
    // 导出为 JSON 格式
    const exportData = {
      title: props.item.title,
      content: props.item.content || props.item.full_content,
      author: props.item.author,
      source: props.item.source,
      source_url: props.item.source_url,
      created_at: props.item.created_at,
      images: props.item.images || [],
      featured_image: props.item.featured_image || null,
      metadata: props.item.metadata || {},
    };
    content = JSON.stringify(exportData, null, 2);
    filename = `${safeTitle}.json`;
    mimeType = "application/json";
  } else if (format === "txt") {
    // 导出为 TXT 格式
    const lines = [
      `标题: ${props.item.title || "无标题"}`,
      `作者: ${props.item.author || "未知"}`,
      `来源: ${getPlatformLabel(props.item.source)}`,
      `链接: ${props.item.source_url || "无"}`,
      `采集时间: ${formatDate(props.item.created_at)}`,
      "",
      "--- 内容 ---",
      "",
      props.item.content || props.item.full_content || "无内容",
    ];

    // 添加图片信息
    if (props.item.images && props.item.images.length > 0) {
      lines.push("");
      lines.push("--- 图片列表 ---");
      lines.push("");
      props.item.images.forEach((img, index) => {
        lines.push(`图片 ${index + 1}: ${img.url}`);
        if (img.alt) {
          lines.push(`  描述: ${img.alt}`);
        }
      });
    }

    content = lines.join("\n");
    filename = `${safeTitle}.txt`;
    mimeType = "text/plain";
  }

  // 创建下载
  try {
    const blob = new Blob([content], { type: `${mimeType};charset=utf-8` });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);

    emit("export", { item: props.item, format });
    ElMessage.success(`已导出为 ${format.toUpperCase()} 格式`);
  } catch (error) {
    log.error("导出失败:", error);
    ElMessage.error("导出失败，请重试");
  }
};

/**
 * 图片点击处理 - Requirements: 2.4
 * @param {number} index - 图片索引
 */
const handleImageClick = (index) => {
  // el-image 组件会自动处理预览
};
</script>

<style scoped>
.content-detail-dialog {
  --dialog-padding: 20px;
}

.detail-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.detail-header-card {
  background: var(--el-fill-color-light);
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.platform-tag-large {
  font-size: 14px;
  padding: 6px 12px;
}

/* 操作按钮区域 - Requirements: 4.1, 4.2, 4.3 */
.action-buttons-card {
  background: var(--el-fill-color-lighter);
  border: 1px dashed var(--el-border-color);
}

.action-buttons {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.action-buttons .el-button {
  min-width: 120px;
}

.detail-section {
  border: 1px solid var(--el-border-color-lighter);
}

.section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
}

.section-header .el-icon {
  color: var(--el-color-primary);
}

.image-count {
  margin-left: auto;
}

.detail-title {
  font-size: 16px;
  font-weight: 500;
  line-height: 1.5;
  color: var(--el-text-color-primary);
}

/* 图片网格布局 - Requirements: 2.3, 2.4 */
.images-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 12px;
}

.image-item {
  position: relative;
  border-radius: 8px;
  overflow: hidden;
  background: var(--el-fill-color-light);
  cursor: pointer;
  transition:
    transform 0.2s ease,
    box-shadow 0.2s ease;
}

.image-item:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.image-item.featured {
  grid-column: span 2;
  grid-row: span 2;
}

.detail-image {
  width: 100%;
  height: 150px;
  display: block;
}

.image-item.featured .detail-image {
  height: 312px;
}

/* 图片加载状态 */
.image-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: var(--el-text-color-placeholder);
  background: var(--el-fill-color-lighter);
}

.image-loading .el-icon {
  font-size: 24px;
  margin-bottom: 8px;
}

/* 图片加载失败 - Requirements: 2.5 */
.image-error {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: var(--el-text-color-placeholder);
  background: var(--el-fill-color-lighter);
}

.image-error .el-icon {
  font-size: 32px;
  margin-bottom: 8px;
}

.image-label {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  padding: 4px 8px;
  background: rgba(0, 0, 0, 0.6);
  color: #fff;
  font-size: 12px;
  text-align: center;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  z-index: 1;
}

/* 图片悬停遮罩 - Requirements: 2.4 */
.image-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #fff;
  opacity: 0;
  transition: opacity 0.2s ease;
  z-index: 2;
}

.image-item:hover .image-overlay {
  opacity: 1;
}

.image-overlay .el-icon {
  font-size: 28px;
  margin-bottom: 4px;
}

.image-overlay span {
  font-size: 12px;
}

/* 内容显示区域 */
.content-display {
  padding: 16px;
  background: var(--el-fill-color-lighter);
  border-radius: 8px;
  line-height: 1.8;
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 400px;
  overflow-y: auto;
  font-size: 14px;
  color: var(--el-text-color-regular);
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

/* 暗色主题适配 */
:deep(.dark) .detail-header-card,
.dark .detail-header-card {
  background: var(--el-fill-color-darker);
}

:deep(.dark) .action-buttons-card,
.dark .action-buttons-card {
  background: var(--el-fill-color-dark);
  border-color: var(--el-border-color-darker);
}

:deep(.dark) .content-display,
.dark .content-display {
  background: var(--el-fill-color-dark);
}

:deep(.dark) .image-item,
.dark .image-item {
  background: var(--el-fill-color-darker);
}

:deep(.dark) .image-loading,
:deep(.dark) .image-error,
.dark .image-loading,
.dark .image-error {
  background: var(--el-fill-color-dark);
}

/* 响应式布局 */
@media (max-width: 768px) {
  .detail-header {
    flex-direction: column;
    align-items: flex-start;
  }

  .action-buttons {
    flex-direction: column;
    width: 100%;
  }

  .action-buttons .el-button {
    width: 100%;
  }

  .images-grid {
    grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  }

  .image-item.featured {
    grid-column: span 1;
    grid-row: span 1;
  }

  .image-item.featured .detail-image {
    height: 150px;
  }
}
</style>
