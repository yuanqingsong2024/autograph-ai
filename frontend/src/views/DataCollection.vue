<template>
  <div class="data-collection">
    <!-- 紧凑型页面标题 -->
    <div class="page-header page-header-compact">
      <!-- 背景装饰层 -->
      <div class="header-background">
        <div class="header-gradient"></div>
        <div class="header-pattern"></div>
      </div>
      
      <!-- 内容层 -->
      <div class="header-content header-content-compact">
        <div class="header-text header-text-compact">
          <h1 class="header-title header-title-compact">
            <el-icon class="title-icon title-icon-compact"><DataAnalysis /></el-icon>
            智能数据采集
          </h1>
          <p class="header-subtitle header-subtitle-compact">
            从各大平台采集热门内容和数据，支持多平台同步采集
          </p>
        </div>
        <div class="header-stats header-stats-compact">
          <div class="stat-card stat-card-compact">
            <div class="stat-icon success">
              <el-icon><DataAnalysis /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ collectionData.length }}</div>
              <div class="stat-label">已采集</div>
            </div>
          </div>
          <div class="stat-card stat-card-compact">
            <div class="stat-icon primary">
              <el-icon><Platform /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ availablePlatforms.filter(p => p.enabled).length }}</div>
              <div class="stat-label">可用平台</div>
            </div>
          </div>
          <div class="stat-card stat-card-compact">
            <div class="stat-icon" :class="collecting ? 'warning' : 'info'">
              <el-icon><VideoPlay v-if="!collecting" /><Loading v-else /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ collecting ? '进行中' : '就绪' }}</div>
              <div class="stat-label">状态</div>
            </div>
          </div>
        </div>
      </div>
    </div>
    
    <!-- 采集配置 -->
    <el-card class="collection-config modern-card" shadow="hover">
      <template #header>
        <div class="card-header-enhanced">
          <div class="header-left">
            <div class="header-icon">
              <el-icon><Setting /></el-icon>
            </div>
            <div class="header-info">
              <h3 class="header-title">采集配置</h3>
              <p class="header-subtitle">配置采集参数和数据源</p>
            </div>
          </div>
          <div class="header-actions">
            <el-button type="primary" @click="startCollection" :loading="collecting" :disabled="collecting" size="large">
              <el-icon><VideoPlay /></el-icon>
              {{ collecting ? '采集中...' : '开始采集' }}
            </el-button>
            <el-button v-if="collecting" type="danger" @click="stopCollection">
              <el-icon><Close /></el-icon>
              停止采集
            </el-button>
          </div>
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
    <el-card v-if="collecting" class="collection-progress modern-card" shadow="hover">
      <template #header>
        <div class="card-header-enhanced">
          <div class="header-left">
            <div class="header-icon animated">
              <el-icon><Loading /></el-icon>
            </div>
            <div class="header-info">
              <h3 class="header-title">采集进度</h3>
              <p class="header-subtitle">正在从 {{ getPlatformLabel(collectionProgress.platform) }} 采集数据</p>
            </div>
          </div>
        </div>
      </template>
      
      <div class="progress-content-enhanced">
        <el-progress 
          :percentage="collectionProgress.percentage" 
          :status="collectionProgress.status"
          :stroke-width="12"
          :format="(percentage) => `${percentage.toFixed(1)}%`"
        />
        <div class="progress-info-enhanced">
          <div class="progress-stat">
            <span class="stat-label">已完成</span>
            <span class="stat-value">{{ collectionProgress.current }} / {{ collectionProgress.total }}</span>
          </div>
          <div class="progress-stat">
            <span class="stat-label">当前平台</span>
            <span class="stat-value">{{ getPlatformLabel(collectionProgress.platform) }}</span>
          </div>
        </div>
      </div>
    </el-card>
    
    <!-- 采集历史 -->
    <el-card class="collection-history modern-card" shadow="hover">
      <template #header>
        <div class="card-header-enhanced">
          <div class="header-left">
            <div class="header-icon">
              <el-icon><List /></el-icon>
            </div>
            <div class="header-info">
              <h3 class="header-title">采集历史</h3>
              <p class="header-subtitle">共 {{ collectionData.length }} 条记录</p>
            </div>
          </div>
          <div class="header-actions">
            <el-button @click="refreshData" :loading="loading">
              <el-icon><Refresh /></el-icon>
              刷新数据
            </el-button>
          </div>
        </div>
      </template>
      
      <!-- 筛选器 -->
      <div class="filters-enhanced">
        <el-row :gutter="16">
          <el-col :span="5">
            <el-select v-model="filters.platform" placeholder="选择平台" clearable>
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
            <el-select v-model="filters.status" placeholder="选择状态" clearable>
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
            style="width: 100%"
          />
          </el-col>
          
          <el-col :span="4">
            <el-button type="primary" @click="handleSearch" :loading="loading" style="width: 100%">
              <el-icon><Search /></el-icon>
              查询
            </el-button>
          </el-col>
        </el-row>
      </div>
      
      <!-- 操作按钮区域 -->
      <div class="table-actions-enhanced">
        <div class="actions-left">
          <el-button 
            type="danger" 
            :disabled="selectedData.length === 0"
            @click="handleBatchDelete"
            :loading="loading"
          >
            <el-icon><Delete /></el-icon>
            批量删除 <span v-if="selectedData.length > 0">({{ selectedData.length }})</span>
          </el-button>
        </div>
        <div class="actions-right">
          <span class="result-count">显示 {{ collectionData.length }} / {{ pagination.total }} 条</span>
        </div>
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
        
        <el-table-column prop="source" label="平台" width="70">
          <template #default="{ row }">
            <el-tag :type="getPlatformTagType(row.source)" size="small">
              {{ getPlatformLabel(row.source) }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="title" label="标题" :min-width="120" show-overflow-tooltip />
        
        <el-table-column label="图片" width="80" align="center">
          <template #default="{ row }">
            <ImageDisplay 
              mode="table" 
              :data="row"
              @imageError="handleImageError"
              @retryLoad="handleImageRetry"
            />
          </template>
        </el-table-column>
        
        <el-table-column prop="content" label="内容预览" :min-width="180" show-overflow-tooltip>
          <template #default="{ row }">
            <div class="content-preview">
              <div class="content-text">
                {{ row.content ? (row.content.length > 20 ? row.content.substring(0, 20) + '...' : row.content) : '暂无内容' }}
              </div>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="status" label="状态" width="80" align="center">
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
    
    <!-- 数据详情对话框 - 优化版 -->
    <el-dialog 
      v-model="dataDetailVisible" 
      title="📖 文章详情" 
      width="75%"
      :before-close="handleDetailClose"
      class="article-dialog"
      :show-close="true"
      :close-on-click-modal="false"
      :close-on-press-escape="true"
      destroy-on-close
    >
      <div v-if="currentData" class="data-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="平台">{{ getPlatformLabel(currentData.source) }}</el-descriptions-item>
          <el-descriptions-item label="标题">{{ currentData.title }}</el-descriptions-item>
          <el-descriptions-item label="URL">
            <el-link :href="currentData.source_url" target="_blank" type="primary">{{ currentData.source_url }}</el-link>
          </el-descriptions-item>
          <el-descriptions-item label="作者">{{ currentData.author || '-' }}</el-descriptions-item>
          <el-descriptions-item label="关键词">{{ Array.isArray(currentData.keywords) ? currentData.keywords.join(', ') : '-' }}</el-descriptions-item>
          <el-descriptions-item label="采集时间" :span="2">{{ formatDate(currentData.created_at) }}</el-descriptions-item>
        </el-descriptions>
        
        <!-- 图片展示区域 - 使用新的ImageDisplay组件 -->
        <div class="images-section" v-if="hasImages(currentData)">
          <h4>相关图片</h4>
          <ImageDisplay 
            mode="detail" 
            :data="currentData"
            @imageError="handleImageError"
            @retryLoad="handleImageRetry"
          />
        </div>
        
        <div class="content-section" v-if="currentData.content || currentData.full_content">
          <h4>完整内容</h4>
          <div 
            class="article-content" 
            :class="getPlatformContentClass(currentData.source)"
            v-html="formatArticleContent(currentData.content || currentData.full_content, currentData.source)"
          ></div>
        </div>
      </div>
    </el-dialog>
    
    <!-- 内容预览对话框 - 优化版 -->
    <el-dialog 
      v-model="contentPreviewVisible" 
      title="📄 内容预览" 
      width="70%"
      :before-close="handleContentPreviewClose"
      class="article-dialog"
      :show-close="true"
      :close-on-click-modal="false"
      :close-on-press-escape="true"
      destroy-on-close
    >
      <div v-if="previewData" class="content-preview-dialog">
        <el-descriptions :column="1" border class="preview-info">
          <el-descriptions-item label="标题">{{ previewData.title }}</el-descriptions-item>
          <el-descriptions-item label="平台">{{ getPlatformLabel(previewData.source) }}</el-descriptions-item>
          <el-descriptions-item label="采集时间">{{ formatDate(previewData.created_at) }}</el-descriptions-item>
        </el-descriptions>
        
        <div class="full-content">
          <h4>完整内容</h4>
          <div 
            class="article-content" 
            :class="getPlatformContentClass(previewData.source)"
            v-html="formatArticleContent(previewData.content, previewData.source)"
          ></div>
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
import { formatDate, formatNumber } from '@/utils'
import { message, confirm } from '@/utils/message'
import { validationRules } from '@/utils/validation'
import api from '@/api'
import { useUserStore } from '@/stores/user'
import ImageDisplay from '@/components/ImageDisplay.vue'
import notificationService from '@/services/NotificationService.js'
import {
  VideoPlay,
  Refresh,
  Search,
  View,
  Download,
  Delete,
  Edit,
  DocumentCopy,
  MagicStick,
  DataAnalysis,
  Close,
  Picture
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
    { required: true, message: '请选择至少一个采集平台', trigger: 'change' }
  ],
  keywords: [
    { 
      validator: (rule, value, callback) => {
        if (!value || value.length === 0) {
          callback(new Error('请输入至少一个关键词'))
        } else if (value.some(keyword => keyword.trim().length === 0)) {
          callback(new Error('关键词不能为空'))
        } else {
          callback()
        }
      }, 
      trigger: 'change' 
    }
  ],
  count: [
    { required: true, message: '请输入采集数量', trigger: 'blur' },
    { type: 'number', min: 1, max: 50, message: '采集数量应在1-50之间', trigger: 'blur' }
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
  // 处理空值情况
  if (!platformValue) {
    return '未知平台'
  }
  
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
    toutiao: '今日头条',
    douyin: '抖音',
    xiaohongshu: '小红书'
  }
  
  return labelMap[platformValue] || platformValue || '未知平台'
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
    'completed': 'success',
    'success': 'success',
    'failed': 'danger',
    'error': 'danger',
    'running': 'warning',
    'processing': 'warning',
    'pending': 'info'
  }
  return typeMap[status] || 'info'
}

