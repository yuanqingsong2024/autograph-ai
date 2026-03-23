<template>
  <div class="image-display-wrapper">
    <!-- 表格中的图片预览 -->
    <div v-if="mode === 'table'" class="table-image-preview">
      <div v-if="hasValidImage" class="image-container">
        <el-image
          :src="imageUrl"
          :alt="imageAlt"
          fit="cover"
          :style="tableImageStyle"
          :preview-src-list="previewList"
          preview-teleported
          :lazy="true"
          @load="handleImageLoad"
          @error="handleImageError"
        >
          <template #placeholder>
            <div class="image-placeholder">
              <el-icon class="loading-icon"><Loading /></el-icon>
            </div>
          </template>
          <template #error>
            <div class="image-error" @click="retryLoad">
              <el-icon><Picture /></el-icon>
              <span class="error-text">加载失败</span>
              <span class="retry-hint">点击重试</span>
            </div>
          </template>
        </el-image>
      </div>
      <div v-else class="no-image" :title="noImageReason">
        <el-icon><Picture /></el-icon>
        <span class="no-image-text">无图片</span>
      </div>
    </div>

    <!-- 详情页面的图片展示 -->
    <div v-else-if="mode === 'detail'" class="detail-images">
      <!-- 特色图片 -->
      <div
        v-if="featuredImage && featuredImage.url"
        class="featured-image-section"
      >
        <h5>特色图片</h5>
        <div class="featured-image-container">
          <el-image
            :src="featuredImage.url"
            :alt="featuredImage.alt_text || '特色图片'"
            fit="cover"
            :style="detailImageStyle"
            :preview-src-list="allImageUrls"
            preview-teleported
            :lazy="true"
            @load="handleImageLoad"
            @error="handleImageError"
          >
            <template #placeholder>
              <div class="image-placeholder large">
                <el-icon class="loading-icon"><Loading /></el-icon>
                <span>加载中...</span>
              </div>
            </template>
            <template #error>
              <div class="image-error large" @click="retryLoad">
                <el-icon><Picture /></el-icon>
                <span class="error-text">图片加载失败</span>
                <el-button size="small" type="primary" @click.stop="retryLoad">
                  <el-icon><Refresh /></el-icon>
                  重试
                </el-button>
                <div class="error-details">
                  <span>URL: {{ featuredImage.url }}</span>
                </div>
              </div>
            </template>
          </el-image>
          <p v-if="featuredImage.caption" class="image-caption">
            {{ featuredImage.caption }}
          </p>
        </div>
      </div>

      <!-- 其他图片 -->
      <div
        v-if="otherImages && otherImages.length > 0"
        class="additional-images-section"
      >
        <h5>相关图片 ({{ otherImages.length }})</h5>
        <div class="images-grid">
          <div
            v-for="(image, index) in otherImages"
            :key="`img-${index}`"
            class="image-item"
          >
            <el-image
              :src="image.url"
              :alt="image.alt_text || `图片${index + 1}`"
              fit="cover"
              :style="thumbnailImageStyle"
              :preview-src-list="allImageUrls"
              :initial-index="getPreviewIndex(index)"
              preview-teleported
              :lazy="true"
              @load="handleImageLoad"
              @error="handleImageError"
            >
              <template #placeholder>
                <div class="image-placeholder small">
                  <el-icon class="loading-icon"><Loading /></el-icon>
                </div>
              </template>
              <template #error>
                <div class="image-error small" @click="retryLoad">
                  <el-icon><Picture /></el-icon>
                  <span class="error-text">失败</span>
                </div>
              </template>
            </el-image>
            <p v-if="image.caption" class="image-caption-small">
              {{ image.caption }}
            </p>
          </div>
        </div>
      </div>

      <!-- 无图片状态 -->
      <div v-if="!hasAnyImages" class="no-images-state">
        <el-empty description="暂无图片" :image-size="80">
          <template #image>
            <el-icon class="empty-icon"><Picture /></el-icon>
          </template>
        </el-empty>
      </div>
    </div>
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("ImageDisplay");
import { computed, ref, nextTick } from "vue";
import { ElMessage } from "element-plus";
import { Picture, Loading, Refresh } from "@element-plus/icons-vue";

const props = defineProps({
  // 显示模式：table（表格中的缩略图）、detail（详情页面的完整展示）
  mode: {
    type: String,
    default: "table",
    validator: (value) => ["table", "detail"].includes(value),
  },
  // 数据对象，包含图片信息
  data: {
    type: Object,
    default: () => ({}),
  },
  // 表格模式下的图片样式
  tableImageStyle: {
    type: Object,
    default: () => ({
      width: "60px",
      height: "40px",
      borderRadius: "4px",
    }),
  },
  // 详情模式下的主图样式
  detailImageStyle: {
    type: Object,
    default: () => ({
      width: "100%",
      maxWidth: "400px",
      height: "250px",
      borderRadius: "8px",
    }),
  },
  // 缩略图样式
  thumbnailImageStyle: {
    type: Object,
    default: () => ({
      width: "150px",
      height: "100px",
      borderRadius: "6px",
    }),
  },
});

