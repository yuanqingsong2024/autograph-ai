<template>
  <div class="data-collection">
    <!-- 页面标题 -->
    <div class="page-header">
      <h1 class="page-title">数据采集</h1>
      <p class="page-description">从各大平台采集热门内容和数据</p>
    </div>
    
    <!-- 采集配置 -->
    <el-card class="collection-config" shadow="hover">
      <template #header>
        <div class="card-header">
          <span class="card-title">采集配置</span>
          <el-button type="primary" @click="startCollection" :loading="collecting">
            <el-icon><VideoPlay /></el-icon>
            {{ collecting ? '采集中...' : '开始采集' }}
          </el-button>
        </div>
      </template>
      
      <el-form :model="collectionForm" :rules="collectionRules" ref="collectionFormRef" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="采集平台" prop="platforms">
              <el-select 
                v-model="collectionForm.platforms" 
                multiple 
                placeholder="选择采集平台"
                style="width: 100%"
              >
                <el-option 
                  v-for="platform in availablePlatforms" 
                  :key="platform.value" 
                  :label="platform.label" 
                  :value="platform.value"
                >
                  <div class="platform-option">
                    <el-icon :class="platform.icon"></el-icon>
                    <span>{{ platform.label }}</span>
                  </div>
                </el-option>
              </el-select>
            </el-form-item>
          </el-col>
          
          <el-col :span="12">
            <el-form-item label="采集数量" prop="count">
              <el-input-number 
                v-model="collectionForm.count" 
                :min="1" 
                :max="100" 
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="关键词过滤">
              <el-input 
                v-model="collectionForm.keywords" 
                placeholder="输入关键词，用逗号分隔"
                type="textarea"
                :rows="2"
              />
            </el-form-item>
          </el-col>
          
          <el-col :span="12">
            <el-form-item label="自定义URL">
              <el-input 
                v-model="collectionForm.customUrl" 
                placeholder="输入自定义采集URL"
                type="textarea"
                :rows="2"
              />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="采集模式">
              <el-radio-group v-model="collectionForm.mode">
                <el-radio label="trending">热门内容</el-radio>
                <el-radio label="latest">最新内容</el-radio>
                <el-radio label="custom">自定义</el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
          
          <el-col :span="12">
            <el-form-item label="数据格式">
              <el-checkbox-group v-model="collectionForm.formats">
                <el-checkbox label="title">标题</el-checkbox>
                <el-checkbox label="content">内容</el-checkbox>
                <el-checkbox label="author">作者</el-checkbox>
                <el-checkbox label="stats">统计数据</el-checkbox>
              </el-checkbox-group>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>
    
    <!-- 采集进度 -->
    <el-card v-if="collecting" class="collection-progress" shadow="hover">
      <template #header>
        <span class="card-title">采集进度</span>
      </template>
      
      <div class="progress-content">
        <el-progress 
          :percentage="collectionProgress.percentage" 
          :status="collectionProgress.status"
          :stroke-width="8"
        />
        <div class="progress-info">
          <span>{{ collectionProgress.current }} / {{ collectionProgress.total }}</span>
          <span class="progress-platform">当前平台: {{ collectionProgress.platform }}</span>
        </div>
      </div>
    </el-card>
    
    <!-- 采集历史 -->
    <el-card class="collection-history" shadow="hover">
      <template #header>
        <div class="card-header">
          <span class="card-title">采集历史</span>
          <div class="header-actions">
            <el-input 
              v-model="searchKeyword" 
              placeholder="搜索数据..."
              prefix-icon="Search"
              size="small"
              style="min-width: 200px; flex: 1; max-width: 300px; margin-right: 10px"
              clearable
            />
            <el-button size="small" @click="refreshData">
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
          </div>
        </div>
      </template>
      
      <!-- 筛选器 -->
      <div class="filters">
        <el-row :gutter="20">
          <el-col :span="6">
            <el-select v-model="filters.platform" placeholder="选择平台" clearable size="small">
              <el-option label="全部平台" value="" />
              <el-option 
                v-for="platform in availablePlatforms" 
                :key="platform.value" 
                :label="platform.label" 
                :value="platform.value"
              />
            </el-select>
          </el-col>
          
          <el-col :span="6">
            <el-select v-model="filters.status" placeholder="选择状态" clearable size="small">
              <el-option label="全部状态" value="" />
              <el-option label="成功" value="success" />
              <el-option label="失败" value="failed" />
              <el-option label="进行中" value="running" />
            </el-select>
          </el-col>
          
          <el-col :span="12">
            <el-date-picker
              v-model="filters.dateRange"
              type="datetimerange"
              range-separator="至"
              start-placeholder="开始日期"
              end-placeholder="结束日期"
              size="small"
              style="width: 100%"
            />
          </el-col>
        </el-row>
      </div>
      
      <!-- 数据表格 -->
      <el-table 
        :data="filteredCollectionData" 
        v-loading="loading"
        stripe
        style="width: 100%"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" />
        
        <el-table-column prop="id" label="ID" width="80" />
        
        <el-table-column prop="platform" label="平台" width="100">
          <template #default="{ row }">
            <el-tag :type="getPlatformTagType(row.platform)" size="small">
              {{ getPlatformLabel(row.platform) }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
        
        <el-table-column prop="count" label="数量" width="80" align="center" />
        
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusTagType(row.status)" size="small">
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="created_at" label="采集时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button type="text" size="small" @click="viewData(row)">
              <el-icon><View /></el-icon>
              查看
            </el-button>
            <el-button type="text" size="small" @click="downloadData(row)">
              <el-icon><Download /></el-icon>
              下载
            </el-button>
            <el-button type="text" size="small" @click="deleteData(row)" class="danger">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <!-- 分页 -->
      <div class="pagination">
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
      
      <!-- 批量操作 -->
      <div v-if="selectedData.length > 0" class="batch-actions">
        <el-alert 
          :title="`已选择 ${selectedData.length} 项`" 
          type="info" 
          show-icon 
          :closable="false"
        >
          <template #default>
            <el-button size="small" @click="batchDownload">
              <el-icon><Download /></el-icon>
              批量下载
            </el-button>
            <el-button size="small" @click="batchDelete" type="danger">
              <el-icon><Delete /></el-icon>
              批量删除
            </el-button>
          </template>
        </el-alert>
      </div>
    </el-card>
    
    <!-- 数据详情对话框 -->
    <el-dialog 
      v-model="dataDetailVisible" 
      title="数据详情" 
      width="80%"
      :before-close="handleDetailClose"
    >
      <div v-if="currentData" class="data-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="ID">{{ currentData.id }}</el-descriptions-item>
          <el-descriptions-item label="平台">{{ getPlatformLabel(currentData.platform) }}</el-descriptions-item>
          <el-descriptions-item label="标题">{{ currentData.title }}</el-descriptions-item>
          <el-descriptions-item label="数量">{{ currentData.count }}</el-descriptions-item>
          <el-descriptions-item label="状态">{{ getStatusLabel(currentData.status) }}</el-descriptions-item>
          <el-descriptions-item label="采集时间">{{ formatDate(currentData.created_at) }}</el-descriptions-item>
        </el-descriptions>
        
        <div class="data-content">
          <h4>采集内容</h4>
          <el-table :data="currentData.items" stripe style="width: 100%">
            <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
            <el-table-column prop="author" label="作者" width="120" />
            <el-table-column prop="views" label="浏览量" width="100" align="center" />
            <el-table-column prop="likes" label="点赞数" width="100" align="center" />
          </el-table>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { formatDate } from '@/utils'
import { message, confirm } from '@/utils/message'
import { validationRules } from '@/utils/validation'
import api from '@/api'
import {
  VideoPlay,
  Refresh,
  Search,
  View,
  Download,
  Delete
} from '@element-plus/icons-vue'

// 表单引用
const collectionFormRef = ref()

// 采集状态
const collecting = ref(false)
const loading = ref(false)

// 搜索关键词
const searchKeyword = ref('')

// 选中的数据
const selectedData = ref([])

// 数据详情对话框
const dataDetailVisible = ref(false)
const currentData = ref(null)

// 采集表单
const collectionForm = reactive({
  platforms: ['weibo'],
  count: 20,
  keywords: '',
  customUrl: '',
  mode: 'trending',
  formats: ['title', 'content', 'author']
})

// 表单验证规则
const collectionRules = {
  platforms: [
    { required: true, message: '请选择采集平台', trigger: 'change' }
  ],
  count: [
    { required: true, message: '请输入采集数量', trigger: 'blur' }
  ]
}

// 采集进度
const collectionProgress = reactive({
  percentage: 0,
  status: 'active',
  current: 0,
  total: 0,
  platform: ''
})

// 筛选器
const filters = reactive({
  platform: '',
  status: '',
  dateRange: null
})

// 分页
const pagination = reactive({
  currentPage: 1,
  pageSize: 20,
  total: 0
})

// 可用平台
const availablePlatforms = [
  { label: '微博', value: 'weibo', icon: 'weibo' },
  { label: '知乎', value: 'zhihu', icon: 'zhihu' },
  { label: '百度', value: 'baidu', icon: 'baidu' },
  { label: '今日头条', value: 'toutiao', icon: 'toutiao' }
]

// 采集数据
const collectionData = ref([
  {
    id: 1,
    platform: 'weibo',
    title: '微博热搜数据采集',
    count: 50,
    status: 'success',
    created_at: new Date(Date.now() - 2 * 60 * 60 * 1000),
    items: [
      { title: '热搜话题1', author: '用户A', views: 12000, likes: 500 },
      { title: '热搜话题2', author: '用户B', views: 8000, likes: 300 }
    ]
  },
  {
    id: 2,
    platform: 'zhihu',
    title: '知乎热门问题采集',
    count: 30,
    status: 'success',
    created_at: new Date(Date.now() - 4 * 60 * 60 * 1000),
    items: [
      { title: '热门问题1', author: '知乎用户A', views: 15000, likes: 800 },
      { title: '热门问题2', author: '知乎用户B', views: 10000, likes: 600 }
    ]
  },
  {
    id: 3,
    platform: 'baidu',
    title: '百度热搜采集',
    count: 25,
    status: 'failed',
    created_at: new Date(Date.now() - 6 * 60 * 60 * 1000),
    items: []
  }
])

// 过滤后的数据
const filteredCollectionData = computed(() => {
  let data = collectionData.value
  
  // 搜索过滤
  if (searchKeyword.value) {
    data = data.filter(item => 
      item.title.toLowerCase().includes(searchKeyword.value.toLowerCase())
    )
  }
  
  // 平台过滤
  if (filters.platform) {
    data = data.filter(item => item.platform === filters.platform)
  }
  
  // 状态过滤
  if (filters.status) {
    data = data.filter(item => item.status === filters.status)
  }
  
  // 日期过滤
  if (filters.dateRange && filters.dateRange.length === 2) {
    const [start, end] = filters.dateRange
    data = data.filter(item => {
      const itemDate = new Date(item.created_at)
      return itemDate >= start && itemDate <= end
    })
  }
  
  return data
})

// 获取平台标签类型
const getPlatformTagType = (platform) => {
  const typeMap = {
    weibo: 'danger',
    zhihu: 'primary',
    baidu: 'success',
    toutiao: 'warning'
  }
  return typeMap[platform] || 'info'
}

// 获取平台标签
const getPlatformLabel = (platform) => {
  const labelMap = {
    weibo: '微博',
    zhihu: '知乎',
    baidu: '百度',
    toutiao: '今日头条'
  }
  return labelMap[platform] || platform
}

// 获取状态标签类型
const getStatusTagType = (status) => {
  const typeMap = {
    success: 'success',
    failed: 'danger',
    running: 'warning'
  }
  return typeMap[status] || 'info'
}

// 获取状态标签
const getStatusLabel = (status) => {
  const labelMap = {
    success: '成功',
    failed: '失败',
    running: '进行中'
  }
  return labelMap[status] || status
}

// 开始采集
const startCollection = async () => {
  try {
    await collectionFormRef.value.validate()
    
    collecting.value = true
    collectionProgress.percentage = 0
    collectionProgress.current = 0
    collectionProgress.total = collectionForm.platforms.length * collectionForm.count
    collectionProgress.status = 'active'
    
    // 模拟采集进度
    const interval = setInterval(() => {
      collectionProgress.current += Math.floor(Math.random() * 5) + 1
      collectionProgress.percentage = Math.min(
        Math.floor((collectionProgress.current / collectionProgress.total) * 100),
        100
      )
      
      if (collectionProgress.percentage >= 100) {
        clearInterval(interval)
        collecting.value = false
        collectionProgress.status = 'success'
        ElMessage.success('数据采集完成')
        refreshData()
      }
    }, 500)
    
    // 这里应该调用实际的采集API
    // const response = await api.dataCollection.collect(collectionForm)
    
  } catch (error) {
        message.error('采集失败: ' + (error.response?.data?.message || error.message))
      }
}

// 刷新数据
const refreshData = async () => {
  loading.value = true
  try {
    // 这里应该调用API获取数据
    // const response = await api.dataCollection.getList({
    //   page: pagination.currentPage,
    //   size: pagination.pageSize,
    //   ...filters
    // })
    // collectionData.value = response.data.items
    // pagination.total = response.data.total
    
    // 模拟延迟
    await new Promise(resolve => setTimeout(resolve, 1000))
    pagination.total = collectionData.value.length
    
  } catch (error) {
      message.error('刷新数据失败: ' + (error.response?.data?.message || error.message))
    } finally {
    loading.value = false
  }
}

// 查看数据
const viewData = (row) => {
  currentData.value = row
  dataDetailVisible.value = true
}

// 下载数据
const downloadData = async (row) => {
  try {
    // 这里应该调用下载API
    // await api.dataCollection.download(row.id)
    ElMessage.success('下载开始')
  } catch (error) {
    console.error('下载失败:', error)
    ElMessage.error('下载失败')
  }
}

// 删除数据
const deleteData = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除数据 "${row.title}" 吗？`,
      '删除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    // 这里应该调用删除API
    // await api.dataCollection.delete(row.id)
    
    // 模拟删除
    const index = collectionData.value.findIndex(item => item.id === row.id)
    if (index > -1) {
      collectionData.value.splice(index, 1)
    }
    
    ElMessage.success('删除成功')
  } catch {
    // 用户取消
  }
}

// 处理选择变化
const handleSelectionChange = (selection) => {
  selectedData.value = selection
}

// 批量下载
const batchDownload = async () => {
  try {
    // 这里应该调用批量下载API
    ElMessage.success(`开始下载 ${selectedData.value.length} 项数据`)
  } catch (error) {
    console.error('批量下载失败:', error)
    ElMessage.error('批量下载失败')
  }
}

// 批量删除
const batchDelete = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedData.value.length} 项数据吗？`,
      '批量删除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    // 这里应该调用批量删除API
    // await api.dataCollection.batchDelete(selectedData.value.map(item => item.id))
    
    // 模拟删除
    const idsToDelete = selectedData.value.map(item => item.id)
    collectionData.value = collectionData.value.filter(item => !idsToDelete.includes(item.id))
    selectedData.value = []
    
    ElMessage.success('批量删除成功')
  } catch {
    // 用户取消
  }
}