// 获取状态标签
const getStatusLabel = (status) => {
  const labelMap = {
    'completed': '已完成',
    'success': '成功',
    'failed': '失败',
    'error': '错误',
    'running': '进行中',
    'processing': '处理中',
    'pending': '待处理'
  }
  return labelMap[status] || status
}

// 开始采集
const startCollection = async () => {
  try {
    await collectionFormRef.value.validate()
    
    collecting.value = true
    collectionProgress.percentage = 0
    collectionProgress.status = 'active'
    collectionProgress.current = 0
    collectionProgress.total = collectionForm.count
    
    const platforms = collectionForm.platforms || ['weibo']
    let totalCollected = 0
    
    console.log('开始采集，平台:', platforms, '参数:', collectionForm)
    
    // 简化的采集逻辑
    for (let i = 0; i < platforms.length; i++) {
      const platform = platforms[i]
      collectionProgress.platform = platform
      
      try {
        // 构建采集参数
        const collectParams = {
          platforms: [platform],
          source: platform,
          keywords: collectionForm.keywords,
          count: Math.ceil(collectionForm.count / platforms.length) // 平均分配采集数量
        }
        
        console.log(`采集平台 ${platform}:`, collectParams)
        
        // 调用采集API
        const response = await api.dataCollection.collect(collectParams)
        console.log(`平台 ${platform} 采集响应:`, response)
        
        // 更新进度
        const platformProgress = ((i + 1) / platforms.length) * 100
        
        // 平滑更新进度条
        const startProgress = collectionProgress.percentage
        const targetProgress = platformProgress
        const steps = 20
        const stepSize = (targetProgress - startProgress) / steps
        
        for (let step = 0; step < steps; step++) {
          await new Promise(resolve => setTimeout(resolve, 50))
          collectionProgress.percentage = Math.min(100, startProgress + (step + 1) * stepSize)
          collectionProgress.current = Math.floor(collectionProgress.percentage / 100 * collectionForm.count)
        }
        
        totalCollected += response.data?.collected_count || 0
        
      } catch (error) {
        console.error(`平台 ${platform} 采集失败:`, error)
        ElMessage.warning(`平台 ${getPlatformLabel(platform)} 采集失败: ${error.message}`)
        
        // 发送错误通知
        await notificationService.notifySystemError(
          `平台 ${getPlatformLabel(platform)} 采集失败: ${error.message}`,
          '数据采集',
          { platform, error: error.message }
        )
        
        // 即使失败也要更新进度
        const platformProgress = ((i + 1) / platforms.length) * 100
        collectionProgress.percentage = platformProgress
      }
    }
    
    // 采集完成
    collecting.value = false
    collectionProgress.status = 'success'
    collectionProgress.percentage = 100.00
    collectionProgress.current = collectionForm.count
    
    ElMessage.success(`数据采集完成！成功采集 ${totalCollected} 条数据`)
    
    // 发送通知
    await notificationService.notifyDataCollectionComplete(
      totalCollected, 
      platforms.join(', '), 
      { 
        platforms: platforms,
        keywords: collectionForm.keywords,
        mode: collectionForm.mode
      }
    )
    
    // 刷新数据列表
    await refreshData()
    
  } catch (error) {
    collecting.value = false
    collectionProgress.status = 'exception'
    console.error('采集失败:', error)
    ElMessage.error('采集失败: ' + (error.response?.data?.message || error.message))
    
    // 发送错误通知
    await notificationService.notifySystemError(
      error.response?.data?.message || error.message,
      '数据采集',
      { platforms: collectionForm.platforms, error: error.message }
    )
  }
}

