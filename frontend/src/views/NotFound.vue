<template>
  <div class="not-found-container">
    <div class="not-found-content">
      <div class="error-code">404</div>
      <h2 class="error-title">页面不存在</h2>
      <p class="error-desc">您访问的页面可能已被移除、更名或暂时不可用</p>
      <ProductFeedback source="not_found" />
      <div class="error-actions">
        <el-button type="primary" size="large" @click="goHome">
          <el-icon><HomeFilled /></el-icon>
          返回首页
        </el-button>
        <el-button size="large" @click="goBack">
          <el-icon><Back /></el-icon>
          返回上页
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import ProductFeedback from "@/components/ProductFeedback.vue";
import { useRouter } from "vue-router";
import { HomeFilled, Back } from "@element-plus/icons-vue";

const router = useRouter();

const goHome = () => router.push("/");
const goBack = () => {
  if (window.history.length > 1) {
    router.go(-1);
  } else {
    router.push("/");
  }
};
</script>

<style scoped>
.not-found-container {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  background: var(--el-bg-color, #f5f7fa);
  padding: 2rem;
}

.not-found-content {
  text-align: center;
  max-width: 480px;
}

.error-code {
  font-size: 8rem;
  font-weight: 800;
  line-height: 1;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  background-clip: text;
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  margin-bottom: 1rem;
  user-select: none;
}

.error-title {
  font-size: 1.5rem;
  font-weight: 600;
  color: var(--el-text-color-primary, #303133);
  margin-bottom: 0.75rem;
}

.error-desc {
  font-size: 0.95rem;
  color: var(--el-text-color-secondary, #909399);
  margin-bottom: 2rem;
  line-height: 1.6;
}

.error-actions {
  display: flex;
  gap: 1rem;
  justify-content: center;
}

/* 暗色主题适配 */
[data-theme="dark"] .not-found-container,
.dark .not-found-container {
  background: var(--el-bg-color, #141414);
}
</style>
