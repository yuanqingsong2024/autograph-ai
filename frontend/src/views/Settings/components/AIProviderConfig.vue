<template>
  <div class="ai-provider-config">
    <!-- 顶部标题栏 -->
    <div class="config-header">
      <div class="header-left">
        <h2 class="title">AI 供应商</h2>
        <p class="subtitle">配置 AI 大模型供应商，管理 API 密钥和路由策略</p>
      </div>
      <div class="header-actions">
        <el-button type="primary" @click="showAddDialog = true">
          <el-icon><Plus /></el-icon>
          添加供应商
        </el-button>
      </div>
    </div>

    <!-- 配置主体：表格 + 详情 -->
    <div class="config-body">
      <!-- 左侧：供应商列表 -->
      <div class="provider-list">
        <el-table
          :data="providers"
          :row-class-name="tableRowClassName"
          @row-click="handleRowClick"
          v-loading="loading"
          stripe
          highlight-current-row
        >
          <el-table-column label="供应商" min-width="180">
            <template #default="{ row }">
              <div class="provider-cell">
                <div class="provider-avatar" :class="`avatar-${row.provider_key}`">
                  {{ row.display_name?.charAt(0) || '?' }}
                </div>
                <div class="provider-info">
                  <span class="provider-name">{{ row.display_name }}</span>
                  <span class="provider-key">{{ row.provider_key }}</span>
                </div>
              </div>
            </template>
          </el-table-column>
          
          <el-table-column label="状态" width="80" align="center">
            <template #default="{ row }">
              <el-switch
                :model-value="row.enabled"
                size="small"
                @change="handleToggle(row, $event)"
                @click.stop
              />
            </template>
          </el-table-column>
          
          <el-table-column label="模型" width="60" align="center">
            <template #default="{ row }">
              <span class="model-count">{{ row.enabled_model_count || 0 }}</span>
            </template>
          </el-table-column>
          
          <el-table-column label="API Key" width="90" align="center">
            <template #default="{ row }">
              <el-tag v-if="row.has_api_key" type="success" size="small" effect="plain">已配置</el-tag>
              <el-tag v-else type="warning" size="small" effect="plain">未配置</el-tag>
            </template>
          </el-table-column>
          
          <el-table-column label="操作" width="120" align="center">
            <template #default="{ row }">
              <div class="action-buttons">
                <el-button 
                  size="small" 
                  text 
                  @click.stop="handleEdit(row)"
                  :icon="Edit"
                />
                <el-button 
                  size="small" 
                  text 
                  :disabled="!row.has_api_key"
                  @click.stop="handleTest(row)"
                  :icon="Connection"
                />
                <el-button 
                  size="small" 
                  text 
                  type="danger" 
                  :disabled="!row.can_delete"
                  @click.stop="handleDelete(row)"
                  :icon="Delete"
                />
              </div>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <!-- 右侧：供应商详情 -->
      <div class="provider-detail-panel">
        <!-- 无选中状态 -->
        <el-empty v-if="!selectedProvider" description="点击左侧列表查看详情" />
        
        <!-- 详情内容 -->
        <template v-else>
          <!-- 供应商信息卡片 -->
          <div class="detail-card">
            <div class="detail-card-header">
              <div class="provider-avatar large" :class="`avatar-${selectedProvider.provider_key}`">
                {{ selectedProvider.display_name?.charAt(0) || '?' }}
              </div>
              <div class="provider-info">
                <h3>{{ selectedProvider.display_name }}</h3>
                <p class="provider-meta">
                  <span class="meta-tag">{{ getProviderLabel(selectedProvider.provider_key) }}</span>
                  <span v-if="selectedProvider.is_builtin" class="meta-tag builtin">内置</span>
                  <span v-if="selectedProvider.is_default" class="meta-tag default">默认</span>
                </p>
              </div>
              <el-button type="primary" plain @click="handleEdit(selectedProvider)">
                <el-icon><Edit /></el-icon>
                编辑配置
              </el-button>
            </div>
            
            <div class="detail-card-body">
              <div class="info-grid">
                <div class="info-item">
                  <span class="info-label">Base URL</span>
                  <span class="info-value">{{ selectedProvider.base_url || '使用默认地址' }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">API Key</span>
                  <span class="info-value">
                    <el-tag v-if="selectedProvider.has_api_key" type="success" size="small">已配置</el-tag>
                    <el-tag v-else type="warning" size="small">未配置</el-tag>
                  </span>
                </div>
              </div>
            </div>
          </div>

          <!-- 模型列表 -->
          <div class="models-section">
            <div class="section-header">
              <h4>模型列表</h4>
              <el-button size="small" @click="showAddModelDialog = true">
                <el-icon><Plus /></el-icon>
                添加模型
              </el-button>
            </div>
            
            <div v-if="selectedProvider.models?.length" class="model-list">
              <div 
                v-for="model in selectedProvider.models" 
                :key="model.id"
                class="model-item"
                :class="{ disabled: !model.is_enabled }"
              >
                <div class="model-main">
                  <div class="model-name-row">
                    <span class="model-name">{{ model.display_name || model.model_id }}</span>
                    <el-tag v-if="model.is_default" size="small" type="warning" effect="light">默认</el-tag>
                    <el-tag v-if="!model.is_enabled" size="small" type="info" effect="plain">已禁用</el-tag>
                  </div>
                  <span class="model-id">{{ model.model_id }}</span>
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
                    size="small"
                    text
                    @click="handleSetDefault(model)"
                  >
                    设为默认
                  </el-button>
                  <el-switch
                    :model-value="model.is_enabled"
                    size="small"
                    @change="handleModelToggle(model, $event)"
                  />
                </div>
              </div>
            </div>
            
            <el-empty v-else description="暂无模型" :image-size="60" />
          </div>
        </template>
      </div>
    </div>

    <!-- 添加供应商弹窗 -->
    <el-dialog
      v-model="showAddDialog"
      title="添加供应商"
      width="520px"
      destroy-on-close
    >
      <el-form :model="addForm" label-position="top" :rules="addRules" ref="addFormRef">
        <el-form-item label="供应商标识" prop="provider_key">
          <el-select
            v-model="addForm.provider_key"
            placeholder="选择或输入供应商"
            filterable
            allow-create
            default-first-option
            style="width: 100%"
          >
            <el-option label="OpenAI" value="openai" />
            <el-option label="Anthropic (Claude)" value="anthropic" />
            <el-option label="通义千问" value="qwen" />
            <el-option label="文心一言" value="wenxin" />
            <el-option label="智谱 AI" value="zhipu" />
            <el-option label="月之暗面 (Moonshot)" value="moonshot" />
            <el-option label="Google" value="google" />
            <el-option label="Azure OpenAI" value="azure" />
            <el-option label="Ollama (本地)" value="ollama" />
            <el-option label="自定义" value="custom" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="显示名称" prop="display_name">
          <el-input v-model="addForm.display_name" placeholder="如：我的 OpenAI 供应商" />
        </el-form-item>
        
        <el-form-item label="Base URL" prop="base_url">
          <el-input v-model="addForm.base_url" placeholder="留空使用官方默认地址" />
        </el-form-item>
        
        <el-form-item label="API Key">
          <el-input
            v-model="addForm.api_key"
            type="password"
            show-password
            placeholder="输入 API Key"
          />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" @click="handleAdd" :loading="addLoading">创建</el-button>
      </template>
    </el-dialog>

    <!-- 添加模型弹窗 -->
    <el-dialog
      v-model="showAddModelDialog"
      title="添加模型"
      width="480px"
      destroy-on-close
    >
      <el-form :model="modelForm" label-position="top">
        <el-form-item label="模型 ID" required>
          <el-input v-model="modelForm.model_id" placeholder="如：gpt-4o、claude-3-sonnet" />
        </el-form-item>
        <el-form-item label="显示名称">
          <el-input v-model="modelForm.display_name" placeholder="留空则与 ID 相同" />
        </el-form-item>
        <el-form-item label="上下文长度">
          <el-input-number v-model="modelForm.context_length" :min="1" :max="1000000" :step="1024" style="width: 100%" />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showAddModelDialog = false">取消</el-button>
        <el-button type="primary" @click="handleAddModel">添加</el-button>
      </template>
    </el-dialog>

    <!-- 编辑供应商抽屉 -->
    <ProviderDetail
      v-model="showEditDialog"
      :provider="editingProvider"
      @save="handleSaveProvider"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, reactive } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import { Plus, Edit, Connection, Delete } from '@element-plus/icons-vue'
