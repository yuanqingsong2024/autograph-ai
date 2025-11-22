<template>
  <div class="publishing-container">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-content">
        <h1>
          <el-icon><Upload /></el-icon>
          内容发布
        </h1>
        <p>将生成的内容发布到各大平台，扩大内容影响力</p>
      </div>
      
      <!-- 统计卡片 -->
      <div class="header-stats">
        <div class="stat-card">
          <el-icon class="stat-icon success"><SuccessFilled /></el-icon>
          <div class="stat-content">
            <div class="stat-value">{{ publishStats.total }}</div>
            <div class="stat-label">已发布</div>
          </div>
        </div>
        <div class="stat-card">
          <el-icon class="stat-icon warning"><Clock /></el-icon>
          <div class="stat-content">
            <div class="stat-value">{{ publishStats.pending }}</div>
            <div class="stat-label">待发布</div>
          </div>
        </div>
        <div class="stat-card">
          <el-icon class="stat-icon primary"><Platform /></el-icon>
          <div class="stat-content">
            <div class="stat-value">{{ selectedPlatforms.length }}</div>
            <div class="stat-label">选中平台</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 主要内容区域 -->
    <el-row :gutter="20">
      <!-- 左侧：内容编辑区 -->
      <el-col :span="16">
        <!-- 内容元数据 -->
        <el-card class="section-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><Edit /></el-icon>
              <span>内容信息</span>
            </div>
          </template>
          <ContentMetadata 
            v-model="metadata" 
            @change="handleMetadataChange"
          />
        </el-card>

        <!-- 内容编辑器 -->
        <el-card class="section-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><Document /></el-icon>
              <span>内容编辑</span>
            </div>
          </template>
          <ContentEditor 
            v-model="content" 
            @change="handleContentChange"
          />
        </el-card>

        <!-- 文件上传 -->
        <el-card class="section-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><FolderOpened /></el-icon>
              <span>附件上传</span>
            </div>
          </template>
          <FileUploader 
            v-model="files"
            :max-files="10"
            :max-size="50"
            @upload-success="handleUploadSuccess"
          />
        </el-card>
      </el-col>

      <!-- 右侧：配置和状态区 -->
      <el-col :span="8">
        <!-- 平台选择 -->
        <el-card class="section-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><Platform /></el-icon>
              <span>发布平台</span>
            </div>
          </template>
          <PlatformSelector 
            v-model="selectedPlatforms"
            @change="handlePlatformChange"
          />
        </el-card>

        <!-- 模板管理 -->
        <el-card class="section-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><Files /></el-icon>
              <span>内容模板</span>
            </div>
          </template>
          <TemplateManager 
            @template-applied="handleTemplateApplied"
          />
        </el-card>

        <!-- 发布操作 -->
        <el-card class="section-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><Promotion /></el-icon>
              <span>发布操作</span>
            </div>
          </template>
          <PublishingActions
            :can-publish="canPublish"
            :publish-status="currentStatus"
            :show-status="true"
            @publish="handlePublish"
            @save-draft="handleSaveDraft"
            @preview="handlePreview"
            @reset="handleReset"
            @import="handleImport"
            @export="handleExport"
            @schedule="handleSchedule"
          />
        </el-card>

        <!-- 发布状态 -->
        <PublishingStatus
          :current-status="currentStatus"
          :progress="progress"
          :progress-text="progressText"
          :last-publish-time="lastPublishTime"
          :platforms="platformStatus"
          :error-message="errorMessage"
          :history="publishHistory"
        />
      </el-col>
    </el-row>

    <!-- 发布历史（可选展开） -->
    <el-card v-if="showHistory" class="section-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <el-icon><Clock /></el-icon>
          <span>发布历史</span>
          <el-button 
            size="small" 
            text 
            @click="showHistory = false"
          >
            收起
          </el-button>
        </div>
      </template>
      <PublishHistory />
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Upload,
  SuccessFilled,
  Clock,
  Platform,
  Edit,
  Document,
  FolderOpened,
  Files,
  Promotion
} from '@element-plus/icons-vue'

// 导入组件
import ContentMetadata from './components/ContentMetadata.vue'
import ContentEditor from './components/ContentEditor.vue'
import FileUploader from './components/FileUploader.vue'
import PlatformSelector from './components/PlatformSelector.vue'
import TemplateManager from './components/TemplateManager.vue'
import PublishingActions from './components/PublishingActions.vue'
import PublishingStatus from './components/PublishingStatus.vue'
import PublishHistory from './components/PublishHistory.vue'

// 导入 composables
import { usePublishingStatus } from './composables/usePublishingStatus'
import { useContentValidation } from './composables/useContentValidation'

