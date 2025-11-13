<template>
  <div class="ai-model-manager">
    <!-- 模型列表 -->
    <el-card class="models-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <div class="header-left">
            <el-icon class="header-icon"><Setting /></el-icon>
            <span class="header-title">AI模型配置</span>
          </div>
          <el-button type="primary" @click="showAddDialog">
            <el-icon><Plus /></el-icon>
            添加模型
          </el-button>
        </div>
      </template>
      
      <el-table 
        :data="models" 
        v-loading="loading"
        element-loading-text="加载模型列表中..."
        stripe
        style="width: 100%"
        :empty-text="loading ? '加载中...' : '暂无数据'"
      >
        <el-table-column prop="display_name" label="模型名称" min-width="150" />
        <el-table-column prop="provider" label="提供商" width="120">
          <template #default="{ row }">
            <el-tag type="info">{{ getProviderLabel(row.provider) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="model_type" label="模型类型" min-width="150" />
        <el-table-column label="状态" width="180">
          <template #default="{ row }">
            <div class="status-tags">
              <el-tag v-if="row.is_default" type="success" size="small" effect="dark">
                <el-icon><Check /></el-icon>
                默认
              </el-tag>
              <el-tag 
                :type="row.is_enabled ? 'success' : 'info'" 
                size="small"
                :effect="row.is_enabled ? 'light' : 'plain'"
              >
                {{ row.is_enabled ? '启用' : '禁用' }}
              </el-tag>
              <el-tag 
                v-if="row.is_available !== undefined"
                :type="row.is_available ? 'success' : 'danger'" 
                size="small"
                effect="plain"
              >
                {{ row.is_available ? '可用' : '不可用' }}
              </el-tag>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="300" fixed="right">
          <template #default="{ row }">
            <div class="action-buttons">
              <el-tooltip content="测试模型连接" placement="top">
                <el-button 
                  size="small" 
                  @click="testModel(row.model_name)"
                  :loading="testingModels[row.model_name]"
                >
                  测试
                </el-button>
              </el-tooltip>
              <el-tooltip content="编辑模型配置" placement="top">
                <el-button 
                  size="small" 
                  @click="editModel(row)"
                >
                  编辑
                </el-button>
              </el-tooltip>
              <el-tooltip 
                v-if="!row.is_default"
                content="设置为默认模型" 
                placement="top"
              >
                <el-button 
                  size="small" 
                  type="primary"
                  @click="setDefault(row.model_name)"
                >
                  设为默认
                </el-button>
              </el-tooltip>
              <el-tooltip 
                :content="row.is_default ? '默认模型不能删除' : '删除此模型'" 
                placement="top"
              >
                <span>
                  <el-button 
                    size="small" 
                    type="danger"
                    :disabled="row.is_default"
                    @click="deleteModel(row)"
                  >
                    删除
                  </el-button>
                </span>
              </el-tooltip>
            </div>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 空状态 -->
    <el-empty 
      v-if="!loading && (!models || models.length === 0)" 
      description="暂无AI模型配置"
      class="empty-state"
    >
      <el-button type="primary" @click="showAddDialog">添加第一个模型</el-button>
    </el-empty>

    <!-- 添加/编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogTitle"
      width="700px"
      :close-on-click-modal="false"
      class="model-dialog"
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="rules"
        label-position="top"
        class="model-form"
      >
        <!-- 基本信息 -->
        <div class="form-section">
          <div class="section-title">基本信息</div>
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="提供商" prop="provider">
                <el-select 
                  v-model="formData.provider" 
                  :disabled="isEdit"
                  placeholder="请选择AI服务商"
                  style="width: 100%"
                  @change="onProviderChange"
                >
                  <el-option label="通义千问" value="qwen" />
                  <el-option label="文心一言" value="wenxin" />
                  <el-option label="智谱AI" value="zhipu" />
                  <el-option label="OpenAI" value="openai" />
                  <el-option label="自定义" value="custom" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="模型名称" prop="model_name">
                <el-input 
                  v-model="formData.model_name" 
                  :disabled="isEdit"
                  placeholder="例如: qwen-turbo"
                />
              </el-form-item>
            </el-col>
          </el-row>

          <el-form-item label="显示名称" prop="display_name">
            <el-input 
              v-model="formData.display_name" 
              placeholder="例如: 通义千问 Turbo"
            />
          </el-form-item>
        </div>

        <!-- API配置 -->
        <div class="form-section">
          <div class="section-title">API配置</div>
          <el-form-item label="API密钥" prop="api_key">
            <el-input 
              v-model="formData.api_key" 
              type="password" 
              placeholder="请输入API密钥"
              show-password
            />
          </el-form-item>

          <el-form-item 
            v-if="formData.provider === 'wenxin'" 
            label="Secret密钥" 
            prop="secret_key"
          >
            <el-input 
              v-model="formData.secret_key" 
              type="password" 
              placeholder="请输入Secret密钥"
              show-password
            />
          </el-form-item>

          <el-form-item label="API端点 (可选)">
            <el-input 
              v-model="formData.base_url" 
              placeholder="留空使用默认端点"
            />
          </el-form-item>
        </div>

        <!-- 模型参数 -->
        <div class="form-section">
          <div class="section-title">模型参数</div>
          <el-row :gutter="20">
            <el-col :span="8">
              <el-form-item label="模型类型" prop="model_type">
                <el-input 
                  v-model="formData.model_type" 
                  placeholder="例如: qwen-turbo"
                />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="最大令牌数">
                <el-input-number 
                  v-model="formData.max_tokens" 
                  :min="1" 
                  :max="8000"
                  :step="100"
                  style="width: 100%"
                />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="温度">
                <el-input-number 
                  v-model="formData.temperature" 
                  :min="0" 
                  :max="2"
                  :step="0.1"
                  :precision="1"
                  style="width: 100%"
                />
              </el-form-item>
            </el-col>
          </el-row>

          <el-form-item label="成本 (每1K令牌)">
            <el-input-number 
              v-model="formData.cost_per_1k_tokens" 
              :min="0" 
              :step="0.001"
              :precision="3"
              style="width: 100%"
            />
          </el-form-item>
        </div>

        <!-- 模型选项 -->
        <div class="form-section">
          <div class="section-title">模型选项</div>
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item>
                <el-checkbox v-model="formData.is_enabled">
                  启用此模型
                </el-checkbox>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item>
                <el-checkbox v-model="formData.is_default">
                  设为默认模型
                </el-checkbox>
              </el-form-item>
            </el-col>
          </el-row>
        </div>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="dialogVisible = false">取消</el-button>
          <el-button 
            type="primary" 
            @click="testCurrentModel" 
            :loading="testingCurrent"
          >
            测试连接
          </el-button>
          <el-button 
            type="success" 
            @click="submitForm" 
            :loading="submitting"
          >
            确认
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Setting, Plus, Check } from '@element-plus/icons-vue'
import api from '@/api'

// 响应式数据
const models = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const dialogTitle = ref('添加AI模型')
const isEdit = ref(false)
const submitting = ref(false)
const testingCurrent = ref(false)
const testingModels = ref({})
const formRef = ref(null)

// 表单数据
const formData = reactive({
  model_name: '',
  display_name: '',
  provider: 'qwen',
  api_key: '',
  secret_key: '',
  base_url: '',
  model_type: '',
  max_tokens: 2000,
  temperature: 0.7,
  cost_per_1k_tokens: 0.0,
  is_default: false,
  is_enabled: true
})

// 表单验证规则
const rules = {
  provider: [
    { required: true, message: '请选择AI服务商', trigger: 'change' }
  ],
  model_name: [
    { required: true, message: '请输入模型名称', trigger: 'blur' },
    { min: 1, max: 100, message: '长度在 1 到 100 个字符', trigger: 'blur' },
    { 
      pattern: /^[a-zA-Z0-9_-]+$/, 
      message: '只能包含字母、数字、下划线和连字符', 
      trigger: 'blur' 
    }
  ],
  display_name: [
    { required: true, message: '请输入显示名称', trigger: 'blur' },
    { min: 1, max: 200, message: '长度在 1 到 200 个字符', trigger: 'blur' }
  ],
  api_key: [
    { required: true, message: '请输入API密钥', trigger: 'blur' },
    { min: 10, message: 'API密钥长度至少10个字符', trigger: 'blur' }
  ],
  model_type: [
    { required: true, message: '请输入模型类型', trigger: 'blur' },
    { min: 1, max: 50, message: '长度在 1 到 50 个字符', trigger: 'blur' }
  ]
}

// 获取提供商标签
const getProviderLabel = (provider) => {
  const labels = {
    qwen: '通义千问',
    wenxin: '文心一言',
    zhipu: '智谱AI',
    openai: 'OpenAI',
    custom: '自定义'
  }
  return labels[provider] || provider
}

// 加载模型列表
const loadModels = async () => {
  loading.value = true
  try {
    const res = await api.aiModels.getModels()
    if (res.success && res.data && res.data.models) {
      models.value = res.data.models
    } else {
      models.value = []
    }
  } catch (error) {
    console.error('加载模型列表失败:', error)
    const errorMsg = error.response?.data?.message || error.message || '加载模型列表失败'
    ElMessage({
      message: errorMsg,
      type: 'error',
      duration: 5000,
      showClose: true
    })
    models.value = []
  } finally {
    loading.value = false
  }
}

// 显示添加对话框
const showAddDialog = () => {
  isEdit.value = false
  dialogTitle.value = '添加AI模型'
  resetForm()
  dialogVisible.value = true
}

// 编辑模型
const editModel = (model) => {
  isEdit.value = true
  dialogTitle.value = '编辑AI模型'
  Object.assign(formData, {
    model_name: model.model_name,
    display_name: model.display_name,
    provider: model.provider,
    api_key: '', // 不显示原密钥
    secret_key: '',
    base_url: model.base_url || '',
    model_type: model.model_type,
    max_tokens: model.max_tokens,
    temperature: model.temperature,
    cost_per_1k_tokens: model.cost_per_1k_tokens,
    is_default: model.is_default,
    is_enabled: model.is_enabled
  })
  dialogVisible.value = true
}

// 重置表单
const resetForm = () => {
  Object.assign(formData, {
    model_name: '',
    display_name: '',
    provider: 'qwen',
    api_key: '',
    secret_key: '',
    base_url: '',
    model_type: '',
    max_tokens: 2000,
    temperature: 0.7,
    cost_per_1k_tokens: 0.0,
    is_default: false,
    is_enabled: true
  })
  if (formRef.value) {
    formRef.value.clearValidate()
  }
}

// 提供商变更处理
const onProviderChange = (provider) => {
  // 根据提供商设置默认值
  if (provider === 'qwen') {
    formData.model_type = 'qwen-turbo'
  } else if (provider === 'wenxin') {
    formData.model_type = 'ernie-bot-turbo'
  } else if (provider === 'zhipu') {
    formData.model_type = 'glm-4'
  } else if (provider === 'openai') {
    formData.model_type = 'gpt-3.5-turbo'
  }
}

// 提交表单
const submitForm = async () => {
  if (!formRef.value) return
  
  try {
    await formRef.value.validate()
  } catch (error) {
    ElMessage.warning('请完善表单信息')
    return
  }
  
  submitting.value = true
  try {
    // 准备提交数据
    const submitData = { ...formData }
    
    // 如果是编辑且密钥为空，不提交密钥字段
    if (isEdit.value && !submitData.api_key) {
      delete submitData.api_key
    }
    if (isEdit.value && !submitData.secret_key) {
      delete submitData.secret_key
    }
    
    if (isEdit.value) {
      await api.aiModels.updateModel(formData.model_name, submitData)
      ElMessage({
        message: '模型更新成功',
        type: 'success',
        duration: 3000
      })
    } else {
      await api.aiModels.createModel(submitData)
      ElMessage({
        message: '模型添加成功',
        type: 'success',
        duration: 3000
      })
    }
    
    dialogVisible.value = false
    await loadModels()
  } catch (error) {
    console.error('保存模型失败:', error)
    const errorMsg = error.response?.data?.message || error.message || '操作失败'
    ElMessage({
      message: errorMsg,
      type: 'error',
      duration: 5000,
      showClose: true
    })
  } finally {
    submitting.value = false
  }
}

// 删除模型
const deleteModel = async (model) => {
  if (model.is_default) {
    ElMessage({
      message: '无法删除默认模型，请先设置其他模型为默认',
      type: 'warning',
      duration: 4000,
      showClose: true
    })
    return
  }
  
  try {
    await ElMessageBox.confirm(
      `确定要删除模型"${model.display_name}"吗？此操作不可恢复。`,
      '删除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
        dangerouslyUseHTMLString: false
      }
    )
    
    await api.aiModels.deleteModel(model.model_name)
    ElMessage({
      message: '模型删除成功',
      type: 'success',
      duration: 3000
    })
    await loadModels()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除模型失败:', error)
      const errorMsg = error.response?.data?.message || error.message || '删除失败'
      ElMessage({
        message: errorMsg,
        type: 'error',
        duration: 5000,
        showClose: true
      })
    }
  }
}

