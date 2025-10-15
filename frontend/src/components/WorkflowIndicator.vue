<template>
  <div class="workflow-indicator">
    <div class="workflow-header">
      <h3>工作流程</h3>
      <el-button size="small" @click="refreshWorkflow">
        <el-icon><Refresh /></el-icon>
        刷新状态
      </el-button>
    </div>
    
    <div class="workflow-steps">
      <div 
        v-for="(step, index) in steps" 
        :key="step.id"
        class="workflow-step"
        :class="{ 
          'active': step.status === 'active',
          'completed': step.status === 'completed',
          'pending': step.status === 'pending',
          'error': step.status === 'error'
        }"
      >
        <!-- 步骤图标 -->
        <div class="step-icon">
          <el-icon v-if="step.status === 'completed'" class="icon-completed">
            <Check />
          </el-icon>
          <el-icon v-else-if="step.status === 'error'" class="icon-error">
            <Close />
          </el-icon>
          <el-icon v-else-if="step.status === 'active'" class="icon-active">
            <Loading />
          </el-icon>
          <span v-else class="step-number">{{ index + 1 }}</span>
        </div>
        
        <!-- 连接线 -->
        <div v-if="index < steps.length - 1" class="step-connector"></div>
        
        <!-- 步骤内容 -->
        <div class="step-content">
          <div class="step-title">{{ step.title }}</div>
          <div class="step-description">{{ step.description }}</div>
          <div v-if="step.count !== undefined" class="step-count">
            {{ step.count }} 项
          </div>
          <div v-if="step.lastUpdate" class="step-time">
            最后更新: {{ formatTime(step.lastUpdate) }}
          </div>
        </div>
        
        <!-- 步骤操作 -->
        <div class="step-actions">
          <el-button 
            v-if="step.actionButton"
            size="small" 
            :type="step.actionButton.type"
            @click="handleStepAction(step)"
          >
            {{ step.actionButton.text }}
          </el-button>
        </div>
      </div>
    </div>
    
    <!-- 整体统计 -->
    <div class="workflow-stats">
      <div class="stat-item">
        <span class="stat-label">总数据量:</span>
        <span class="stat-value">{{ totalDataCount }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">生成内容:</span>
        <span class="stat-value">{{ totalGeneratedContent }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">已发布:</span>
        <span class="stat-value">{{ totalPublishedContent }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">成功率:</span>
        <span class="stat-value">{{ successRate }}%</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Check, Close, Loading, Refresh } from '@element-plus/icons-vue'
import { formatDate } from '@/utils'
import api from '@/api'

// 路由实例
const router = useRouter()

// 响应式数据
const loading = ref(false)
const totalDataCount = ref(0)
const totalGeneratedContent = ref(0)
const totalPublishedContent = ref(0)

// 工作流程步骤
const steps = reactive([
  {
    id: 'data_collection',
    title: '数据采集',
    description: '收集和整理原始数据',
    status: 'pending',
    count: 0,
    lastUpdate: null,
    actionButton: {
      text: '去采集',
      type: 'primary',
      route: '/data-collection'
    }
  },
  {
    id: 'ai_generation',
    title: 'AI内容生成',
    description: '基于采集数据生成内容',
    status: 'pending',
    count: 0,
    lastUpdate: null,
    actionButton: {
      text: '去生成',
      type: 'success',
      route: '/ai-generation'
    }
  },
  {
    id: 'content_publishing',
    title: '内容发布',
    description: '将生成的内容发布到各平台',
    status: 'pending',
    count: 0,
    lastUpdate: null,
    actionButton: {
      text: '去发布',
      type: 'warning',
      route: '/publishing'
    }
  }
])

// 计算属性
const successRate = computed(() => {
  if (totalGeneratedContent.value === 0) return 0
  return Math.round((totalPublishedContent.value / totalGeneratedContent.value) * 100)
})

// 方法
const refreshWorkflow = async () => {
  try {
    loading.value = true
    
    // 获取数据采集统计
    try {
      const dataResponse = await api.dataCollection.getStats()
      const dataStats = dataResponse.data || {}
      
      steps[0].count = dataStats.totalCount || 0
      steps[0].lastUpdate = dataStats.lastUpdate
      steps[0].status = dataStats.totalCount > 0 ? 'completed' : 'pending'
      
      totalDataCount.value = dataStats.totalCount || 0
    } catch (error) {
      console.warn('获取数据采集统计失败:', error)
      steps[0].status = 'error'
    }
    
    // 获取AI生成统计
    try {
      const aiResponse = await api.aiGeneration.getStats()
      const aiStats = aiResponse.data || {}
      
      steps[1].count = aiStats.totalCount || 0
      steps[1].lastUpdate = aiStats.lastUpdate
      steps[1].status = aiStats.totalCount > 0 ? 'completed' : 'pending'
      
      totalGeneratedContent.value = aiStats.totalCount || 0
    } catch (error) {
      console.warn('获取AI生成统计失败:', error)
      steps[1].status = 'error'
    }
    
    // 获取发布统计
    try {
      const publishResponse = await api.publishing.getStats()
      const publishStats = publishResponse.data || {}
      
      steps[2].count = publishStats.totalPublished || 0
      steps[2].lastUpdate = publishStats.lastUpdate
      steps[2].status = publishStats.totalPublished > 0 ? 'completed' : 'pending'
      
      totalPublishedContent.value = publishStats.totalPublished || 0
    } catch (error) {
      console.warn('获取发布统计失败:', error)
      steps[2].status = 'error'
    }
    
    ElMessage.success('工作流程状态已更新')
    
  } catch (error) {
    console.error('刷新工作流程失败:', error)
    ElMessage.error('刷新工作流程失败')
  } finally {
    loading.value = false
  }
}

const handleStepAction = (step) => {
  console.log('WorkflowIndicator - 点击步骤按钮:', step)
  console.log('WorkflowIndicator - router对象:', router)
  
  if (step.actionButton?.route) {
    console.log('WorkflowIndicator - 准备导航到:', step.actionButton.route)
    try {
      router.push(step.actionButton.route)
      console.log('WorkflowIndicator - 导航成功')
    } catch (error) {
      console.error('WorkflowIndicator - 导航失败:', error)
    }
  } else {
    console.warn('WorkflowIndicator - 没有找到路由信息')
  }
}

const formatTime = (timestamp) => {
  if (!timestamp) return '暂无'
  return formatDate(timestamp)
}

// 生命周期
onMounted(() => {
  refreshWorkflow()
})

// 暴露方法给父组件
defineExpose({
  refreshWorkflow
})
</script>

<style scoped>
.workflow-indicator {
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.workflow-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid #ebeef5;
}

.workflow-header h3 {
  margin: 0;
  color: #303133;
  font-size: 18px;
  font-weight: 600;
}

.workflow-steps {
  position: relative;
  margin-bottom: 20px;
}

.workflow-step {
  display: flex;
  align-items: flex-start;
  gap: 15px;
  margin-bottom: 20px;
  position: relative;
}

.workflow-step:last-child {
  margin-bottom: 0;
}

.step-icon {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  font-size: 14px;
  flex-shrink: 0;
  position: relative;
  z-index: 2;
}

.workflow-step.pending .step-icon {
  background: #f5f7fa;
  color: #909399;
  border: 2px solid #e4e7ed;
}

.workflow-step.active .step-icon {
  background: #e6f7ff;
  color: #1890ff;
  border: 2px solid #1890ff;
}

.workflow-step.completed .step-icon {
  background: #f6ffed;
  color: #52c41a;
  border: 2px solid #52c41a;
}

.workflow-step.error .step-icon {
  background: #fff2f0;
  color: #ff4d4f;
  border: 2px solid #ff4d4f;
}

.icon-completed,
.icon-error,
.icon-active {
  font-size: 16px;
}

.step-connector {
  position: absolute;
  left: 15px;
  top: 32px;
  width: 2px;
  height: 40px;
  background: #e4e7ed;
  z-index: 1;
}

.workflow-step.completed .step-connector {
  background: #52c41a;
}

.step-content {
  flex: 1;
  min-width: 0;
}

.step-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.step-description {
  font-size: 14px;
  color: #606266;
  margin-bottom: 8px;
}

.step-count {
  font-size: 13px;
  color: #409eff;
  font-weight: 500;
  margin-bottom: 4px;
}

.step-time {
  font-size: 12px;
  color: #909399;
}

.step-actions {
  flex-shrink: 0;
}

.workflow-stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
  gap: 15px;
  padding: 15px;
  background: #f8f9fa;
  border-radius: 6px;
}

.stat-item {
  text-align: center;
}

.stat-label {
  display: block;
  font-size: 12px;
  color: #909399;
  margin-bottom: 4px;
}

.stat-value {
  display: block;
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

@media (max-width: 768px) {
  .workflow-indicator {
    padding: 15px;
  }
  
  .workflow-header {
    flex-direction: column;
    gap: 10px;
    align-items: flex-start;
  }
  
  .workflow-step {
    gap: 10px;
  }
  
  .step-icon {
    width: 28px;
    height: 28px;
    font-size: 12px;
  }
  
  .step-connector {
    left: 13px;
    top: 28px;
    height: 35px;
  }
  
  .workflow-stats {
    grid-template-columns: repeat(2, 1fr);
    gap: 10px;
  }
}
</style>