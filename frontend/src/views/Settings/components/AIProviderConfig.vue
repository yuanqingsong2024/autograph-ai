<template>
  <div class="ai-provider-config">
    <!-- 顶部标题栏 -->
    <div class="config-header">
      <div class="header-left">
        <h2 class="title">AI 供应商</h2>
        <p class="subtitle">管理 AI 大模型供应商配置和路由策略</p>
      </div>
      <div class="header-actions">
        <el-button type="primary" @click="showAddProviderDialog = true">
          <el-icon><Plus /></el-icon>
          添加供应商
        </el-button>
      </div>
    </div>

    <el-skeleton :loading="loading" animated :rows="8">
      <template #default>
        <div class="config-body">
          <!-- 左侧：供应商卡片网格 -->
          <div class="provider-section">
            <div class="section-header">
              <span class="section-title">供应商列表</span>
              <span class="section-count">{{ providers.length }} 个供应商</span>
            </div>
            
            <div class="provider-grid">
              <ProviderCard
                v-for="provider in providers"
                :key="provider.id"
                :provider="provider"
                :class="{ active: selectedProviderId === provider.id }"
                @click="selectProvider(provider)"
                @edit="openEditProvider"
                @test="testProvider"
                @toggle="toggleProvider"
                @delete="handleDeleteProvider"
              />
            </div>
          </div>

          <!-- 右侧：详情 + 成本 -->
          <div class="detail-section">
            <!-- 成本监控 -->
            <CostMonitor
              :current-cost="costData.currentMonth"
              :budget-limit="costData.budget"
              :provider-costs="costData.providers"
              @showReport="showCostReport"
              @showBudget="showBudgetSettings"
            />

            <!-- 供应商详情 -->
            <div v-if="selectedProvider" class="provider-detail">
              <div class="detail-header">
                <span class="detail-title">模型配置</span>
                <el-button size="small" @click="showAddModelDialog = true">
                  <el-icon><Plus /></el-icon>
                  添加模型
                </el-button>
              </div>

              <!-- 模型列表 -->
              <div v-if="selectedProvider.models?.length" class="model-list">
                <div
                  v-for="model in selectedProvider.models"
                  :key="model.id"
                  class="model-item"
                  :class="{ disabled: !model.is_enabled }"
                >
                  <div class="model-info">
                    <span class="model-name">{{ model.display_name }}</span>
                    <span class="model-id">{{ model.model_id }}</span>
                    <el-tag v-if="model.is_default" size="small" type="warning" effect="light">默认</el-tag>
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
                      :model-value="model.is_enabled"
                      size="small"
                      @change="toggleModel(selectedProvider!.id, model.id, $event as boolean)"
                    />
                  </div>
                </div>
              </div>

              <el-empty v-else description="暂无模型" :image-size="60" />
            </div>

            <!-- 未选中状态 -->
            <div v-else class="no-selection">
              <el-empty description="点击左侧卡片查看详情" />
            </div>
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
          <el-input v-model="newModelForm.model_id" placeholder="如：gpt-4o" />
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

    <!-- 供应商详情编辑抽屉 -->
    <ProviderDetail
      v-model="showEditProviderDialog"
      :provider="editingProvider"
      @save="handleUpdateProvider"
    />
  </div>
</template>

<script setup lang="ts">
/**
 * AIProviderConfig - AI 供应商配置组件
 * 
 * 重构版本：卡片式 UI 设计
 * - 左侧：供应商卡片网格
 * - 右侧：成本监控 + 模型列表
 * - 抽屉：供应商详情编辑
 */
