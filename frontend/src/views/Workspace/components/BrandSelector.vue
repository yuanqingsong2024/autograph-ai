<template>
  <el-card class="brand-selector">
    <template #header>
      <div class="card-header">
        <span>品牌配置</span>
        <el-button text size="small" @click="showAddDialog = true">
          <el-icon><Plus /></el-icon>
          新建品牌
        </el-button>
      </div>
    </template>

    <div class="brand-content">
      <!-- 品牌下拉选择 -->
      <el-select
        v-model="localValue"
        placeholder="选择品牌"
        clearable
        filterable
        class="brand-select"
        @change="handleChange"
      >
        <el-option
          v-for="brand in brands"
          :key="brand.id"
          :label="brand.name"
          :value="brand.id"
        >
          <div class="brand-option">
            <div class="brand-info">
              <span class="brand-name">{{ brand.name }}</span>
              <span class="brand-tone">{{ getToneLabel(brand.tone) }}</span>
            </div>
            <el-tag size="small" :type="brand.enabled ? 'success' : 'info'">
              {{ brand.enabled ? '已启用' : '已禁用' }}
            </el-tag>
          </div>
        </el-option>
      </el-select>

      <!-- 品牌详情预览 -->
      <div v-if="selectedBrand" class="brand-preview">
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="品牌名称">
            {{ selectedBrand.name }}
          </el-descriptions-item>
          <el-descriptions-item label="品牌调性">
            <el-tag size="small">{{ getToneLabel(selectedBrand.tone) }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="目标受众" :span="2">
            {{ selectedBrand.target_audience || '未设置' }}
          </el-descriptions-item>
        </el-descriptions>
      </div>

      <!-- 提示词预览 -->
      <div v-if="selectedBrand" class="prompt-preview">
        <div class="preview-header">
          <span class="preview-title">平台提示词</span>
          <el-tag size="small" type="info">{{ platformPrompts.length }} 个平台</el-tag>
        </div>
        <div class="prompt-list">
          <div v-for="prompt in platformPrompts.slice(0, 3)" :key="prompt.platform" class="prompt-item">
            <span class="prompt-platform">{{ getPlatformLabel(prompt.platform) }}</span>
            <el-tag size="small" type="success">已配置</el-tag>
          </div>
          <el-button v-if="platformPrompts.length > 3" text size="small">
            查看全部 {{ platformPrompts.length }} 个平台...
          </el-button>
        </div>
      </div>
    </div>

    <!-- 新建品牌弹窗 -->
    <el-dialog v-model="showAddDialog" title="新建品牌" width="500px" destroy-on-close>
      <el-form :model="newBrandForm" label-position="top">
        <el-form-item label="品牌名称" required>
          <el-input v-model="newBrandForm.name" placeholder="如：官方品牌" />
        </el-form-item>
        <el-form-item label="品牌调性">
          <el-select v-model="newBrandForm.tone" placeholder="选择品牌调性">
            <el-option label="专业正式" value="professional" />
            <el-option label="活泼轻松" value="casual" />
            <el-option label="简约时尚" value="minimal" />
            <el-option label="高端奢华" value="premium" />
          </el-select>
        </el-form-item>
        <el-form-item label="目标受众">
          <el-input v-model="newBrandForm.target_audience" type="textarea" :rows="2" placeholder="描述目标受众特征" />
        </el-form-item>
        <el-form-item label="禁止词（每行一个）">
          <el-input v-model="newBrandForm.forbidden_words" type="textarea" :rows="3" placeholder="输入禁止出现的词汇" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" @click="handleCreate">创建</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ref, computed, reactive, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'

interface Brand {
  id: number
  name: string
  tone?: string
  target_audience?: string
  enabled: boolean
}

interface PlatformPrompt {
  id: number
  brand_id: number
  platform: string
  style_guide?: any
}

const props = defineProps<{
  modelValue: number | null
}>()

const emit = defineEmits<{
  'update:modelValue': [value: number | null]
}>()

// 本地双向绑定，避免直接修改 prop
const localValue = ref<number | null>(props.modelValue)
watch(() => props.modelValue, (val) => { localValue.value = val })

// 品牌列表
const brands = ref<Brand[]>([
  { id: 1, name: '官方品牌', tone: 'professional', target_audience: '企业用户', enabled: true },
  { id: 2, name: '年轻品牌', tone: 'casual', enabled: true }
])

// 选中品牌
const selectedBrand = computed(() => 
  brands.value.find(b => b.id === props.modelValue) || null
)

// 平台提示词列表
const platformPrompts = ref<PlatformPrompt[]>([])

// 显示新建弹窗
const showAddDialog = ref(false)

// 新建品牌表单
const newBrandForm = reactive({
  name: '',
  tone: '',
  target_audience: '',
  forbidden_words: ''
})

// 获取调性标签
function getToneLabel(tone?: string): string {
  const labels: Record<string, string> = {
    professional: '专业正式',
    casual: '活泼轻松',
    minimal: '简约时尚',
    premium: '高端奢华'
  }
  return labels[tone || ''] || tone || '未设置'
}

// 获取平台标签
function getPlatformLabel(platform: string): string {
  const labels: Record<string, string> = {
    weibo: '微博',
    zhihu: '知乎',
    xiaohongshu: '小红书',
    douyin: '抖音',
    wechat: '微信公众号'
  }
  return labels[platform] || platform
}

// 选择变化
function handleChange(value: number | null) {
  localValue.value = value
  emit('update:modelValue', value)
}

// 创建品牌
function handleCreate() {
  if (!newBrandForm.name) {
    ElMessage.warning('请输入品牌名称')
    return
  }
  // TODO: 调用 API 创建
  ElMessage.success('品牌创建成功')
  showAddDialog.value = false
}

// 加载数据
onMounted(() => {
  // TODO: 加载品牌列表
})
</script>

<style scoped>
.brand-selector {
  border-radius: 12px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}

.brand-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.brand-select {
  width: 100%;
}

.brand-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  /* A-G7：下拉项内容区给足右侧留白，避免「已启用」徽标被下拉框右缘裁切。
     el-select 下拉面板对选项内容有 overflow 裁剪，紧贴右缘的 tag 会被切掉。 */
  gap: 12px;
  padding-right: 12px;
  box-sizing: border-box;
}

.brand-info {
  display: flex;
  flex-direction: column;
  /* 名称过长时省略，把空间让给徽标，避免徽标被挤出可视区 */
  min-width: 0;
  flex: 1;
}

.brand-name {
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.brand-tone {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

/* A-G7：徽标不被裁切 —— 不收缩、不换行、完整显示 */
.brand-option .el-tag {
  flex-shrink: 0;
  white-space: nowrap;
}

.brand-preview {
  padding: 12px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
}

.prompt-preview {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.preview-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.preview-title {
  font-size: 13px;
  font-weight: 500;
  color: var(--el-text-color-secondary);
}

.prompt-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.prompt-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 10px;
  background: var(--el-fill-color-light);
  border-radius: 6px;
  font-size: 13px;
}

.prompt-platform {
  color: var(--el-text-color-primary);
}
</style>
