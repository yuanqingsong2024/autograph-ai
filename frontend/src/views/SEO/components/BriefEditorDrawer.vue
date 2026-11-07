<template>
  <el-drawer
    v-model="visible"
    :title="isEdit ? '编辑 GEO Brief' : '新建 GEO Brief'"
    size="65%"
    :before-close="handleClose"
  >
    <div v-if="loading" class="loading-state">
      <el-skeleton :rows="8" animated />
    </div>

    <div v-else class="brief-editor">
      <el-form label-width="100px">
        <!-- 标题 -->
        <el-form-item label="Brief 标题" required>
          <el-input
            v-model="form.title"
            placeholder="如：跨境物流 · GEO Brief"
            @input="markDirty"
          />
        </el-form-item>

        <!-- 种子关键词 -->
        <el-form-item label="种子关键词" required>
          <el-input
            v-model="form.seed_keyword"
            placeholder="核心关键词"
            @input="markDirty"
          />
        </el-form-item>

        <!-- 目标平台 -->
        <el-form-item label="目标平台">
          <el-select
            v-model="form.target_platform"
            placeholder="选择发布平台（可选）"
            clearable
            @change="markDirty"
            style="width: 100%"
          >
            <el-option label="微信公众号" value="wechat" />
            <el-option label="微博" value="weibo" />
            <el-option label="小红书" value="xiaohongshu" />
            <el-option label="今日头条" value="toutiao" />
          </el-select>
        </el-form-item>

        <!-- 状态 -->
        <el-form-item label="状态">
          <el-radio-group v-model="form.status" @change="markDirty">
            <el-radio value="draft">草稿</el-radio>
            <el-radio value="ready">就绪</el-radio>
            <el-radio value="used">已生成</el-radio>
          </el-radio-group>
        </el-form-item>

        <!-- 问题列表 -->
        <el-form-item label="问题列表">
          <div class="questions-section">
            <div class="questions-list">
              <div
                v-for="(q, index) in form.questions"
                :key="q.id || index"
                class="question-item"
              >
                <el-input
                  v-model="q.text"
                  placeholder="问题内容"
                  style="flex: 1"
                  @input="markDirty"
                />
                <el-input
                  v-model="q.notes"
                  placeholder="要点/答案草稿（可选）"
                  style="flex: 1"
                  @input="markDirty"
                />
                <el-tag size="small" effect="plain" type="info">
                  {{ q.source || 'manual' }}
                </el-tag>
                <el-button
                  type="danger"
                  size="small"
                  :icon="Delete"
                  circle
                  @click="removeQuestion(index)"
                />
                <el-icon class="drag-handle"><Rank /></el-icon>
              </div>
            </div>

            <el-button type="dashed" @click="addQuestion">
              <el-icon><Plus /></el-icon>
              添加问题
            </el-button>
          </div>
        </el-form-item>

        <!-- 内容建议 -->
        <el-form-item label="内容建议">
          <div class="guidelines-section">
            <div
              v-for="(g, index) in form.guidelines"
              :key="index"
              class="guideline-item"
            >
              <el-input
                v-model="form.guidelines[index]"
                placeholder="内容建议"
                @input="markDirty"
              />
              <el-button
                type="danger"
                size="small"
                :icon="Delete"
                circle
                @click="removeGuideline(index)"
              />
            </div>
            <el-button type="dashed" @click="addGuideline">
              <el-icon><Plus /></el-icon>
              添加建议
            </el-button>
          </div>
        </el-form-item>

        <!-- 备注 -->
        <el-form-item label="备注">
          <el-input
            v-model="form.notes"
            type="textarea"
            :rows="3"
            placeholder="其他备注信息"
            @input="markDirty"
          />
        </el-form-item>
      </el-form>

      <!-- Markdown 预览 -->
      <div class="preview-section">
        <div class="preview-header">
          <span>Markdown 预览</span>
          <el-button size="small" @click="copyMarkdown">
            <el-icon><DocumentCopy /></el-icon>
            复制
          </el-button>
          <el-button size="small" @click="exportMarkdown">
            <el-icon><Download /></el-icon>
            导出
          </el-button>
        </div>
        <div class="preview-content markdown-body" v-html="markdownPreview" />
      </div>
    </div>

    <template #footer>
      <div class="drawer-footer">
        <span class="save-status">{{ saveStatus }}</span>
        <el-button @click="handleClose">取消</el-button>
        <el-button @click="saveBrief(true)">
          保存
        </el-button>
      </div>
    </template>
  </el-drawer>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { Delete, Plus, Rank, DocumentCopy, Download } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { geoBriefs, type GeoBrief, type BriefQuestion } from '@/api/modules/geoBriefs'