// 使用 composables
const {
  currentStatus,
  progress,
  progressText,
  lastPublishTime,
  errorMessage,
  platforms: platformStatus,
  history: publishHistory,
  startPublishing,
  publishSuccess,
  publishFailed,
  schedulePublish,
  simulatePublish
} = usePublishingStatus()

const {
  validateAll,
  isValid,
  validationErrors
} = useContentValidation()

// 响应式数据
const metadata = ref({
  title: '',
  summary: '',
  tags: [],
  category: '',
  coverImage: '',
  publishTime: null,
  visibility: 'public',
  allowComments: true,
  isOriginal: true,
  sourceUrl: ''
})

const content = ref('')
const files = ref([])
const selectedPlatforms = ref([])
const showHistory = ref(false)

// 计算属性
const publishStats = computed(() => ({
  total: publishHistory.value.filter(h => h.status === 'success').length,
  pending: 0,
  failed: publishHistory.value.filter(h => h.status === 'failed').length
}))

const canPublish = computed(() => {
  return (
    metadata.value.title &&
    content.value &&
    selectedPlatforms.value.length > 0 &&
    currentStatus.value !== 'publishing'
  )
})

// 方法
const handleMetadataChange = (newMetadata) => {
  // 元数据变化处理
}

const handleContentChange = (newContent) => {
  // 内容变化处理
}

const handlePlatformChange = (platforms) => {
  // 平台选择变化处理
}

const handleUploadSuccess = (data) => {
  ElMessage.success('文件上传成功')
}

const handleTemplateApplied = (template) => {
  // 应用模板
  if (template.fields) {
    template.fields.forEach(field => {
      if (field.key in metadata.value) {
        metadata.value[field.key] = field.defaultValue
      }
    })
  }
  ElMessage.success('模板应用成功')
}

const handlePublish = async () => {
  // 验证内容
  const isValidContent = validateAll({
    ...metadata.value,
    content: content.value,
    platforms: selectedPlatforms.value
  })

  if (!isValidContent) {
    ElMessage.error('请完善发布内容')
    return
  }

  // 开始发布
  try {
    await simulatePublish(selectedPlatforms.value)
  } catch (error) {
    ElMessage.error('发布失败：' + error.message)
  }
}

const handleSaveDraft = () => {
  // 保存草稿逻辑
  ElMessage.success('草稿已保存')
}

const handlePreview = () => {
  // 预览逻辑
  ElMessage.info('预览功能开发中')
}

const handleReset = () => {
  // 重置表单
  metadata.value = {
    title: '',
    summary: '',
    tags: [],
    category: '',
    coverImage: '',
    publishTime: null,
    visibility: 'public',
    allowComments: true,
    isOriginal: true,
    sourceUrl: ''
  }
  content.value = ''
  files.value = []
  selectedPlatforms.value = []
  ElMessage.success('已重置')
}

const handleImport = () => {
  // 导入逻辑
  ElMessage.info('导入功能开发中')
}

const handleExport = () => {
  // 导出逻辑
  ElMessage.info('导出功能开发中')
}

const handleSchedule = (scheduleData) => {
  // 定时发布
  schedulePublish(scheduleData.publishTime)
}

// 生命周期
onMounted(() => {
  // 初始化逻辑
})
</script>

<style scoped>
.publishing-container {
  padding: 20px;
  max-width: 1600px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 24px;
  padding: 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  color: white;
}

.header-content h1 {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 0 0 8px 0;
  font-size: 28px;
  font-weight: 600;
}

.header-content p {
  margin: 0;
  opacity: 0.9;
  font-size: 14px;
}

.header-stats {
  display: flex;
  gap: 16px;
  margin-top: 20px;
}

.stat-card {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: rgba(255, 255, 255, 0.15);
  backdrop-filter: blur(10px);
  border-radius: 8px;
  transition: all 0.3s;
}

.stat-card:hover {
  background: rgba(255, 255, 255, 0.25);
  transform: translateY(-2px);
}

.stat-icon {
  font-size: 32px;
}

.stat-icon.success {
  color: #67c23a;
}

.stat-icon.warning {
  color: #e6a23c;
}

.stat-icon.primary {
  color: #409eff;
}

.stat-content {
  flex: 1;
}

.stat-value {
  font-size: 24px;
  font-weight: 600;
  line-height: 1;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 12px;
  opacity: 0.8;
}

.section-card {
  margin-bottom: 20px;
  border-radius: 8px;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 500;
}

/* 响应式 */
@media (max-width: 1200px) {
  .publishing-container {
    padding: 16px;
  }
}

@media (max-width: 768px) {
  .header-stats {
    flex-direction: column;
  }
  
  .stat-card {
    width: 100%;
  }
}
</style>