import { useAIProviders, type Provider, type ProviderModel } from '../composables/useAIProviders'
import ProviderDetail from './ProviderDetail.vue'

const {
  providers,
  selectedProviderId,
  selectedProvider,
  loading,
  fetchProviders,
  createProvider,
  updateProviderKey,
  toggleProvider,
  testProvider,
  deleteProvider,
  addModel,
  setDefaultModel,
  toggleModel,
} = useAIProviders()

// 弹窗状态
const showAddDialog = ref(false)
const showAddModelDialog = ref(false)
const showEditDialog = ref(false)
const addLoading = ref(false)
const editingProvider = ref<Provider | null>(null)
const addFormRef = ref<FormInstance>()

// 添加供应商表单
const addForm = reactive({
  provider_key: '',
  display_name: '',
  base_url: '',
  api_key: ''
})

const addRules: FormRules = {
  provider_key: [{ required: true, message: '请选择或输入供应商', trigger: 'change' }],
  display_name: [{ required: true, message: '请输入显示名称', trigger: 'blur' }]
}

// 添加模型表单
const modelForm = reactive({
  model_id: '',
  display_name: '',
  context_length: 4096
})

// 获取供应商标签
function getProviderLabel(key: string): string {
  const labels: Record<string, string> = {
    'openai': 'OpenAI',
    'anthropic': 'Anthropic',
    'claude': '通义千问',
    'wenxin': '文心一言',
    'moonshot': '月之暗面',
    'zhipu': '智谱AI',
    'google': 'Google',
    'azure': 'Azure',
    'ollama': 'Ollama',
    'custom': '自定义'
  }
  return labels[key] || key
}