import MarkdownIt from 'markdown-it'

// markdown-it 实例
const md = new MarkdownIt({
  html: true,
  linkify: true,
  typographer: true,
})

const props = defineProps<{
  modelValue: boolean
  briefId?: number | null
  initialData?: any
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  'saved': []
  'deleted': []
}>()

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val)
})

const loading = ref(false)
const saving = ref(false)
const isDirty = ref(false)
const saveStatus = ref('')
const saveTimeout = ref<ReturnType<typeof setTimeout> | null>(null)

const isEdit = computed(() => !!props.briefId)

interface BriefForm {
  title: string
  seed_keyword: string
  target_platform: string | null
  status: 'draft' | 'ready' | 'used'
  questions: Array<{
    id: string
    text: string
    source: BriefQuestion['source']
    notes: string
    order: number
  }>
  guidelines: string[]
  notes: string
}

const form = ref<BriefForm>({
  title: '',
  seed_keyword: '',
  target_platform: null,
  status: 'draft',
  questions: [],
  guidelines: ['', '', ''],
  notes: ''
})

// 加载 Brief 数据
async function loadBrief() {
  if (!props.briefId) {
    // 新建模式
    if (props.initialData) {
      form.value.title = props.initialData.title || ''
      form.value.seed_keyword = props.initialData.seed_keyword || ''
      form.value.questions = props.initialData.questions || []
      form.value.guidelines = props.initialData.guidelines || ['', '', '']
    } else {
      resetForm()
    }
    return
  }

  loading.value = true
  try {
    const res = await geoBriefs.get(props.briefId)
    const data = res.data
    form.value = {
      title: data.title || '',
      seed_keyword: data.seed_keyword || '',
      target_platform: data.target_platform || null,
      status: data.status || 'draft',
      questions: (data.questions || []).map((q: any, i: number) => ({
        id: q.id || `q-${i}`,
        text: q.text || '',
        source: (q.source || 'manual') as BriefQuestion['source'],
        notes: q.notes || '',
        order: q.order ?? i
      })),
      guidelines: data.guidelines?.length ? data.guidelines : ['', '', ''],
      notes: data.notes || ''
    }
    isDirty.value = false
  } catch (error: any) {
    ElMessage.error('加载失败')
    visible.value = false
  } finally {
    loading.value = false
  }
}

function resetForm() {
  form.value = {
    title: '',
    seed_keyword: '',
    target_platform: null,
    status: 'draft',
    questions: [],
    guidelines: ['', '', ''],
    notes: ''
  }
  isDirty.value = false
}

function markDirty() {
  isDirty.value = true
  saveStatus.value = '有未保存的更改'

  // 防抖保存
  if (saveTimeout.value) {
    clearTimeout(saveTimeout.value)
  }
  saveTimeout.value = setTimeout(() => {
    saveBrief(false)
  }, 1500)
}

// 添加问题
function addQuestion() {
  form.value.questions.push({
    id: `q-new-${Date.now()}`,
    text: '',
    source: 'manual',
    notes: '',
    order: form.value.questions.length
  })
  markDirty()
}

// 移除问题
function removeQuestion(index: number) {
  form.value.questions.splice(index, 1)
  // 重新排序
  form.value.questions.forEach((q, i) => {
    q.order = i
  })
  markDirty()
}

// 添加建议
function addGuideline() {
  form.value.guidelines.push('')
  markDirty()
}

// 移除建议
function removeGuideline(index: number) {
  form.value.guidelines.splice(index, 1)
  markDirty()
}

// 生成 Markdown
const markdownContent = computed(() => {
  const lines: string[] = [
    `# ${form.value.title || '未命名 Brief'}`,
    '',
    '## 目标关键词',
    form.value.seed_keyword || '(未设置)',
    '',
    '## 用户问题',
  ]

  const validQuestions = form.value.questions.filter(q => q.text.trim())
  if (validQuestions.length) {
    validQuestions.forEach((q, i) => {
      lines.push(`${i + 1}. ${q.text}`)
      if (q.notes) {
        lines.push(`   要点：${q.notes}`)
      }
    })
  } else {
    lines.push('(暂无问题)')
  }

  lines.push('')
  lines.push('## 内容建议')

  const validGuidelines = form.value.guidelines.filter(g => g.trim())
  if (validGuidelines.length) {
    validGuidelines.forEach(g => {
      lines.push(`- ${g}`)
    })
  } else {
    lines.push('- 开头使用 Answer Block 格式回答核心问题')
    lines.push('- 包含数据和统计信息（注明来源）')
    lines.push('- 添加 FAQ Section 覆盖相关问题')
  }

  if (form.value.notes) {
    lines.push('')
    lines.push('## 备注')
    lines.push(form.value.notes)
  }

  return lines.join('\n')
})