// 停止采集
const stopCollection = () => {
  collecting.value = false
  collectionProgress.status = 'exception'
  collectionProgress.percentage = 0
  collectionProgress.current = 0
  ElMessage.warning('采集已停止')
}

// 处理搜索
const handleSearch = () => {
  // 重置到第一页
  pagination.currentPage = 1
  console.log('执行搜索，筛选条件:', {
    platform: filters.platform,
    status: filters.status,
    dateRange: filters.dateRange
  })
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
      params.source = filters.platform  // 后端使用source字段
      console.log('添加平台筛选:', params.source)
    }
    
    if (filters.status) {
      params.status = filters.status
      console.log('添加状态筛选:', params.status)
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
      console.log('添加日期筛选:', params.start_date, '至', params.end_date)
    }
    
    console.log('发送请求参数:', params)
    const response = await api.dataCollection.getList(params)
    console.log('接收到响应:', response)
    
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
        platform: previewData.value.source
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

// 判断是否有图片
const hasImages = (data) => {
  if (!data) return false
  
  // 检查是否有特色图片
  const hasFeaturedImage = data.featured_image && data.featured_image.url;
  
  // 检查是否有其他图片
  const hasOtherImages = data.images && data.images.length > 0 && data.images.some(img => img.url);
  
  return hasFeaturedImage || hasOtherImages
}

// 获取平台内容样式类
const getPlatformContentClass = (platform) => {
  const platformClasses = {
    'weibo': 'platform-weibo',
    'zhihu': 'platform-zhihu',
    'xiaohongshu': 'platform-xiaohongshu',
    'douyin': 'platform-douyin',
    'bilibili': 'platform-bilibili'
  }
  return platformClasses[platform] || 'platform-default'
}