const emit = defineEmits(["imageLoad", "imageError", "retryLoad"]);

// 响应式数据
const loadingImages = ref(new Set());
const failedImages = ref(new Set());
const retryCount = ref(new Map());

// 计算属性
const featuredImage = computed(() => {
  return props.data?.featured_image || null;
});

const otherImages = computed(() => {
  const images = props.data?.images || [];
  return images.filter((img) => img && img.url && isValidImageUrl(img.url));
});

const hasValidImage = computed(() => {
  if (props.mode === "table") {
    return (
      featuredImage.value &&
      featuredImage.value.url &&
      isValidImageUrl(featuredImage.value.url)
    );
  }
  return hasAnyImages.value;
});

const hasAnyImages = computed(() => {
  const hasFeatured =
    featuredImage.value &&
    featuredImage.value.url &&
    isValidImageUrl(featuredImage.value.url);
  const hasOthers = otherImages.value.length > 0;
  return hasFeatured || hasOthers;
});

const imageUrl = computed(() => {
  if (props.mode === "table" && featuredImage.value) {
    return featuredImage.value.url;
  }
  return null;
});

const imageAlt = computed(() => {
  if (props.mode === "table" && featuredImage.value) {
    return featuredImage.value.alt_text || "图片";
  }
  return "图片";
});

const previewList = computed(() => {
  if (props.mode === "table" && featuredImage.value) {
    return [featuredImage.value.url];
  }
  return allImageUrls.value;
});

const allImageUrls = computed(() => {
  const urls = [];

  // 添加特色图片
  if (featuredImage.value && featuredImage.value.url) {
    urls.push(featuredImage.value.url);
  }

  // 添加其他图片
  otherImages.value.forEach((img) => {
    if (img.url && !urls.includes(img.url)) {
      urls.push(img.url);
    }
  });

  return urls;
});

const noImageReason = computed(() => {
  if (!props.data) return "无数据";
  if (!props.data.has_images) return "内容不包含图片";
  if (!featuredImage.value) return "无特色图片";
  if (!featuredImage.value.url) return "图片URL无效";
  return "无可用图片";
});

// 方法
const isValidImageUrl = (url) => {
  if (!url || typeof url !== "string") return false;

  // 检查URL格式
  try {
    new URL(url);
  } catch {
    return false;
  }

  // 检查是否是图片URL
  const imageExtensions = [
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".webp",
    ".svg",
    ".bmp",
  ];
  const urlLower = url.toLowerCase();

  // 检查文件扩展名或常见图片服务域名
  const hasImageExtension = imageExtensions.some((ext) =>
    urlLower.includes(ext),
  );
  const isImageService =
    /\.(jpg|jpeg|png|gif|webp|svg|bmp)(\?|$)/i.test(url) ||
    /image|img|photo|pic|avatar|thumb/i.test(url);

  return hasImageExtension || isImageService;
};

const getPreviewIndex = (imageIndex) => {
  // 如果有特色图片，其他图片的预览索引需要+1
  return featuredImage.value && featuredImage.value.url
    ? imageIndex + 1
    : imageIndex;
};

const handleImageLoad = (event) => {
  const url = event.target?.src;
  if (url) {
    loadingImages.value.delete(url);
    failedImages.value.delete(url);
    retryCount.value.delete(url);
  }

  emit("imageLoad", event);
};

const handleImageError = (event) => {
  const url = event.target?.src;
  if (url) {
    loadingImages.value.delete(url);
    failedImages.value.add(url);

    // 记录重试次数
    const currentRetries = retryCount.value.get(url) || 0;
    retryCount.value.set(url, currentRetries + 1);

    log.warn(`图片加载失败 (重试${currentRetries}次):`, url);
  }

  emit("imageError", event);
};

const retryLoad = async (event) => {
  event?.stopPropagation();

  const imageElements = document.querySelectorAll(".image-display-wrapper img");
  const retryPromises = [];

  imageElements.forEach((img) => {
    const url = img.src;
    if (failedImages.value.has(url)) {
      const currentRetries = retryCount.value.get(url) || 0;

      if (currentRetries < 3) {
        // 最多重试3次
        loadingImages.value.add(url);
        failedImages.value.delete(url);

        // 重新加载图片
        const retryPromise = new Promise((resolve) => {
          const newImg = new Image();
          newImg.onload = () => {
            // 强制刷新Element Plus的图片组件
            img.src = url + "?retry=" + Date.now();
            resolve(true);
          };
          newImg.onerror = () => {
            resolve(false);
          };
          newImg.src = url;
        });

        retryPromises.push(retryPromise);
      } else {
        ElMessage.warning("图片重试次数已达上限");
      }
    }
  });

  if (retryPromises.length > 0) {
    ElMessage.info("正在重新加载图片...");

    try {
      const results = await Promise.all(retryPromises);
      const successCount = results.filter(Boolean).length;

      if (successCount > 0) {
        ElMessage.success(`成功重新加载 ${successCount} 张图片`);
      } else {
        ElMessage.error("图片重新加载失败，请检查网络连接");
      }
    } catch (error) {
      log.error("重试加载图片时出错:", error);
      ElMessage.error("重试加载图片时出错");
    }
  }

  emit("retryLoad", event);
};

