<template>
  <div class="ai-provider-config">
    <!-- 顶部标题栏 -->
    <div class="config-header">
      <div class="header-left">
        <h2 class="title">AI 模型供应商</h2>
        <p class="subtitle">配置 API Key，启用/禁用供应商和模型</p>
      </div>
      <el-button type="primary" :icon="Plus" @click="showAddProviderDialog = true">
        添加自定义供应商
      </el-button>
    </div>

    <el-skeleton :loading="loading" animated :rows="6">
      <template #default>
        <div class="config-body">
          <!-- 左栏：供应商列表 -->
          <div class="provider-sidebar">
            <div
              v-for="provider in providers"
              :key="provider.id"
              class="provider-item"
              :class="{ active: selectedProviderId === provider.id, disabled: !provider.is_enabled }"
              @click="selectedProviderId = provider.id"
            >
              <!-- 供应商图标（首字母） -->
              <div class="provider-avatar" :class="`avatar-${provider.provider_key}`">
                {{ provider.display_name.charAt(0) }}
              </div>

              <div class="provider-info">
                <span class="provider-name">{{ provider.display_name }}</span>
                <span class="provider-stat">
                  <template v-if="provider.has_api_key">
                    {{ provider.enabled_model_count }} 个模型已启用
                  </template>
                  <template v-else>
                    <span class="no-key">未配置 API Key</span>
                  </template>
                </span>
              </div>

              <el-switch
                v-model="provider.is_enabled"
                size="small"
                @change="(val: boolean) => toggleProvider(provider.id, val)"
                @click.stop
              />
            </div>
          </div>

          <!-- 右栏：供应商详情 + 模型列表 -->
          <div v-if="selectedProvider" class="provider-detail">
            <!-- 供应商信息卡 -->
            <div class="provider-card">
              <div class="card-header">
                <div class="provider-title">
                  <div class="provider-avatar lg" :class="`avatar-${selectedProvider.provider_key}`">
                    {{ selectedProvider.display_name.charAt(0) }}
                  </div>
                  <div>
                    <h3>{{ selectedProvider.display_name }}</h3>
                    <a
                      v-if="selectedProvider.website"
                      :href="selectedProvider.website"
                      target="_blank"
                      class="provider-link"
                    >
                      官网 ↗
                    </a>
                  </div>
                </div>
                <div class="card-actions">
                  <el-button
                    :loading="testingProviderId === selectedProvider.id"
                    :disabled="!selectedProvider.has_api_key"
                    size="small"
                    @click="testProvider(selectedProvider.id)"
                  >
                    测试连接
                  </el-button>
                  <el-button
                    v-if="!selectedProvider.is_builtin"
                    type="danger"
                    size="small"
                    plain
                    @click="handleDeleteProvider(selectedProvider.id)"
                  >
                    删除
                  </el-button>
                </div>
              </div>

              <!-- API Key 配置区 -->
              <div class="api-key-section">
                <el-form :model="keyForm" label-width="100px" size="default">
                  <el-form-item label="API Key">
                    <el-input
                      v-model="keyForm.api_key"
                      :placeholder="selectedProvider.has_api_key ? '已配置（输入新值可更新）' : '请输入 API Key'"
                      type="password"
                      show-password
                      clearable
                    >
                      <template #suffix>
                        <el-tag v-if="selectedProvider.has_api_key" size="small" type="success" effect="plain">
                          已配置
                        </el-tag>
                      </template>
                    </el-input>
                  </el-form-item>

                  <el-form-item v-if="selectedProvider.needs_secret_key" label="Secret Key">
                    <el-input
                      v-model="keyForm.secret_key"
                      placeholder="请输入 Secret Key（文心一言等双 Key 供应商需要）"
                      type="password"
                      show-password
                      clearable
                    />
                  </el-form-item>

                  <el-form-item label="代理地址">
                    <el-input
                      v-model="keyForm.base_url"
                      :placeholder="selectedProvider.base_url || '使用默认地址'"
                      clearable
                    />
                    <div class="field-hint">留空则使用官方地址，可填写国内代理</div>
                  </el-form-item>

                  <el-form-item>
                    <el-button type="primary" @click="handleSaveKey">保存配置</el-button>
                  </el-form-item>
                </el-form>
              </div>
            </div>

            <!-- 模型列表 -->
            <div class="model-section">
              <div class="section-header">
                <span class="section-title">模型列表</span>
                <el-button size="small" :icon="Plus" @click="showAddModelDialog = true">
                  添加模型
                </el-button>
              </div>

              <div v-if="selectedProvider.models.length === 0" class="empty-models">
                <el-empty description="暂无模型，点击「添加模型」手动添加" :image-size="80" />
              </div>

              <!-- 按分组展示 -->
              <template v-else>
                <div
                  v-for="[groupName, groupModels] in groupedModels"
                  :key="groupName"
                  class="model-group"
                >
                  <div class="group-label">{{ groupName || '其他' }}</div>
                  <div class="model-list">
                    <div
                      v-for="model in groupModels"
                      :key="model.id"
                      class="model-row"
                      :class="{ disabled: !model.is_enabled }"
                    >
                      <div class="model-info">
                        <span class="model-name">{{ model.display_name }}</span>
                        <span class="model-id">{{ model.model_id }}</span>
                        <el-tag v-if="model.is_default" size="small" type="warning" effect="light">
                          默认
                        </el-tag>
                        <el-tag v-if="!model.is_builtin" size="small" effect="plain">自定义</el-tag>
                      </div>

                      <div class="model-meta">
                        <span v-if="model.context_length > 0" class="meta-tag">
                          {{ formatContext(model.context_length) }}
                        </span>
                        <span v-if="model.input_price > 0" class="meta-tag price">
                          ${{ model.input_price }}/M
                        </span>
                      </div>

                      <div class="model-actions">
                        <el-button
                          v-if="!model.is_default && model.is_enabled"
                          link
                          size="small"
                          @click="setDefaultModel(selectedProvider.id, model.id)"
                        >
                          设为默认
                        </el-button>
                        <el-switch
                          v-model="model.is_enabled"
                          size="small"
                          @change="(val: boolean) => toggleModel(selectedProvider!.id, model.id, val)"
                        />
                        <el-button
                          v-if="!model.is_builtin"
                          link
                          type="danger"
                          size="small"
                          @click="handleDeleteModel(selectedProvider.id, model.id)"
                        >
                          删除
                        </el-button>
                      </div>
                    </div>
                  </div>
                </div>
              </template>
            </div>
          </div>

          <!-- 未选中状态 -->
          <div v-else class="no-selection">
            <el-empty description="请从左侧选择一个供应商进行配置" />
          </div>
        </div>
      </template>
    </el-skeleton>

    <!-- 添加自定义供应商 Dialog -->
    <el-dialog
      v-model="showAddProviderDialog"
      title="添加自定义供应商"
      width="480px"
      destroy-on-close
    >
      <el-form :model="newProviderForm" label-width="100px">
        <el-form-item label="供应商名称" required>
          <el-input v-model="newProviderForm.display_name" placeholder="如：My Private LLM" />
        </el-form-item>
        <el-form-item label="供应商标识" required>
          <el-input v-model="newProviderForm.provider_key" placeholder="如：my-llm（小写字母+连字符）" />
        </el-form-item>
        <el-form-item label="API Key">
          <el-input v-model="newProviderForm.api_key" type="password" show-password />
        </el-form-item>
        <el-form-item label="Base URL" required>
          <el-input v-model="newProviderForm.base_url" placeholder="https://your-api-endpoint/v1" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddProviderDialog = false">取消</el-button>
        <el-button type="primary" @click="handleCreateProvider">创建</el-button>
      </template>
    </el-dialog>

    <!-- 添加模型 Dialog -->
    <el-dialog
      v-model="showAddModelDialog"
      title="添加模型"
      width="480px"
      destroy-on-close
    >
      <el-form :model="newModelForm" label-width="100px">
        <el-form-item label="模型 ID" required>
          <el-input v-model="newModelForm.model_id" placeholder="如：gpt-4o（与 API 一致）" />
        </el-form-item>
        <el-form-item label="显示名称">
          <el-input v-model="newModelForm.display_name" placeholder="留空则与 ID 相同" />
        </el-form-item>
        <el-form-item label="分组">
          <el-input v-model="newModelForm.group_name" placeholder="如：GPT-4 系列" />
        </el-form-item>
        <el-form-item label="上下文长度">
          <el-input-number v-model="newModelForm.context_length" :min="1" :step="1024" />
          <span class="unit">tokens</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddModelDialog = false">取消</el-button>
        <el-button type="primary" @click="handleAddModel">添加</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
