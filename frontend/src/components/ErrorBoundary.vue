<template>
  <div v-if="hasError" class="error-boundary">
    <div class="error-container">
      <div class="error-icon">
        <el-icon size="48"><Warning /></el-icon>
      </div>
      <h2 class="error-title">出现了一些问题</h2>
      <p class="error-message">{{ errorMessage }}</p>

      <div class="error-actions">
        <el-button type="primary" @click="retry">
          <el-icon><Refresh /></el-icon>
          重试
        </el-button>
        <el-button @click="goHome">
          <el-icon><House /></el-icon>
          返回首页
        </el-button>
        <el-button v-if="showDetails" text @click="toggleDetails">
          {{ showErrorDetails ? "隐藏详情" : "显示详情" }}
        </el-button>
      </div>

      <div v-if="showErrorDetails" class="error-details">
        <h4>错误详情</h4>
        <div class="error-info">
          <p><strong>错误类型:</strong> {{ errorInfo.type }}</p>
          <p>
            <strong>时间:</strong> {{ formatTimestamp(errorInfo.timestamp) }}
          </p>
          <p><strong>页面:</strong> {{ errorInfo.url }}</p>
          <p><strong>用户代理:</strong> {{ errorInfo.userAgent }}</p>
        </div>

        <div v-if="errorInfo.stack" class="error-stack">
          <h5>堆栈跟踪</h5>
          <pre>{{ errorInfo.stack }}</pre>
        </div>

        <div class="error-context">
          <h5>上下文信息</h5>
          <pre>{{ JSON.stringify(errorInfo.context, null, 2) }}</pre>
        </div>
      </div>
    </div>
  </div>
  <slot v-else />
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("ErrorBoundary");
import { ref, reactive, onErrorCaptured, onMounted } from "vue";
import { useRouter } from "vue-router";
import { errorTracker } from "@/utils/monitoring-system";

// Props
const props = defineProps({
  fallback: {
    type: [String, Object],
    default: null,
  },
  onError: {
    type: Function,
    default: null,
  },
  showDetails: {
    type: Boolean,
    default: true,
  },
});

// 响应式数据
const hasError = ref(false);
const errorMessage = ref("");
const showErrorDetails = ref(false);
const errorInfo = reactive({
  type: "",
  message: "",
  stack: "",
  timestamp: 0,
  url: "",
  userAgent: "",
  context: {},
});

// 路由
const router = useRouter();

// 错误捕获
onErrorCaptured((error, instance, info) => {
  log.error("Error caught by boundary:", error);

  // 记录错误信息
  errorInfo.type = "Vue Component Error";
  errorInfo.message = error.message;
  errorInfo.stack = error.stack;
  errorInfo.timestamp = Date.now();
  errorInfo.url = window.location.href;
  errorInfo.userAgent = navigator.userAgent;
  errorInfo.context = {
    componentName: instance?.$options.name || "Unknown",
    errorInfo: info,
    props: instance?.$props,
    route: router.currentRoute.value,
  };

  // 设置用户友好的错误消息
  errorMessage.value = getErrorMessage(error);
  hasError.value = true;

  // 调用自定义错误处理器
  if (props.onError) {
    props.onError(error, instance, info);
  }

  // 发送错误到监控系统
  errorTracker.recordError({
    type: "component",
    message: error.message,
    stack: error.stack,
    component: instance?.$options.name,
    errorInfo: info,
    timestamp: Date.now(),
    url: window.location.href,
    userAgent: navigator.userAgent,
  });

  // 阻止错误继续传播
  return false;
});

// 全局错误处理
onMounted(() => {
  // 监听未捕获的错误
  window.addEventListener("error", handleGlobalError);
  window.addEventListener("unhandledrejection", handleUnhandledRejection);
});

const handleGlobalError = (event) => {
  if (!hasError.value) {
    errorInfo.type = "JavaScript Error";
    errorInfo.message = event.message;
    errorInfo.stack = event.error?.stack || "";
    errorInfo.timestamp = Date.now();
    errorInfo.url = window.location.href;
    errorInfo.userAgent = navigator.userAgent;
    errorInfo.context = {
      filename: event.filename,
      lineno: event.lineno,
      colno: event.colno,
    };

    errorMessage.value = getErrorMessage(
      event.error || new Error(event.message),
    );
    hasError.value = true;
  }
};

const handleUnhandledRejection = (event) => {
  if (!hasError.value) {
    const error = event.reason;

    errorInfo.type = "Unhandled Promise Rejection";
    errorInfo.message = error?.message || String(error);
    errorInfo.stack = error?.stack || "";
    errorInfo.timestamp = Date.now();
    errorInfo.url = window.location.href;
    errorInfo.userAgent = navigator.userAgent;
    errorInfo.context = {
      reason: error,
    };

    errorMessage.value = getErrorMessage(error);
    hasError.value = true;
  }
};

const getErrorMessage = (error) => {
  // 根据错误类型返回用户友好的消息
  const message = error?.message || String(error);

  if (message.includes("ChunkLoadError")) {
    return "页面资源加载失败，请刷新页面重试";
  }

  if (message.includes("Network")) {
    return "网络连接出现问题，请检查网络后重试";
  }

  if (message.includes("Permission")) {
    return "权限不足，请联系管理员";
  }

  if (message.includes("Timeout")) {
    return "请求超时，请稍后重试";
  }

  return "应用出现异常，请刷新页面或联系技术支持";
};

const retry = () => {
  hasError.value = false;
  errorMessage.value = "";
  showErrorDetails.value = false;

  // 重置错误信息
  Object.assign(errorInfo, {
    type: "",
    message: "",
    stack: "",
    timestamp: 0,
    url: "",
    userAgent: "",
    context: {},
  });

  // 刷新页面
  window.location.reload();
};

const goHome = () => {
  hasError.value = false;
  router.push("/");
};

const toggleDetails = () => {
  showErrorDetails.value = !showErrorDetails.value;
};

const formatTimestamp = (timestamp) => {
  return new Date(timestamp).toLocaleString();
};
</script>

<style scoped>
.error-boundary {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  background: #f5f7fa;
  padding: 20px;
}

.error-container {
  max-width: 600px;
  background: white;
  border-radius: 12px;
  padding: 40px;
  text-align: center;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.error-icon {
  color: #f56565;
  margin-bottom: 20px;
}

.error-title {
  color: #2d3748;
  margin: 0 0 12px 0;
  font-size: 24px;
  font-weight: 600;
}

.error-message {
  color: #718096;
  margin: 0 0 24px 0;
  font-size: 16px;
  line-height: 1.5;
}

.error-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
  flex-wrap: wrap;
  margin-bottom: 24px;
}

.error-details {
  text-align: left;
  background: #f7fafc;
  border-radius: 8px;
  padding: 20px;
  margin-top: 20px;
}

.error-details h4,
.error-details h5 {
  color: #2d3748;
  margin: 0 0 12px 0;
}

.error-info p {
  margin: 8px 0;
  color: #4a5568;
}

.error-stack pre,
.error-context pre {
  background: #edf2f7;
  padding: 12px;
  border-radius: 4px;
  font-size: 12px;
  overflow-x: auto;
  color: #2d3748;
}

@media (max-width: 768px) {
  .error-container {
    padding: 20px;
  }

  .error-actions {
    flex-direction: column;
  }

  .error-details {
    padding: 16px;
  }
}
</style>
