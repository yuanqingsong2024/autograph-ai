<template>
  <div class="publishing-actions">
    <!-- 主要操作按钮 -->
    <div class="primary-actions">
      <el-button-group>
        <el-button 
          type="primary" 
          :loading="publishing"
          :disabled="!canPublish"
          @click="handlePublish"
          :icon="Promotion"
        >
          {{ publishButtonText }}
        </el-button>
        <el-dropdown 
          @command="handleDropdownCommand"
          :disabled="publishing"
        >
          <el-button type="primary" :icon="ArrowDown" />
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="publish-now">立即发布</el-dropdown-item>
              <el-dropdown-item command="schedule">定时发布</el-dropdown-item>
              <el-dropdown-item command="draft">保存草稿</el-dropdown-item>
              <el-dropdown-item command="preview" divided>预览</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </el-button-group>
      
      <el-button 
        :loading="saving"
        @click="handleSaveDraft"
        :icon="DocumentAdd"
      >
        保存草稿
      </el-button>
      
      <el-button 
        @click="handlePreview"
        :icon="View"
      >
        预览
      </el-button>
    </div>

    <!-- 次要操作按钮 -->
    <div class="secondary-actions">
      <el-button 
        size="small" 
        @click="handleReset"
        :icon="RefreshLeft"
        :disabled="publishing || saving"
      >
        重置
      </el-button>
      
      <el-button 
        size="small" 
        @click="handleImport"
        :icon="Upload"
      >
        导入
      </el-button>
      
      <el-button 
        size="small" 
        @click="handleExport"
        :icon="Download"
      >
        导出
      </el-button>
    </div>

    <!-- 发布状态指示器 -->
    <div class="status-indicator" v-if="showStatus">
      <div class="status-item" :class="statusClass">
        <el-icon class="status-icon">
          <Loading v-if="publishing" />
          <CircleCheck v-else-if="publishStatus === 'success'" />
          <CircleClose v-else-if="publishStatus === 'error'" />
          <Clock v-else-if="publishStatus === 'scheduled'" />
          <Edit v-else />
        </el-icon>
        <span class="status-text">{{ statusText }}</span>
      </div>
    </div>

    <!-- 定时发布对话框 -->
    <el-dialog 
      v-model="showScheduleDialog" 
      title="定时发布"
      width="500px"
    >
      <el-form :model="scheduleForm" label-width="80px">
        <el-form-item label="发布时间">
          <el-date-picker
            v-model="scheduleForm.publishTime"
            type="datetime"
            placeholder="选择发布时间"
            :disabled-date="disabledDate"
            :disabled-hours="disabledHours"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="重复发布">
          <el-switch v-model="scheduleForm.repeat" />
        </el-form-item>
        <el-form-item label="重复频率" v-if="scheduleForm.repeat">
          <el-select v-model="scheduleForm.frequency" placeholder="选择频率">
            <el-option label="每天" value="daily" />
            <el-option label="每周" value="weekly" />
            <el-option label="每月" value="monthly" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showScheduleDialog = false">取消</el-button>
        <el-button type="primary" @click="confirmSchedule">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Promotion,
  ArrowDown,
  DocumentAdd,
  View,
  RefreshLeft,
  Upload,
  Download,
  Loading,
  CircleCheck,
  CircleClose,
  Clock,
  Edit
} from '@element-plus/icons-vue'

