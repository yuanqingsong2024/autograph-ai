<template>
  <div class="dashboard page-background">
    <div class="dashboard-container">
      <el-tabs v-model="activeTab" class="dashboard-tabs">
        <el-tab-pane label="概览" name="overview">
          <transition name="fade-slide" mode="out-in">
            <OverviewTab v-if="activeTab === 'overview'" />
          </transition>
        </el-tab-pane>
        <el-tab-pane label="深入分析" name="analytics">
          <transition name="fade-slide" mode="out-in">
            <AnalyticsTab v-if="activeTab === 'analytics'" :active="activeTab === 'analytics'" />
          </transition>
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import OverviewTab from "./components/OverviewTab.vue";
import AnalyticsTab from "./components/AnalyticsTab.vue";

const activeTab = ref("overview");
</script>

<style lang="scss" scoped>
.dashboard {
  width: 100%;
  max-width: 100%;
  overflow-x: hidden;
  box-sizing: border-box;
  min-height: 100vh;
  position: relative;
}

.dashboard-container {
  padding: 20px;
}

/* 调整 Tabs 样式以匹配整体风格 */
:deep(.el-tabs__nav-wrap::after) {
  height: 1px;
  background-color: var(--el-border-color-light);
}

:deep(.el-tabs__item) {
  font-size: 16px;
  height: 50px;
  line-height: 50px;
  color: var(--el-text-color-regular);
  transition: all 0.3s ease;

  &.is-active {
    color: var(--el-color-primary);
    font-weight: 600;
  }
  
  &:hover {
    color: var(--el-color-primary);
  }
}

:deep(.el-tabs__content) {
  padding-top: 20px;
  overflow: visible; /* 允许子元素溢出（如下拉菜单） */
}

/* Tab切换动画 */
.fade-slide-enter-active,
.fade-slide-leave-active {
  transition: opacity 0.3s ease, transform 0.3s ease;
}

.fade-slide-enter-from {
  opacity: 0;
  transform: translateX(10px);
}

.fade-slide-leave-to {
  opacity: 0;
  transform: translateX(-10px);
}
</style>
