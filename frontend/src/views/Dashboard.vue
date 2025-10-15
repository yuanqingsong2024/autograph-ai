<template>
  <div class="dashboard">
    <!-- 页面标题 -->
    <div class="page-header">
      <p class="page-description">系统概览与数据统计</p>
    </div>
    
    <!-- 工作流程指示器 - 暂时隐藏，因为没有实际统计数据 -->
    <!-- <div class="workflow-section">
      <WorkflowIndicator ref="workflowIndicatorRef" />
    </div> -->
    
    <!-- 统计卡片 -->
    <div class="stats-grid">
      <el-card class="stats-card" shadow="hover">
        <div class="stats-content">
          <div class="stats-icon data-collection">
            <el-icon><Collection /></el-icon>
          </div>
          <div class="stats-info">
            <div class="stats-number">{{ formatNumber(stats.totalCollectedData) }}</div>
            <div class="stats-label">采集数据</div>
            <div class="stats-change positive">
              <el-icon><ArrowUp /></el-icon>
              {{ (stats.dataGrowth || 0) >= 0 ? '+' : '' }}{{ (stats.dataGrowth || 0).toFixed(2) }}%
            </div>
          </div>
        </div>
      </el-card>
      
      <el-card class="stats-card" shadow="hover">
        <div class="stats-content">
          <div class="stats-icon ai-generation">
            <el-icon><MagicStick /></el-icon>
          </div>
          <div class="stats-info">
            <div class="stats-number">{{ formatNumber(stats.totalGeneratedContent) }}</div>
            <div class="stats-label">生成内容</div>
            <div class="stats-change positive">
              <el-icon><ArrowUp /></el-icon>
              {{ (stats.contentGrowth || 0) >= 0 ? '+' : '' }}{{ (stats.contentGrowth || 0).toFixed(2) }}%
            </div>
          </div>
        </div>
      </el-card>
      
      <el-card class="stats-card" shadow="hover">
        <div class="stats-content">
          <div class="stats-icon publishing">
            <el-icon><Share /></el-icon>
          </div>
          <div class="stats-info">
            <div class="stats-number">{{ formatNumber(stats.totalPublishedContent) }}</div>
            <div class="stats-label">发布内容</div>
            <div class="stats-change positive">
              <el-icon><ArrowUp /></el-icon>
              {{ (stats.publishGrowth || 0) >= 0 ? '+' : '' }}{{ (stats.publishGrowth || 0).toFixed(2) }}%
            </div>
          </div>
        </div>
      </el-card>
      
      <el-card class="stats-card" shadow="hover">
        <div class="stats-content">
          <div class="stats-icon success-rate">
            <el-icon><TrendCharts /></el-icon>
          </div>
          <div class="stats-info">
            <div class="stats-number">{{ formatPercentage(stats.successRate / 100) }}</div>
            <div class="stats-label">成功率</div>
            <div class="stats-change positive">
              <el-icon><ArrowUp /></el-icon>
              {{ (stats.rateGrowth || 0) >= 0 ? '+' : '' }}{{ (stats.rateGrowth || 0).toFixed(2) }}%
            </div>
          </div>
        </div>
      </el-card>
    </div>
    
    <!-- 图表区域 -->
    <div class="charts-grid">
      <!-- 数据趋势图 -->
      <el-card class="chart-card" shadow="hover">
        <template #header>
          <div class="card-header">
            
            <el-select v-model="trendPeriod" size="small" style="min-width: 100px; max-width: 150px;">
              <el-option label="7天" value="7d" />
              <el-option label="30天" value="30d" />
              <el-option label="90天" value="90d" />
            </el-select>
          </div>
        </template>
        <div class="chart-container" ref="trendChartRef"></div>
      </el-card>
      
      <!-- 平台分布图 -->
      <el-card class="chart-card" shadow="hover">
        <template #header>
          <div class="card-header">
            
          </div>
        </template>
        <div class="chart-container" ref="platformChartRef"></div>
      </el-card>
    </div>
    
    <!-- 最近活动 -->
    <div class="activity-section">
      <el-card shadow="hover">
        <template #header>
          <div class="card-header">
            
            <el-button type="text" @click="refreshActivities">
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
          </div>
        </template>
        
        <el-timeline class="activity-timeline">
          <el-timeline-item
            v-for="activity in recentActivities"
            :key="activity.id"
            :timestamp="formatDate(activity.time)"
            :type="activity.type"
            :icon="getActivityIcon(activity.action)"
          >
            <div class="activity-content">
              <div class="activity-title">{{ activity.title }}</div>
              <div class="activity-description">{{ activity.description }}</div>
              <div class="activity-meta">
                <el-tag :type="getActivityTagType(activity.status)" size="small">
                  {{ activity.status }}
                </el-tag>
                <span class="activity-user">{{ activity.user }}</span>
              </div>
            </div>
          </el-timeline-item>
        </el-timeline>
        
        <div v-if="recentActivities.length === 0" class="no-activities">
          <el-empty description="暂无活动记录" />
        </div>
      </el-card>
    </div>
    
    <!-- 快速操作 -->
    <div class="quick-actions">
      <el-card shadow="hover">
        <template #header>
          
        </template>
        
        <div class="actions-grid">
          <div class="action-item" @click="goToDataCollection">
            <div class="action-icon data-collection">
              <el-icon><Collection /></el-icon>
            </div>
            <div class="action-text">
              <div class="action-title">数据采集</div>
              <div class="action-desc">采集热门内容</div>
            </div>
          </div>
          
          <div class="action-item" @click="goToAiGeneration">
            <div class="action-icon ai-generation">
              <el-icon><MagicStick /></el-icon>
            </div>
            <div class="action-text">
              <div class="action-title">AI生成</div>
              <div class="action-desc">智能内容创作</div>
            </div>
          </div>
          
          <div class="action-item" @click="goToPublishing">
            <div class="action-icon publishing">
              <el-icon><Share /></el-icon>
            </div>
            <div class="action-text">
              <div class="action-title">内容发布</div>
              <div class="action-desc">多平台发布</div>
            </div>
          </div>
          
          <div class="action-item" @click="goToSettings">
            <div class="action-icon settings">
              <el-icon><Setting /></el-icon>
            </div>
            <div class="action-text">
              <div class="action-title">系统设置</div>
              <div class="action-desc">配置管理</div>
            </div>
          </div>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { formatDate, formatNumber, formatPercentage } from '@/utils'