// 格式化文章内容，将Markdown转换为HTML，支持平台样式
const formatArticleContent = (content, platform = 'default') => {
  if (!content) return ''
  
  let formattedContent = content
  
  // 处理标题
  formattedContent = formattedContent.replace(/^### (.*$)/gm, '<h3 class="article-h3">$1</h3>')
  formattedContent = formattedContent.replace(/^## (.*$)/gm, '<h2 class="article-h2">$1</h2>')
  formattedContent = formattedContent.replace(/^# (.*$)/gm, '<h1 class="article-h1">$1</h1>')
  
  // 处理粗体
  formattedContent = formattedContent.replace(/\*\*(.*?)\*\*/g, '<strong class="article-bold">$1</strong>')
  
  // 处理表格
  formattedContent = formattedContent.replace(/\|(.+)\|/g, (match, content) => {
    const cells = content.split('|').map(cell => cell.trim()).filter(cell => cell)
    if (cells.length > 0) {
      const cellsHtml = cells.map(cell => `<td class="article-td">${cell}</td>`).join('')
      return `<tr class="article-tr">${cellsHtml}</tr>`
    }
    return match
  })
  
  // 包装表格
  formattedContent = formattedContent.replace(/(<tr class="article-tr">.*?<\/tr>)/gs, (match) => {
    return `<table class="article-table"><tbody>${match}</tbody></table>`
  })
  
  // 处理列表项
  formattedContent = formattedContent.replace(/^- (.*$)/gm, '<li class="article-li">$1</li>')
  formattedContent = formattedContent.replace(/^\* (.*$)/gm, '<li class="article-li">$1</li>')
  formattedContent = formattedContent.replace(/^(\d+)\. (.*$)/gm, '<li class="article-li-numbered">$2</li>')
  
  // 处理复选框
  formattedContent = formattedContent.replace(/^- \[ \] (.*$)/gm, '<li class="article-checkbox"><input type="checkbox" disabled> $1</li>')
  formattedContent = formattedContent.replace(/^- \[x\] (.*$)/gm, '<li class="article-checkbox"><input type="checkbox" checked disabled> $1</li>')
  formattedContent = formattedContent.replace(/^- \[✓\] (.*$)/gm, '<li class="article-checkbox"><input type="checkbox" checked disabled> $1</li>')
  
  // 包装列表
  formattedContent = formattedContent.replace(/(<li class="article-li">.*?<\/li>)/gs, (match) => {
    return `<ul class="article-ul">${match}</ul>`
  })
  formattedContent = formattedContent.replace(/(<li class="article-li-numbered">.*?<\/li>)/gs, (match) => {
    return `<ol class="article-ol">${match}</ol>`
  })
  formattedContent = formattedContent.replace(/(<li class="article-checkbox">.*?<\/li>)/gs, (match) => {
    return `<ul class="article-checklist">${match}</ul>`
  })
  
  // 处理引用
  formattedContent = formattedContent.replace(/^> (.*$)/gm, '<blockquote class="article-quote">$1</blockquote>')
  
  // 处理代码块
  formattedContent = formattedContent.replace(/```([\s\S]*?)```/g, '<pre class="article-code"><code>$1</code></pre>')
  formattedContent = formattedContent.replace(/`([^`]+)`/g, '<code class="article-inline-code">$1</code>')
  
  // 处理emoji和特殊符号
  formattedContent = formattedContent.replace(/📊|📈|📉|📋|📝|📱|💰|🔥|⚡|🌟|🎯|🚀|💡|🔮|⭐|✅|❌|⚠️|🎉|💪|🤔|👥|🏢|🌐|🔧|📅|🏆|🌱|🔬|💼|📞|💌|📧|🌍|🤝|🔗|📱|🎨|🔒|🌊|⚠️/g, '<span class="article-emoji">$&</span>')
  
  // 根据平台进行特殊处理
  formattedContent = applyPlatformSpecificFormatting(formattedContent, platform)
  
  // 处理段落
  formattedContent = formattedContent.replace(/\n\n/g, '</p><p class="article-paragraph">')
  formattedContent = '<p class="article-paragraph">' + formattedContent + '</p>'
  
  // 处理单个换行
  formattedContent = formattedContent.replace(/\n/g, '<br>')
  
  // 清理空段落
  formattedContent = formattedContent.replace(/<p class="article-paragraph"><\/p>/g, '')
  
  return formattedContent
}

// 应用平台特定的格式化
const applyPlatformSpecificFormatting = (content, platform) => {
  switch (platform) {
    case 'weibo':
      // 微博样式：处理话题标签、@用户
      content = content.replace(/#([^#\s]+)#/g, '<span class="weibo-topic">#$1#</span>')
      content = content.replace(/@([^\s@]+)/g, '<span class="weibo-mention">@$1</span>')
      break
      
    case 'zhihu':
      // 知乎样式：处理专业术语、引用
      content = content.replace(/「([^」]+)」/g, '<span class="zhihu-quote">「$1」</span>')
      break
      
    case 'xiaohongshu':
      // 小红书样式：处理标签、emoji
      content = content.replace(/\[([^\]]+)\]/g, '<span class="xhs-tag">[$1]</span>')
      break
      
    case 'douyin':
      // 抖音样式：处理挑战标签
      content = content.replace(/#([^#\s]+)/g, '<span class="douyin-challenge">#$1</span>')
      break
      
    case 'bilibili':
      // B站样式：处理弹幕风格
      content = content.replace(/【([^】]+)】/g, '<span class="bilibili-highlight">【$1】</span>')
      break
      
    default:
      // 默认处理
      break
  }
  
  return content
}

// 图片错误处理
const handleImageError = (event) => {
  console.warn('图片加载失败:', event)
  // 可以在这里添加统计或日志记录
}

// 图片重试处理
const handleImageRetry = (event) => {
  console.log('用户触发图片重试')
  ElMessage.info('正在重新加载图片...')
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
  background: linear-gradient(135deg, #f5f7fa 0%, #e8eef5 100%);
  min-height: 100vh;
  position: relative;
  
  /* 添加背景装饰 */
  &::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 400px;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    opacity: 0.05;
    z-index: 0;
    pointer-events: none;
  }
  
  .dark & {
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
    
    &::before {
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      opacity: 0.08;
    }
  }
  
  /* 确保所有子元素也遵循宽度限制 */
  * {
    box-sizing: border-box;
  }
  
  > * {
    position: relative;
    z-index: 1;
  }
}

/* 页面头部样式由 page-header-compact.css 提供 */

/* DataCollection特定的头部增强 */
.data-collection .page-header-compact {
  margin-bottom: 20px;
}

/* 现代化卡片样式 */
.modern-card {
  margin: 0 20px 24px 20px;
  border-radius: 20px;
  border: 1px solid rgba(255, 255, 255, 0.8);
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.08);
  transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: hidden;
  position: relative;

  /* 添加顶部装饰条 */
  &::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 4px;
    background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
    transition: height 0.3s ease;
  }

  &:hover {
    box-shadow: 0 16px 48px rgba(0, 0, 0, 0.12);
    transform: translateY(-2px);
    border-color: rgba(102, 126, 234, 0.3);
    
    &::before {
      height: 6px;
    }
  }
  
  .dark & {
    background: rgba(30, 41, 59, 0.95);
    border-color: rgba(71, 85, 105, 0.5);
    
    &:hover {
      border-color: rgba(102, 126, 234, 0.5);
    }
    transform: translateY(-2px);
  }
}

/* 增强的卡片头部 */
.card-header-enhanced {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 24px;
  padding: 4px 0;

  .header-left {
    display: flex;
    align-items: center;
    gap: 18px;
    flex: 1;

    .header-icon {
      width: 56px;
      height: 56px;
      border-radius: 16px;
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      display: flex;
      align-items: center;
      justify-content: center;
      color: white;
      font-size: 26px;
      box-shadow: 0 8px 24px rgba(102, 126, 234, 0.35);
      flex-shrink: 0;
      position: relative;
      transition: all 0.3s ease;

      /* 添加光泽效果 */
      &::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        border-radius: 16px;
        background: linear-gradient(135deg, rgba(255, 255, 255, 0.3) 0%, transparent 100%);
      }

      &.animated {
        animation: pulse 2s ease-in-out infinite;
      }
      
      &:hover {
        transform: scale(1.05) rotate(5deg);
        box-shadow: 0 12px 32px rgba(102, 126, 234, 0.45);
      }
    }

    .header-info {
      flex: 1;
      min-width: 0;

      .header-title {
        margin: 0 0 6px 0;
        font-size: 19px;
        font-weight: 700;
        color: #1f2937;
        letter-spacing: -0.02em;
        
        .dark & {
          color: #f1f5f9;
        }
      }

      .header-subtitle {
        margin: 0;
        font-size: 14px;
        color: #6b7280;
        line-height: 1.5;
        
        .dark & {
          color: #94a3b8;
        }
      }
    }
  }

  .header-actions {
    display: flex;
    gap: 12px;
    flex-shrink: 0;
    
    .el-button {
      border-radius: 12px;
      font-weight: 600;
      transition: all 0.3s ease;
      
      &:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 16px rgba(0, 0, 0, 0.15);
      }
    }
  }
}

@keyframes pulse {
  0%, 100% {
    transform: scale(1);
    box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
  }
  50% {
    transform: scale(1.05);
    box-shadow: 0 6px 16px rgba(102, 126, 234, 0.5);
  }
}

.collection-config {
  margin-bottom: 20px;

  &:hover {
    box-shadow: 0 8px 30px rgba(0, 0, 0, 0.1);
  }
  
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    padding: 20px 24px;
    background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
    border-radius: 16px 16px 0 0;
    border-bottom: 1px solid #e2e8f0;
  }
  
  .card-title {
    font-size: 18px;
    font-weight: 600;
    color: #0f0f0f;
    display: flex;
    align-items: center;
    gap: 8px;
    
    .dark & {
      color: #f9fafb;
    }
  }
  
  .platform-option {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 8px 12px;
    border-radius: 8px;
    transition: all 0.3s ease;
    
    &:hover {
      background: rgba(64, 158, 255, 0.1);
    }
  }

  :deep(.el-card__body) {
    padding: 24px;
  }
}

.collection-progress {
  margin-bottom: 20px;
  
  .progress-content-enhanced {
    padding: 24px;
    
    .progress-info-enhanced {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-top: 20px;
      gap: 24px;
      padding: 16px;
      background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
      border-radius: 12px;
      border: 1px solid #e5e7eb;
      
      .progress-stat {
        display: flex;
        flex-direction: column;
        gap: 4px;
        
        .stat-label {
          font-size: 12px;
          color: #6b7280;
          font-weight: 500;
        }
        
        .stat-value {
          font-size: 16px;
          color: #1f2937;
          font-weight: 700;
        }
      }
    }
  }
}

/* 增强的筛选器 */
.filters-enhanced {
  margin-bottom: 20px;
  padding: 20px;
  background: linear-gradient(135deg, #f8fafc 0%, #ffffff 100%);
  border-radius: 12px;
  border: 1px solid #e5e7eb;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  
  :deep(.el-select),
  :deep(.el-date-picker) {
    width: 100%;
  }
  
  :deep(.el-input__wrapper) {
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
    transition: all 0.3s ease;
    
    &:hover {
      box-shadow: 0 2px 6px rgba(0, 0, 0, 0.12);
    }
  }
  
  :deep(.el-button) {
    font-weight: 600;
  }
}

.collection-history {
  border-radius: 16px;
  border: 1px solid #e5e7eb;
  background: white;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
  transition: all 0.3s ease;

  &:hover {
    box-shadow: 0 8px 30px rgba(0, 0, 0, 0.12);
  }
  
  :deep(.el-card__header) {
    background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
    border-radius: 16px 16px 0 0;
    padding: 20px 24px;
    border-bottom: 1px solid #e2e8f0;
  }
  
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    
    h3 {
      margin: 0;
      color: #0f0f0f;
      font-size: 18px;
      font-weight: 600;
    }
    
    .header-actions {
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
    }
  }
  
  .filters {
    margin-bottom: 16px;
    padding: 16px;
    background: var(--theme-bg-secondary);
    border-radius: 6px;
    border: 1px solid var(--theme-border-primary);
    
    .dark & {
      background: #374151;
    }
  }
  
  .pagination {
    margin-top: 20px;
    text-align: right;
    padding: 16px 0;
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

  /* 表格操作按钮增强 */
  .table-actions-enhanced {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 16px;
    padding: 12px 16px;
    background: linear-gradient(135deg, #f8fafc 0%, #ffffff 100%);
    border-radius: 8px;
    border: 1px solid #e5e7eb;
    
    .actions-left {
      display: flex;
      gap: 12px;
    }
    
    .actions-right {
      .result-count {
        font-size: 14px;
        color: #6b7280;
        font-weight: 500;
      }
    }
  }

  /* 美化表格 */
  :deep(.el-table) {
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid #e5e7eb;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
    
    .el-table__header {
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      
      th {
        background: transparent;
        color: white;
        font-weight: 600;
        border: none;
        padding: 14px 0;
        font-size: 14px;
      }
    }
    
    .el-table__body {
      tr {
        transition: all 0.3s ease;
        
        &:hover {
          background: linear-gradient(135deg, rgba(102, 126, 234, 0.05) 0%, rgba(118, 75, 162, 0.05) 100%);
          transform: translateX(2px);
        }
        
        td {
          padding: 12px 0;
          border-bottom: 1px solid #f3f4f6;
        }
      }
    }
    
    /* 美化操作按钮 */
    .action-buttons {
      display: flex;
      gap: 8px;
      justify-content: center;
      
      .el-button {
        padding: 6px 12px;
        font-size: 13px;
        border-radius: 6px;
        transition: all 0.3s ease;
        
        &:hover {
          transform: translateY(-2px);
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        }
      }
    }
    
    /* 美化标签 */
    .el-tag {
      border-radius: 6px;
      padding: 4px 12px;
      font-weight: 500;
    }
  }
  
  /* 美化分页 */
  .pagination {
    margin-top: 20px;
    padding: 16px;
    background: linear-gradient(135deg, #f8fafc 0%, #ffffff 100%);
    border-radius: 12px;
    border: 1px solid #e5e7eb;
    display: flex;
    justify-content: center;
    
    :deep(.el-pagination) {
      .el-pager li {
        border-radius: 6px;
        transition: all 0.3s ease;
        
        &:hover {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          color: white;
        }
        
        &.is-active {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          color: white;
        }
      }
      
      .btn-prev,
      .btn-next {
        border-radius: 6px;
        transition: all 0.3s ease;
        
        &:hover {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          color: white;
        }
      }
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
    margin-bottom: 12px;
    padding: 16px 12px;
    border-radius: 6px;
    
    .header-content {
      flex-direction: column;
      gap: 20px;
      text-align: center;

      .title-section {
        .page-title {
          font-size: 24px;
          justify-content: center;

          .title-icon {
            font-size: 28px;
          }
        }

        .page-description {
          font-size: 14px;
        }
      }

      .header-stats {
        justify-content: center;
        flex-wrap: wrap;
        gap: 12px;

        .stat-card {
          padding: 12px 16px;
          min-width: 80px;

          .stat-number {
            font-size: 20px;
          }

          .stat-label {
            font-size: 11px;
          }
        }
      }
    }
  }
  
  .collection-config,
  .collection-progress,
  .collection-history {
    margin-bottom: 12px;
    border-radius: 6px;
    
    .el-card {
      width: 100% !important;
      max-width: 100% !important;
    }

    :deep(.el-card__header) {
      padding: 12px;
      border-radius: 6px 6px 0 0;
    }

    :deep(.el-card__body) {
      padding: 16px;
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

/* 图片相关样式 */
.image-preview {
  display: flex;
  justify-content: center;
  align-items: center;
}

.no-image {
  display: flex;
  justify-content: center;
  align-items: center;
  width: 60px;
  height: 40px;
  background: #f5f7fa;
  border-radius: 4px;
  color: #c0c4cc;
}

.image-slot {
  display: flex;
  justify-content: center;
  align-items: center;
  width: 100%;
  height: 100%;
  background: #f5f7fa;
  color: #c0c4cc;
}

/* 详情对话框图片样式 */
.images-section {
  margin-top: 24px;
  
  h4 {
    margin-bottom: 16px;
    color: #303133;
    font-size: 16px;
    font-weight: 600;
  }
  
  h5 {
    margin-bottom: 12px;
    color: #606266;
    font-size: 14px;
    font-weight: 500;
  }
}

.images-grid {
  .featured-image {
    margin-bottom: 24px;
    
    .image-caption {
      margin-top: 8px;
      font-size: 12px;
      color: #909399;
      text-align: center;
    }
  }
  
  .additional-images {
    .images-row {
      display: flex;
      gap: 16px;
      flex-wrap: wrap;
      
      .image-item {
        .image-caption-small {
          margin-top: 6px;
          font-size: 11px;
          color: #909399;
          text-align: center;
          width: 150px;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
      }
    }
  }
}

.image-error {
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  width: 100%;
  height: 100%;
  background: #f5f7fa;
  color: #c0c4cc;
  
  span {
    margin-top: 8px;
    font-size: 12px;
  }
}

.image-error-small {
  display: flex;
  justify-content: center;
  align-items: center;
  width: 100%;
  height: 100%;
  background: #f5f7fa;
  color: #c0c4cc;
}

/* 文章内容样式 - 文章阅读版 */
.article-content {
  max-width: 800px;
  margin: 0 auto;
  line-height: 1.7;
  font-size: 16px;
  color: #333;
  padding: 30px 40px;
  background: #fff;
  
  .dark & {
    color: #e5e7eb;
    background: #1f2937;
  }
  
  /* 平台特定样式 */
  &.platform-weibo {
    .weibo-topic {
      color: #ff6b35;
      font-weight: 600;
      background: rgba(255, 107, 53, 0.1);
      padding: 2px 6px;
      border-radius: 4px;
    }
    
    .weibo-mention {
      color: #1890ff;
      font-weight: 500;
      
      &:hover {
        text-decoration: underline;
      }
    }
  }
  
  &.platform-zhihu {
    font-family: -apple-system, BlinkMacSystemFont, 'Helvetica Neue', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei UI', 'Microsoft YaHei', Arial, sans-serif;
    
    .zhihu-quote {
      background: #f6f6f6;
      padding: 2px 8px;
      border-radius: 4px;
      font-style: italic;
      color: #666;
    }
  }
  
  &.platform-xiaohongshu {
    .xhs-tag {
      background: linear-gradient(45deg, #ff2442, #ff6b9d);
      color: white;
      padding: 2px 8px;
      border-radius: 12px;
      font-size: 14px;
      font-weight: 500;
    }
  }
  
  &.platform-douyin {
    .douyin-challenge {
      color: #fe2c55;
      font-weight: 600;
      background: rgba(254, 44, 85, 0.1);
      padding: 2px 6px;
      border-radius: 4px;
    }
  }
  
  &.platform-bilibili {
    .bilibili-highlight {
      background: #00a1d6;
      color: white;
      padding: 2px 8px;
      border-radius: 4px;
      font-weight: 500;
    }
  }
  
  /* 响应式调整 - 文章阅读版 */
  @media (max-width: 768px) {
    & {
      padding: 20px 20px;
      font-size: 15px;
    }
    
    :deep(.article-h1) {
      font-size: 24px;
      margin: 25px 0 15px 0;
    }
    
    :deep(.article-h2) {
      font-size: 20px;
      margin: 20px 0 12px 0;
    }
    
    :deep(.article-h3) {
      font-size: 18px;
      margin: 18px 0 10px 0;
    }
    
    :deep(.article-paragraph) {
      margin: 15px 0;
    }
    
    :deep(.article-quote) {
      padding: 15px 20px;
      margin: 15px 0;
    }
    
    :deep(.article-code) {
      padding: 15px;
      font-size: 14px;
    }
  }
}
  
  /* 标题样式 - 文章阅读版 */
  :deep(.article-h1) {
    font-size: 28px;
    font-weight: 700;
    color: #1a202c;
    margin: 30px 0 20px 0;
    text-align: center;
    
    .dark & {
      color: #f7fafc;
    }
  }
  
  :deep(.article-h2) {
    font-size: 22px;
    font-weight: 600;
    color: #2d3748;
    margin: 25px 0 15px 0;
    
    .dark & {
      color: #e2e8f0;
    }
  }
  
  :deep(.article-h3) {
    font-size: 20px;
    font-weight: 600;
    color: #4a5568;
    margin: 20px 0 10px 0;
    
    .dark & {
      color: #cbd5e0;
    }
  }
  
  /* 段落样式 - 文章阅读版 */
  :deep(.article-paragraph) {
    margin: 18px 0;
    line-height: 1.8;
    color: #374151;
    text-align: justify;
    
    .dark & {
      color: #d1d5db;
    }
  }
  
  /* 粗体样式 - 简洁版 */
  :deep(.article-bold) {
    font-weight: 600;
    color: #3b82f6;
    
    .dark & {
      color: #60a5fa;
    }
  }
  
  /* 表格样式 - 简洁版 */
  :deep(.article-table) {
    width: 100%;
    border-collapse: collapse;
    margin: 16px 0;
    border: 1px solid #e5e7eb;
    border-radius: 6px;
    overflow: hidden;
    
    .dark & {
      border-color: #374151;
    }
  }
  
  :deep(.article-tr) {
    &:nth-child(even) {
      background: #f9fafb;
      
      .dark & {
        background: #374151;
      }
    }
  }
  
  :deep(.article-td) {
    padding: 8px 12px;
    border-bottom: 1px solid #e5e7eb;
    text-align: center;
    color: #374151;
    
    .dark & {
      border-bottom-color: #4b5563;
      color: #d1d5db;
    }
    
    &:first-child {
      font-weight: 600;
      background: #3b82f6;
      color: white;
      
      .dark & {
        background: #1d4ed8;
      }
    }
  }
  
  /* 列表样式 - 文章阅读版 */
  :deep(.article-ul) {
    margin: 16px 0;
    padding-left: 20px;
  }
  
  :deep(.article-ol) {
    margin: 16px 0;
    padding-left: 20px;
  }
  
  :deep(.article-li) {
    margin: 8px 0;
    line-height: 1.7;
    color: #374151;
    
    .dark & {
      color: #d1d5db;
    }
  }
  
  :deep(.article-li-numbered) {
    margin: 8px 0;
    line-height: 1.7;
    color: #374151;
    
    .dark & {
      color: #d1d5db;
    }
  }
  
  :deep(.article-checklist) {
    margin: 16px 0;
    padding-left: 0;
    list-style: none;
  }
  
  :deep(.article-checkbox) {
    margin: 8px 0;
    display: flex;
    align-items: center;
    
    input[type="checkbox"] {
      margin-right: 8px;
      transform: scale(1.2);
    }
  }
  
  /* 引用样式 - 文章阅读版 */
  :deep(.article-quote) {
    margin: 20px 0;
    padding: 20px 25px;
    background: #f8f9fa;
    border-left: 4px solid #6c757d;
    font-style: italic;
    color: #495057;
    
    .dark & {
      background: #374151;
      color: #d1d5db;
      border-left-color: #9ca3af;
    }
  }
  
  /* 代码样式 - 简洁版 */
  :deep(.article-code) {
    background: #f3f4f6;
    border: 1px solid #d1d5db;
    border-radius: 4px;
    padding: 12px;
    margin: 12px 0;
    overflow-x: auto;
    font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
    
    .dark & {
      background: #374151;
      border-color: #4b5563;
    }
    
    code {
      background: none;
      padding: 0;
      font-size: 14px;
      color: #374151;
      
      .dark & {
        color: #e5e7eb;
      }
    }
  }
  
  :deep(.article-inline-code) {
    background: #e5e7eb;
    padding: 2px 4px;
    border-radius: 3px;
    font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
    font-size: 14px;
    color: #dc2626;
    
    .dark & {
      background: #4b5563;
      color: #fca5a5;
    }
  }
  
  /* Emoji样式 - 简洁版 */
  :deep(.article-emoji) {
    font-size: 16px;
    margin: 0 2px;
    display: inline-block;
    vertical-align: middle;
  }
  


/* 文章对话框样式 - 文章阅读版 */
:deep(.article-dialog) {
  .el-dialog {
    max-width: 800px;
    width: 75%;
    
    .dark & {
      background: #1f2937;
    }
  }
  
  .el-dialog__body {
    padding: 0;
    max-height: 80vh;
    overflow-y: auto;
  }
}

/* 数据详情样式 - 文章阅读版 */
.data-detail {
  padding: 0;
  
  .el-descriptions {
    margin-bottom: 0;
    padding: 20px 40px 0 40px;
  }
  
  @media (max-width: 768px) {
    .el-descriptions {
      padding: 15px 20px 0 20px;
    }
  }
}

/* 内容预览对话框样式 - 文章阅读版 */
.content-preview-dialog {
  padding: 0;
  
  .preview-info {
    margin-bottom: 0;
    padding: 20px 40px;
    border-bottom: 1px solid #e5e7eb;
    
    .dark & {
      border-bottom-color: #4b5563;
    }
  }
  
  .full-content {
    h4 {
      display: none;
    }
  }
  
  .preview-actions {
    display: flex;
    justify-content: center;
    gap: 12px;
    margin-top: 0;
    padding: 20px 40px;
    border-top: 1px solid #e5e7eb;
    
    .dark & {
      border-top-color: #4b5563;
    }
  }
  
  @media (max-width: 768px) {
    .preview-info {
      padding: 15px 20px;
    }
    
    .preview-actions {
      padding: 15px 20px;
    }
  }
}

/* 文章对话框样式 - 文章阅读版 */
:deep(.article-dialog) {
  .el-dialog {
    max-width: 800px;
    width: 75%;
    
    .dark & {
      background: #1f2937;
    }
  }
  
  .el-dialog__body {
    padding: 0;
    max-height: 80vh;
    overflow-y: auto;
  }
}

/* 数据详情样式 - 文章阅读版 */
.data-detail {
  padding: 0;
  
  .el-descriptions {
    margin-bottom: 0;
    padding: 20px 40px 0 40px;
  }
  
  @media (max-width: 768px) {
    .el-descriptions {
      padding: 15px 20px 0 20px;
    }
  }
}

/* 内容预览对话框样式 - 文章阅读版 */
.content-preview-dialog {
  padding: 0;
  
  .preview-info {
    margin-bottom: 0;
    padding: 20px 40px;
    border-bottom: 1px solid #e5e7eb;
    
    .dark & {
      border-bottom-color: #4b5563;
    }
  }
  
  .full-content {
    h4 {
      display: none;
    }
  }
  
  .preview-actions {
    display: flex;
    justify-content: center;
    gap: 12px;
    margin-top: 0;
    padding: 20px 40px;
    border-top: 1px solid #e5e7eb;
    
    .dark & {
      border-top-color: #4b5563;
    }
  }
  
  @media (max-width: 768px) {
    .preview-info {
      padding: 15px 20px;
    }
    
    .preview-actions {
      padding: 15px 20px;
    }
  }
}
</style>