// 暴露方法给父组件
defineExpose({
  retryLoad,
  hasValidImage,
  hasAnyImages,
});
</script>

<style lang="scss" scoped>
.image-display-wrapper {
  .table-image-preview {
    display: flex;
    justify-content: center;
    align-items: center;

    .image-container {
      position: relative;
    }

    .no-image {
      display: flex;
      flex-direction: column;
      justify-content: center;
      align-items: center;
      width: 60px;
      height: 40px;
      background: #f5f7fa;
      border-radius: 4px;
      color: #c0c4cc;
      font-size: 12px;

      .no-image-text {
        margin-top: 2px;
        font-size: 10px;
      }
    }
  }

  .detail-images {
    .featured-image-section {
      margin-bottom: 24px;

      h5 {
        margin-bottom: 12px;
        color: #606266;
        font-size: 14px;
        font-weight: 500;
      }

      .featured-image-container {
        text-align: center;

        .image-caption {
          margin-top: 8px;
          font-size: 12px;
          color: #909399;
          text-align: center;
        }
      }
    }

    .additional-images-section {
      h5 {
        margin-bottom: 12px;
        color: #606266;
        font-size: 14px;
        font-weight: 500;
      }

      .images-grid {
        display: flex;
        gap: 16px;
        flex-wrap: wrap;

        .image-item {
          .image-caption-small {
            margin-top: 6px;
            font-size: 11px;
            color: #909399;
            text-align: center;
            width: 150px;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
          }
        }
      }
    }

    .no-images-state {
      text-align: center;
      padding: 40px 20px;

      .empty-icon {
        font-size: 80px;
        color: #c0c4cc;
      }
    }
  }
}

// 图片占位符样式
.image-placeholder {
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  width: 100%;
  height: 100%;
  background: #f5f7fa;
  color: #c0c4cc;

  .loading-icon {
    animation: rotate 2s linear infinite;
  }

  &.large {
    span {
      margin-top: 8px;
      font-size: 14px;
    }
  }

  &.small {
    font-size: 12px;
  }
}

// 图片错误样式
.image-error {
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  width: 100%;
  height: 100%;
  background: #f5f7fa;
  color: #c0c4cc;
  cursor: pointer;
  transition: all 0.3s ease;

  &:hover {
    background: #ebeef5;
    color: #909399;
  }

  .error-text {
    margin-top: 4px;
    font-size: 12px;
  }

  .retry-hint {
    margin-top: 2px;
    font-size: 10px;
    color: #409eff;
  }

  &.large {
    padding: 20px;

    .error-text {
      margin-top: 8px;
      font-size: 14px;
    }

    .el-button {
      margin-top: 12px;
    }

    .error-details {
      margin-top: 8px;
      font-size: 10px;
      color: #909399;
      word-break: break-all;
      text-align: center;
      max-width: 300px;
    }
  }

  &.small {
    .error-text {
      font-size: 10px;
    }
  }
}

// 旋转动画
@keyframes rotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

// 响应式设计
@media (max-width: 768px) {
  .detail-images {
    .images-grid {
      gap: 12px;

      .image-item {
        .image-caption-small {
          width: 120px;
        }
      }
    }
  }
}

/* 深色主题优化 */
.dark {
  .table-image-preview {
    .no-image {
      background: rgba(31, 41, 55, 0.8) !important;
      color: #9ca3af !important;
      border: 1px solid rgba(75, 85, 99, 0.3);

      .el-icon {
        color: #6b7280 !important;
      }

      .no-image-text {
        color: #9ca3af !important;
      }
    }
  }

  .image-placeholder {
    background: rgba(31, 41, 55, 0.8) !important;
    color: #9ca3af !important;
    border: 1px solid rgba(75, 85, 99, 0.3);

    .loading-icon {
      color: #6b7280 !important;
    }

    &.large span,
    &.small {
      color: #9ca3af !important;
    }
  }

  .image-error {
    background: rgba(31, 41, 55, 0.8) !important;
    color: #9ca3af !important;
    border: 1px solid rgba(75, 85, 99, 0.3);

    &:hover {
      background: rgba(55, 65, 81, 0.9) !important;
      color: #d1d5db !important;
    }

    .el-icon {
      color: #6b7280 !important;
    }

    .error-text {
      color: #9ca3af !important;
    }

    .retry-hint {
      color: #60a5fa !important;
    }

    &.large {
      .error-details {
        color: #9ca3af !important;
      }
    }
  }

  .detail-images {
    .featured-image-section h5,
    .additional-images-section h5 {
      color: #e5e7eb !important;
    }

    .image-caption,
    .image-caption-small {
      color: #9ca3af !important;
    }

    .no-images-state {
      .empty-icon {
        color: #6b7280 !important;
      }
    }
  }
}
</style>
