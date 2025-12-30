<template>
  <div>
    <div 
      class="avatar-upload"
      @click="triggerFileInput"
      @dragover.prevent="handleDragOver"
      @dragleave.prevent="handleDragLeave"
      @drop.prevent="handleDrop"
      :class="{ 'dragging': isDragging }"
      role="button"
      tabindex="0"
      :aria-label="`上传头像，当前头像: ${props.username || '未设置'}`"
      @keydown.enter="triggerFileInput"
      @keydown.space.prevent="triggerFileInput"
    >
      <!-- Current Avatar Display -->
      <div class="avatar-display">
        <el-avatar 
          :size="size" 
          :src="avatarUrl" 
          :alt="`${props.username}的头像`"
          class="enhanced-avatar"
        >
          <span class="avatar-fallback">{{ fallbackText }}</span>
        </el-avatar>
        
        <!-- Upload Overlay -->
        <div class="upload-overlay" aria-hidden="true">
          <el-icon :size="32" class="upload-icon">
            <Upload />
          </el-icon>
          <span class="upload-text">上传头像</span>
        </div>
      </div>

      <!-- Hidden File Input -->
      <input
        ref="fileInputRef"
        type="file"
        accept="image/jpeg,image/png,image/gif"
        @change="handleFileSelect"
        style="display: none"
        aria-label="选择头像文件"
        aria-describedby="avatar-upload-hint"
      />
    </div>
    
    <!-- Screen reader hint -->
    <div id="avatar-upload-hint" class="sr-only">
      点击或按回车键上传新头像。支持 JPG、PNG、GIF 格式，最大 5MB。
    </div>

    <!-- Validation Error Display -->
    <div v-if="validationError" class="validation-error" role="alert" aria-live="assertive">
      <el-alert
        :title="validationError"
        type="error"
        :closable="true"
        @close="validationError = ''"
        aria-describedby="validation-error-message"
      />
      <span id="validation-error-message" class="sr-only">{{ validationError }}</span>
    </div>

    <!-- Preview Dialog -->
    <el-dialog
      v-model="previewDialogVisible"
      title="预览头像"
      width="400px"
      :close-on-click-modal="false"
      :close-on-press-escape="!uploading"
      :append-to-body="true"
      :modal-append-to-body="true"
      role="dialog"
      aria-labelledby="avatar-preview-title"
      aria-modal="true"
    >
      <h2 id="avatar-preview-title" class="sr-only">预览头像</h2>
      <div class="preview-container">
        <!-- 圆形头像预览 -->
        <div class="avatar-preview-wrapper">
          <el-avatar 
            v-if="previewUrl" 
            :src="previewUrl" 
            :size="200"
            alt="头像预览"
            class="preview-avatar"
          />
        </div>

        <!-- Upload Progress -->
        <div v-if="uploading" class="upload-progress" role="status" aria-live="polite" :aria-label="`上传进度 ${uploadProgress}%`">
          <el-progress 
            :percentage="uploadProgress" 
            :status="uploadProgress === 100 ? 'success' : undefined"
            class="progress-bar-animate"
            :aria-label="`上传进度 ${uploadProgress}%`"
          />
          <p class="progress-text pulse-animation" aria-live="polite">上传中... {{ uploadProgress }}%</p>
        </div>

        <!-- Upload Error -->
        <div v-if="uploadError" class="upload-error" role="alert" aria-live="assertive">
          <el-alert
            :title="uploadError"
            type="error"
            :closable="false"
            :aria-label="`错误: ${uploadError}`"
          />
          <div v-if="retryCount < maxRetries" class="retry-section">
            <el-button 
              type="warning" 
              size="small"
              @click="retryUpload"
              :disabled="uploading"
              class="retry-button"
            >
              <el-icon class="retry-icon"><RefreshRight /></el-icon>
              重试上传 ({{ retryCount }}/{{ maxRetries }})
            </el-button>
          </div>
        </div>
      </div>

      <template #footer>
        <el-button @click="cancelPreview" :disabled="uploading">取消</el-button>
        <el-button 
          type="primary" 
          @click="confirmUpload"
          :loading="uploading"
          :disabled="uploading"
        >
          {{ uploading ? '上传中...' : '确认上传' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { Upload, RefreshRight, Check } from '@element-plus/icons-vue'

const props = defineProps({
  currentAvatar: {
    type: String,
    default: ''
  },
  username: {
    type: String,
    default: ''
  },
  size: {
    type: Number,
    default: 120
  },
  maxSize: {
    type: Number,
    default: 5 * 1024 * 1024 // 5MB
  },
  acceptedFormats: {
    type: Array,
    default: () => ['image/jpeg', 'image/png', 'image/gif']
  }
})

const emit = defineEmits(['upload', 'upload-success', 'upload-error', 'validation-error'])

// 监听 currentAvatar prop 变化 - 使用 immediate 选项确保初始加载时也触发
watch(() => props.currentAvatar, (newAvatar, oldAvatar) => {
  console.log('🖼️ [AvatarUpload] currentAvatar props 变化:', {
    old: oldAvatar,
    new: newAvatar,
    timestamp: Date.now(),
    hasTimestamp: newAvatar ? newAvatar.includes('t=') : false
  })
  
  // 如果是新上传的头像（包含时间戳），记录更详细信息
  if (newAvatar && newAvatar.includes('t=')) {
    const timestampMatch = newAvatar.match(/[?&]t=(\d+)/)
    const timestamp = timestampMatch ? timestampMatch[1] : 'unknown'
    console.log('📸 [AvatarUpload] 检测到新上传的头像:', {
      url: newAvatar,
      timestamp: timestamp,
      timestampDate: timestamp !== 'unknown' ? new Date(parseInt(timestamp)).toISOString() : 'invalid'
    })
  }
}, { immediate: true })

// Refs
const fileInputRef = ref(null)
const isDragging = ref(false)
const validationError = ref('')
const previewDialogVisible = ref(false)
const previewUrl = ref('')
const selectedFile = ref(null)
const uploading = ref(false)
const uploadProgress = ref(0)
const uploadError = ref('')

// Computed
const fallbackText = computed(() => {
  return props.username ? props.username.charAt(0).toUpperCase() : 'U'
})

// 计算完整的头像 URL - 处理所有 URL 格式并保留缓存破坏时间戳
const avatarUrl = computed(() => {
  if (!props.currentAvatar) {
    console.log('🖼️ [AvatarUpload] avatarUrl 计算: 空头像')
    return ''
  }
  
  let finalUrl = ''
  
  // 如果已经是完整 URL（包含协议），直接返回并保留所有查询参数
  if (props.currentAvatar.startsWith('http://') || props.currentAvatar.startsWith('https://')) {
    finalUrl = props.currentAvatar
    console.log('🖼️ [AvatarUpload] avatarUrl 计算: 完整 URL', {
      input: props.currentAvatar,
      output: finalUrl,
      hasTimestamp: finalUrl.includes('t=')
    })
    return finalUrl
  }
  
  // 处理相对路径 - 构建完整 URL 并保留查询参数
  const path = props.currentAvatar.startsWith('/') ? props.currentAvatar : `/${props.currentAvatar}`
  
  // 检查是否已经包含查询参数（包括时间戳）
  const hasQueryParams = path.includes('?')
  
  // 直接使用后端 URL (临时方案,直到 Vite 代理配置生效)
  finalUrl = `http://localhost:8888${path}`
  
  console.log('🖼️ [AvatarUpload] avatarUrl 计算: 相对路径转换', {
    input: props.currentAvatar,
    path: path,
    output: finalUrl,
    hasQueryParams: hasQueryParams,
    hasTimestamp: finalUrl.includes('t=')
  })
  
  return finalUrl
})

// Methods
const triggerFileInput = () => {
  fileInputRef.value?.click()
}

const handleFileSelect = (event) => {
  const file = event.target.files?.[0]
  if (file) {
    processFile(file)
  }
  // Reset input to allow selecting the same file again
  event.target.value = ''
}

const handleDragOver = (event) => {
  isDragging.value = true
}

const handleDragLeave = (event) => {
  isDragging.value = false
}

const handleDrop = (event) => {
  isDragging.value = false
  const file = event.dataTransfer?.files?.[0]
  if (file) {
    processFile(file)
  }
}

const processFile = async (file) => {
  // Clear previous error
  validationError.value = ''
  
  // Validate file
  const validation = validateFile(file)
  if (!validation.valid) {
    validationError.value = validation.error
    emit('validation-error', validation.error)
    return
  }
  
  try {
    // Import compressImage directly to avoid WebP conversion
    const { compressImage, blobToFile } = await import('@/utils/imageOptimizer')
    
    // Determine output format based on original file type
    // Keep original format if it's supported, otherwise convert to JPEG
    let outputFormat = file.type
    if (!props.acceptedFormats.includes(file.type)) {
      outputFormat = 'image/jpeg'
    }
    
    // Compress image while keeping supported format
    const optimized = await compressImage(file, {
      maxWidth: 800,
      maxHeight: 800,
      quality: 0.85,
      maxSizeKB: 500,
      outputFormat: outputFormat
    })
    
    // Determine file extension
    const extensionMap = {
      'image/jpeg': '.jpg',
      'image/jpg': '.jpg',
      'image/png': '.png',
      'image/gif': '.gif'
    }
    const extension = extensionMap[outputFormat] || '.jpg'
    
    // Convert optimized blob to file
    const optimizedFile = blobToFile(
      optimized,
      file.name.replace(/\.[^/.]+$/, '') + extension
    )
    
    // Store optimization info
    optimizedFile.optimizationInfo = {
      originalSize: file.size,
      optimizedSize: optimized.size,
      compressionRatio: ((1 - optimized.size / file.size) * 100).toFixed(1),
      format: outputFormat
    }
    
    // Store optimized file
    selectedFile.value = optimizedFile
    
    // Show preview with optimized image
    showPreview(optimizedFile)
    
    // Log optimization results
    console.log('Image optimization:', {
      original: `${(file.size / 1024).toFixed(1)}KB`,
      optimized: `${(optimized.size / 1024).toFixed(1)}KB`,
      saved: `${optimizedFile.optimizationInfo.compressionRatio}%`,
      format: outputFormat
    })
  } catch (error) {
    console.error('Image optimization failed:', error)
    // Fall back to original file if optimization fails
    selectedFile.value = file
    showPreview(file)
  }
}

const validateFile = (file) => {
  // Check file type
  if (!props.acceptedFormats.includes(file.type)) {
    return {
      valid: false,
      error: `不支持的文件格式。请上传 JPG、PNG 或 GIF 格式的图片。`
    }
  }
  
  // Check file size
  if (file.size > props.maxSize) {
    const maxSizeMB = (props.maxSize / (1024 * 1024)).toFixed(1)
    return {
      valid: false,
      error: `文件大小超过限制。最大允许 ${maxSizeMB}MB。`
    }
  }
  
  return { valid: true }
}

const showPreview = (file) => {
  // Create preview URL
  const reader = new FileReader()
  reader.onload = (e) => {
    previewUrl.value = e.target.result
    previewDialogVisible.value = true
  }
  reader.readAsDataURL(file)
}

const cancelPreview = () => {
  if (!uploading.value) {
    previewDialogVisible.value = false
    previewUrl.value = ''
    selectedFile.value = null
    uploadError.value = ''
    uploadProgress.value = 0
  }
}

const retryCount = ref(0)
const maxRetries = ref(3)

const confirmUpload = async () => {
  if (!selectedFile.value || uploading.value) return

  // Reset upload state
  uploadError.value = ''
  uploadProgress.value = 0
  uploading.value = true

  try {
    // Emit upload event with file and progress callback
    const result = await new Promise((resolve, reject) => {
      emit('upload', selectedFile.value, (progress) => {
        uploadProgress.value = progress
      }, resolve, reject)
    })

    // Upload successful
    emit('upload-success', result)
    retryCount.value = 0 // Reset retry count on success
    
    // Close dialog after a short delay to show 100% progress
    setTimeout(() => {
      previewDialogVisible.value = false
      previewUrl.value = ''
      selectedFile.value = null
      uploading.value = false
      uploadProgress.value = 0
    }, 500)
  } catch (error) {
    // Upload failed
    uploading.value = false
    
    // Determine error type and message
    let errorMessage = '上传失败，请重试'
    let isNetworkError = false
    
    if (error.message) {
      if (error.message.includes('网络') || error.message.includes('Network') || 
          error.message.includes('timeout') || error.message.includes('连接')) {
        errorMessage = '网络连接失败，请检查网络后重试'
        isNetworkError = true
      } else if (error.message.includes('大小') || error.message.includes('size')) {
        errorMessage = '文件大小超过限制'
      } else if (error.message.includes('格式') || error.message.includes('format') || error.message.includes('type')) {
        errorMessage = '文件格式不支持'
      } else {
        errorMessage = error.message
      }
    }
    
    uploadError.value = errorMessage
    emit('upload-error', { ...error, isNetworkError })
  }
}

const retryUpload = () => {
  if (retryCount.value < maxRetries.value) {
    retryCount.value++
    uploadError.value = ''
    confirmUpload()
  } else {
    uploadError.value = '已达到最大重试次数，请稍后再试'
  }
}

const formatFileSize = (bytes) => {
  if (!bytes) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
}

// Export validation function and retry for testing
defineExpose({
  validateFile,
  retryUpload,
  retryCount
})
</script>

<style scoped>
/* 样式已迁移到 @/styles/pages/profile.css，通过主入口自动加载 */

.avatar-upload {
  position: relative;
  display: inline-block;
  cursor: pointer;
  transition: transform var(--duration-fast, 150ms) var(--easing-ease-out, ease-out);
}

.avatar-upload:hover {
  transform: scale(1.02);
}

.avatar-upload.dragging {
  transform: scale(1.05);
}

.avatar-display {
  position: relative;
  border-radius: 50%;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
  overflow: hidden;
  line-height: 0;
}

/* 确保 el-avatar 组件没有额外空隙 */
.avatar-display :deep(.el-avatar) {
  display: block;
  line-height: 0;
}

/* Enhanced Default Avatar Styling */
.avatar-display :deep(.el-avatar.enhanced-avatar) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
  font-weight: 700 !important;
  color: white !important;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
  transition: all var(--duration-normal, 300ms) var(--easing-ease-out, ease-out);
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
}

.avatar-upload:hover .avatar-display :deep(.el-avatar.enhanced-avatar) {
  box-shadow: 0 6px 16px rgba(102, 126, 234, 0.4);
  transform: scale(1.02);
}

/* Avatar Fallback Text Styling - 更大更明显 */
.avatar-fallback {
  display: inline-block;
  font-size: 48px !important;
  font-weight: 700 !important;
  text-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
  letter-spacing: 0.05em;
  line-height: 1 !important;
  color: white !important;
}

/* Dark theme support for enhanced avatar */
[data-theme="dark"] .avatar-display :deep(.el-avatar.enhanced-avatar) {
  background: linear-gradient(135deg, #7c3aed 0%, #a855f7 100%);
  box-shadow: 0 4px 12px rgba(124, 58, 237, 0.4);
}

[data-theme="dark"] .avatar-upload:hover .avatar-display :deep(.el-avatar.enhanced-avatar) {
  box-shadow: 0 6px 16px rgba(124, 58, 237, 0.5);
}

.avatar-upload.dragging .avatar-display {
  box-shadow: 0 8px 24px rgba(102, 126, 234, 0.4), 0 0 0 4px rgba(102, 126, 234, 0.3);
}

/* Upload Overlay */
.upload-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.6);
  backdrop-filter: blur(4px);
  -webkit-backdrop-filter: blur(4px);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: opacity var(--duration-normal, 300ms) var(--easing-ease-out, ease-out);
  border-radius: 50%;
}