import { ref, reactive, computed, onMounted, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { useAIProviders, type ProviderModel } from '../composables/useAIProviders'
import { useRipple } from '@/composables/useRipple'
import ProviderCard from './ProviderCard.vue'
import CostMonitor from './CostMonitor.vue'
import ProviderDetail from './ProviderDetail.vue'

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

// 成本数据
const costData = ref({
  currentMonth: 0,
  budget: 100,
  providers: [] as { provider_id: number; provider_name: string; provider_key: string; cost: number }[]
})

// 本地状态
const showAddProviderDialog = ref(false)
const showAddModelDialog = ref(false)
const showEditProviderDialog = ref(false)
const editingProvider = ref<any>(null)

const newProviderForm = reactive({
  display_name: '',
  provider_key: '',
  api_key: '',
  base_url: ''
})

const newModelForm = reactive({
  model_id: '',
  display_name: '',
  group_name: '',
  context_length: 4096
})

// 选择供应商
function selectProvider(provider: any) {
  selectedProviderId.value = provider.id
}

// 打开编辑弹窗
function openEditProvider(provider: any) {
  editingProvider.value = provider
  showEditProviderDialog.value = true
}

// 保存供应商更新
async function handleUpdateProvider(id: number, data: Record<string, any>) {
  if (typeof data.api_key !== 'string') throw new Error('API Key is required')
  await updateProviderKey(id, {
    api_key: data.api_key,
    secret_key: typeof data.secret_key === 'string' ? data.secret_key : undefined,
    base_url: typeof data.base_url === 'string' ? data.base_url : undefined,
  })
  ElMessage.success('供应商配置已更新')
}

// 创建供应商
async function handleCreateProvider() {
  if (!newProviderForm.display_name || !newProviderForm.provider_key) {
    ElMessage.warning('请填写供应商名称和标识')
    return
  }
  await createProvider({ ...newProviderForm })
  showAddProviderDialog.value = false
  Object.assign(newProviderForm, { display_name: '', provider_key: '', api_key: '', base_url: '' })
  ElMessage.success('供应商创建成功')
}

// 添加模型
async function handleAddModel() {
  if (!selectedProvider.value || !newModelForm.model_id) return
  await addModel(selectedProvider.value.id, { ...newModelForm })
  showAddModelDialog.value = false
  Object.assign(newModelForm, { model_id: '', display_name: '', group_name: '', context_length: 4096 })
  ElMessage.success('模型添加成功')
}

// 删除供应商
async function handleDeleteProvider(provider: any) {
  if (provider.is_default) {
    ElMessage.warning('默认供应商不可删除')
    return
  }
  if (provider.is_builtin) {
    ElMessage.warning('内置供应商不可删除')
    return
  }
  try {
    await ElMessageBox.confirm(
      `确定要删除供应商「${provider.display_name}」吗？此操作不可恢复。`,
      '删除确认',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    await deleteProvider(provider.id)
    ElMessage.success('供应商已删除')
  } catch {
    // 用户取消
  }
}

// 成本报告
function showCostReport() {
  ElMessage.info('详细报表功能开发中')
}

// 预算设置
function showBudgetSettings() {
  ElMessage.info('预算设置功能开发中')
}

// 格式化上下文长度
function formatContext(tokens: number): string {
  if (tokens >= 1000000) return `${(tokens / 1000000).toFixed(1)}M`
  if (tokens >= 1000) return `${Math.round(tokens / 1000)}K`
  return String(tokens)
}

// 初始化
onMounted(async () => {
  await fetchProviders()

  // 应用涟漪效果
  const { addRipple } = useRipple()
  nextTick(() => {
    document.querySelectorAll('.ai-provider-config .el-button').forEach(btn => {
      if (!btn.classList.contains('ripple-container')) {
        btn.classList.add('ripple-container')
        btn.addEventListener('click', addRipple as EventListener)
      }
    })
  })
})
</script>

<style scoped>
/* 整体布局 */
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

/* 配置主体 */
.config-body {
  display: grid;
  grid-template-columns: 1fr 400px;
  gap: 20px;
  flex: 1;
  min-height: 0;
}

/* 供应商卡片区域 */
.provider-section {
  display: flex;
  flex-direction: column;
  gap: 12px;
  overflow-y: auto;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.section-count {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.provider-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 16px;
}

/* 右侧详情区域 */
.detail-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
  overflow-y: auto;
}

/* 供应商详情 */
.provider-detail {
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: var(--radius-md, 12px);
  padding: 16px;
  flex: 1;
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.detail-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

/* 模型列表 */
.model-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.model-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm, 8px);
  transition: all 0.15s ease;
}

.model-item:hover {
  background: var(--el-fill-color);
}

.model-item.disabled {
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
  border-radius: var(--radius-xs, 4px);
  background: var(--el-fill-color);
  color: var(--el-text-color-secondary);
}

.meta-tag.price {
  background: var(--color-success-50, #f0fdf4);
  color: var(--el-color-success);
}

.model-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* 未选中状态 */
.no-selection {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-md, 12px);
}

/* 辅助 */
.unit {
  margin-left: 8px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

/* 响应式 */
@media (max-width: 1200px) {
  .config-body {
    grid-template-columns: 1fr;
  }

  .provider-grid {
    grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  }
}

@media (max-width: 768px) {
  .provider-grid {
    grid-template-columns: 1fr;
  }
}

/* 按钮涟漪效果 */
.el-button.ripple-container {
  position: relative;
  overflow: hidden;
}
</style>
