<template>
  <div class="data-collection">
    <!-- 页面标题 -->
    <div class="page-header">
      <p class="page-description">从各大平台采集热门内容和数据</p>
    </div>
    
    <!-- 采集配置 -->
    <el-card class="collection-config" shadow="hover">
      <template #header>
        <div class="card-header">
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
                aria-label="搜索关键词"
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
                aria-label="自定义采集URL"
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
      </template>
      
      <div class="progress-content">
        <el-progress 
          :percentage="collectionProgress.percentage" 
          :status="collectionProgress.status"
          :stroke-width="8"
          :format="(percentage) => `${percentage}%`"
        />
        <div class="progress-info">
          <span>{{ collectionProgress.current }} / {{ collectionProgress.total }}</span>
          <span class="progress-platform">当前平台: {{ getPlatformLabel(collectionProgress.platform) }}</span>
        </div>
      </div>
    </el-card>
    
    <!-- 采集历史 -->
    <el-card class="collection-history" shadow="hover">
      <template #header>
        <div class="card-header">
          <div class="header-actions">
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
          <el-col :span="5">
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
          
          <el-col :span="5">
            <el-select v-model="filters.status" placeholder="选择状态" clearable size="small">
              <el-option label="全部状态" value="" />
              <el-option label="成功" value="success" />
              <el-option label="失败" value="failed" />
              <el-option label="进行中" value="running" />
            </el-select>
          </el-col>
          
          <el-col :span="10">
            <el-date-picker
            v-model="filters.dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            size="small"
            style="width: 100%"
            :locale="zhCn"
          />
          </el-col>
          
          <el-col :span="4">
            <el-button type="primary" size="small" @click="handleSearch" :loading="loading">
              <el-icon><Search /></el-icon>
              查询
            </el-button>
          </el-col>
        </el-row>
      </div>
      
      <!-- 操作按钮区域 -->
      <div class="table-actions" style="margin-bottom: 16px;">
        <el-button 
          type="danger" 
          size="small" 
          :disabled="selectedData.length === 0"
          @click="handleBatchDelete"
          :loading="loading"
        >
          <el-icon><Delete /></el-icon>
          批量删除 ({{ selectedData.length }})
        </el-button>
      </div>
      
      <!-- 数据表格 -->
      <el-table 
        :data="collectionData" 
        v-loading="loading"
        stripe
        style="width: 100%"
        @selection-change="handleSelectionChange"
        :table-layout="'auto'"
      >
        <el-table-column type="selection" width="55" />
        
        <el-table-column prop="platform" label="平台" width="70">
          <template #default="{ row }">
            <el-tag :type="getPlatformTagType(row.platform)" size="small">
              {{ getPlatformLabel(row.platform) }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="title" label="标题" :min-width="100" show-overflow-tooltip />
        
        <el-table-column prop="content" label="内容预览" :min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <div class="content-preview">
              <div class="content-text">
                {{ row.content ? (row.content.length > 20 ? row.content.substring(0, 20) + '...' : row.content) : '暂无内容' }}
              </div>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="engagement" label="互动数" width="80" align="center">
          <template #default="{ row }">
            {{ row.engagement ? formatNumber(row.engagement) : '-' }}
          </template>
        </el-table-column>
        
        <el-table-column prop="status" label="状态" width="70">
          <template #default="{ row }">
            <el-tag :type="getStatusTagType(row.status)" size="small">
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="created_at" label="生成时间" width="140">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <div class="action-buttons">
              <div class="button-row">
                <el-button type="primary" size="small" @click="viewData(row)" class="action-btn">
                  <el-icon><View /></el-icon>
                  查看
                </el-button>
                <el-button type="success" size="small" @click="editData(row)" class="action-btn">
                  <el-icon><Edit /></el-icon>
                  编辑
                </el-button>
              </div>
              <div class="button-row">
                <el-button type="warning" size="small" @click="regenerateData(row)" class="action-btn">
                  <el-icon><Refresh /></el-icon>
                  重新生成
                </el-button>
                <el-button type="danger" size="small" @click="deleteData(row)" class="action-btn">
                  <el-icon><Delete /></el-icon>
                  删除
                </el-button>
              </div>
            </div>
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
          <el-descriptions-item label="平台">{{ getPlatformLabel(currentData.platform) }}</el-descriptions-item>
          <el-descriptions-item label="标题">{{ currentData.title }}</el-descriptions-item>
          <el-descriptions-item label="URL">
            <el-link :href="currentData.url" target="_blank" type="primary">{{ currentData.url }}</el-link>
          </el-descriptions-item>
          <el-descriptions-item label="互动数">{{ formatNumber(currentData.engagement || 0) }}</el-descriptions-item>
          <el-descriptions-item label="关键词">{{ currentData.keywords || '-' }}</el-descriptions-item>
          <el-descriptions-item label="采集时间" :span="2">{{ formatDate(currentData.created_at) }}</el-descriptions-item>
        </el-descriptions>
        
        <div class="content-section" v-if="currentData.content">
          <h4>完整内容</h4>
          <div class="content-text">
            {{ currentData.content }}
          </div>
        </div>
      </div>
    </el-dialog>
    
    <!-- 内容预览对话框 -->
    <el-dialog 
      v-model="contentPreviewVisible" 
      title="内容预览" 
      width="70%"
      :before-close="handleContentPreviewClose"
    >
      <div v-if="previewData" class="content-preview-dialog">
        <el-descriptions :column="1" border class="preview-info">
          <el-descriptions-item label="标题">{{ previewData.title }}</el-descriptions-item>
          <el-descriptions-item label="平台">{{ getPlatformLabel(previewData.platform) }}</el-descriptions-item>
          <el-descriptions-item label="采集时间">{{ formatDate(previewData.created_at) }}</el-descriptions-item>
        </el-descriptions>
        
        <div class="full-content">
          <h4>完整内容</h4>
          <div class="content-display">
            {{ previewData.content }}
          </div>
        </div>
        
        <div class="preview-actions">
          <el-button @click="copyContent">
            <el-icon><DocumentCopy /></el-icon>
            复制内容
          </el-button>
          <el-button type="primary" @click="useForGeneration">
            <el-icon><MagicStick /></el-icon>
            用于生成
          </el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import zhCn from 'element-plus/dist/locale/zh-cn.mjs'
import { formatDate, formatNumber } from '@/utils'
import { message, confirm } from '@/utils/message'
import { validationRules } from '@/utils/validation'
import api from '@/api'
import { useUserStore } from '@/stores/user'
import {
  VideoPlay,
  Refresh,
  Search,
  View,
  Download,
  Delete,
  Edit,
  DocumentCopy,
  MagicStick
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

// 内容预览对话框
const contentPreviewVisible = ref(false)
const previewData = ref(null)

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
const collectionData = ref([])

// 获取平台中文名称
const getPlatformLabel = (platformValue) => {
  // 如果传入的是对象，直接返回label
  if (typeof platformValue === 'object' && platformValue.label) {
    return platformValue.label
  }
  
  // 如果传入的是字符串，查找对应的平台
  const platform = availablePlatforms.find(p => p.value === platformValue)
  if (platform) {
    return platform.label
  }
  
  // 如果没有找到，使用映射表
  const labelMap = {
    weibo: '微博',
    zhihu: '知乎',
    baidu: '百度',
    toutiao: '今日头条'
  }
  return labelMap[platformValue] || platformValue
}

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
    collectionProgress.status = ''
    collectionProgress.current = 0
    collectionProgress.total = collectionForm.count
    collectionProgress.platform = collectionForm.platforms[0] || ''
    
    // 调用采集API
    const response = await api.dataCollection.collect(collectionForm)
    
    // 模拟进度更新
    const interval = setInterval(() => {
      if (collectionProgress.percentage < 100) {
        collectionProgress.percentage = Math.min(100, collectionProgress.percentage + Math.random() * 20)
        collectionProgress.current = Math.floor(collectionProgress.percentage / 100 * collectionForm.count)
        
        if (collectionProgress.percentage >= 100) {
          clearInterval(interval)
          collecting.value = false
          collectionProgress.status = 'success'
          collectionProgress.percentage = 100
          collectionProgress.current = collectionForm.count
          ElMessage.success('数据采集完成')
          refreshData()
        }
      }
    }, 500)
    
  } catch (error) {
    collecting.value = false
    console.error('采集失败:', error)
    // 移除重复的错误提示，让API拦截器统一处理
    // ElMessage.error('采集失败: ' + (error.response?.data?.message || error.message))
  }
}

