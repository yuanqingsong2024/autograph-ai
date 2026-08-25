<template>
  <el-card class="audit-mode-selector">
    <template #header>
      <div class="card-header">
        <span>审核模式</span>
        <el-tooltip content="AI 审核会检测内容风险和合规性">
          <el-icon><QuestionFilled /></el-icon>
        </el-tooltip>
      </div>
    </template>

    <div class="mode-content">
      <el-radio-group v-model="selectedMode" @change="handleChange" class="mode-group">
        <div
          v-for="mode in modes"
          :key="mode.value"
          class="mode-option"
          :class="{ selected: modelValue === mode.value }"
          @click="selectMode(mode.value)"
        >
          <div class="mode-header">
            <el-icon class="mode-icon" :style="{ color: mode.color }">
              <component :is="mode.icon" />
            </el-icon>
            <el-radio :value="mode.value" />
          </div>
          <div class="mode-info">
            <span class="mode-label">{{ mode.label }}</span>
            <span class="mode-desc">{{ mode.description }}</span>
          </div>
          <div class="mode-tags">
            <el-tag
              v-for="tag in mode.tags"
              :key="tag"
              size="small"
              :type="mode.value === modelValue ? 'primary' : 'info'"
            >
              {{ tag }}
            </el-tag>
          </div>
        </div>
      </el-radio-group>
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { Warning, InfoFilled, CircleCheck, QuestionFilled } from '@element-plus/icons-vue'

interface AuditMode {
  value: 'strict' | 'standard' | 'lenient'
  label: string
  description: string
  icon: any
  color: string
  tags: string[]
}

const props = defineProps<{
  modelValue: 'strict' | 'standard' | 'lenient'
}>()

const emit = defineEmits<{
  'update:modelValue': [value: 'strict' | 'standard' | 'lenient']
}>()

const selectedMode = ref(props.modelValue)

const modes: AuditMode[] = [
  {
    value: 'strict',
    label: '严格模式',
    description: '适合官方账号、企业品牌、高风险行业',
    icon: Warning,
    color: '#f56c6c',
    tags: ['AI痕迹', '敏感词', '品牌调性', '原创性']
  },
  {
    value: 'standard',
    label: '标准模式',
    description: '适合常规运营、中等风险场景',
    icon: InfoFilled,
    color: '#e6a23c',
    tags: ['AI痕迹', '敏感词']
  },
  {
    value: 'lenient',
    label: '宽松模式',
    description: '适合个人账号、测试阶段',
    icon: CircleCheck,
    color: '#67c23a',
    tags: ['高风险敏感词']
  }
]

watch(() => props.modelValue, (newVal) => {
  selectedMode.value = newVal
})

function selectMode(value: 'strict' | 'standard' | 'lenient') {
  selectedMode.value = value
  emit('update:modelValue', value)
}

function handleChange(value: 'strict' | 'standard' | 'lenient') {
  emit('update:modelValue', value)
}
</script>

<style scoped>
.audit-mode-selector {
  border-radius: 12px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}

.mode-content {
  padding: 4px 0;
}

.mode-group {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.mode-option {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 14px;
  background: var(--el-fill-color-light);
  border: 2px solid transparent;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.mode-option:hover {
  background: var(--el-fill-color);
}

.mode-option.selected {
  border-color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}

.mode-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.mode-icon {
  font-size: 20px;
}

.mode-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.mode-label {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.mode-desc {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.mode-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
</style>
