<template>
  <div class="progressive-image" :class="{ loaded: isLoaded, error: hasError }">
    <!-- 骨架屏加载器 -->
    <SkeletonLoader
      v-if="!isLoaded && !hasError"
      type="image"
      :width="width"
      :height="height"
      :border-radius="borderRadius"
    />

    <!-- 实际图片 -->
    <img
      v-show="isLoaded"
      ref="imageRef"
      :src="currentSrc"
      :alt="alt"
      :class="imageClass"
      :style="imageStyle"
      @load="handleLoad"
      @error="handleError"
    />

    <!-- 错误占位 -->
    <div v-if="hasError" class="image-error" :style="imageStyle">
      <el-icon class="error-icon"><PictureFilled /></el-icon>
      <span class="error-text">{{ errorText }}</span>
      <el-button
        v-if="retryable"
        type="primary"
        size="small"
        text
        @click="retry"
      >
        重试加载
      </el-button>
    </div>

    <!-- 加载进度 -->
    <div v-if="showProgress && !isLoaded && !hasError" class="loading-progress">
      <el-progress
        :percentage="loadProgress"
        :show-text="false"
        :stroke-width="2"
      />
    </div>
  </div>
</template>

<script setup>
/**
 * ProgressiveImage - 渐进式图片加载组件
 *
 * 特性:
 * - 骨架屏占位
 * - 懒加载支持
 * - 错误处理和重试
 * - 加载进度显示
 * - 渐进式加载动画
 */

import { ref, computed, onMounted, onBeforeUnmount, watch } from "vue";
import { PictureFilled } from "@element-plus/icons-vue";
import SkeletonLoader from "./SkeletonLoader.vue";

const props = defineProps({
  // 图片源
  src: {
    type: String,
    required: true,
  },

  // 低质量占位图（可选）
  placeholder: {
    type: String,
    default: "",
  },

  // 替代文本
  alt: {
    type: String,
    default: "",
  },

  // 宽度
  width: {
    type: [String, Number],
    default: "100%",
  },

  // 高度
  height: {
    type: [String, Number],
    default: "auto",
  },

  // 圆角
  borderRadius: {
    type: String,
    default: "8px",
  },

  // 是否懒加载
  lazy: {
    type: Boolean,
    default: true,
  },

  // 懒加载阈值（像素）
  threshold: {
    type: Number,
    default: 100,
  },

  // 是否可重试
  retryable: {
    type: Boolean,
    default: true,
  },

  // 最大重试次数
  maxRetries: {
    type: Number,
    default: 3,
  },

  // 是否显示加载进度
  showProgress: {
    type: Boolean,
    default: false,
  },

  // 错误提示文本
  errorText: {
    type: String,
    default: "图片加载失败",
  },

  // 自定义图片类名
  imageClass: {
    type: String,
    default: "",
  },
});

const emit = defineEmits(["load", "error", "retry"]);

// 状态
const isLoaded = ref(false);
const hasError = ref(false);
const retryCount = ref(0);
const loadProgress = ref(0);
const imageRef = ref(null);
const observer = ref(null);

// 当前图片源（支持占位图）
const currentSrc = computed(() => {
  if (props.placeholder && !isLoaded.value) {
    return props.placeholder;
  }
  return props.src;
});

// 图片样式
const imageStyle = computed(() => ({
  width: typeof props.width === "number" ? `${props.width}px` : props.width,
  height: typeof props.height === "number" ? `${props.height}px` : props.height,
  borderRadius: props.borderRadius,
}));

/**
 * 加载图片
 */
const loadImage = () => {
  if (!props.src) return;

  // 模拟加载进度
  if (props.showProgress) {
    const progressInterval = setInterval(() => {
      if (loadProgress.value < 90) {
        loadProgress.value += 10;
      }
    }, 100);

    // 清理定时器
    const cleanup = () => clearInterval(progressInterval);
    setTimeout(cleanup, 1000);
  }

  // 创建新图片对象预加载
  const img = new Image();
  img.src = props.src;

  img.onload = () => {
    isLoaded.value = true;
    hasError.value = false;
    loadProgress.value = 100;
    emit("load", img);
  };

  img.onerror = () => {
    handleError();
  };
};

/**
 * 处理加载完成
 */
const handleLoad = () => {
  isLoaded.value = true;
  hasError.value = false;
  loadProgress.value = 100;
  emit("load", imageRef.value);
};

/**
 * 处理加载错误
 */
const handleError = () => {
  if (retryCount.value < props.maxRetries) {
    // 自动重试
    setTimeout(
      () => {
        retry();
      },
      1000 * (retryCount.value + 1),
    ); // 指数退避
  } else {
    hasError.value = true;
    isLoaded.value = false;
    emit("error", new Error("Image load failed"));
  }
};

/**
 * 重试加载
 */
const retry = () => {
  retryCount.value++;
  hasError.value = false;
  isLoaded.value = false;
  loadProgress.value = 0;
  emit("retry", retryCount.value);
  loadImage();
};

/**
 * 设置懒加载
 */
const setupLazyLoad = () => {
  if (!props.lazy || !imageRef.value) return;

  observer.value = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          loadImage();
          observer.value?.disconnect();
        }
      });
    },
    {
      rootMargin: `${props.threshold}px`,
    },
  );

  observer.value.observe(imageRef.value);
};

// 监听src变化
watch(
  () => props.src,
  () => {
    isLoaded.value = false;
    hasError.value = false;
    retryCount.value = 0;
    loadProgress.value = 0;

    if (props.lazy) {
      setupLazyLoad();
    } else {
      loadImage();
    }
  },
);

// 生命周期
onMounted(() => {
  if (props.lazy) {
    setupLazyLoad();
  } else {
    loadImage();
  }
});

onBeforeUnmount(() => {
  observer.value?.disconnect();
});
</script>

<style scoped>
.progressive-image {
  position: relative;
  display: inline-block;
  overflow: hidden;
}

.progressive-image img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  opacity: 0;
  transition: opacity 0.3s ease-in-out;
}

.progressive-image.loaded img {
  opacity: 1;
}

.image-error {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  background: #f5f5f5;
  color: #999;
}

.dark .image-error {
  background: #2a2a2a;
  color: #666;
}

.error-icon {
  font-size: 48px;
  opacity: 0.5;
}

.error-text {
  font-size: 14px;
}

.loading-progress {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  padding: 8px;
  background: rgba(0, 0, 0, 0.5);
}

/* 加载动画 */
@keyframes fadeIn {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

.progressive-image.loaded {
  animation: fadeIn 0.3s ease-in-out;
}
</style>
