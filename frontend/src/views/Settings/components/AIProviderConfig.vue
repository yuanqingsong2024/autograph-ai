<template>
  <div class="ai-provider-config">
    <div class="config-header">
      <div class="header-left">
        <h2 class="title">AI 供应商</h2>
        <p class="subtitle">配置 AI 大模型，管理 API 密钥</p>
      </div>
      <div class="header-actions">
        <el-button type="primary" @click="openAddDialog">
          <el-icon><Plus /></el-icon>
          添加供应商
        </el-button>
      </div>
    </div>

    <div class="provider-list">
      <el-table :data="userProviders" v-loading="loading" highlight-current-row>
        <el-table-column label="供应商" min-width="200">
          <template #default="{ row }">
            <div class="provider-cell">
              <div class="provider-avatar" :class="'avatar-' + row.provider_key">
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
            <el-switch :model-value="row.enabled" size="small" @change="handleToggle(row, $event)" @click.stop />
          </template>
        </el-table-column>
        
        <el-table-column label="API Key" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="row.has_api_key ? 'success' : 'warning'" size="small" effect="plain">
              {{ row.has_api_key ? '已配置' : '未配置' }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column label="操作" width="120" align="center" fixed="right">
          <template #default="{ row }">
            <div class="action-buttons">
              <el-button size="small" text type="primary" @click.stop="openEditDialog(row)">配置</el-button>
              <el-button size="small" text type="danger" :disabled="!row.can_delete" @click.stop="handleDelete(row)">删除</el-button>
            </div>
          </template>
        </el-table-column>
        
        <template #empty>
          <div class="empty-state">
            <p>暂无自定义供应商</p>
            <el-button type="primary" @click="openAddDialog"><el-icon><Plus /></el-icon>添加第一个供应商</el-button>
          </div>
        </template>
      </el-table>
    </div>

    <el-dialog v-model="dialogVisible" :title="isEditMode ? '配置供应商' : '添加供应商'" width="520px" destroy-on-close>
      <el-form :model="form" label-position="top" :rules="rules" ref="formRef">
        <el-form-item label="供应商类型" prop="provider_key">
          <el-select v-if="!isEditMode" v-model="form.provider_key" placeholder="选择供应商" style="width: 100%">
            <el-option label="OpenAI" value="openai" />
            <el-option label="Anthropic (Claude)" value="anthropic" />
            <el-option label="通义千问" value="qwen" />
            <el-option label="文心一言" value="wenxin" />
            <el-option label="智谱 AI" value="zhipu" />
            <el-option label="月之暗面" value="moonshot" />
            <el-option label="Google Gemini" value="google" />
            <el-option label="Azure OpenAI" value="azure" />
            <el-option label="Ollama (本地)" value="ollama" />
            <el-option label="DeepSeek" value="deepseek" />
            <el-option label="自定义" value="custom" />
          </el-select>
          <el-input v-else :model-value="form.provider_key" disabled />
        </el-form-item>
        
        <el-form-item label="显示名称" prop="display_name">
          <el-input v-model="form.display_name" placeholder="如：我的 OpenAI" />
        </el-form-item>
        
        <el-form-item label="Base URL">
          <el-input v-model="form.base_url" placeholder="留空使用官方默认地址" />
        </el-form-item>
        
        <el-form-item label="API Key" prop="api_key">
          <el-input v-model="form.api_key" type="password" show-password placeholder="输入 API Key" />
          <div class="form-tip" v-if="isEditMode && form.has_api_key">已配置 API Key，输入新值可更新</div>
        </el-form-item>
        
        <el-form-item label="Secret Key" v-if="form.needs_secret_key">
          <el-input v-model="form.secret_key" type="password" show-password placeholder="输入 Secret Key" />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitLoading">{{ isEditMode ? '保存' : '添加' }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { useAIProviders, type Provider } from '../composables/useAIProviders'

const { providers, loading, fetchProviders, createProvider, updateProviderKey, toggleProvider, deleteProvider } = useAIProviders()

const dialogVisible = ref(false)
const isEditMode = ref(false)
const submitLoading = ref(false)
const formRef = ref<FormInstance>()

const form = reactive({
  id: null as number | string | null,
  provider_key: '',
  display_name: '',
  base_url: '',
  api_key: '',
  secret_key: '',
  needs_secret_key: false,
  has_api_key: false,
})

const rules: FormRules = {
  provider_key: [{ required: true, message: '请选择供应商', trigger: 'change' }],
  display_name: [{ required: true, message: '请输入名称', trigger: 'blur' }],
}

// 只显示用户添加的供应商
const userProviders = computed(() => providers.value.filter(p => !p.is_builtin || p.can_delete))

function openAddDialog() {
  isEditMode.value = false
  Object.assign(form, { id: null, provider_key: '', display_name: '', base_url: '', api_key: '', secret_key: '', needs_secret_key: false, has_api_key: false })
  dialogVisible.value = true
}

function openEditDialog(row: Provider) {
  isEditMode.value = true
  Object.assign(form, {
    id: row.id,
    provider_key: row.provider_key || row.id as string,
    display_name: row.display_name || row.name || '',
    base_url: row.base_url || '',
    api_key: '',
    secret_key: '',
    needs_secret_key: row.needs_secret_key || false,
    has_api_key: row.has_api_key || false,
  })
  dialogVisible.value = true
}

async function handleToggle(row: Provider, enabled: boolean) {
  try { await toggleProvider(row.id, enabled) } catch (e: any) { ElMessage.error(e.message) }
}

async function handleSubmit() {
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    submitLoading.value = true
    try {
      const data = { provider_key: form.provider_key, display_name: form.display_name, base_url: form.base_url || undefined, api_key: form.api_key || undefined, secret_key: form.secret_key || undefined }
      if (isEditMode.value) { await updateProviderKey(form.id as number, data); ElMessage.success('配置已保存') }
      else { await createProvider(data); ElMessage.success('供应商添加成功') }
      dialogVisible.value = false
      await fetchProviders()
    } catch (e: any) { ElMessage.error(e.message) } finally { submitLoading.value = false }
  })
}

