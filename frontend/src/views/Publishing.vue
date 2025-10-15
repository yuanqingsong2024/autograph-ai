<template>
  <div class="publishing">
    <!-- 页面标题 -->
    <div class="page-header">
      <p>将生成的内容发布到各大平台</p>
    </div>

    <!-- 发布配置 -->
    <el-card class="publish-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span>发布配置</span>
          <el-button type="primary" @click="publishContent" :loading="publishing">
            <el-icon><Upload /></el-icon>
            {{ publishing ? '发布中...' : '开始发布' }}
          </el-button>
        </div>
      </template>

      <el-form :model="publishForm" :rules="publishRules" ref="publishFormRef" label-width="120px">
        <el-form-item label="选择内容" prop="contentId">
          <el-select 
            v-model="publishForm.contentId" 
            placeholder="请选择要发布的内容" 
            style="width: 100%"
            @change="onContentSelect"
          >
            <el-option
              v-for="content in availableContents"
              :key="content.id"
              :label="content.title"
              :value="content.id"
            >
              <div class="content-option">
                <div class="content-title">{{ content.title }}</div>
                <div class="content-meta">
                  <el-tag size="small" type="info">{{ getContentTypeLabel(content.contentType) }}</el-tag>
                  <el-tag size="small" type="success">{{ getPlatformLabel(content.platform) }}</el-tag>
                  <span class="meta-text">{{ content.wordCount }}字</span>
                  <span class="meta-text">{{ formatDate(content.createdAt) }}</span>
                </div>
              </div>
            </el-option>
          </el-select>
        </el-form-item>

        <el-form-item label="发布平台" prop="platforms">
          <el-checkbox-group v-model="publishForm.platforms">
            <el-row :gutter="20">
              <el-col :span="8" v-for="platform in availablePlatforms" :key="platform.value">
                <el-checkbox :label="platform.value" :disabled="!platform.enabled">
                  <div class="platform-option">
                    <el-icon class="platform-icon" :class="platform.iconClass">
                      <component :is="platform.icon" />
                    </el-icon>
                    <span>{{ platform.label }}</span>
                    <el-tag v-if="!platform.enabled" size="small" type="warning">未配置</el-tag>
                  </div>
                </el-checkbox>
              </el-col>
            </el-row>
          </el-checkbox-group>
        </el-form-item>

        <el-form-item label="发布时间" prop="publishTime">
          <el-radio-group v-model="publishForm.publishType">
            <el-radio label="immediate">立即发布</el-radio>
            <el-radio label="scheduled">定时发布</el-radio>
          </el-radio-group>
          <el-date-picker
            v-if="publishForm.publishType === 'scheduled'"
            v-model="publishForm.publishTime"
            type="datetime"
            placeholder="选择发布时间"
            format="YYYY-MM-DD HH:mm:ss"
            value-format="YYYY-MM-DD HH:mm:ss"
            style="margin-left: 20px; min-width: 200px; max-width: 300px; flex: 1;"
          />
        </el-form-item>

        <el-form-item label="发布选项">
          <el-row :gutter="20">
            <el-col :span="8">
              <el-checkbox v-model="publishForm.autoOptimize">自动优化内容</el-checkbox>
            </el-col>
            <el-col :span="8">
              <el-checkbox v-model="publishForm.addWatermark">添加水印</el-checkbox>
            </el-col>
            <el-col :span="8">
              <el-checkbox v-model="publishForm.enableComments">开启评论</el-checkbox>
            </el-col>
          </el-row>
        </el-form-item>

        <el-form-item label="发布备注">
          <el-input
            v-model="publishForm.notes"
            type="textarea"
            :rows="3"
            placeholder="添加发布备注（可选）"
          />
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 发布进度 -->
    <el-card v-if="publishing" class="progress-card" shadow="hover">
      <template #header>
        <span>发布进度</span>
      </template>
      <div class="progress-content">
        <div v-for="platform in publishProgress" :key="platform.name" class="platform-progress">
          <div class="platform-info">
            <el-icon class="platform-icon">
              <component :is="platform.icon" />
            </el-icon>
            <span class="platform-name">{{ platform.label }}</span>
          </div>
          <el-progress 
            :percentage="platform.progress" 
            :status="platform.status"
            :stroke-width="8"
          />
          <span class="progress-text">{{ platform.message }}</span>
        </div>
      </div>
    </el-card>

    <!-- 发布统计 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <el-statistic title="今日发布" :value="stats.todayPublished" />
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <el-statistic title="本月发布" :value="stats.monthlyPublished" />
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <el-statistic title="成功率" :value="stats.successRate" suffix="%" />
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <el-statistic title="总发布量" :value="stats.totalPublished" />
        </el-card>
      </el-col>
    </el-row>

    <!-- 发布历史 -->
    <el-card class="history-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span>发布历史</span>
          <div class="header-actions">
            <el-input
              v-model="searchKeyword"
              placeholder="搜索发布记录"
              style="min-width: 200px; flex: 1; max-width: 300px; margin-right: 10px"
              clearable
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
            </el-input>
            <el-button @click="refreshHistory">
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
          </div>
        </div>
      </template>

      <div class="filter-bar">
        <el-row :gutter="20">
          <el-col :span="6">
            <el-select v-model="historyFilter.platform" placeholder="发布平台" clearable>
              <el-option label="全部" value="" />
              <el-option
                v-for="platform in availablePlatforms"
                :key="platform.value"
                :label="platform.label"
                :value="platform.value"
              />
            </el-select>
          </el-col>
          <el-col :span="6">
            <el-select v-model="historyFilter.status" placeholder="发布状态" clearable>
              <el-option label="全部" value="" />
              <el-option label="成功" value="success" />
              <el-option label="失败" value="failed" />
              <el-option label="进行中" value="pending" />
            </el-select>
          </el-col>
          <el-col :span="6">
            <el-date-picker
              v-model="historyFilter.dateRange"
              type="daterange"
              range-separator="至"
              start-placeholder="开始日期"
              end-placeholder="结束日期"
              format="YYYY-MM-DD"
              value-format="YYYY-MM-DD"
            />
          </el-col>
          <el-col :span="6">
            <el-button type="primary" @click="filterHistory">筛选</el-button>
            <el-button @click="resetFilter">重置</el-button>
          </el-col>
        </el-row>
      </div>

      <el-table :data="filteredHistory" v-loading="historyLoading" stripe>
        <el-table-column prop="title" label="内容标题" min-width="200" show-overflow-tooltip />
        <el-table-column prop="platform" label="发布平台" width="120">
          <template #default="{ row }">
            <div class="platform-cell">
              <el-icon class="platform-icon">
                <component :is="getPlatformIcon(row.platform)" />
              </el-icon>
              <span>{{ getPlatformLabel(row.platform) }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="publishTime" label="发布时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.publishTime) }}
          </template>
        </el-table-column>
        <el-table-column prop="views" label="阅读量" width="100">
          <template #default="{ row }">
            <span v-if="row.views !== null">{{ formatNumber(row.views) }}</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="likes" label="点赞数" width="100">
          <template #default="{ row }">
            <span v-if="row.likes !== null">{{ formatNumber(row.likes) }}</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="viewPublishDetail(row)">详情</el-button>
            <el-button 
              v-if="row.status === 'failed'" 
              size="small" 
              type="primary" 
              @click="retryPublish(row)"
            >
              重试
            </el-button>
            <el-button 
              v-if="row.status === 'success'" 
              size="small" 
              type="success" 
              @click="viewOnPlatform(row)"
            >
              查看
            </el-button>
            <el-button size="small" type="danger" @click="deletePublishRecord(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="pagination.currentPage"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <!-- 发布详情对话框 -->
    <el-dialog v-model="detailDialogVisible" title="发布详情" width="70%" top="5vh">
      <div v-if="selectedRecord" class="publish-detail">
        <div class="detail-header">
          <h3>{{ selectedRecord.title }}</h3>
          <div class="detail-meta">
            <el-tag :type="getStatusType(selectedRecord.status)">{{ getStatusLabel(selectedRecord.status) }}</el-tag>
            <span class="meta-item">平台: {{ getPlatformLabel(selectedRecord.platform) }}</span>
            <span class="meta-item">时间: {{ formatDate(selectedRecord.publishTime) }}</span>
          </div>
        </div>
        
        <div class="detail-content">
          <el-descriptions title="发布信息" :column="2" border>
            <el-descriptions-item label="发布平台">{{ getPlatformLabel(selectedRecord.platform) }}</el-descriptions-item>
            <el-descriptions-item label="发布状态">
              <el-tag :type="getStatusType(selectedRecord.status)">{{ getStatusLabel(selectedRecord.status) }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="发布时间">{{ formatDate(selectedRecord.publishTime) }}</el-descriptions-item>
            <el-descriptions-item label="阅读量">{{ selectedRecord.views || '-' }}</el-descriptions-item>
            <el-descriptions-item label="点赞数">{{ selectedRecord.likes || '-' }}</el-descriptions-item>
            <el-descriptions-item label="评论数">{{ selectedRecord.comments || '-' }}</el-descriptions-item>
            <el-descriptions-item label="分享数">{{ selectedRecord.shares || '-' }}</el-descriptions-item>
          </el-descriptions>
          
          <div v-if="selectedRecord.errorMessage" class="error-message">
            <h4>错误信息:</h4>
            <el-alert :title="selectedRecord.errorMessage" type="error" show-icon :closable="false" />
          </div>
          
          <div v-if="selectedRecord.platformUrl" class="platform-link">
            <h4>平台链接:</h4>
            <el-link :href="selectedRecord.platformUrl" target="_blank" type="primary">
              {{ selectedRecord.platformUrl }}
            </el-link>
          </div>
        </div>
      </div>
      
      <template #footer>
        <el-button @click="detailDialogVisible = false">关闭</el-button>
        <el-button 
          v-if="selectedRecord?.status === 'failed'" 
          type="primary" 
          @click="retryPublish(selectedRecord)"
        >
          重试发布
        </el-button>
        <el-button 
          v-if="selectedRecord?.platformUrl" 
          type="success" 
          @click="viewOnPlatform(selectedRecord)"
        >
          查看原文
        </el-button>
      </template>
    </el-dialog>

    <!-- 完整内容预览对话框 -->
    <el-dialog 
      v-model="contentPreviewDialogVisible" 
      title="完整内容预览" 
      width="80%" 
      top="5vh"
      :close-on-click-modal="false"
    >
      <div v-if="fullContentData" class="full-content-preview">
        <div class="content-header">
          <h2>{{ fullContentData.title }}</h2>
          <div class="content-meta">
            <el-tag size="small">{{ getContentTypeLabel(fullContentData.contentType) }}</el-tag>
            <el-tag size="small" type="success">{{ getPlatformLabel(fullContentData.platform) }}</el-tag>
            <span class="meta-item">{{ fullContentData.wordCount }}字</span>
            <span class="meta-item">质量评分: {{ fullContentData.qualityScore || 'N/A' }}/100</span>
            <span class="meta-item">{{ formatDate(fullContentData.createdAt) }}</span>
          </div>
        </div>
        
        <div class="content-body">
          <div class="content-text" v-html="fullContentData.content"></div>
        </div>
        
        <div v-if="fullContentData.tags && fullContentData.tags.length > 0" class="content-tags">
          <h4>标签</h4>
          <el-tag 
            v-for="tag in fullContentData.tags" 
            :key="tag" 
            class="tag-item"
          >
            {{ tag }}
          </el-tag>
        </div>
        
        <div v-if="fullContentData.summary" class="content-summary">
          <h4>摘要</h4>
          <p>{{ fullContentData.summary }}</p>
        </div>
      </div>
      
      <template #footer>
        <el-button @click="contentPreviewDialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="editContent">编辑内容</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Upload, Search, Refresh } from '@element-plus/icons-vue'
import { formatDate, formatNumber } from '@/utils'
import api from '@/api'

// 响应式数据
const publishing = ref(false)
const historyLoading = ref(false)
const detailDialogVisible = ref(false)
const selectedRecord = ref(null)
const searchKeyword = ref('')
const selectedContentPreview = ref(null) // 选中内容的预览数据
const contentPreviewDialogVisible = ref(false) // 完整内容预览对话框
const fullContentData = ref(null) // 完整内容数据

// 表单数据
const publishForm = reactive({
  contentId: '',
  platforms: [],
  publishType: 'immediate',
  publishTime: '',
  autoOptimize: true,
  addWatermark: false,
  enableComments: true,
  notes: ''
})

// 表单验证规则
const publishRules = {
  contentId: [{ required: true, message: '请选择要发布的内容', trigger: 'change' }],
  platforms: [{ required: true, message: '请选择发布平台', trigger: 'change' }]
}

const publishFormRef = ref()

// 发布进度
const publishProgress = ref([])

// 历史记录筛选
const historyFilter = reactive({
  platform: '',
  status: '',
  dateRange: null
})

// 分页
const pagination = reactive({
  currentPage: 1,
  pageSize: 10,
  total: 0
})

// 统计数据
const stats = reactive({
  todayPublished: 12,
  monthlyPublished: 156,
  successRate: 95.2,
  totalPublished: 1248
})

// 可用内容
const availableContents = ref([])

// 可用平台
const availablePlatforms = ref([])

// 发布历史数据
const historyData = ref([])

// 计算属性
const filteredHistory = computed(() => {
  let filtered = historyData.value
  
  if (searchKeyword.value) {
    filtered = filtered.filter(item => 
      item.title.includes(searchKeyword.value)
    )
  }
  
  if (historyFilter.platform) {
    filtered = filtered.filter(item => item.platform === historyFilter.platform)
  }
  
  if (historyFilter.status) {
    filtered = filtered.filter(item => item.status === historyFilter.status)
  }
  
  if (historyFilter.dateRange && historyFilter.dateRange.length === 2) {
    const [startDate, endDate] = historyFilter.dateRange
    filtered = filtered.filter(item => {
      const itemDate = item.publishTime.split(' ')[0]
      return itemDate >= startDate && itemDate <= endDate
    })
  }
  
  return filtered
})

// 方法
const publishContent = async () => {
  try {
    await publishFormRef.value.validate()
    
    publishing.value = true
    
    // 初始化发布进度
    publishProgress.value = publishForm.platforms.map(platform => {
      const platformInfo = availablePlatforms.value.find(p => p.value === platform)
      return {
        name: platform,
        label: platformInfo.label,
        icon: platformInfo.icon,
        progress: 0,
        status: '',
        message: '准备发布...'
      }
    })
    
    // 调用真实的发布API
    try {
      const response = await api.publishing.publish({
        content_id: publishForm.contentId,
        platforms: publishForm.platforms
      })
      
      // 更新发布进度为成功
      publishProgress.value.forEach(platform => {
        platform.progress = 100
        platform.status = 'success'
        platform.message = '发布成功'
      })
      
      ElMessage.success('发布成功！')
      
      // 刷新发布历史
      await refreshHistory()
      
    } catch (error) {
      console.error('发布失败:', error)
      
      // 更新发布进度为失败
      publishProgress.value.forEach(platform => {
        platform.progress = 100
        platform.status = 'exception'
        platform.message = '发布失败'
      })
      
      // ElMessage.error('发布失败：' + (error.response?.data?.detail || error.message)) // 移除重复的错误提示，让API拦截器处理
    }
    
  } catch (error) {
    console.error('表单验证失败:', error)
    // ElMessage.error('请检查表单输入') // 移除重复的错误提示，让API拦截器处理
  } finally {
    publishing.value = false
    setTimeout(() => {
      publishProgress.value = []
    }, 3000)
  }
}

const refreshHistory = async () => {
  try {
    historyLoading.value = true
    
    const response = await api.publishing.getList({
      page: pagination.currentPage,
      size: pagination.pageSize
    })
    
    historyData.value = response.data.items || []
    pagination.total = response.data.total || 0
    
    ElMessage.success('历史记录已刷新')
  } catch (error) {
    console.error('刷新历史记录失败:', error)
    ElMessage.error('刷新失败')
  } finally {
    historyLoading.value = false
  }
}

const filterHistory = () => {
  pagination.currentPage = 1
  ElMessage.success('筛选完成')
}

const resetFilter = () => {
  historyFilter.platform = ''
  historyFilter.status = ''
  historyFilter.dateRange = null
  searchKeyword.value = ''
  pagination.currentPage = 1
  ElMessage.success('筛选条件已重置')
}

const viewPublishDetail = (record) => {
  selectedRecord.value = record
  detailDialogVisible.value = true
}

const retryPublish = async (record) => {
  try {
    await ElMessageBox.confirm('确定要重试发布此内容吗？', '确认操作', {
      type: 'warning'
    })
    
    // 重试发布逻辑
    publishForm.contentId = record.contentId
    publishForm.platforms = [record.platform]
    await publishContent()
  } catch {
    // 用户取消
  }
}

const viewOnPlatform = (record) => {
  if (record.platformUrl) {
    window.open(record.platformUrl, '_blank')
  } else {
    ElMessage.warning('暂无平台链接')
  }
}

const deletePublishRecord = async (record) => {
  try {
    await ElMessageBox.confirm('确定要删除此发布记录吗？', '确认删除', {
      type: 'warning'
    })
    
    // 调用真实的删除API
    await api.publishing.deleteRecord(record.id)
    
    // 从本地数据中移除
    const index = historyData.value.findIndex(item => item.id === record.id)
    if (index > -1) {
      historyData.value.splice(index, 1)
      pagination.total = Math.max(0, pagination.total - 1)
    }
    
    ElMessage.success('删除成功')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除发布记录失败:', error)
      ElMessage.error('删除失败：' + (error.response?.data?.detail || error.message))
    }
  }
}





// 辅助方法
const getPlatformLabel = (value) => {
  const platform = availablePlatforms.value.find(p => p.value === value)
  return platform ? platform.label : value
}

const getPlatformIcon = (value) => {
  const platform = availablePlatforms.value.find(p => p.value === value)
  return platform ? platform.icon : 'Platform'
}

const getContentTypeLabel = (value) => {
  const types = {
    'article': '文章',
    'social': '社交媒体',
    'video': '视频脚本',
    'product': '产品描述',
    'news': '新闻',
    'blog': '博客'
  }
  return types[value] || value
}

const getStatusType = (status) => {
  switch (status) {
    case 'success': return 'success'
    case 'failed': return 'danger'
    case 'pending': return 'warning'
    default: return 'info'
  }
}

const getStatusLabel = (status) => {
  switch (status) {
    case 'success': return '成功'
    case 'failed': return '失败'
    case 'pending': return '进行中'
    default: return '未知'
  }
}

// 内容选择和预览方法
const onContentSelect = async (contentId) => {
  if (!contentId) {
    selectedContentPreview.value = null
    return
  }
  
  try {
    // 从可用内容中找到选中的内容
    const content = availableContents.value.find(c => c.id === contentId)
    if (content) {
      selectedContentPreview.value = content
    }
  } catch (error) {
    console.error('获取内容预览失败:', error)
    ElMessage.error('获取内容预览失败')
  }
}

const truncateText = (text, maxLength = 200) => {
  if (!text) return ''
  if (text.length <= maxLength) return text
  return text.substring(0, maxLength) + '...'
}

const viewFullContent = async () => {
  if (!selectedContentPreview.value) return
  
  try {
    // 获取完整内容数据
    const response = await api.aiGeneration.getContent(selectedContentPreview.value.id)
    fullContentData.value = response.data
    contentPreviewDialogVisible.value = true
  } catch (error) {
    console.error('获取完整内容失败:', error)
    ElMessage.error('获取完整内容失败')
  }
}

const editContent = () => {
  if (!selectedContentPreview.value) return
  
  // 跳转到AI生成页面进行编辑
  this.$router.push({
    name: 'AIGeneration',
    query: { editId: selectedContentPreview.value.id }
  })
}

const handleSizeChange = async (size) => {
  pagination.pageSize = size
  pagination.currentPage = 1
  await refreshHistory()
}

const handleCurrentChange = async (page) => {
  pagination.currentPage = page
  await refreshHistory()
}

// 生命周期
onMounted(async () => {
  try {
    // 获取发布统计数据
    try {
      const statsResponse = await api.publishing.getStats()
      console.log('发布统计响应:', statsResponse)
      
      if (statsResponse?.data) {
        stats.todayPublished = statsResponse.data.todayPublished || 0
        stats.monthlyPublished = statsResponse.data.monthlyPublished || 0
        stats.successRate = statsResponse.data.successRate || 0
        stats.totalPublished = statsResponse.data.totalPublished || 0
      }
    } catch (error) {
      console.warn('获取发布统计失败:', error)
      // 保持默认值或设为0
      stats.todayPublished = 0
      stats.monthlyPublished = 0
      stats.successRate = 0
      stats.totalPublished = 0
    }
    
    // 获取可用内容
    try {
      const contentsResponse = await api.aiGeneration.getList({ page: 1, size: 100 })
      availableContents.value = contentsResponse.data?.items || []
    } catch (error) {
      console.error('获取可用内容失败:', error)
      availableContents.value = []
    }
    
    // 获取可用平台
    try {
      const platformsResponse = await api.publishing.getPlatforms()
      availablePlatforms.value = platformsResponse.data || []
    } catch (error) {
      console.error('获取可用平台失败:', error)
      availablePlatforms.value = []
    }
    
    // 获取发布历史
    try {
      const historyResponse = await api.publishing.getList({
        page: pagination.currentPage,
        size: pagination.pageSize
      })
      historyData.value = historyResponse.data?.items || []
      pagination.total = historyResponse.data?.total || 0
    } catch (error) {
      console.error('获取发布历史失败:', error)
      historyData.value = []
      pagination.total = 0
    }
    
  } catch (error) {
    console.error('初始化数据失败:', error)
    ElMessage.error('初始化数据失败: ' + (error.response?.data?.message || error.message))
  }
})
</script>

<style scoped>
.publishing {
  padding: 20px;
}

.page-header {
  margin-bottom: 20px;
}

.page-header h1 {
  margin: 0 0 8px 0;
  color: #303133;
  font-size: 24px;
  font-weight: 600;
}

.page-header p {
  margin: 0;
  color: #606266;
  font-size: 14px;
}

.publish-card,
.progress-card,
.history-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 10px;
}