import api from '@/api'
import WorkflowIndicator from '@/components/WorkflowIndicator.vue'
import {
  Collection,
  MagicStick,
  Share,
  TrendCharts,
  ArrowUp,
  Refresh,
  Setting
} from '@element-plus/icons-vue'

const router = useRouter()

// 工作流程指示器引用
const workflowIndicatorRef = ref()

// 图表引用
const trendChartRef = ref()
const platformChartRef = ref()

// 趋势周期
const trendPeriod = ref('7d')

// 统计数据
const stats = reactive({
  totalCollectedData: 0,
  totalGeneratedContent: 0,
  totalPublishedContent: 0,
  successRate: 0,
  dataGrowth: 0,
  contentGrowth: 0,
  publishGrowth: 0,
  rateGrowth: 0
})

// 最近活动
const recentActivities = ref([])

// 获取活动图标
const getActivityIcon = (action) => {
  const iconMap = {
    collect: Collection,
    generate: MagicStick,
    publish: Share,
    config: Setting
  }
  return iconMap[action] || Setting
}

// 获取活动标签类型
const getActivityTagType = (status) => {
  const typeMap = {
    '成功': 'success',
    '完成': 'primary',
    '失败': 'danger',
    '进行中': 'warning'
  }
  return typeMap[status] || 'info'
}

// 初始化图表
const initCharts = async () => {
  await nextTick()
  
  // 这里可以使用 ECharts 或其他图表库
  // 由于没有引入图表库，这里只是占位
  if (trendChartRef.value) {
    trendChartRef.value.innerHTML = '<div style="height: 300px; display: flex; align-items: center; justify-content: center; color: #909399;">趋势图表区域</div>'
  }
  
  if (platformChartRef.value) {
    platformChartRef.value.innerHTML = '<div style="height: 300px; display: flex; align-items: center; justify-content: center; color: #909399;">平台分布图表区域</div>'
  }
}