async function handleDelete(row: Provider) {
  try {
    await ElMessageBox.confirm(`确定要删除「${row.display_name}」吗？`, '删除确认', { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' })
    await deleteProvider(row.id)
    ElMessage.success('已删除')
  } catch { /* 取消 */ }
}

onMounted(() => fetchProviders())
</script>

<style scoped>
.ai-provider-config { height: 100%; display: flex; flex-direction: column; gap: 16px; }
.config-header { display: flex; justify-content: space-between; align-items: flex-end; padding-bottom: 12px; border-bottom: 1px solid var(--el-border-color-lighter); }
.title { margin: 0 0 4px; font-size: 18px; font-weight: 600; }
.subtitle { margin: 0; font-size: 13px; color: var(--el-text-color-secondary); }
.provider-list { flex: 1; overflow: auto; }
.provider-cell { display: flex; align-items: center; gap: 12px; }
.provider-avatar { width: 36px; height: 36px; border-radius: 8px; display: flex; align-items: center; justify-content: center; font-size: 16px; font-weight: 700; color: #fff; flex-shrink: 0; }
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
.provider-info { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.provider-name { font-weight: 500; color: var(--el-text-color-primary); }
.provider-key { font-size: 12px; color: var(--el-text-color-secondary); }
.action-buttons { display: flex; gap: 8px; justify-content: center; }
.empty-state { padding: 48px 0; text-align: center; }
.empty-state p { margin: 0 0 16px; color: var(--el-text-color-secondary); }
.form-tip { margin-top: 4px; font-size: 12px; color: var(--el-text-color-secondary); }
</style>
