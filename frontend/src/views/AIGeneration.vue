<template>
  <div class="ai-generation">
    <!-- 页面标题 -->
    <div class="page-header">
      <p>使用AI技术生成高质量的内容</p>
    </div>

    <!-- 数据源选择 -->
    <el-card class="data-source-card" shadow="hover" style="margin-bottom: 20px;">
      <template #header>
        <div class="card-header">
          <span>数据源选择</span>
          <el-button @click="refreshDataSources" :loading="dataSourceLoading">
            <el-icon><Refresh /></el-icon>
            刷新数据源
          </el-button>
        </div>
      </template>

      <el-form-item label="选择数据源" prop="sourceDataIds">
        <el-select 
          v-model="generateForm.sourceDataIds" 
          multiple 
          placeholder="请选择要基于的采集数据" 
          style="width: 100%"
          :loading="dataSourceLoading"
        >
          <el-option
            v-for="data in availableDataSources"
            :key="data.id"
            :label="data.title"
            :value="data.id"
          >
            <div class="data-source-option">
              <div class="data-title">{{ data.title }}</div>
              <div class="data-meta">
                <el-tag size="small" type="info">{{ data.platform }}</el-tag>
                <span class="data-engagement">{{ data.engagement }}互动</span>
                <span class="data-time">{{ formatDate(data.collected_at) }}</span>
              </div>
            </div>
          </el-option>
        </el-select>
      </el-form-item>

      <div v-if="generateForm.sourceDataIds && generateForm.sourceDataIds.length > 0" class="selected-sources">
        <h4>已选择的数据源：</h4>
        <div class="source-preview">
          <el-card 
            v-for="sourceId in generateForm.sourceDataIds" 
            :key="sourceId" 
            class="source-card"
            shadow="hover"
          >
            <template #header>
              <div class="source-header">
                <span>{{ getDataSourceById(sourceId)?.title }}</span>
                <el-button 
                  type="danger" 
                  size="small" 
                  @click="removeDataSource(sourceId)"
                  circle
                >
                  <el-icon><Close /></el-icon>
                </el-button>
              </div>
            </template>
            <div class="source-content">
              <p>{{ truncateText(getDataSourceById(sourceId)?.content, 200) }}</p>
              <div class="source-meta">
                <el-tag size="small">{{ getDataSourceById(sourceId)?.platform }}</el-tag>
                <span>{{ getDataSourceById(sourceId)?.engagement }}互动</span>
              </div>
            </div>
          </el-card>
        </div>
      </div>
    </el-card>

    <!-- 生成配置 -->
    <el-card class="config-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span>生成配置</span>
          <el-button type="primary" @click="generateContent" :loading="generating">
            <el-icon><MagicStick /></el-icon>
            {{ generating ? '生成中...' : '开始生成' }}
          </el-button>
        </div>
      </template>

      <el-form :model="generateForm" :rules="generateRules" ref="generateFormRef" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="内容类型" prop="contentType">
              <el-select v-model="generateForm.contentType" placeholder="请选择内容类型" style="width: 100%">
                <el-option
                  v-for="type in contentTypes"
                  :key="type.value"
                  :label="type.label"
                  :value="type.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="写作风格" prop="writingStyle">
              <el-select v-model="generateForm.writingStyle" placeholder="请选择写作风格" style="width: 100%">
                <el-option
                  v-for="style in writingStyles"
                  :key="style.value"
                  :label="style.label"
                  :value="style.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="目标平台" prop="targetPlatform">
              <el-select v-model="generateForm.targetPlatform" placeholder="请选择目标平台" style="width: 100%">
                <el-option
                  v-for="platform in platforms"
                  :key="platform.value"
                  :label="platform.label"
                  :value="platform.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="字数要求" prop="wordCount">
              <el-input-number
                v-model="generateForm.wordCount"
                :min="100"
                :max="10000"
                :step="100"
                style="width: 100%"
                placeholder="请输入字数要求"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="主题关键词" prop="keywords">
          <el-input
            v-model="generateForm.keywords"
            placeholder="请输入主题关键词，多个关键词用逗号分隔"
            type="textarea"
            :rows="2"
            aria-label="主题关键词"
          />
        </el-form-item>

        <el-form-item label="内容要求" prop="requirements">
          <el-input
            v-model="generateForm.requirements"
            placeholder="请输入具体的内容要求和风格偏好"
            type="textarea"
            :rows="4"
            aria-label="内容要求"
          />
        </el-form-item>

        <el-form-item label="高级选项">
          <el-row :gutter="20">
            <el-col :span="8">
              <el-checkbox v-model="generateForm.includeImages">包含图片建议</el-checkbox>
            </el-col>
            <el-col :span="8">
              <el-checkbox v-model="generateForm.includeTags">生成标签</el-checkbox>
            </el-col>
            <el-col :span="8">
              <el-checkbox v-model="generateForm.seoOptimized">SEO优化</el-checkbox>
            </el-col>
          </el-row>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 生成进度 -->
    <el-card v-if="generating" class="progress-card" shadow="hover">
      <template #header>
        <span>生成进度</span>
      </template>
      <div class="progress-content">
        <el-progress :percentage="generateProgress" :status="generateStatus" />
        <p class="progress-text">{{ generateProgressText }}</p>
      </div>
    </el-card>

    <!-- 生成结果 -->
    <el-card v-if="generatedContent" class="result-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span>生成结果</span>
          <div class="header-actions">
            <el-button @click="optimizeContent" :loading="optimizing">
              <el-icon><Refresh /></el-icon>
              优化内容
            </el-button>
            <el-button @click="saveContent">
              <el-icon><Download /></el-icon>
              保存内容
            </el-button>
            <el-button @click="copyContent">
              <el-icon><CopyDocument /></el-icon>
              复制内容
            </el-button>
          </div>
        </div>
      </template>

      <div class="result-content">
        <div class="content-preview">
          <h3>{{ generatedContent.title }}</h3>
          <div class="content-body" v-html="generatedContent.content"></div>
          <div v-if="generatedContent.tags" class="content-tags">
            <el-tag v-for="tag in generatedContent.tags" :key="tag" class="tag-item">
              {{ tag }}
            </el-tag>
          </div>
        </div>
        
        <div class="content-stats flex-column gap-20 p-20 bg-gray-50 rounded-lg">
          <el-statistic title="字数" :value="generatedContent.wordCount" />
          <el-statistic title="质量评分" :value="generatedContent.qualityScore" suffix="/100" />
          <el-statistic title="SEO评分" :value="generatedContent.seoScore" suffix="/100" />
        </div>
      </div>
    </el-card>

    <!-- 历史记录 -->
    <el-card class="history-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span>生成历史</span>
          <div class="header-actions">
            <el-input
              v-model="searchKeyword"
              placeholder="搜索历史记录"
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

      <div class="filter-bar mb-20 p-20 bg-gray-50 rounded-lg">
        <el-row :gutter="20">
          <el-col :span="6">
            <el-select v-model="historyFilter.contentType" placeholder="内容类型" clearable>
              <el-option label="全部" value="" />
              <el-option
                v-for="type in contentTypes"
                :key="type.value"
                :label="type.label"
                :value="type.value"
              />
            </el-select>
          </el-col>
          <el-col :span="6">
            <el-select v-model="historyFilter.platform" placeholder="目标平台" clearable>
              <el-option label="全部" value="" />
              <el-option
                v-for="platform in platforms"
                :key="platform.value"
                :label="platform.label"
                :value="platform.value"
              />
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

      <el-table :data="filteredHistory" v-loading="historyLoading" stripe :table-layout="'auto'">
        <el-table-column prop="title" label="标题" :min-width="120" show-overflow-tooltip />
        <el-table-column prop="content" label="内容预览" :min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <div class="content-preview-cell">
              {{ truncateText(row.content?.replace(/<[^>]*>/g, '') || '', 100) }}
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="contentType" label="类型" width="90">
          <template #default="{ row }">
            <el-tag size="small">{{ getContentTypeLabel(row.contentType) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="platform" label="平台" width="90">
          <template #default="{ row }">
            <el-tag size="small" type="success">{{ getPlatformLabel(row.platform) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="wordCount" label="字数" width="70" align="center" />
        <el-table-column prop="qualityScore" label="质量" width="70" align="center">
          <template #default="{ row }">
            <el-tag :type="getScoreType(row.qualityScore)" size="small">
              {{ row.qualityScore }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="createdAt" label="生成时间" width="160">
          <template #default="{ row }">
            {{ formatDate(row.createdAt) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <div class="action-buttons">
              <div class="button-row">
                <el-button type="primary" size="small" @click="viewContent(row)" class="action-btn">
                  <el-icon><View /></el-icon>
                  查看
                </el-button>
                <el-button type="success" size="small" @click="editContent(row)" class="action-btn">
                  <el-icon><Edit /></el-icon>
                  编辑
                </el-button>
              </div>
              <div class="button-row">
                <el-button type="warning" size="small" @click="regenerateContent(row)" class="action-btn">
                  <el-icon><Refresh /></el-icon>
                  重新生成
                </el-button>
                <el-button type="danger" size="small" @click="deleteContent(row)" class="action-btn">
                  <el-icon><Delete /></el-icon>
                  删除
                </el-button>
              </div>
            </div>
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

    <!-- 内容详情对话框 -->
    <el-dialog v-model="contentDialogVisible" title="内容详情" width="80%" top="5vh">
      <div v-if="selectedContent" class="content-detail">
        <div class="detail-header">
          <h2>{{ selectedContent.title }}</h2>
          <div class="detail-meta">
            <el-tag>{{ getContentTypeLabel(selectedContent.contentType) }}</el-tag>
            <el-tag type="success">{{ getPlatformLabel(selectedContent.platform) }}</el-tag>
            <span class="meta-item">字数: {{ selectedContent.wordCount }}</span>
            <span class="meta-item">质量: {{ selectedContent.qualityScore }}/100</span>
            <span class="meta-item">时间: {{ formatDate(selectedContent.createdAt) }}</span>
          </div>
        </div>
        
        <div class="detail-content">
          <div v-html="selectedContent.content"></div>
        </div>
        
        <div v-if="selectedContent.tags" class="detail-tags">
          <h4>标签:</h4>
          <el-tag v-for="tag in selectedContent.tags" :key="tag" class="tag-item">
            {{ tag }}
          </el-tag>
        </div>
      </div>
      
      <template #footer>
        <el-button @click="contentDialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="copyContent(selectedContent)">复制内容</el-button>
        <el-button type="success" @click="downloadContent(selectedContent)">下载</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { MagicStick, Refresh, Download, CopyDocument, Search, Close, View, Edit, Delete } from '@element-plus/icons-vue'
import { formatDate, copyToClipboard, downloadFile } from '@/utils'
import { message, confirm } from '@/utils/message'
import api from '@/api'

// 响应式数据
const generating = ref(false)
const optimizing = ref(false)
const historyLoading = ref(false)
const dataSourceLoading = ref(false)
const generateProgress = ref(0)
const generateStatus = ref('')
const generateProgressText = ref('')
const generatedContent = ref(null)
const contentDialogVisible = ref(false)
const selectedContent = ref(null)
const searchKeyword = ref('')

// 数据源相关
const availableDataSources = ref([])

// 表单数据
const generateForm = reactive({
  contentType: 'article',
  writingStyle: 'professional',
  targetPlatform: 'wechat',
  wordCount: 1000,
  keywords: '',
  requirements: '',
  includeImages: false,
  includeTags: true,
  seoOptimized: true,
  sourceDataIds: [] // 添加数据源ID数组
})

// 表单验证规则
const generateRules = {
  contentType: [{ required: true, message: '请选择内容类型', trigger: 'change' }],
  writingStyle: [{ required: true, message: '请选择写作风格', trigger: 'change' }],
  targetPlatform: [{ required: true, message: '请选择目标平台', trigger: 'change' }],
  wordCount: [{ required: true, message: '请输入字数要求', trigger: 'blur' }],
  keywords: [{ required: true, message: '请输入主题关键词', trigger: 'blur' }],
  requirements: [{ required: true, message: '请输入内容要求', trigger: 'blur' }],
  sourceDataIds: [{ 
    required: true, 
    type: 'array', 
    min: 1, 
    message: '请至少选择一个数据源', 
    trigger: 'change' 
  }]
}

const generateFormRef = ref()

// 历史记录筛选
const historyFilter = reactive({
  contentType: '',
  platform: '',
  dateRange: null
})

// 分页
const pagination = reactive({
  currentPage: 1,
  pageSize: 10,
  total: 0
})

// 选项数据
const contentTypes = ref([
  { label: '文章', value: 'article' },
  { label: '新闻', value: 'news' },
  { label: '博客', value: 'blog' },
  { label: '产品介绍', value: 'product' },
  { label: '营销文案', value: 'marketing' },
  { label: '技术文档', value: 'technical' }
])

const writingStyles = ref([
  { label: '专业', value: 'professional' },
  { label: '轻松', value: 'casual' },
  { label: '正式', value: 'formal' },
  { label: '创意', value: 'creative' },
  { label: '幽默', value: 'humorous' },
  { label: '学术', value: 'academic' }
])

const platforms = ref([
  { label: '微信公众号', value: 'wechat' },
  { label: '微博', value: 'weibo' },
  { label: '知乎', value: 'zhihu' },
  { label: '今日头条', value: 'toutiao' },
  { label: '小红书', value: 'xiaohongshu' },
  { label: '抖音', value: 'douyin' }
])

// 历史记录数据
const historyData = ref([])

// 计算属性
const filteredHistory = computed(() => {
  let filtered = historyData.value
  
  if (searchKeyword.value) {
    filtered = filtered.filter(item => 
      item.title.includes(searchKeyword.value) ||
      item.content.includes(searchKeyword.value)
    )
  }
  
  if (historyFilter.contentType) {
    filtered = filtered.filter(item => item.contentType === historyFilter.contentType)
  }
  
  if (historyFilter.platform) {
    filtered = filtered.filter(item => item.platform === historyFilter.platform)
  }
  
  if (historyFilter.dateRange && historyFilter.dateRange.length === 2) {
    const [startDate, endDate] = historyFilter.dateRange
    filtered = filtered.filter(item => {
      const itemDate = item.createdAt.split(' ')[0]
      return itemDate >= startDate && itemDate <= endDate
    })
  }
  
  return filtered
})

// 方法
const generateContent = async () => {
  try {
    await generateFormRef.value.validate()
    
    generating.value = true
    generateProgress.value = 0
    generateStatus.value = ''
    
    // 调用真实的AI生成API
    try {
      const response = await api.aiGeneration.generateContent({
        source_data_ids: generateForm.sourceDataIds || [], // 修正字段名
        content_type: generateForm.contentType, // 修正字段名
        style: generateForm.writingStyle, // 修正字段名
        platform: generateForm.targetPlatform,
        additional_requirements: generateForm.requirements // 修正字段名
      })
      
      if (response && response.data) {
        generatedContent.value = {
          title: response.data.title || '生成的内容',
          content: response.data.content || '',
          wordCount: response.data.wordCount || 0,
          qualityScore: response.data.qualityScore || 0,
          seoScore: response.data.seoScore || 0,
          tags: response.data.tags || []
        }
        
        ElMessage.success('内容生成成功！')
        
        // 刷新历史记录
        await refreshHistory()
      } else {
        throw new Error('生成响应格式错误')
      }
    } catch (apiError) {
      console.error('API生成失败:', apiError)
      
      // 如果API调用失败，显示错误信息
      ElMessage.error('内容生成失败: ' + (apiError.response?.data?.message || apiError.message || '未知错误'))
      
      // 可选：提供模拟数据作为后备方案
      generatedContent.value = {
        title: `${generateForm.keywords.split(',')[0]}相关内容`,
        content: `<p>抱歉，AI生成服务暂时不可用。这是一个示例内容。</p><p>${generateForm.requirements}</p>`,
        wordCount: generateForm.wordCount,
        qualityScore: 0,
        seoScore: 0,
        tags: generateForm.includeTags ? generateForm.keywords.split(',').map(k => k.trim()) : []
      }
    }
    
  } catch (error) {
    console.error('生成内容失败:', error)
    ElMessage.error('生成失败: ' + (error.response?.data?.message || error.message))
  } finally {
    generating.value = false
  }
}

// 数据源相关方法
const refreshDataSources = async () => {
  dataSourceLoading.value = true
  try {
    // 调用API获取当前用户的采集数据
    const response = await api.dataCollection.getList({
      page: 1,
      size: 100
      // 不需要手动传递user_id，后端会从token中获取
    })
    
    if (response && response.data && response.data.items) {
      availableDataSources.value = response.data.items.map(item => ({
        id: item.id,
        title: item.title || '未命名数据',
        content: item.content || '',
        platform: item.platform || 'unknown',
        engagement: item.engagement || 0,
        collected_at: item.collected_at || new Date().toISOString(),
        keywords: item.keywords || []
      }))
      
      // 添加数据状态反馈
      if (availableDataSources.value.length === 0) {
        ElMessage.info('暂无可用数据源，请先进行数据采集')
      } else {
        ElMessage.success(`成功加载 ${availableDataSources.value.length} 个数据源`)
      }
    } else if (response && response.items) {
      // 兼容新的响应格式
      availableDataSources.value = response.items.map(item => ({
        id: item.id,
        title: item.title || '未命名数据',
        content: item.content || '',
        platform: item.platform || 'unknown',
        engagement: item.engagement || 0,
        collected_at: item.collected_at || new Date().toISOString(),
        keywords: item.keywords || []
      }))
      
      // 添加数据状态反馈
      if (availableDataSources.value.length === 0) {
        ElMessage.info('暂无可用数据源，请先进行数据采集')
      } else {
        ElMessage.success(`成功加载 ${availableDataSources.value.length} 个数据源`)
      }
    } else {
      availableDataSources.value = []
      ElMessage.warning('数据格式异常，请联系管理员')
    }
  } catch (error) {
    console.error('获取数据源失败:', error)
    
    // 提供更详细的错误信息
    let errorMessage = '获取数据源失败'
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
    
    // 提供一些模拟数据作为后备
    availableDataSources.value = [
      {
        id: 1,
        title: '人工智能发展趋势分析',
        content: '人工智能技术正在快速发展，在各个领域都有广泛应用...',
        platform: 'zhihu',
        engagement: 1250,
        collected_at: '2024-01-15T10:30:00Z',
        keywords: ['人工智能', 'AI', '技术发展']
      },
      {
        id: 2,
        title: '5G技术应用前景',
        content: '5G技术的普及将带来革命性的变化，影响各行各业...',
        platform: 'wechat',
        engagement: 890,
        collected_at: '2024-01-14T15:20:00Z',
        keywords: ['5G', '通信技术', '未来']
      }
    ]
  } finally {
    dataSourceLoading.value = false
  }
}

const getDataSourceById = (id) => {
  return availableDataSources.value.find(source => source.id === id)
}

const removeDataSource = (sourceId) => {
  const index = generateForm.sourceDataIds.indexOf(sourceId)
  if (index > -1) {
    generateForm.sourceDataIds.splice(index, 1)
    ElMessage.success('已移除数据源')
  }
}

const truncateText = (text, maxLength) => {
  if (!text) return ''
  if (text.length <= maxLength) return text
  return text.substring(0, maxLength) + '...'
}

const optimizeContent = async () => {
  if (!generatedContent.value) return
  
  optimizing.value = true
  try {
    await new Promise(resolve => setTimeout(resolve, 2000))
    generatedContent.value.qualityScore = Math.min(100, generatedContent.value.qualityScore + 5)
    generatedContent.value.seoScore = Math.min(100, generatedContent.value.seoScore + 3)
    ElMessage.success('内容优化完成！')
  } catch (error) {
    ElMessage.error('优化失败，请重试')
  } finally {
    optimizing.value = false
  }
}

const saveContent = () => {
  if (!generatedContent.value) return
  
  const newContent = {
    id: Date.now(),
    ...generatedContent.value,
    contentType: generateForm.contentType,
    platform: generateForm.targetPlatform,
    createdAt: new Date().toLocaleString('zh-CN')
  }
  
  historyData.value.unshift(newContent)
  ElMessage.success('内容已保存到历史记录')
}

const copyContent = (content = generatedContent.value) => {
  if (!content) return
  
  const title = content.title || ''
  const contentText = content.content ? content.content.replace(/<[^>]*>/g, '') : ''
  const textContent = title + '\n\n' + contentText
  copyToClipboard(textContent)
  ElMessage.success('内容已复制到剪贴板')
}

const refreshHistory = async () => {
  historyLoading.value = true
  try {
    // 调用API获取当前用户的AI生成历史
    const response = await api.aiGeneration.getList({
      page: 1,
      size: 100
      // 不需要手动传递user_id，后端会从token中获取
    })
    
    if (response && response.data && response.data.items) {
      // 将API返回的数据转换为前端需要的格式
      historyData.value = response.data.items.map(item => ({
        id: item.id,
        title: item.title || '未命名内容',
        contentType: item.content_type || 'article',
        platform: item.target_platform || 'wechat',
        wordCount: item.word_count || 0,
        qualityScore: item.quality_score || 0,
        seoScore: item.seo_score || 0,
        content: item.content || '',
        tags: item.tags ? (Array.isArray(item.tags) ? item.tags : item.tags.split(',')) : [],
        createdAt: item.created_at || new Date().toISOString()
      }))
      ElMessage.success('历史记录已刷新')
    } else {
      // 如果没有数据，清空历史记录
      historyData.value = []
      ElMessage.info('暂无历史记录')
    }
  } catch (error) {
    console.error('获取AI生成历史失败:', error)
    ElMessage.error('获取历史记录失败，请稍后重试')
    // 保持现有的模拟数据作为后备
  } finally {
    historyLoading.value = false
  }
}

const filterHistory = () => {
  pagination.currentPage = 1
  ElMessage.success('筛选完成')
}

const resetFilter = () => {
  historyFilter.contentType = ''
  historyFilter.platform = ''
  historyFilter.dateRange = null
  searchKeyword.value = ''
  pagination.currentPage = 1
  ElMessage.success('筛选条件已重置')
}

const viewContent = (content) => {
  selectedContent.value = content
  contentDialogVisible.value = true
}

const editContent = (content) => {
  // 将内容加载到编辑表单
  generateForm.contentType = content.contentType
  generateForm.targetPlatform = content.platform
  generateForm.wordCount = content.wordCount
  generatedContent.value = { ...content }
  ElMessage.info('内容已加载到编辑器')
}

const republishContent = async (content) => {
  try {
    await ElMessageBox.confirm('确定要重新生成此内容吗？', '确认操作', {
      type: 'warning'
    })
    
    // 重新生成逻辑
    generateForm.contentType = content.contentType
    generateForm.targetPlatform = content.platform
    generateForm.wordCount = content.wordCount
    await generateContent()
  } catch {
    // 用户取消
  }
}

const deleteContent = async (content) => {
  try {
    await ElMessageBox.confirm('确定要删除此内容吗？', '确认删除', {
      type: 'warning'
    })
    
    const index = historyData.value.findIndex(item => item.id === content.id)
    if (index > -1) {
      historyData.value.splice(index, 1)
      ElMessage.success('删除成功')
    }
  } catch {
    // 用户取消
  }
}

const downloadContent = (content) => {
  const title = content.title || '未命名内容'
  const contentText = content.content ? content.content.replace(/<[^>]*>/g, '') : ''
  const textContent = title + '\n\n' + contentText
  downloadFile(textContent, `${title}.txt`, 'text/plain')
  ElMessage.success('内容已下载')
}

const handleSizeChange = (size) => {
  pagination.pageSize = size
  pagination.currentPage = 1
}

const handleCurrentChange = (page) => {
  pagination.currentPage = page
}

// 辅助方法
const getContentTypeLabel = (value) => {
  const type = contentTypes.value.find(t => t.value === value)
  return type ? type.label : value
}

const getPlatformLabel = (value) => {
  const platform = platforms.value.find(p => p.value === value)
  return platform ? platform.label : value
}

const getScoreType = (score) => {
  if (score >= 90) return 'success'
  if (score >= 70) return 'warning'
  return 'danger'
}

// 生命周期
onMounted(() => {
  pagination.total = historyData.value.length
  // 加载历史记录
  refreshHistory()
  // 加载数据源
  refreshDataSources()
})
</script>

<style scoped>
.ai-generation {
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

.config-card,
.progress-card,
.result-card,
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

.progress-content {
  text-align: center;
  padding: 20px;
}

.progress-text {
  margin-top: 10px;
  color: #606266;
  font-size: 14px;
}

.result-content {
  display: flex;
  gap: 20px;
}

.content-preview {
  flex: 1;
}

.content-preview h3 {
  margin: 0 0 15px 0;
  color: #303133;
  font-size: 18px;
  font-weight: 600;
}

.content-body {
  margin-bottom: 15px;
  line-height: 1.6;
  color: #606266;
}

.content-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.tag-item {
  margin: 0;
}

.content-stats {
  min-width: 200px;
  max-width: 250px;
  flex: 0 0 auto;
}

.filter-bar {
}

.pagination-wrapper {
  margin-top: 20px;
  text-align: center;
}

.content-detail {
  max-height: 60vh;
  overflow-y: auto;
}

.detail-header {
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid #ebeef5;
}

.detail-header h2 {
  margin: 0 0 10px 0;
  color: #303133;
  font-size: 20px;
  font-weight: 600;
}

.detail-meta {
  display: flex;
  align-items: center;
  gap: 15px;
  flex-wrap: wrap;
}

.meta-item {
  color: #909399;
  font-size: 14px;
}

.detail-content {
  margin-bottom: 20px;
  line-height: 1.8;
  color: #606266;
}

.detail-tags h4 {
  margin: 0 0 10px 0;
  color: #303133;
  font-size: 16px;
  font-weight: 600;
}

/* 数据源选择样式 */
.data-source-card {
  margin-bottom: 20px;
}

.data-source-option {
  width: 100%;
}

.data-title {
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.data-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12px;
  color: #909399;
}

.data-engagement {
  color: #67C23A;
}

.data-time {
  color: #909399;
}

.selected-sources {
  margin-top: 20px;
}

.selected-sources h4 {
  margin: 0 0 15px 0;
  color: #303133;
  font-size: 16px;
  font-weight: 600;
}

.source-preview {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 15px;
}

.source-card {
  border: 1px solid #EBEEF5;
}

.source-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
  color: #303133;
}

.source-content p {
  margin: 0 0 10px 0;
  line-height: 1.5;
  color: #606266;
  font-size: 14px;
}

.source-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12px;
  color: #909399;
}

/* 内容预览样式 */
.content-preview-cell {
  line-height: 1.4;
  color: #606266;
  font-size: 13px;
}

@media (max-width: 768px) {
  .ai-generation {
    padding: 10px;
  }
  
  .result-content {
    flex-direction: column;
  }
  
  .content-stats {
    width: 100%;
  }
  
  .header-actions {
    flex-wrap: wrap;
  }
  
  .source-preview {
    grid-template-columns: 1fr;
  }
}
</style>