// 设置默认模型
const setDefault = async (modelName) => {
  try {
    await api.aiModels.setDefaultModel(modelName)
    ElMessage({
      message: '默认模型设置成功',
      type: 'success',
      duration: 3000
    })
    await loadModels()
  } catch (error) {
    console.error('设置默认模型失败:', error)
    const errorMsg = error.response?.data?.message || error.message || '设置失败'
    ElMessage({
      message: errorMsg,
      type: 'error',
      duration: 5000,
      showClose: true
    })
  }
}

// 测试模型连接
const testModel = async (modelName) => {
  testingModels.value[modelName] = true
  try {
    const res = await api.aiModels.testModel(modelName)
    if (res.success && res.data && res.data.is_available) {
      const responseTime = res.data.response_time?.toFixed(2) || '未知'
      ElMessage({
        message: `连接测试成功 (响应时间: ${responseTime}s)`,
        type: 'success',
        duration: 3000
      })
    } else {
      const errorMsg = res.data?.message || '连接测试失败'
      ElMessage({
        message: errorMsg,
        type: 'error',
        duration: 5000,
        showClose: true
      })
    }
  } catch (error) {
    console.error('测试连接失败:', error)
    const errorMsg = error.response?.data?.message || error.message || '测试失败'
    ElMessage({
      message: errorMsg,
      type: 'error',
      duration: 5000,
      showClose: true
    })
  } finally {
    testingModels.value[modelName] = false
  }
}