// 格式化上下文
function formatContext(tokens: number): string {
  if (tokens >= 1000000) return `${(tokens / 1000000).toFixed(1)}M`
  if (tokens >= 1000) return `${Math.round(tokens / 1000)}K`
  return String(tokens)
}

// 表格行样式
function tableRowClassName({ row }: { row: Provider }) {
  return selectedProviderId.value === row.id ? 'selected-row' : ''
}

// 点击行
function handleRowClick(row: Provider) {
  selectedProviderId.value = row.id
}

// 切换供应商状态
async function handleToggle(row: Provider, enabled: boolean) {
  await toggleProvider(row.id, enabled)
}

// 编辑供应商
function handleEdit(row: Provider) {
  editingProvider.value = row
  showEditDialog.value = true
}

// 测试连接
async function handleTest(row: Provider) {
  await testProvider(row.id)
}

// 删除供应商
async function handleDelete(row: Provider) {
  if (!row.can_delete) {
    ElMessage.warning('内置供应商不可删除')
    return
  }
  try {
    await ElMessageBox.confirm(
      `确定要删除供应商「${row.display_name}」吗？此操作不可恢复。`,
      '删除确认',
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' }
    )
    await deleteProvider(row.id)
    ElMessage.success('供应商已删除')
  } catch { /* 取消 */ }
}

// 添加供应商
async function handleAdd() {
  if (!addFormRef.value) return
  await addFormRef.value.validate(async (valid) => {
    if (!valid) return
    addLoading.value = true
    try {
      await createProvider({ ...addForm })
      showAddDialog.value = false
      Object.assign(addForm, { provider_key: '', display_name: '', base_url: '', api_key: '' })
      ElMessage.success('供应商创建成功')
    } catch (e: any) {
      ElMessage.error(e.message)
    } finally {
      addLoading.value = false
    }
  })
}

// 保存供应商
async function handleSaveProvider(id: number, data: Record<string, any>) {
  try {
    await updateProviderKey(id, {
      api_key: data.api_key,
      secret_key: data.secret_key,
      base_url: data.base_url,
    })
    ElMessage.success('配置已保存')
  } catch (e: any) {
    ElMessage.error(e.message)
  }
}

// 添加模型
async function handleAddModel() {
  if (!selectedProvider.value || !modelForm.model_id) return
  try {
    await addModel(selectedProvider.value.id, { ...modelForm })
    showAddModelDialog.value = false
    Object.assign(modelForm, { model_id: '', display_name: '', context_length: 4096 })
    ElMessage.success('模型添加成功')
  } catch (e: any) {
    ElMessage.error(e.message)
  }
}