const markdownPreview = computed(() => {
  return md.render(markdownContent.value)
})

// 复制 Markdown
function copyMarkdown() {
  navigator.clipboard.writeText(markdownContent.value).then(() => {
    ElMessage.success('已复制到剪贴板')
  }).catch(() => {
    ElMessage.error('复制失败')
  })
}

// 导出 Markdown
async function exportMarkdown() {
  try {
    if (!form.value.title) {
      ElMessage.warning('请先填写标题')
      return
    }
    const blob = new Blob([markdownContent.value], { type: 'text/markdown;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${form.value.title}.md`
    a.click()
    URL.revokeObjectURL(url)
  } catch (error: any) {
    ElMessage.error('导出失败')
  }
}

// 保存 Brief
async function saveBrief(showMessage = true) {
  if (!form.value.title.trim()) {
    if (showMessage) ElMessage.warning('请填写标题')
    return
  }
  if (!form.value.seed_keyword.trim()) {
    if (showMessage) ElMessage.warning('请填写种子关键词')
    return
  }

  saving.value = true
  saveStatus.value = '保存中...'

  try {
    const payload = {
      title: form.value.title.trim(),
      seed_keyword: form.value.seed_keyword.trim(),
      target_platform: form.value.target_platform || undefined,
      status: form.value.status,
      questions: form.value.questions
        .filter(q => q.text.trim())
        .map((q, i) => ({
          id: q.id,
          text: q.text.trim(),
          source: (q.source || 'manual') as BriefQuestion['source'],
          notes: q.notes?.trim() || '',
          order: i
        })),
      guidelines: form.value.guidelines.filter(g => g.trim()),
      notes: form.value.notes?.trim() || undefined
    }

    if (isEdit.value && props.briefId) {
      await geoBriefs.update(props.briefId, payload)
      if (showMessage) ElMessage.success('已更新')
    } else {
      await geoBriefs.create(payload)
      if (showMessage) ElMessage.success('已创建')
    }

    isDirty.value = false
    saveStatus.value = '已保存'
    emit('saved')

    if (showMessage) {
      setTimeout(() => {
        visible.value = false
      }, 500)
    }
  } catch (error: any) {
    saveStatus.value = '保存失败'
    if (showMessage) ElMessage.error(error?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

// 关闭前确认
function handleClose() {
  if (isDirty.value) {
    // 自动保存
    saveBrief(false)
  }
  visible.value = false
}

// 监听 visible 变化加载数据
watch(visible, (val) => {
  if (val) {
    loadBrief()
  }
})

// 监听 briefId 变化重新加载
watch(() => props.briefId, () => {
  if (visible.value) {
    loadBrief()
  }
})
</script>

<style scoped>
.loading-state {
  padding: 20px;
}

.brief-editor {
  display: flex;
  flex-direction: column;
  gap: 20px;
  height: 100%;
}

.questions-section,
.guidelines-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: 100%;
}

.questions-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 300px;
  overflow-y: auto;
}

.question-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.question-item .el-input {
  flex: 1;
}

.drag-handle {
  cursor: grab;
  color: #999;
}

.guideline-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.guideline-item .el-input {
  flex: 1;
}

.preview-section {
  border: 1px solid #eee;
  border-radius: 4px;
  padding: 12px;
  margin-top: auto;
}

.preview-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
  font-weight: 500;
}

.preview-content {
  max-height: 300px;
  overflow-y: auto;
  padding: 12px;
  background: #fafafa;
  border-radius: 4px;
}

.drawer-footer {
  display: flex;
  align-items: center;
  gap: 12px;
  justify-content: flex-end;
}

.save-status {
  margin-right: auto;
  color: #999;
  font-size: 12px;
}

:deep(.markdown-body) {
  font-size: 14px;
  line-height: 1.6;
}

:deep(.markdown-body h1) {
  font-size: 20px;
  margin-bottom: 12px;
}

:deep(.markdown-body h2) {
  font-size: 16px;
  margin: 16px 0 8px;
}

:deep(.markdown-body ul) {
  padding-left: 20px;
}

:deep(.markdown-body li) {
  margin: 4px 0;
}
</style>