.content-option {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.content-title {
  font-weight: 500;
  color: #303133;
  font-size: 14px;
}

.content-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.meta-text {
  font-size: 12px;
  color: #909399;
}

/* 内容预览卡片样式 */
.content-preview-card {
  margin-top: 10px;
  border: 1px solid #e4e7ed;
}

.preview-header {
  margin-bottom: 15px;
}

.preview-header h4 {
  margin: 0 0 8px 0;
  color: #303133;
  font-size: 16px;
  font-weight: 600;
}

.preview-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 13px;
  color: #606266;
}

.preview-content {
  margin-bottom: 15px;
}

.content-excerpt {
  padding: 12px;
  background: #f8f9fa;
  border-radius: 6px;
  font-size: 14px;
  line-height: 1.6;
  color: #606266;
  margin-bottom: 10px;
}

.preview-tags {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.tags-label {
  font-size: 13px;
  color: #909399;
  font-weight: 500;
}

.tag-item {
  margin-right: 6px;
  margin-bottom: 4px;
}

.preview-actions {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  padding-top: 10px;
  border-top: 1px solid #f0f0f0;
}

/* 完整内容预览对话框样式 */
.full-content-preview {
  max-height: 70vh;
  overflow-y: auto;
}

.full-content-preview .content-header {
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid #ebeef5;
}

.full-content-preview .content-header h2 {
  margin: 0 0 10px 0;
  color: #303133;
  font-size: 20px;
  font-weight: 600;
}

.full-content-preview .content-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.full-content-preview .meta-item {
  font-size: 13px;
  color: #606266;
}

.full-content-preview .content-body {
  margin-bottom: 20px;
}

.full-content-preview .content-text {
  font-size: 14px;
  line-height: 1.8;
  color: #303133;
}

.full-content-preview .content-text :deep(h1),
.full-content-preview .content-text :deep(h2),
.full-content-preview .content-text :deep(h3) {
  margin: 20px 0 10px 0;
  color: #303133;
}

.full-content-preview .content-text :deep(p) {
  margin: 10px 0;
}

.full-content-preview .content-text :deep(ul),
.full-content-preview .content-text :deep(ol) {
  margin: 10px 0;
  padding-left: 20px;
}

.full-content-preview .content-tags,
.full-content-preview .content-summary {
  margin-bottom: 20px;
  padding: 15px;
  background: #f8f9fa;
  border-radius: 8px;
}

.full-content-preview .content-tags h4,
.full-content-preview .content-summary h4 {
  margin: 0 0 10px 0;
  color: #303133;
  font-size: 14px;
  font-weight: 600;
}

.full-content-preview .content-summary p {
  margin: 0;
  font-size: 14px;
  line-height: 1.6;
  color: #606266;
}

@media (max-width: 768px) {
  .publishing {
    padding: 10px;
  }
  
  .platform-progress {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }
  
  .header-actions {
    flex-wrap: wrap;
  }
  
  .stats-row .el-col {
    margin-bottom: 10px;
  }
}
</style>