// 设置默认模型
async function handleSetDefault(model: ProviderModel) {
  if (!selectedProvider.value) return
  try {
    await setDefaultModel(selectedProvider.value.id, model.id)
    ElMessage.success('已设为默认模型')
  } catch (e: any) {
    ElMessage.error(e.message)
  }
}

// 切换模型状态
async function handleModelToggle(model: ProviderModel, enabled: boolean) {
  if (!selectedProvider.value) return
  try {
    await toggleModel(selectedProvider.value.id, model.id, enabled)
  } catch (e: any) {
    ElMessage.error(e.message)
  }
}

// 初始化
onMounted(() => {
  fetchProviders()
})
</script>

<style scoped>
.ai-provider-config {
  height: 100%;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 头部 */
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

/* 主体布局 */
.config-body {
  display: grid;
  grid-template-columns: 1fr 420px;
  gap: 20px;
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

/* 供应商列表 */
.provider-list {
  overflow: auto;
}

.provider-list :deep(.el-table) {
  --el-table-border-color: var(--el-border-color-lighter);
}

.provider-list :deep(.selected-row) {
  background-color: var(--el-color-primary-light-9) !important;
}

.provider-cell {
  display: flex;
  align-items: center;
  gap: 12px;
}

.provider-avatar {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  font-weight: 700;
  color: #fff;
  flex-shrink: 0;
}

.provider-avatar.large {
  width: 48px;
  height: 48px;
  font-size: 20px;
}

.avatar-openai { background: linear-gradient(135deg, #10a37f, #059669); }
.avatar-anthropic { background: linear-gradient(135deg, #d97706, #b45309); }
.avatar-deepseek { background: linear-gradient(135deg, #2563eb, #1d4ed8); }
.avatar-qwen { background: linear-gradient(135deg, #7c3aed, #6d28d9); }
.avatar-wenxin { background: linear-gradient(135deg, #dc2626, #b91c1c); }
.avatar-moonshot { background: linear-gradient(135deg, #0891b2, #0e7490); }
.avatar-zhipu { background: linear-gradient(135deg, #059669, #047857); }
.avatar-google { background: linear-gradient(135deg, #ea4335, #c5221f); }
.avatar-azure { background: linear-gradient(135deg, #0078d4, #005a9e); }
.avatar-ollama { background: linear-gradient(135deg, #6b7280, #4b5563); }
.avatar-custom { background: linear-gradient(135deg, #6b7280, #4b5563); }

.provider-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.provider-name {
  font-weight: 500;
  color: var(--el-text-color-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.provider-key {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.model-count {
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.action-buttons {
  display: flex;
  gap: 4px;
  justify-content: center;
}

/* 详情面板 */
.provider-detail-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
  overflow-y: auto;
}

.detail-card {
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 12px;
  overflow: hidden;
}

.detail-card-header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.detail-card-header .provider-info h3 {
  margin: 0 0 4px;
  font-size: 16px;
  font-weight: 600;
}

.provider-meta {
  display: flex;
  gap: 6px;
  margin: 0;
}

.meta-tag {
  font-size: 12px;
  padding: 2px 8px;
  background: var(--el-fill-color-light);
  border-radius: 4px;
  color: var(--el-text-color-secondary);
}

.meta-tag.builtin {
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
}

.meta-tag.default {
  background: var(--el-color-warning-light-9);
  color: var(--el-color-warning);
}

.detail-card-body {
  padding: 16px;
}

.info-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.info-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.info-value {
  font-size: 14px;
  color: var(--el-text-color-primary);
  word-break: break-all;
}

/* 模型列表 */
.models-section {
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 12px;
  overflow: hidden;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.section-header h4 {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
}

.model-list {
  padding: 8px;
}

.model-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border-radius: 8px;
  transition: background 0.2s;
}

.model-item:hover {
  background: var(--el-fill-color-light);
}

.model-item.disabled {
  opacity: 0.5;
}

.model-main {
  flex: 1;
  min-width: 0;
}

.model-name-row {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 2px;
}

.model-name {
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.model-id {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.model-meta {
  display: flex;
  gap: 8px;
}

.model-meta .meta-tag {
  font-size: 11px;
  padding: 2px 6px;
}

.model-meta .meta-tag.price {
  color: var(--el-color-success);
}

.model-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* 响应式 */
@media (max-width: 1024px) {
  .config-body {
    grid-template-columns: 1fr;
  }
  
  .provider-detail-panel {
    max-height: 400px;
  }
}
</style>
