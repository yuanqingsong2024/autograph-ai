<template>
  <el-card class="platform-selector">
    <template #header>
      <div class="card-header">
        <span>发布平台</span>
        <el-tag size="small" type="info">
          已选 {{ modelValue.length }} 个平台
        </el-tag>
      </div>
    </template>

    <div class="platform-content">
      <el-checkbox-group v-model="selectedPlatforms" @change="handleChange">
        <div class="platform-grid">
          <el-checkbox
            v-for="platform in platforms"
            :key="platform.value"
            :value="platform.value"
            class="platform-checkbox"
          >
            <div class="platform-card" :class="{ selected: modelValue.includes(platform.value) }">
              <div class="platform-icon" :style="{ background: platform.color }">
                {{ platform.label.charAt(0) }}
              </div>
              <span class="platform-name">{{ platform.label }}</span>
              <el-tag v-if="platform.badge" size="small" :type="platform.badgeType">
                {{ platform.badge }}
              </el-tag>
            </div>
          </el-checkbox>
        </div>
      </el-checkbox-group>
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'

interface Platform {
  value: string
  label: string
  color: string
  badge?: string
  badgeType?: 'success' | 'warning' | 'danger' | 'info' | 'primary'
}

const props = defineProps<{
  modelValue: string[]
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string[]]
}>()

const selectedPlatforms = ref<string[]>([...props.modelValue])

const platforms: Platform[] = [
  { value: 'weibo', label: '微博', color: '#ff8200', badge: '热门', badgeType: 'danger' },
  { value: 'zhihu', label: '知乎', color: '#0084ff', badge: '推荐', badgeType: 'primary' },
  { value: 'xiaohongshu', label: '小红书', color: '#ff2442', badge: '年轻', badgeType: 'warning' },
  { value: 'douyin', label: '抖音', color: '#000000' },
  { value: 'wechat', label: '微信公众号', color: '#07c160' },
  { value: 'bilibili', label: 'B站', color: '#fb7299' },
  { value: 'toutiao', label: '头条', color: '#f85959' },
  { value: 'baidu', label: '百家号', color: '#2932e1' }
]

watch(() => props.modelValue, (newVal) => {
  selectedPlatforms.value = [...newVal]
})

function handleChange(value: string[]) {
  emit('update:modelValue', value)
}
</script>

<style scoped>
.platform-selector {
  border-radius: 12px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}

.platform-content {
  padding: 4px 0;
}

.platform-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.platform-checkbox {
  margin: 0;
}

.platform-checkbox :deep(.el-checkbox__input) {
  display: none;
}

.platform-checkbox :deep(.el-checkbox__label) {
  padding: 0;
  width: 100%;
}

.platform-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 16px 8px;
  background: var(--el-fill-color-light);
  border: 2px solid transparent;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.platform-card:hover {
  background: var(--el-fill-color);
}

.platform-card.selected {
  border-color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}

.platform-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  font-weight: 700;
  color: #fff;
}

.platform-name {
  font-size: 12px;
  font-weight: 500;
  color: var(--el-text-color-primary);
}

@media (max-width: 768px) {
  .platform-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