// 测试当前编辑的模型
const testCurrentModel = async () => {
  if (!formRef.value) return
  
  try {
    await formRef.value.validate()
  } catch (error) {
    ElMessage({
      message: '请先完善表单信息',
      type: 'warning',
      duration: 3000
    })
    return
  }
  
  testingCurrent.value = true
  try {
    // 如果是新建模型，需要先创建临时测试
    // 这里简化处理，直接提示用户先保存
    if (!isEdit.value) {
      ElMessage({
        message: '请先保存模型后再测试连接',
        type: 'info',
        duration: 3000
      })
      testingCurrent.value = false
      return
    }
    
    const res = await api.aiModels.testModel(formData.model_name)
    if (res.success && res.data && res.data.is_available) {
      const responseTime = res.data.response_time?.toFixed(2) || '未知'
      ElMessage({
        message: `连接测试成功 (响应时间: ${responseTime}s)`,
        type: 'success',
        duration: 3000
      })
    } else {
      const errorMsg = res.data?.message || '连接测试失败'
      ElMessage({
        message: errorMsg,
        type: 'error',
        duration: 5000,
        showClose: true
      })
    }
  } catch (error) {
    console.error('测试连接失败:', error)
    const errorMsg = error.response?.data?.message || error.message || '测试失败'
    ElMessage({
      message: errorMsg,
      type: 'error',
      duration: 5000,
      showClose: true
    })
  } finally {
    testingCurrent.value = false
  }
}