// 加载统计数据
const loadStats = async () => {
  try {
    // 获取数据采集统计
    try {
      const dataCollectionResponse = await api.dataCollection.getList({ 
        page: 1, 
        size: 1
        // 不需要手动传递user_id，后端会从token中获取
      })
      console.log('数据采集响应:', dataCollectionResponse)
      stats.totalCollectedData = dataCollectionResponse?.data?.total || 0
    } catch (error) {
      console.warn('获取数据采集统计失败:', error)
      stats.totalCollectedData = 0
    }
    
    // 获取AI生成内容统计
    try {
      const aiGenerationResponse = await api.aiGeneration.getList({ 
        page: 1, 
        size: 1
        // 不需要手动传递user_id，后端会从token中获取
      })
      console.log('AI生成响应:', aiGenerationResponse)
      stats.totalGeneratedContent = aiGenerationResponse?.data?.total || 0
    } catch (error) {
      console.warn('获取AI生成统计失败:', error)
      stats.totalGeneratedContent = 0
    }
    
    // 获取发布统计
    try {
      const publishingStatsResponse = await api.publishing.getStats()
      console.log('发布统计响应:', publishingStatsResponse)
      stats.totalPublishedContent = publishingStatsResponse?.data?.totalPublished || 0
      stats.successRate = publishingStatsResponse?.data?.successRate || 0
    } catch (error) {
      console.warn('获取发布统计失败:', error)
      stats.totalPublishedContent = 0
      stats.successRate = 0
    }
    
    // 获取发布记录统计
    try {
      const publishingResponse = await api.publishing.getList({ page: 1, size: 1 })
      console.log('发布记录响应:', publishingResponse)
      // 这里可以根据需要处理发布记录数据
    } catch (error) {
      console.warn('获取发布记录失败:', error)
    }
    
    // 获取真实的增长率数据
    try {
      const growthStatsResponse = await api.statistics.getGrowthStats()
      console.log('增长率统计响应:', growthStatsResponse)
      
      if (growthStatsResponse?.data) {
        stats.dataGrowth = growthStatsResponse.data.dataGrowth || 0
        stats.contentGrowth = growthStatsResponse.data.contentGrowth || 0
        stats.publishGrowth = growthStatsResponse.data.publishGrowth || 0
        stats.rateGrowth = growthStatsResponse.data.rateGrowth || 0
      } else {
        // 如果没有历史数据，显示0%增长
        stats.dataGrowth = 0
        stats.contentGrowth = 0
        stats.publishGrowth = 0
        stats.rateGrowth = 0
      }
    } catch (error) {
      console.warn('获取增长率统计失败:', error)
      // 如果API调用失败，显示0%增长
      stats.dataGrowth = 0
      stats.contentGrowth = 0
      stats.publishGrowth = 0
      stats.rateGrowth = 0
    }
    
    console.log('统计数据加载完成:', stats)
    
  } catch (error) {
    console.error('加载统计数据失败:', error)
    ElMessage.error('加载统计数据失败: ' + (error.message || '未知错误'))
  }
}

// 刷新活动
const refreshActivities = async () => {
  try {
    // 这里可以调用API获取最新活动
    // const response = await api.getRecentActivities()
    // recentActivities.value = response.data
    
    ElMessage.success('活动数据已刷新')
  } catch (error) {
    console.error('刷新活动失败:', error)
    ElMessage.error('刷新活动失败')
  }
}

// 快速操作导航
const goToDataCollection = () => {
  console.log('点击了数据采集按钮')
  console.log('router对象:', router)
  try {
    router.push('/data-collection')
    console.log('导航到数据采集页面成功')
  } catch (error) {
    console.error('导航失败:', error)
  }
}

const goToAiGeneration = () => {
  console.log('点击了AI生成按钮')
  console.log('router对象:', router)
  try {
    router.push('/ai-generation')
    console.log('导航到AI生成页面成功')
  } catch (error) {
    console.error('导航失败:', error)
  }
}

const goToPublishing = () => {
  console.log('点击了内容发布按钮')
  console.log('router对象:', router)
  try {
    router.push('/publishing')
    console.log('导航到发布页面成功')
  } catch (error) {
    console.error('导航失败:', error)
  }
}

const goToSettings = () => {
  console.log('点击了系统设置按钮')
  console.log('router对象:', router)
  try {
    router.push('/settings')
    console.log('导航到设置页面成功')
  } catch (error) {
    console.error('导航失败:', error)
  }
}

onMounted(() => {
  loadStats()
  initCharts()
})
</script>

<style lang="scss" scoped>
.dashboard {
  padding: 0;
}