const props = defineProps({
  // 是否可以发布
  canPublish: {
    type: Boolean,
    default: false
  },
  // 发布状态
  publishStatus: {
    type: String,
    default: 'idle', // idle, publishing, success, error, scheduled
    validator: (value) => ['idle', 'publishing', 'success', 'error', 'scheduled'].includes(value)
  },
  // 是否显示状态
  showStatus: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits([
  'publish',
  'save-draft',
  'preview',
  'reset',
  'import',
  'export',
  'schedule'
])

const publishing = ref(false)
const saving = ref(false)
const showScheduleDialog = ref(false)

const scheduleForm = ref({
  publishTime: null,
  repeat: false,
  frequency: 'daily'
})

// 计算属性
const publishButtonText = computed(() => {
  if (publishing.value) return '发布中...'
  if (props.publishStatus === 'scheduled') return '已定时'
  return '发布'
})

const statusClass = computed(() => {
  return {
    'status-publishing': props.publishStatus === 'publishing',
    'status-success': props.publishStatus === 'success',
    'status-error': props.publishStatus === 'error',
    'status-scheduled': props.publishStatus === 'scheduled'
  }
})

const statusText = computed(() => {
  const statusMap = {
    idle: '准备就绪',
    publishing: '发布中...',
    success: '发布成功',
    error: '发布失败',
    scheduled: '已定时发布'
  }
  return statusMap[props.publishStatus] || '未知状态'
})

// 方法
const handlePublish = async () => {
  if (!props.canPublish) {
    ElMessage.warning('请完善发布内容')
    return
  }
  
  try {
    publishing.value = true
    emit('publish')
  } catch (error) {
    ElMessage.error('发布失败：' + error.message)
  } finally {
    publishing.value = false
  }
}

const handleDropdownCommand = (command) => {
  switch (command) {
    case 'publish-now':
      handlePublish()
      break
    case 'schedule':
      showScheduleDialog.value = true
      break
    case 'draft':
      handleSaveDraft()
      break
    case 'preview':
      handlePreview()
      break
  }
}

const handleSaveDraft = async () => {
  try {
    saving.value = true
    emit('save-draft')
    ElMessage.success('草稿保存成功')
  } catch (error) {
    ElMessage.error('保存失败：' + error.message)
  } finally {
    saving.value = false
  }
}

const handlePreview = () => {
  emit('preview')
}

const handleReset = async () => {
  try {
    await ElMessageBox.confirm(
      '确定要重置所有内容吗？此操作不可恢复。',
      '确认重置',
      {
        type: 'warning',
        confirmButtonText: '确定',
        cancelButtonText: '取消'
      }
    )
    emit('reset')
    ElMessage.success('已重置')
  } catch (error) {
    // 用户取消
  }
}

const handleImport = () => {
  emit('import')
}

const handleExport = () => {
  emit('export')
}

const confirmSchedule = () => {
  if (!scheduleForm.value.publishTime) {
    ElMessage.warning('请选择发布时间')
    return
  }
  
  emit('schedule', scheduleForm.value)
  showScheduleDialog.value = false
  ElMessage.success('定时发布设置成功')
}

// 日期选择器限制
const disabledDate = (time) => {
  // 不能选择过去的日期
  return time.getTime() < Date.now() - 8.64e7
}

const disabledHours = () => {
  const hours = []
  const now = new Date()
  const selectedDate = scheduleForm.value.publishTime
  
  if (selectedDate && selectedDate.toDateString() === now.toDateString()) {
    // 如果是今天，禁用已过去的小时
    for (let i = 0; i < now.getHours(); i++) {
      hours.push(i)
    }
  }
  
  return hours
}
</script>

<style scoped>
.publishing-actions {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.primary-actions {
  display: flex;
  gap: 12px;
  align-items: center;
}

.secondary-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.status-indicator {
  padding: 12px 16px;
  border-radius: 6px;
  background: var(--el-bg-color-page);
  border: 1px solid var(--el-border-color);
}

.status-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.status-icon {
  font-size: 18px;
}

.status-text {
  font-size: 14px;
  font-weight: 500;
}

/* 状态颜色 */
.status-publishing {
  color: var(--el-color-warning);
  background: var(--el-color-warning-light-9);
  border-color: var(--el-color-warning-light-5);
}

.status-success {
  color: var(--el-color-success);
  background: var(--el-color-success-light-9);
  border-color: var(--el-color-success-light-5);
}

.status-error {
  color: var(--el-color-error);
  background: var(--el-color-error-light-9);
  border-color: var(--el-color-error-light-5);
}

.status-scheduled {
  color: var(--el-color-info);
  background: var(--el-color-info-light-9);
  border-color: var(--el-color-info-light-5);
}

/* 响应式 */
@media (max-width: 768px) {
  .primary-actions {
    flex-wrap: wrap;
  }
  
  .secondary-actions {
    flex-wrap: wrap;
  }
}
</style>
