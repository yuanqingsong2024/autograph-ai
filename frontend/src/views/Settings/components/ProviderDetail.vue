<template>
  <el-drawer
    v-model="visible"
    :title="`配置 ${provider?.display_name || '供应商'}`"
    size="600px"
    direction="rtl"
    destroy-on-close
  >
    <div v-if="provider" class="provider-detail">
      <!-- 供应商信息 -->
      <div class="detail-section">
        <h4 class="section-title">供应商信息</h4>
        <el-form :model="form" label-position="top" size="default">
          <el-form-item label="供应商名称">
            <el-input v-model="form.display_name" placeholder="供应商显示名称" />
          </el-form-item>
          
          <el-form-item label="API Key">
            <el-input
              v-model="form.api_key"
              type="password"
              show-password
              clearable
              :placeholder="provider.has_api_key ? '已配置（输入新值可更新）' : '请输入 API Key'"
            >
              <template #suffix>
                <el-tag v-if="provider.has_api_key" size="small" type="success" effect="plain">
                  已配置
                </el-tag>
              </template>
            </el-input>
          </el-form-item>

          <el-form-item v-if="provider.needs_secret_key" label="Secret Key">
            <el-input
              v-model="form.secret_key"
              type="password"
              show-password
              clearable
              placeholder="请输入 Secret Key"
            />
          </el-form-item>

          <el-form-item label="代理地址（可选）">
            <el-input
              v-model="form.base_url"
              clearable
              :placeholder="provider.base_url || '使用默认地址'"
            />
            <div class="field-hint">留空则使用官方地址，可填写代理地址</div>
          </el-form-item>
        </el-form>
      </div>

      <!-- 路由策略 -->
      <div class="detail-section">
        <h4 class="section-title">路由策略</h4>
        <el-form label-position="top" size="default">
          <el-form-item label="负载均衡策略">
            <el-radio-group v-model="form.routing_strategy">
              <el-radio value="simple-shuffle">轮询（推荐）</el-radio>
              <el-radio value="latency">延迟优先</el-radio>
              <el-radio value="cost">成本优先</el-radio>
            </el-radio-group>
          </el-form-item>

          <el-form-item>
            <el-checkbox v-model="form.fallback_enabled">
              启用故障转移
            </el-checkbox>
          </el-form-item>

          <el-form-item label="最大重试次数">
            <el-input-number
              v-model="form.max_retries"
              :min="1"
              :max="5"
            />
          </el-form-item>
        </el-form>
      </div>

      <!-- 操作按钮 -->
      <div class="detail-actions">
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSave">
          保存配置
        </el-button>
      </div>
    </div>
  </el-drawer>
</template>

<script setup lang="ts">
import { ref, reactive, watch, computed } from 'vue'

interface Provider {
  id: number
  display_name: string
  provider_key: string
  enabled: boolean
  is_default: boolean
  has_api_key: boolean
  needs_secret_key?: boolean
  base_url?: string
  routing_strategy?: string
  fallback_enabled?: boolean
  max_retries?: number
}

const props = defineProps<{
  modelValue: boolean
  provider: Provider | null
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  save: [id: number, data: Record<string, any>]
}>()

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val)
})

const saving = ref(false)

const form = reactive({
  display_name: '',
  api_key: '',
  secret_key: '',
  base_url: '',
  routing_strategy: 'simple-shuffle',
  fallback_enabled: true,
  max_retries: 3
})

// 监听 provider 变化，更新表单
watch(() => props.provider, (newProvider) => {
  if (newProvider) {
    form.display_name = newProvider.display_name || ''
    form.api_key = ''
    form.secret_key = ''
    form.base_url = newProvider.base_url || ''
    form.routing_strategy = newProvider.routing_strategy || 'simple-shuffle'
    form.fallback_enabled = newProvider.fallback_enabled ?? true
    form.max_retries = newProvider.max_retries || 3
  }
}, { immediate: true })

async function handleSave() {
  if (!props.provider) return
  
  saving.value = true
  try {
    emit('save', props.provider.id, {
      display_name: form.display_name,
      api_key: form.api_key || undefined,
      secret_key: form.secret_key || undefined,
      base_url: form.base_url || undefined,
      routing_strategy: form.routing_strategy,
      fallback_enabled: form.fallback_enabled,
      max_retries: form.max_retries
    })
    visible.value = false
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.provider-detail {
  display: flex;
  flex-direction: column;
  gap: 24px;
  height: 100%;
}

.detail-section {
  background: var(--el-fill-color-light, #f5f7fa);
  border-radius: var(--radius-sm, 8px);
  padding: 16px;
}

.section-title {
  margin: 0 0 16px;
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary, #303133);
}

.field-hint {
  font-size: 12px;
  color: var(--el-text-color-secondary, #909399);
  margin-top: 4px;
}

.detail-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding-top: 16px;
  border-top: 1px solid var(--el-border-color-lighter);
  margin-top: auto;
}

:deep(.el-form-item) {
  margin-bottom: 16px;
}

:deep(.el-form-item:last-child) {
  margin-bottom: 0;
}
</style>