// 处理搜索
const handleSearch = () => {
  refreshData()
}

// 刷新数据
const refreshData = async () => {
  loading.value = true
  try {
    // 从userStore获取当前用户信息
    const userStore = useUserStore()
    
    // 构建请求参数
    const params = {
      page: pagination.currentPage,
      size: pagination.pageSize,
      keyword: searchKeyword.value
      // 不需要手动传递user_id，后端会从token中获取
    }
    
    // 添加筛选条件
    if (filters.platform) {
      params.platform = filters.platform
    }
    
    if (filters.status) {
      params.status = filters.status
    }
    
    // 添加日期筛选
    if (filters.dateRange && filters.dateRange.length === 2) {
      // 由于value-format="YYYY-MM-DD"，dateRange中存储的是字符串格式的日期
      // 需要转换为Date对象再调用toISOString()
      const startDate = new Date(filters.dateRange[0])
      const endDate = new Date(filters.dateRange[1])
      
      // 设置时间为当天的开始和结束
      startDate.setHours(0, 0, 0, 0)
      endDate.setHours(23, 59, 59, 999)
      
      params.start_date = startDate.toISOString()
      params.end_date = endDate.toISOString()
    }
    
    const response = await api.dataCollection.getList(params)
    
    // 检查响应数据结构
    if (response && response.items) {
      // 直接使用 response.items，因为后端返回的就是 CollectedDataList 格式
      collectionData.value = response.items || []
      pagination.total = response.total || 0
      
      // 添加数据状态反馈
      if (collectionData.value.length === 0) {
        ElMessage.info('暂无采集数据，请先进行数据采集')
      } else {
        console.log(`成功加载 ${collectionData.value.length} 条采集数据`)
      }
    } else if (response && response.data) {
      // 兼容旧的响应格式
      collectionData.value = response.data.items || []
      pagination.total = response.data.total || 0
      
      // 添加数据状态反馈
      if (collectionData.value.length === 0) {
        ElMessage.info('暂无采集数据，请先进行数据采集')
      } else {
        console.log(`成功加载 ${collectionData.value.length} 条采集数据`)
      }
    } else {
      // 如果响应数据结构不符合预期，设置为空数组
      console.warn('响应数据结构不符合预期:', response)
      collectionData.value = []
      pagination.total = 0
      ElMessage.warning('数据格式异常，请联系管理员')
    }
    
  } catch (error) {
    console.error('刷新数据失败:', error)
    
    // 提供更详细的错误信息
    let errorMessage = '刷新数据失败'
    if (error.response) {
      if (error.response.status === 401) {
        errorMessage = '登录已过期，请重新登录'
      } else if (error.response.status === 403) {
        errorMessage = '没有权限访问数据'
      } else if (error.response.data?.detail) {
        errorMessage = error.response.data.detail
      }
    } else if (error.request) {
      errorMessage = '网络连接失败，请检查网络设置'
    }
    
    ElMessage.error(errorMessage)
    
    // 出错时设置为空数组
    collectionData.value = []
    pagination.total = 0
  } finally {
    loading.value = false
  }
}