/**
 * AIProviderConfig - AI 供应商分层配置组件
 * 
 * 优化内容：
 * - 为所有按钮添加涟漪点击效果
 *
 * 参考 Cherry Studio 的供应商+模型两级配置交互设计：
 *  - 左栏：供应商列表（含启用开关）
 *  - 右栏：API Key 编辑 + 模型列表（含启用/默认开关）
 */
import { ref, reactive, computed, watch, onMounted, nextTick } from 'vue'
import { ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { useAIProviders, type ProviderModel } from '../composables/useAIProviders'
import { useRipple } from '@/composables/useRipple'

const {
  providers,
  selectedProviderId,
  selectedProvider,
  loading,
  testingProviderId,
  fetchProviders,
  updateProviderKey,
  toggleProvider,
  testProvider,
  createProvider,
  deleteProvider,
  toggleModel,
  setDefaultModel,
  addModel,
  deleteModel,
} = useAIProviders()

// ── 本地表单状态 ──────────────────────────────────────────────────────────────

const keyForm = reactive({ api_key: '', secret_key: '', base_url: '' })
const showAddProviderDialog = ref(false)
const showAddModelDialog = ref(false)
const newProviderForm = reactive({ display_name: '', provider_key: '', api_key: '', base_url: '' })
const newModelForm = reactive({ model_id: '', display_name: '', group_name: '', context_length: 4096 })

// 切换供应商时重置 keyForm
watch(selectedProviderId, () => {
  keyForm.api_key = ''
  keyForm.secret_key = ''
  keyForm.base_url = selectedProvider.value?.base_url ?? ''
})

// ── 计算属性：模型按分组分类 ───────────────────────────────────────────────────

const groupedModels = computed<[string, ProviderModel[]][]>(() => {
  if (!selectedProvider.value) return []
  const map = new Map<string, ProviderModel[]>()
  for (const m of selectedProvider.value.models) {
    const g = m.group_name ?? ''
    if (!map.has(g)) map.set(g, [])
    map.get(g)!.push(m)
  }
  return [...map.entries()]
})

// ── 事件处理 ──────────────────────────────────────────────────────────────────

async function handleSaveKey() {
  if (!selectedProvider.value) return
  if (!keyForm.api_key && !selectedProvider.value.has_api_key) {
    ElMessageBox.alert('请填写 API Key', '提示')
    return
  }
  await updateProviderKey(selectedProvider.value.id, {
    api_key: keyForm.api_key,
    secret_key: keyForm.secret_key || undefined,
    base_url: keyForm.base_url || undefined,
  })
  keyForm.api_key = ''
  keyForm.secret_key = ''
}

async function handleCreateProvider() {
  if (!newProviderForm.display_name || !newProviderForm.provider_key) {
    ElMessageBox.alert('请填写供应商名称和标识', '提示')
    return
  }
  await createProvider({ ...newProviderForm })
  showAddProviderDialog.value = false
  Object.assign(newProviderForm, { display_name: '', provider_key: '', api_key: '', base_url: '' })
}

async function handleDeleteProvider(id: number) {
  await ElMessageBox.confirm('确认删除该供应商？此操作不可撤销，且只能删除自定义供应商。', '确认删除', {
    type: 'warning',
    confirmButtonText: '删除',
    confirmButtonClass: 'el-button--danger',
  })
  await deleteProvider(id)
}

async function handleAddModel() {
  if (!selectedProvider.value || !newModelForm.model_id) return
  await addModel(selectedProvider.value.id, { ...newModelForm })
  showAddModelDialog.value = false
  Object.assign(newModelForm, { model_id: '', display_name: '', group_name: '', context_length: 4096 })
}

async function handleDeleteModel(providerId: number, modelId: number) {
  await ElMessageBox.confirm('确认删除该模型？', '确认删除', { type: 'warning' })
  await deleteModel(providerId, modelId)
}

// ── 工具函数 ──────────────────────────────────────────────────────────────────

function formatContext(tokens: number): string {
  if (tokens >= 1000000) return `${(tokens / 1000000).toFixed(1)}M`
  if (tokens >= 1000) return `${Math.round(tokens / 1000)}K`
  return String(tokens)
}

// ── 初始化 ────────────────────────────────────────────────────────────────────

onMounted(() => {
  fetchProviders()

  // 应用涟漪效果到所有按钮
  const { addRipple } = useRipple()
  nextTick(() => {
    const buttons = document.querySelectorAll('.ai-provider-config .el-button')
    buttons.forEach(button => {
      if (!button.classList.contains('ripple-container')) {
        button.classList.add('ripple-container')
        button.addEventListener('click', addRipple as EventListener)
      }
    })
  })
})
</script>

<style scoped>
/* ── 整体布局 ─────────────────────────────────────────────────────────────── */
.ai-provider-config {
  height: 100%;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.config-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.title {
  margin: 0 0 4px;
  font-size: 18px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.subtitle {
  margin: 0;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.config-body {
  display: flex;
  gap: 16px;
  flex: 1;
  min-height: 500px;
}

/* ── 左栏供应商列表 ─────────────────────────────────────────────────────────── */
.provider-sidebar {
  width: 220px;
  flex-shrink: 0;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  overflow: hidden;
  background: var(--el-bg-color);
  height: fit-content;
}

.provider-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  cursor: pointer;
  border-bottom: 1px solid var(--el-border-color-extra-light);
  transition: background 0.15s;
}

.provider-item:last-child {
  border-bottom: none;
}

.provider-item:hover {
  background: var(--el-fill-color-light);
}

.provider-item.active {
  background: var(--el-color-primary-light-9);
  border-left: 3px solid var(--el-color-primary);
}

.provider-item.disabled {
  opacity: 0.5;
}

.provider-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.provider-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--el-text-color-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.provider-stat {
  font-size: 11px;
  color: var(--el-text-color-secondary);
}

.no-key {
  color: var(--el-color-warning);
}

/* ── 供应商 Avatar ─────────────────────────────────────────────────────────── */
.provider-avatar {
  width: 28px;
  height: 28px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 700;
  color: #fff;
  background: var(--el-color-primary);
  flex-shrink: 0;
}

.provider-avatar.lg {
  width: 40px;
  height: 40px;
  font-size: 16px;
  border-radius: 10px;
}

/* 各供应商特定颜色 */
.avatar-openai { background: #10a37f; }
.avatar-anthropic { background: #d97706; }
.avatar-deepseek { background: #2563eb; }
.avatar-qwen { background: #7c3aed; }
.avatar-wenxin { background: #dc2626; }
.avatar-moonshot { background: #0891b2; }
.avatar-zhipu { background: #059669; }
.avatar-google { background: #ea4335; }
.avatar-mistral { background: #f97316; }
.avatar-custom { background: #6b7280; }

/* ── 右栏详情 ────────────────────────────────────────────────────────────── */
.provider-detail {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-width: 0;
}

.no-selection {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}

/* ── 供应商信息卡 ────────────────────────────────────────────────────────── */
.provider-card {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  padding: 20px;
  background: var(--el-bg-color);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 20px;
}

.provider-title {
  display: flex;
  align-items: center;
  gap: 12px;
}

.provider-title h3 {
  margin: 0 0 4px;
  font-size: 16px;
  font-weight: 600;
}

.provider-link {
  font-size: 12px;
  color: var(--el-color-primary);
  text-decoration: none;
}

.card-actions {
  display: flex;
  gap: 8px;
}

/* API Key 表单 */
.api-key-section :deep(.el-form-item) {
  margin-bottom: 14px;
}

.field-hint {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-top: 4px;
}

/* ── 模型列表 ────────────────────────────────────────────────────────────── */
.model-section {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  background: var(--el-bg-color);
  overflow: hidden;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 20px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.empty-models {
  padding: 32px;
}

.model-group {
  padding: 0 20px 12px;
}

.group-label {
  font-size: 11px;
  font-weight: 600;
  color: var(--el-text-color-secondary);
  letter-spacing: 0.5px;
  text-transform: uppercase;
  padding: 12px 0 8px;
}

.model-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 12px;
  border-radius: 6px;
  transition: background 0.15s;
}

.model-row:hover {
  background: var(--el-fill-color-light);
}

.model-row.disabled {
  opacity: 0.5;
}

.model-info {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.model-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.model-id {
  font-size: 11px;
  color: var(--el-text-color-secondary);
  font-family: monospace;
}

.model-meta {
  display: flex;
  gap: 6px;
}

.meta-tag {
  font-size: 11px;
  padding: 2px 6px;
  border-radius: 4px;
  background: var(--el-fill-color);
  color: var(--el-text-color-secondary);
}

.meta-tag.price {
  background: var(--el-color-success-light-9);
  color: var(--el-color-success);
}

.model-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

/* ── dialog 表单辅助 ─────────────────────────────────────────────────────── */
.unit {
  margin-left: 8px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

/* ==================== 交互动效优化 ==================== */

/* 按钮涟漪效果容器 */
.el-button.ripple-container {
  position: relative;
  overflow: hidden;
}
</style>