.avatar-upload:hover .upload-overlay,
.avatar-upload.dragging .upload-overlay {
  opacity: 1;
}

.upload-icon {
  color: white;
  margin-bottom: var(--spacing-2, 8px);
}

.upload-text {
  color: white;
  font-size: var(--font-size-sm, 14px);
  font-weight: var(--font-weight-medium, 500);
}

/* Dark theme support */
[data-theme="dark"] .avatar-display {
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5);
}

[data-theme="dark"] .avatar-upload.dragging .avatar-display {
  box-shadow: 0 8px 24px rgba(124, 58, 237, 0.4), 0 0 0 4px rgba(124, 58, 237, 0.3);
}

/* Validation Error */
.validation-error {
  margin-top: var(--spacing-3, 12px);
  max-width: 400px;
}

/* Preview Dialog */
.preview-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--spacing-6, 24px);
  padding: var(--spacing-4, 16px) 0;
}

.avatar-preview-wrapper {
  display: flex;
  justify-content: center;
  align-items: center;
  padding: var(--spacing-4, 16px);
}

.preview-avatar {
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
  transition: transform var(--duration-normal, 300ms) var(--easing-ease-out, ease-out);
}

.preview-avatar:hover {
  transform: scale(1.05);
}

[data-theme="dark"] .preview-avatar {
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.3);
}