// 查看数据
const viewData = async (row) => {
  try {
    // 调用后端API获取完整的数据详情
    const response = await api.dataCollection.getDetail(row.id)
    
    if (response && response.data) {
      currentData.value = response.data
    } else {
      currentData.value = response
    }
    
    dataDetailVisible.value = true
  } catch (error) {
    console.error('获取数据详情失败:', error)
    ElMessage.error('获取数据详情失败: ' + (error.response?.data?.message || error.message))
  }
}

// 显示内容预览
const showContentPreview = (row) => {
  previewData.value = row
  contentPreviewVisible.value = true
}

// 关闭内容预览对话框
const handleContentPreviewClose = () => {
  contentPreviewVisible.value = false
  previewData.value = null
}

// 复制内容
const copyContent = async () => {
  if (!previewData.value?.content) {
    ElMessage.warning('没有可复制的内容')
    return
  }
  
  try {
    await navigator.clipboard.writeText(previewData.value.content)
    ElMessage.success('内容已复制到剪贴板')
  } catch (error) {
    console.error('复制失败:', error)
    ElMessage.error('复制失败，请手动复制')
  }
}

// 用于生成
const useForGeneration = () => {
  if (!previewData.value) {
    ElMessage.warning('没有可用的数据')
    return
  }
  
  // 跳转到AI生成页面，并传递数据
  const router = useRouter()
  router.push({
    path: '/ai-generation',
    query: {
      sourceData: JSON.stringify({
        id: previewData.value.id,
        title: previewData.value.title,
        content: previewData.value.content,
        platform: previewData.value.platform
      })
    }
  })
  
  contentPreviewVisible.value = false
}

