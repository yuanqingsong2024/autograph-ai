<template>
  <div class="dashboard page-background">
    <PageTemplate
      title="仪表盘"
      subtitle="欢迎回来！深入分析系统运行状态和数据流"
      icon="ti-dashboard"
    >
      <template #actions>
        <el-button size="small" @click="refresh">
          <span class="ti ti-refresh"></span>
          刷新
        </el-button>
      </template>

      <!-- 统计卡片 -->
      <div class="stats-grid">
        <StatCard
          value="运行中"
          label="系统状态"
          icon="ti-sun"
          type="green"
        />
        <StatCard
          value="100%"
          label="服务连通性"
          icon="ti-wifi"
          type="blue"
        />
        <StatCard
          value="实时"
          label="数据更新"
          icon="ti-clock"
          type="purple"
        />
      </div>

      <!-- 快捷操作 -->
      <PageCard title="快捷操作" icon="ti lightning">
        <template #actions>
          <el-button type="primary" size="small">
            <span class="ti ti-plus"></span>
            新建内容
          </el-button>
        </template>
        <div class="quick-actions">
          <div class="action-item">
            <span class="ti ti-pencil"></span>
            <span>AI 创作</span>
          </div>
          <div class="action-item">
            <span class="ti ti-search"></span>
            <span>SEO 分析</span>
          </div>
          <div class="action-item">
            <span class="ti ti-sparkles"></span>
            <span>GEO 优化</span>
          </div>
          <div class="action-item">
            <span class="ti ti-robot"></span>
            <span>AI 监控</span>
          </div>
        </div>
      </PageCard>

      <!-- 推荐内容 -->
      <div class="dashboard-bottom">
        <RecommendationPanel
          title="热门话题"
          type="trending"
          :limit="8"
          :show-filters="false"
          class="recommendation-panel"
          @topic-click="handleTopicClick"
        />
      </div>

      <!-- Tabs -->
      <el-tabs v-model="activeTab" class="dashboard-tabs">
        <el-tab-pane label="概览" name="overview">
          <OverviewTab v-if="activeTab === 'overview'" />
        </el-tab-pane>
        <el-tab-pane label="深入分析" name="analytics">
          <AnalyticsTab v-if="activeTab === 'analytics'" />
        </el-tab-pane>
      </el-tabs>
    </PageTemplate>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue";
import PageTemplate from "@/components/PageTemplate.vue";
import StatCard from "@/components/StatCard.vue";
import PageCard from "@/components/PageCard.vue";
import OverviewTab from "./components/OverviewTab.vue";
import AnalyticsTab from "./components/AnalyticsTab.vue";
import RecommendationPanel from "@/components/RecommendationPanel.vue";
import { ElMessage } from "element-plus";

const activeTab = ref("overview");

function refresh() {
  ElMessage.success("数据已刷新");
}

function handleTopicClick(topic: { id: string; title?: string }) {
  ElMessage.info(`已选择话题: ${topic.title || topic.id}`);
}
</script>

<style scoped lang="scss">
.dashboard {
  width: 100%;
  min-height: 100vh;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 12px;
}

.quick-actions {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.action-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 16px;
  background: #fafbfc;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s ease;

  .ti {
    font-size: 24px;
    color: #4a90d9;
  }

  span:last-child {
    font-size: 12px;
    color: #5a6778;
  }

  &:hover {
    background: #e8f4fd;
    transform: translateY(-2px);
    
    .ti {
      color: #3a7bc8;
    }
  }
}

.dashboard-tabs {
  :deep(.el-tabs__header) {
    margin-bottom: 12px;
  }
  
  :deep(.el-tabs__nav-wrap::after) {
    height: 1px;
    background-color: #e2e6ea;
  }
  
  :deep(.el-tabs__item) {
    font-size: 14px;
    height: 40px;
    line-height: 40px;
    color: #5a6778;
    
    &.is-active {
      color: #4a90d9;
      font-weight: 600;
    }
    
    &:hover {
      color: #4a90d9;
    }
  }
}

.dashboard-bottom {
  margin-bottom: 16px;
}

@media (max-width: 768px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }
  
  .quick-actions {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