// 处理页面大小变化
const handleSizeChange = (size) => {
  pagination.pageSize = size
  refreshData()
}

// 处理当前页变化
const handleCurrentChange = (page) => {
  pagination.currentPage = page
  refreshData()
}

// 关闭详情对话框
const handleDetailClose = () => {
  dataDetailVisible.value = false
  currentData.value = null
}

onMounted(() => {
  refreshData()
})
</script>

<style lang="scss" scoped>
.data-collection {
  padding: 0;
  width: 100%;
  max-width: 100%;
  overflow-x: hidden;
  box-sizing: border-box;
  
  /* 确保所有子元素也遵循宽度限制 */
  * {
    box-sizing: border-box;
  }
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

.collection-config {
  margin-bottom: 24px;
  
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
  }
  
  .card-title {
    font-size: 16px;
    font-weight: 600;
    color: #303133;
    
    .dark & {
      color: #f9fafb;
    }
  }
  
  .platform-option {
    display: flex;
    align-items: center;
    gap: 8px;
  }
}

.collection-progress {
  margin-bottom: 24px;
  
  .progress-content {
    .progress-info {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-top: 12px;
      font-size: 14px;
      color: #606266;
      flex-wrap: wrap;
      gap: 8px;
      
      .dark & {
        color: #d1d5db;
      }
      
      .progress-platform {
        font-weight: 600;
      }
    }
  }
}