/* Upload Progress */
.upload-progress {
  width: 100%;
  margin-top: var(--spacing-4, 16px);
  padding: var(--spacing-4, 16px);
  background: var(--color-blue-50, #eff6ff);
  border-radius: var(--border-radius-md, 6px);
}

.progress-text {
  margin-top: var(--spacing-2, 8px);
  text-align: center;
  font-size: var(--font-size-sm, 14px);
  color: var(--color-blue-600, #2563eb);
  font-weight: var(--font-weight-medium, 500);
}

[data-theme="dark"] .upload-progress {
  background: var(--color-blue-900, #1e3a8a);
}

[data-theme="dark"] .progress-text {
  color: var(--color-blue-300, #93c5fd);
}

/* Upload Error */
.upload-error {
  width: 100%;
  margin-top: var(--spacing-4, 16px);
}

.retry-section {
  margin-top: var(--spacing-3, 12px);
  display: flex;
  justify-content: center;
}

.retry-button {
  display: flex;
  align-items: center;
  gap: var(--spacing-2, 8px);
}

.retry-icon {
  animation: rotate 1s linear infinite;
}

@keyframes rotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

.retry-button:not(:hover) .retry-icon {
  animation: none;
}

/* Screen reader only content */
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border-width: 0;
}

/* Reduced motion support */
@media (prefers-reduced-motion: reduce) {
  .avatar-upload,
  .upload-overlay {
    transition: none;
  }
}
</style>