.page-header {
  margin-bottom: 24px;
  
  .page-title {
    font-size: 24px;
    font-weight: 600;
    color: #303133;
    margin: 0 0 8px 0;
    
    .dark & {
      color: #f9fafb;
    }
  }
  
  .page-description {
    color: #606266;
    margin: 0;
    
    .dark & {
      color: #d1d5db;
    }
  }
}

.workflow-section {
  margin-bottom: 24px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 20px;
  margin-bottom: 24px;
}

.stats-card {
  .stats-content {
    display: flex;
    align-items: center;
    gap: 16px;
  }
  
  .stats-icon {
    width: 60px;
    height: 60px;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 24px;
    color: #fff;
    
    &.data-collection {
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
    
    &.ai-generation {
      background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
    }
    
    &.publishing {
      background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
    }
    
    &.success-rate {
      background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
    }
  }
  
  .stats-info {
    flex: 1;
  }
  
  .stats-number {
    font-size: 28px;
    font-weight: 700;
    color: #303133;
    line-height: 1;
    margin-bottom: 4px;
    
    .dark & {
      color: #f9fafb;
    }
  }
  
  .stats-label {
    font-size: 14px;
    color: #606266;
    margin-bottom: 8px;
    
    .dark & {
      color: #d1d5db;
    }
  }
  
  .stats-change {
    display: flex;
    align-items: center;
    gap: 4px;
    font-size: 12px;
    
    &.positive {
      color: #67c23a;
    }
    
    &.negative {
      color: #f56c6c;
    }
  }
}

.charts-grid {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 20px;
  margin-bottom: 24px;
}

.chart-card {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  
  .card-title {
    font-size: 16px;
    font-weight: 600;
    color: #303133;
    
    .dark & {
      color: #f9fafb;
    }
  }
  
  .chart-container {
    width: 100%;
    height: auto;
    min-height: 300px;
    max-height: none;
    background: #fafafa;
    border-radius: 8px;
    
    .dark & {
      background: #374151;
    }
  }
}

.activity-section {
  margin-bottom: 24px;
  
  .activity-timeline {
    max-height: none;
    height: auto;
    overflow-y: auto;
    
    &::-webkit-scrollbar {
      width: 4px;
    }
    
    &::-webkit-scrollbar-track {
      background: #f1f1f1;
    }
    
    &::-webkit-scrollbar-thumb {
      background: #c1c1c1;
      border-radius: 2px;
    }
  }
  
  .activity-content {
    .activity-title {
      font-weight: 600;
      color: #303133;
      margin-bottom: 4px;
      
      .dark & {
        color: #f9fafb;
      }
    }
    
    .activity-description {
      color: #606266;
      font-size: 14px;
      margin-bottom: 8px;
      
      .dark & {
        color: #d1d5db;
      }
    }
    
    .activity-meta {
      display: flex;
      align-items: center;
      gap: 12px;
      
      .activity-user {
        font-size: 12px;
        color: #909399;
        
        .dark & {
          color: #9ca3af;
        }
      }
    }
  }
  
  .no-activities {
    padding: 40px 0;
  }
}

.quick-actions {
  .actions-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 16px;
  }
  
  .action-item {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 16px;
    border-radius: 8px;
    background: #f8f9fa;
    cursor: pointer;
    transition: all 0.3s;
    
    &:hover {
      background: #e9ecef;
      transform: translateY(-2px);
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
    }
    
    .dark & {
      background: #374151;
      
      &:hover {
        background: #4b5563;
      }
    }
  }
  
  .action-icon {
    width: 40px;
    height: 40px;
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 18px;
    color: #fff;
    
    &.data-collection {
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
    
    &.ai-generation {
      background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
    }
    
    &.publishing {
      background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
    }
    
    &.settings {
      background: linear-gradient(135deg, #a8edea 0%, #fed6e3 100%);
      color: #333;
    }
  }
  
  .action-text {
    .action-title {
      font-weight: 600;
      color: #303133;
      margin-bottom: 2px;
      
      .dark & {
        color: #f9fafb;
      }
    }
    
    .action-desc {
      font-size: 12px;
      color: #606266;
      
      .dark & {
        color: #d1d5db;
      }
    }
  }
}

// 响应式设计
@media (max-width: 768px) {
  .charts-grid {
    grid-template-columns: 1fr;
  }
  
  .stats-grid {
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  }
  
  .actions-grid {
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  }
}

@media (max-width: 480px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }
  
  .actions-grid {
    grid-template-columns: 1fr;
  }
}
</style>