// 组件挂载时加载数据
onMounted(() => {
  loadModels()
})
</script>

<style scoped>
.ai-model-manager {
  width: 100%;
}

.models-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-icon {
  font-size: 18px;
  color: var(--el-color-primary);
}

.header-title {
  font-size: 16px;
  font-weight: 600;
}

.status-tags {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}

.action-buttons {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}

.empty-state {
  padding: 40px 0;
}

.model-dialog :deep(.el-dialog__body) {
  padding: 20px 30px;
}

.model-form {
  max-height: 60vh;
  overflow-y: auto;
}

.form-section {
  margin-bottom: 24px;
  padding-bottom: 24px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.form-section:last-child {
  border-bottom: none;
  margin-bottom: 0;
  padding-bottom: 0;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  margin-bottom: 16px;
  padding-left: 8px;
  border-left: 3px solid var(--el-color-primary);
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

/* 表格行悬停效果 */
:deep(.el-table__row) {
  transition: all 0.3s ease;
}

:deep(.el-table__row:hover) {
  background-color: var(--el-fill-color-light);
}

/* 按钮禁用状态样式 */
.action-buttons .el-button:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

/* 状态标签间距 */
.status-tags .el-tag {
  margin-right: 4px;
}

.status-tags .el-tag:last-child {
  margin-right: 0;
}

/* 加载状态优化 */
:deep(.el-loading-mask) {
  background-color: rgba(255, 255, 255, 0.8);
}

/* 表单项间距优化 */
.model-form .el-form-item {
  margin-bottom: 18px;
}

/* 对话框标题样式 */
:deep(.el-dialog__header) {
  border-bottom: 1px solid var(--el-border-color-lighter);
  padding: 20px 30px;
}

:deep(.el-dialog__title) {
  font-size: 18px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

/* 对话框底部样式 */
:deep(.el-dialog__footer) {
  border-top: 1px solid var(--el-border-color-lighter);
  padding: 15px 30px;
}

/* 暗色主题适配 */
.dark .models-card {
  background-color: var(--el-bg-color);
}

.dark .section-title {
  color: var(--el-text-color-primary);
}

.dark :deep(.el-table__row:hover) {
  background-color: var(--el-fill-color-dark);
}

.dark :deep(.el-loading-mask) {
  background-color: rgba(0, 0, 0, 0.8);
}

/* 响应式设计 */
@media (max-width: 768px) {
  .action-buttons {
    flex-direction: column;
    align-items: stretch;
  }
  
  .action-buttons .el-button {
    width: 100%;
    margin-bottom: 4px;
  }
  
  .card-header {
    flex-direction: column;
    gap: 12px;
  }
  
  .card-header .el-button {
    width: 100%;
  }
}
</style>