// 下载数据
const downloadData = async (row) => {
  try {
    // 调用下载API
    await api.dataCollection.download(row.id)
    ElMessage.success('下载开始')
  } catch (error) {
    console.error('下载失败:', error)
    ElMessage.error('下载失败: ' + (error.response?.data?.message || error.message))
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
    
    // 调用删除API
    await api.dataCollection.delete(row.id)
    
    ElMessage.success('删除成功')
    refreshData()
    
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除失败:', error)
      ElMessage.error('删除失败: ' + (error.response?.data?.message || error.message))
    }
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
const handleBatchDelete = async () => {
  if (selectedData.value.length === 0) {
    ElMessage.warning('请先选择要删除的数据')
    return
  }
  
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
    
    loading.value = true
    
    // 调用批量删除API
    const idsToDelete = selectedData.value.map(item => item.id)
    const userStore = useUserStore()
    const response = await fetch('/api/data-collection/batch-delete', {
      method: 'DELETE',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${userStore.token}`
      },
      body: JSON.stringify({ ids: idsToDelete })
    })
    
    if (response.ok) {
      ElMessage.success('批量删除成功')
      selectedData.value = []
      await refreshData()
    } else {
      const error = await response.json()
      ElMessage.error(error.detail || '删除失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  } finally {
    loading.value = false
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

/* 内容预览对话框样式 */
.content-preview-dialog {
  .preview-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 16px;
    padding-bottom: 12px;
    border-bottom: 1px solid #ebeef5;
    
    .preview-title {
      font-size: 16px;
      font-weight: 600;
      color: #303133;
    }
    
    .preview-meta {
      font-size: 12px;
      color: #909399;
    }
  }
  
  .preview-content {
    max-height: 400px;
    overflow-y: auto;
    padding: 16px;
    background-color: #f8f9fa;
    border-radius: 6px;
    border: 1px solid #e4e7ed;
    line-height: 1.6;
    font-size: 14px;
    color: #606266;
    white-space: pre-wrap;
    word-break: break-word;
  }
  
  .preview-actions {
    display: flex;
    justify-content: flex-end;
    gap: 12px;
    margin-top: 16px;
    padding-top: 16px;
    border-top: 1px solid #ebeef5;
  }
}

/* 内容预览按钮样式 */
.content-preview-btn {
  padding: 4px 8px;
  font-size: 12px;
  border-radius: 4px;
  background-color: #409eff;
  color: white;
  border: none;
  cursor: pointer;
  transition: background-color 0.3s;
  
  &:hover {
    background-color: #337ecc;
  }
}
</style>