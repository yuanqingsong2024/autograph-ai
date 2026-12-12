<template>
  <div class="ai-provider-config">
    <div class="config-header">
      <div>
        <h2>AI 供应商</h2>
        <p>管理 AI 大模型配置，支持 OpenAI、Claude、通义千问等</p>
      </div>
      <el-button type="primary" @click="openAddDialog">
        <el-icon><Plus /></el-icon>
        添加供应商
      </el-button>
    </div>

    <div class="provider-grid">
      <!-- D-G9：空态此前只有一个「添加供应商」虚线卡片，用户不知道这里是干什么的、
           也不知道该选哪家。空态必须给一段说明文案 + 明确的下一步。 -->
      <div
        v-if="!loading && providers.length === 0"
        class="provider-empty"
        data-testid="provider-empty-hint"
      >
        <h3>还没有配置 AI 供应商</h3>
        <p>
          内容生成、SEO 优化、GEO 采样等功能都需要先接入一个可用的大模型。
          点右侧虚线卡片添加供应商，填入 API Key 后即可使用；常见选择是 OpenAI、
          Anthropic (Claude)、通义千问或 DeepSeek，本地部署可选 Ollama。
        </p>
      </div>
      <div
        v-for="p in providers"
        :key="p.id"
        class="provider-card"
        :class="{ disabled: !p.enabled }"
      >
        <div class="card-header">
          <div class="provider-icon" :class="'icon-' + p.provider_key">
            {{ p.display_name?.charAt(0) || '?' }}
          </div>
          <el-switch :model-value="p.enabled" size="small" @change="handleToggle(p.id, $event)" />
        </div>
        
        <div class="card-body">
          <h3>{{ p.display_name }}</h3>
          <p class="provider-type">{{ getLabel(p.provider_key) }}</p>
          <el-tag :type="p.has_api_key ? 'success' : 'warning'" size="small">
            {{ p.has_api_key ? 'API 已配置' : '未配置 API' }}
          </el-tag>
        </div>
        
        <div class="card-footer">
          <el-button size="small" @click="openConfigDialog(p)">
            {{ p.has_api_key ? '重新配置' : '配置' }}
          </el-button>
          <el-button v-if="p.can_delete" size="small" type="danger" plain @click="handleDelete(p)">
            删除
          </el-button>
        </div>
      </div>

      <div class="provider-card add-card" @click="openAddDialog">
        <el-icon><Plus /></el-icon>
        <span>添加供应商</span>
      </div>
    </div>

    <el-dialog v-model="configVisible" :title="isEdit ? '配置供应商' : '添加供应商'" width="480px" destroy-on-close>
      <el-form :model="form" label-position="top" :rules="rules" ref="formRef">
        <el-form-item label="供应商" prop="provider_key">
          <el-select v-if="!isEdit" v-model="form.provider_key" placeholder="选择供应商" style="width: 100%">
            <el-option-group label="国际">
              <el-option label="OpenAI" value="openai" />
              <el-option label="Anthropic (Claude)" value="anthropic" />
              <el-option label="Google Gemini" value="google" />
            </el-option-group>
            <el-option-group label="国内">
              <el-option label="通义千问" value="qwen" />
              <el-option label="文心一言" value="wenxin" />
              <el-option label="智谱 AI" value="zhipu" />
              <el-option label="月之暗面" value="moonshot" />
              <el-option label="DeepSeek" value="deepseek" />
            </el-option-group>
            <el-option-group label="其他">
              <el-option label="Azure OpenAI" value="azure" />
              <el-option label="Ollama (本地)" value="ollama" />
              <el-option label="自定义" value="custom" />
            </el-option-group>
          </el-select>
          <div v-else class="current-p"><el-icon><Connection /></el-icon>{{ getLabel(form.provider_key) }}</div>
        </el-form-item>

        <el-form-item label="显示名称" prop="display_name">
          <el-input v-model="form.display_name" placeholder="如：我的 OpenAI" />
        </el-form-item>

        <el-form-item label="API 地址">
          <el-input v-model="form.base_url" placeholder="留空使用官方地址" />
          <div class="hint">填写代理地址</div>
        </el-form-item>

        <el-form-item label="API Key" prop="api_key">
          <input
            v-model="form.api_key"
            type="text"
            autocomplete="off"
            autocorrect="off"
            autocapitalize="off"
            spellcheck="false"
            class="api-key-input"
            :placeholder="isEdit && form.has_api_key ? '已配置，输入新值可更新' : '输入 API Key'"
          />
        </el-form-item>

        <el-form-item v-if="form.provider_key === 'wenxin' || form.provider_key === 'azure'" label="Secret Key">
          <input
            v-model="form.secret_key"
            type="text"
            autocomplete="off"
            autocorrect="off"
            autocapitalize="off"
            spellcheck="false"
            class="api-key-input"
            placeholder="输入 Secret Key"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="configVisible = false">取消</el-button>
        <el-button type="primary" @click="submit" :loading="loading">{{ isEdit ? '保存' : '添加' }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import { Plus, Connection } from '@element-plus/icons-vue'
import { useAIProviders, type Provider } from '../composables/useAIProviders'

const { providers, loading, fetchProviders, createProvider, updateProviderKey, toggleProvider, deleteProvider } = useAIProviders()

const configVisible = ref(false)
const isEdit = ref(false)
const formRef = ref<FormInstance>()
const editingId = ref<number | null>(null)

const form = reactive({
  provider_key: '',
  display_name: '',
  base_url: '',
  api_key: '',
  secret_key: '',
  has_api_key: false,
})

const rules: FormRules = {
  provider_key: [{ required: true, message: '请选择', trigger: 'change' }],
  display_name: [{ required: true, message: '请输入名称', trigger: 'blur' }],
  api_key: [{ required: true, message: '请输入 API Key', trigger: 'blur' }],
}

function getLabel(key: string): string {
  const m: Record<string, string> = {
    openai: 'OpenAI', anthropic: 'Anthropic', google: 'Google Gemini',
    qwen: '通义千问', wenxin: '文心一言', zhipu: '智谱 AI',
    moonshot: '月之暗面', claude: 'Claude',
    azure: 'Azure', ollama: 'Ollama', custom: '自定义',
  }
  return m[key] || key
}

function openAddDialog() {
  isEdit.value = false
  editingId.value = null
  Object.assign(form, { provider_key: '', display_name: '', base_url: '', api_key: '', secret_key: '', has_api_key: false })
  configVisible.value = true
}

function openConfigDialog(p: Provider) {
  isEdit.value = true
  editingId.value = p.id
  form.provider_key = p.provider_key || String(p.id)
  form.display_name = (p as any).name || p.display_name || ''
  form.base_url = p.base_url || ''
  form.api_key = ''
  form.secret_key = ''
  form.has_api_key = p.has_api_key || false
  configVisible.value = true
}

async function handleToggle(id: number, enabled: boolean) {
  try { await toggleProvider(id, enabled) } catch (e: any) { ElMessage.error(e.message) }
}

async function handleDelete(p: Provider) {
  try {
    await ElMessageBox.confirm(`确定删除「${p.display_name}」吗？`, '删除', { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' })
    await deleteProvider(p.id)
    ElMessage.success('已删除')
  } catch {}
}

async function submit() {
  if (!formRef.value) return
  await formRef.value.validate(async valid => {
    if (!valid) return
    loading.value = true
    try {
      const data = { provider_key: form.provider_key, display_name: form.display_name, base_url: form.base_url || undefined, api_key: form.api_key || undefined, secret_key: form.secret_key || undefined }
      if (isEdit.value && editingId.value) {
        await updateProviderKey(editingId.value, data)
        ElMessage.success('配置已保存')
      } else {
        await createProvider(data)
        ElMessage.success('添加成功')
      }
      configVisible.value = false
      await fetchProviders()
    } catch (e: any) { ElMessage.error(e.message) } finally { loading.value = false }
  })
}

onMounted(() => fetchProviders())
</script>

<style scoped>
.ai-provider-config { padding: 0; }
.config-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }
.config-header h2 { margin: 0 0 4px; font-size: 18px; font-weight: 600; }
.config-header p { margin: 0; font-size: 13px; color: var(--el-text-color-secondary); }

.provider-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 16px; }
/* D-G9：空态说明块独占整行，与右侧「添加供应商」虚线卡片并排，不留大片空白 */
.provider-empty {
  grid-column: 1 / -1;
  padding: 20px 24px;
  border-radius: 12px;
  background: var(--el-fill-color-lighter);
  border: 1px solid var(--el-border-color-lighter);
}
.provider-empty h3 { margin: 0 0 8px; font-size: 15px; font-weight: 600; }
.provider-empty p { margin: 0; font-size: 13px; line-height: 1.7; color: var(--el-text-color-secondary); }
.provider-card { background: var(--el-bg-color); border: 1px solid var(--el-border-color-lighter); border-radius: 12px; padding: 16px; }
.provider-card:hover { border-color: var(--el-color-primary-light-5); }
.provider-card.disabled { opacity: 0.6; }
.add-card { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px; border-style: dashed; cursor: pointer; color: var(--el-text-color-secondary); min-height: 160px; }
.add-card:hover { color: var(--el-color-primary); border-color: var(--el-color-primary); }
.add-card .el-icon { font-size: 24px; }

.card-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.provider-icon { width: 44px; height: 44px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 18px; font-weight: 700; color: var(--el-color-white); }
.icon-openai { background: linear-gradient(135deg, #10a37f, #059669); }
.icon-anthropic { background: linear-gradient(135deg, #d97706, #b45309); }
.icon-google { background: linear-gradient(135deg, #ea4335, #c5221f); }
.icon-qwen { background: linear-gradient(135deg, #7c3aed, #6d28d9); }
.icon-wenxin { background: linear-gradient(135deg, #dc2626, #b91c1c); }
.icon-zhipu { background: linear-gradient(135deg, #059669, #047857); }
.icon-moonshot { background: linear-gradient(135deg, #0891b2, #0e7490); }
.icon-deepseek { background: linear-gradient(135deg, #2563eb, #1d4ed8); }
.icon-azure { background: linear-gradient(135deg, #0078d4, #005a9e); }
.icon-ollama, .icon-custom { background: linear-gradient(135deg, #6b7280, #4b5563); }

.card-body h3 { margin: 0 0 4px; font-size: 15px; font-weight: 600; }
.provider-type { margin: 0 0 8px; font-size: 12px; color: var(--el-text-color-secondary); }
.card-footer { display: flex; gap: 8px; margin-top: 12px; }
.card-footer .el-button { flex: 1; }

.current-p { display: flex; align-items: center; gap: 8px; padding: 8px 12px; background: var(--el-fill-color-light); border-radius: 8px; }
.hint { margin-top: 4px; font-size: 12px; color: var(--el-text-color-secondary); }

/* API Key 输入框样式，防止浏览器密码自动填充 */
.api-key-input {
  width: 100%;
  padding: 10px 12px;
  font-size: 14px;
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  background: var(--el-bg-color);
  color: var(--el-text-color-primary);
  outline: none;
  transition: border-color 0.2s;
  box-sizing: border-box;
}
.api-key-input:focus {
  border-color: var(--el-color-primary);
}
.api-key-input::placeholder {
  color: var(--el-text-color-placeholder);
}
</style>