.collection-history {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    
    .header-actions {
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
    }
  }
  
  .filters {
    margin-bottom: 20px;
    padding: 16px;
    background: #f8f9fa;
    border-radius: 8px;
    
    .dark & {
      background: #374151;
    }
  }
  
  .pagination {
    margin-top: 20px;
    text-align: right;
  }
  
  .batch-actions {
    margin-top: 16px;
  }
  
  .danger {
    color: #f56c6c;
    
    &:hover {
      color: #f78989;
    }
  }
}

.data-detail {
  .data-content {
    margin-top: 20px;
    
    h4 {
      margin-bottom: 12px;
      color: #303133;
      
      .dark & {
        color: #f9fafb;
      }
    }
  }
}

// 响应式设计
@media (max-width: 768px) {
  .data-collection {
    padding: 0;
  }
  
  .page-header {
    margin-bottom: 16px;
    
    .page-title {
      font-size: 20px;
    }
  }
  
  .collection-config,
  .data-display {
    margin-bottom: 16px;
    
    .el-card {
      width: 100% !important;
      max-width: 100% !important;
    }
  }
  
  .config-form {
    .form-row {
      flex-direction: column;
      gap: 12px;
      
      .el-form-item {
        margin-bottom: 12px;
        width: 100% !important;
        
        .el-input,
        .el-select,
        .el-input-number {
          width: 100% !important;
          max-width: 100% !important;
        }
      }
    }
  }
  
  .data-table {
    .el-table {
      width: 100% !important;
      
      .el-table__cell {
        padding: 8px 4px;
        font-size: 12px;
      }
    }
  }
  
  .filters {
    .el-row {
      .el-col {
        margin-bottom: 12px;
      }
    }
  }
  
  .card-header {
    flex-direction: column;
    gap: 12px;
    align-items: flex-start !important;
    
    .header-actions {
      width: 100%;
      justify-content: space-between;
    }
  }
  
  .collection-config .card-header {
    flex-direction: column;
    align-items: stretch;
    
    .card-title {
      text-align: center;
    }
  }
}

@media (max-width: 480px) {
  .data-collection {
    padding: 0;
  }
  
  .page-header {
    margin-bottom: 12px;
    
    .page-title {
      font-size: 18px;
    }
    
    .page-description {
      font-size: 12px;
    }
  }
  
  .collection-config,
  .data-display {
    margin-bottom: 12px;
    
    .el-card {
      width: 100% !important;
      max-width: 100% !important;
      
      .el-card__body {
        padding: 12px !important;
      }
    }
  }
  
  .config-form {
    .form-row {
      .el-form-item {
        margin-bottom: 8px;
        
        .el-form-item__label {
          font-size: 12px;
        }
        
        .el-input,
        .el-select,
        .el-input-number {
          width: 100% !important;
          max-width: 100% !important;
        }
      }
    }
  }
  
  .el-table {
    font-size: 12px;
  }
  
  .pagination {
    text-align: center;
    
    :deep(.el-pagination) {
      justify-content: center;
    }
  }
  
  .page-header {
    text-align: center;
    
    .page-title {
      font-size: 20px;
    }
  }
}
</style>