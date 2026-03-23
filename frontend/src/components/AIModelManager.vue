<template>
  <div class="ai-model-manager">
    <!-- 统一配置头部 -->
    <div class="settings-config-header">
      <div class="config-header-left">
        <div class="config-header-icon">🤖</div>
        <div class="config-header-info">
          <h3 class="config-header-title">AI模型配置</h3>
          <p class="config-header-subtitle">
            管理AI模型的增删改查、测试连接和默认模型设置
          </p>
        </div>
      </div>
      <div class="config-header-actions">
        <el-button type="primary" @click="showAddDialog">
          <el-icon><Plus /></el-icon>
          添加模型
        </el-button>
      </div>
    </div>

    <!-- 模型列表 -->
    <el-card class="models-card" shadow="hover">
      <el-table
        v-loading="loading"
        :data="models"
        element-loading-text="加载模型列表中..."
        size="default"
        style="width: 100%"
        :empty-text="loading ? '加载中...' : '暂无数据'"
        :show-overflow-tooltip="false"
      >
        <el-table-column prop="display_name" label="模型名称" min-width="200">
          <template #default="{ row }">
            <div class="model-name-cell">
              <el-icon
                v-if="row.is_default"
                class="default-icon"
                :style="{ color: 'var(--el-color-success)' }"
                ><StarFilled
              /></el-icon>
              <span class="model-name-text">{{ row.display_name }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="provider" label="提供商" width="120">
          <template #default="{ row }">
            <el-tag :type="getProviderTagType(row.provider)" size="small">
              {{ getProviderLabel(row.provider) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="model_type" label="模型类型" min-width="150">
          <template #default="{ row }">
            <span class="model-type-text">{{ row.model_type }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="140">
          <template #default="{ row }">
            <div class="status-tags">
              <el-tag
                v-if="row.is_default"
                type="success"
                size="small"
                effect="dark"
              >
                默认
              </el-tag>
              <el-tag :type="row.is_enabled ? 'success' : 'info'" size="small">
                {{ row.is_enabled ? "启用" : "禁用" }}
              </el-tag>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="110" fixed="right">
          <template #default="{ row }">
            <div class="table-action-buttons">
              <div class="button-row">
                <el-button
                  size="small"
                  :icon="Connection"
                  circle
                  plain
                  :loading="testingModels[row.model_name]"
                  title="测试连接"
                  @click.stop="testModel(row.model_name)"
                />
                <el-button
                  size="small"
                  :icon="Edit"
                  circle
                  plain
                  title="编辑"
                  @click.stop="editModel(row)"
                />
              </div>
              <div class="button-row">
                <el-button
                  v-if="!row.is_default"
                  size="small"
                  :icon="Star"
                  circle
                  plain
                  type="warning"
                  title="设为默认"
                  @click.stop="setDefault(row.model_name)"
                />
                <el-button
                  size="small"
                  :icon="Delete"
                  circle
                  plain
                  type="danger"
                  :disabled="row.is_default"
                  :title="row.is_default ? '默认模型不能删除' : '删除'"
                  @click.stop="deleteModel(row)"
                />
              </div>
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
      <el-button type="primary" @click="showAddDialog"
        >添加第一个模型</el-button
      >
    </el-empty>

    <!-- 添加/编辑对话框 - 紧凑多列布局 -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogTitle"
      width="680px"
      :close-on-click-modal="false"
      :close-on-press-escape="true"
      class="model-dialog"
      top="8vh"
      @close="handleDialogClose"
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="rules"
        label-position="top"
        class="model-form"
        autocomplete="off"
        @submit.prevent
      >
        <!-- 隐藏的假输入框,防止浏览器密码保存提示 -->
        <input type="text" style="display: none" autocomplete="username" />
        <input
          type="password"
          style="display: none"
          autocomplete="new-password"
        />

        <!-- 基本信息 - 2列布局 -->
        <div class="form-section">
          <div class="section-title">
            基本信息
            <el-tooltip content="配置AI模型的基本标识信息" placement="top">
              <el-icon class="help-icon"><QuestionFilled /></el-icon>
            </el-tooltip>
          </div>
          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item prop="provider">
                <template #label>
                  <span class="form-label-with-help">
                    提供商
                    <el-tooltip
                      content="选择AI服务提供商，不同提供商有不同的API接口和计费方式"
                      placement="top"
                    >
                      <el-icon class="label-help-icon"
                        ><QuestionFilled
                      /></el-icon>
                    </el-tooltip>
                  </span>
                </template>
                <el-select
                  v-model="formData.provider"
                  :disabled="isEdit"
                  placeholder="请选择AI服务商"
                  style="width: 100%"
                  filterable
                  @change="onProviderChange"
                >
                  <el-option-group label="国内主流">
                    <el-option label="通义千问 (Qwen)" value="qwen" />
                    <el-option label="文心一言 (ERNIE)" value="wenxin" />
                    <el-option label="智谱AI (GLM)" value="zhipu" />
                    <el-option label="火山引擎 (豆包)" value="doubao" />
                    <el-option label="DeepSeek" value="deepseek" />
                    <el-option label="月之暗面 (Kimi)" value="moonshot" />
                    <el-option label="百川智能 (Baichuan)" value="baichuan" />
                    <el-option label="MiniMax" value="minimax" />
                  </el-option-group>
                  <el-option-group label="国际主流">
                    <el-option label="OpenAI (GPT)" value="openai" />
                    <el-option label="Anthropic (Claude)" value="anthropic" />
                    <el-option label="Google (Gemini)" value="google" />
                    <el-option label="Meta (Llama)" value="meta" />
                    <el-option label="Mistral AI" value="mistral" />
                    <el-option label="Cohere" value="cohere" />
                  </el-option-group>
                  <el-option-group label="其他">
                    <el-option label="自定义" value="custom" />
                  </el-option-group>
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item prop="model_name">
                <template #label>
                  <span class="form-label-with-help">
                    模型名称
                    <el-tooltip
                      content="模型的唯一标识符，用于API调用时识别模型"
                      placement="top"
                    >
                      <el-icon class="label-help-icon"
                        ><QuestionFilled
                      /></el-icon>
                    </el-tooltip>
                  </span>
                </template>
                <el-input
                  v-model="formData.model_name"
                  :disabled="isEdit"
                  placeholder="例如: qwen-turbo"
                  autocomplete="off"
                />
              </el-form-item>
            </el-col>
          </el-row>

          <!-- 平台快捷信息条 -->
          <div
            v-if="currentPlatformInfo && formData.provider !== 'custom'"
            class="platform-quick-info"
          >
            <div class="quick-info-content">
              <span class="quick-info-desc">{{
                currentPlatformInfo.description
              }}</span>
            </div>
            <div class="quick-info-links">
              <a
                v-if="currentPlatformInfo.officialWebsite"
                :href="currentPlatformInfo.officialWebsite"
                target="_blank"
                rel="noopener noreferrer"
                class="quick-link"
                @click.stop
              >
                <el-icon><Link /></el-icon>
                官网
              </a>
              <a
                v-if="currentPlatformInfo.apiKeyUrl"
                :href="currentPlatformInfo.apiKeyUrl"
                target="_blank"
                rel="noopener noreferrer"
                class="quick-link primary"
                @click.stop
              >
                <el-icon><Key /></el-icon>
                获取密钥
              </a>
              <a
                v-if="currentPlatformInfo.documentationUrl"
                :href="currentPlatformInfo.documentationUrl"
                target="_blank"
                rel="noopener noreferrer"
                class="quick-link"
                @click.stop
              >
                <el-icon><Document /></el-icon>
                文档
              </a>
            </div>
          </div>

          <el-form-item prop="display_name">
            <template #label>
              <span class="form-label-with-help">
                显示名称
                <el-tooltip
                  content="在界面上显示的友好名称，便于识别和选择"
                  placement="top"
                >
                  <el-icon class="label-help-icon"><QuestionFilled /></el-icon>
                </el-tooltip>
              </span>
            </template>
            <el-input
              v-model="formData.display_name"
              placeholder="例如: 通义千问 Turbo"
              clearable
              autocomplete="off"
            >
              <template #suffix>
                <el-tooltip
                  content="根据提供商和模型自动生成显示名称"
                  placement="top"
                >
                  <el-button
                    link
                    type="primary"
                    :disabled="!formData.provider || !formData.model_type"
                    @click="autoGenerateDisplayName"
                  >
                    <el-icon><MagicStick /></el-icon>
                  </el-button>
                </el-tooltip>
              </template>
            </el-input>
          </el-form-item>
        </div>

        <!-- API配置 - 紧凑排列 -->
        <div class="form-section">
          <div class="section-title">
            API配置
            <el-tooltip
              content="配置与AI服务商通信所需的认证信息"
              placement="top"
            >
              <el-icon class="help-icon"><QuestionFilled /></el-icon>
            </el-tooltip>
          </div>

          <!-- API密钥行 - 文心一言时与Secret密钥并排 -->
          <el-row :gutter="16">
            <el-col :span="formData.provider === 'wenxin' ? 12 : 24">
              <el-form-item prop="api_key">
                <template #label>
                  <span class="form-label-with-help">
                    API密钥
                    <el-tooltip
                      content="从AI服务商控制台获取的API密钥，用于身份验证"
                      placement="top"
                    >
                      <el-icon class="label-help-icon"
                        ><QuestionFilled
                      /></el-icon>
                    </el-tooltip>
                  </span>
                </template>
                <el-input
                  v-model="formData.api_key"
                  type="password"
                  :placeholder="isEdit ? '留空保持原密钥不变' : '请输入API密钥'"
                  show-password
                  autocomplete="off"
                  readonly
                  @focus="$event.target.removeAttribute('readonly')"
                >
                  <template v-if="isEdit && !formData.api_key" #append>
                    <el-button
                      :icon="View"
                      :loading="loadingApiKey"
                      title="查看已保存的密钥"
                      @click="loadSavedApiKey"
                    >
                      查看
                    </el-button>
                  </template>
                </el-input>
              </el-form-item>
            </el-col>

            <!-- Secret密钥 - 仅文心一言显示，与API密钥并排 -->
            <el-col v-if="formData.provider === 'wenxin'" :span="12">
              <el-form-item prop="secret_key">
                <template #label>
                  <span class="form-label-with-help">
                    Secret密钥
                    <el-tooltip
                      content="文心一言特有的Secret Key，与API Key配合使用"
                      placement="top"
                    >
                      <el-icon class="label-help-icon"
                        ><QuestionFilled
                      /></el-icon>
                    </el-tooltip>
                  </span>
                </template>
                <el-input
                  v-model="formData.secret_key"
                  type="password"
                  :placeholder="
                    isEdit ? '留空保持原密钥不变' : '请输入Secret密钥'
                  "
                  show-password
                  autocomplete="off"
                  readonly
                  @focus="$event.target.removeAttribute('readonly')"
                >
                  <template v-if="isEdit && !formData.secret_key" #append>
                    <el-button
                      :icon="View"
                      :loading="loadingSecretKey"
                      title="查看已保存的密钥"
                      @click="loadSavedSecretKey"
                    >
                      查看
                    </el-button>
                  </template>
                </el-input>
              </el-form-item>
            </el-col>
          </el-row>

          <!-- 编辑模式提示 - 放在密钥行下方 -->
          <div v-if="isEdit" class="form-hint api-hint">
            <el-icon><InfoFilled /></el-icon>
            <span>编辑时留空表示保持原密钥不变</span>
          </div>

          <el-form-item class="api-endpoint-item">
            <template #label>
              <span class="form-label-with-help">
                API端点 (可选)
                <el-tooltip
                  content="自定义API端点地址，留空则使用服务商默认端点"
                  placement="top"
                >
                  <el-icon class="label-help-icon"><QuestionFilled /></el-icon>
                </el-tooltip>
              </span>
            </template>
            <el-input
              v-model="formData.base_url"
              placeholder="留空使用默认端点"
              autocomplete="off"
            />
          </el-form-item>
        </div>

        <!-- 模型参数 - 2列布局 -->
        <div class="form-section">
          <div class="section-title">
            模型参数
            <el-tooltip content="调整模型的生成行为和输出限制" placement="top">
              <el-icon class="help-icon"><QuestionFilled /></el-icon>
            </el-tooltip>
          </div>
          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item prop="model_type">
                <template #label>
                  <span class="form-label-with-help">
                    模型类型
                    <el-tooltip
                      content="具体的模型版本，如 qwen-turbo、gpt-4 等"
                      placement="top"
                    >
                      <el-icon class="label-help-icon"
                        ><QuestionFilled
                      /></el-icon>
                    </el-tooltip>
                  </span>
                </template>
                <el-input
                  v-model="formData.model_type"
                  placeholder="例如: qwen-turbo"
                  autocomplete="off"
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item>
                <template #label>
                  <span class="form-label-with-help">
                    最大令牌数
                    <el-tooltip
                      content="生成内容的最大长度限制，1个中文字约等于2个令牌"
                      placement="top"
                    >
                      <el-icon class="label-help-icon"
                        ><QuestionFilled
                      /></el-icon>
                    </el-tooltip>
                  </span>
                </template>
                <el-input-number
                  v-model="formData.max_tokens"
                  :min="1"
                  :max="8000"
                  :step="100"
                  style="width: 100%"
                  controls-position="right"
                />
              </el-form-item>
            </el-col>
          </el-row>
        </div>

        <!-- 高级选项 - 可折叠 -->
        <div class="form-section advanced-section">
          <el-collapse v-model="advancedExpanded">
            <el-collapse-item name="advanced">
              <template #title>
                <div class="section-title collapse-title">
                  <el-icon><Setting /></el-icon>
                  高级选项
                  <el-tooltip
                    content="温度、成本配置和平台详细信息"
                    placement="top"
                  >
                    <el-icon class="help-icon"><QuestionFilled /></el-icon>
                  </el-tooltip>
                </div>
              </template>

              <!-- 温度和成本配置 - 2列布局 -->
              <el-row :gutter="16">
                <el-col :span="12">
                  <el-form-item>
                    <template #label>
                      <span class="form-label-with-help">
                        温度
                        <el-tooltip
                          content="控制输出的随机性，0为确定性输出，2为最大随机性。大多数场景使用默认值0.7即可"
                          placement="top"
                        >
                          <el-icon class="label-help-icon"
                            ><QuestionFilled
                          /></el-icon>
                        </el-tooltip>
                      </span>
                    </template>
                    <el-input-number
                      v-model="formData.temperature"
                      :min="0"
                      :max="2"
                      :step="0.1"
                      :precision="1"
                      style="width: 100%"
                      controls-position="right"
                    />
                  </el-form-item>
                </el-col>
                <el-col :span="12">
                  <el-form-item class="cost-item">
                    <template #label>
                      <span class="form-label-with-help">
                        成本 (每1K令牌)
                        <el-tooltip
                          content="用于成本估算，设置每1000个令牌的费用（元）"
                          placement="top"
                        >
                          <el-icon class="label-help-icon"
                            ><QuestionFilled
                          /></el-icon>
                        </el-tooltip>
                      </span>
                    </template>
                    <div class="cost-input-wrapper">
                      <el-input-number
                        v-model="formData.cost_per_1k_tokens"
                        :min="0"
                        :step="0.001"
                        :precision="3"
                        style="width: 100%"
                        controls-position="right"
                      />
                      <span class="cost-unit">元</span>
                    </div>
                  </el-form-item>
                </el-col>
              </el-row>

              <!-- 平台信息面板 - 紧凑版 -->
              <PlatformInfoPanel
                v-if="formData.provider"
                :provider="formData.provider"
                :compact="true"
                class="platform-info-compact"
              />
            </el-collapse-item>
          </el-collapse>
        </div>

        <!-- 模型选项 - 2列布局 -->
        <div class="form-section options-section">
          <div class="section-title">
            模型选项
            <el-tooltip content="控制模型的启用状态和默认设置" placement="top">
              <el-icon class="help-icon"><QuestionFilled /></el-icon>
            </el-tooltip>
          </div>
          <el-row :gutter="16">
            <el-col :span="12">
              <el-tooltip
                content="禁用后该模型将不会出现在模型选择列表中"
                placement="top"
              >
                <el-checkbox v-model="formData.is_enabled">
                  启用此模型
                </el-checkbox>
              </el-tooltip>
            </el-col>
            <el-col :span="12">
              <el-tooltip
                content="设为默认后，新建内容时将自动选择此模型"
                placement="top"
              >
                <el-checkbox v-model="formData.is_default">
                  设为默认模型
                </el-checkbox>
              </el-tooltip>
            </el-col>
          </el-row>
        </div>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <div class="footer-left">
            <el-button size="default" @click="handleDialogClose">
              <el-icon style="margin-right: 4px"><Close /></el-icon>
              取消
            </el-button>
          </div>
          <div class="footer-right">
            <el-button
              type="primary"
              plain
              :loading="testingCurrent"
              size="default"
              @click="testCurrentModel"
            >
              <el-icon style="margin-right: 4px"><Connection /></el-icon>
              测试连接
            </el-button>
            <el-button
              type="success"
              :loading="submitting"
              size="default"
              @click="submitForm"
            >
              <el-icon style="margin-right: 4px"><Check /></el-icon>
              确认
            </el-button>
          </div>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import {
  Setting,
  Plus,
  Check,
  Close,
  Connection,
  MagicStick,
  Edit,
  Delete,
  Star,
  StarFilled,
  InfoFilled,
  Operation,
  WarningFilled,
  View,
  QuestionFilled,
  Link,
  Key,
  Document,
} from "@element-plus/icons-vue";
import PlatformInfoPanel from "@/components/PlatformInfoPanel.vue";
import { useAIModelManager } from "./AIModelManager/useAIModelManager";

const {
  // 响应式数据
  models,
  loading,
  dialogVisible,
  dialogTitle,
  isEdit,
  submitting,
  testingCurrent,
  testingModels,
  formRef,
  loadingApiKey,
  loadingSecretKey,
  advancedExpanded,
  formData,
  // Computed
  currentPlatformInfo,
  rules,
  // 工具函数
  getProviderLabel,
  getProviderTagType,
  // CRUD 操作
  showAddDialog,
  editModel,
  submitForm,
  deleteModel,
  setDefault,
  // 连接测试
  testModel,
  handleDialogClose,
  testCurrentModel,
  // 密钥加载
  loadSavedApiKey,
  loadSavedSecretKey,
  // 提供商处理
  onProviderChange,
} = useAIModelManager();
</script>
<style scoped>
.ai-model-manager {
  width: 100%;
}

.models-card {
  margin-bottom: 0;
}

/* 表格样式 - 紧凑优化 */
.models-card :deep(.el-table) {
  font-size: 13px;
}

.models-card :deep(.el-table__header th) {
  background-color: var(--el-fill-color-light);
  font-weight: 600;
  color: var(--el-text-color-primary);
  padding: 10px 0;
}

.models-card :deep(.el-table__body td) {
  padding: 16px 0;
}

.models-card :deep(.el-table__row) {
  transition: all 0.3s ease;
}

.models-card :deep(.el-table__row:hover) {
  background-color: var(--el-fill-color-lighter);
}

/* 完全隐藏所有滚动条 */
.models-card :deep(.el-table__body-wrapper) {
  overflow: hidden !important;
}

.models-card :deep(.el-table__body-wrapper)::-webkit-scrollbar {
  display: none !important;
  width: 0 !important;
  height: 0 !important;
}

.models-card :deep(.el-table) {
  overflow: hidden !important;
}

/* 操作列单元格允许溢出，避免悬停放大效果被裁剪 */
.models-card :deep(.el-table__fixed-right) {
  overflow: visible !important;
}

.models-card :deep(.el-table__fixed-right .el-table__body td) {
  overflow: visible !important;
}

.models-card :deep(.el-table__fixed-right .cell) {
  overflow: visible !important;
}

/* 表格操作按钮 - 两排布局 */
.table-action-buttons {
  display: flex;
  flex-direction: column;
  gap: 4px;
  opacity: 0.6;
  transition: opacity 0.3s ease;
  padding-top: 4px; /* 为悬停放大效果预留空间 */
  padding-bottom: 4px;
}

.models-card :deep(.el-table__row:hover) .table-action-buttons {
  opacity: 1;
}

.button-row {
  display: flex;
  gap: 4px;
  justify-content: center;
}

.table-action-buttons .el-button.is-circle {
  width: 26px;
  height: 26px;
  padding: 0;
  transition: all 0.3s ease;
}

.table-action-buttons .el-button.is-circle:hover {
  transform: translateY(-2px) scale(1.1);
  box-shadow: var(--el-box-shadow-light);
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

.model-name-cell {
  display: flex;
  align-items: center;
  gap: 6px;
}

.model-name-text {
  font-size: 13px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.model-type-text {
  font-size: 13px;
  color: var(--el-text-color-regular);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.default-icon {
  font-size: 14px;
  flex-shrink: 0;
}

.number-cell {
  font-family: "Monaco", "Menlo", "Consolas", monospace;
  font-size: 12px;
  color: var(--el-text-color-regular);
  font-weight: 500;
}

.status-tags {
  display: flex;
  gap: 4px;
  flex-wrap: nowrap;
  align-items: center;
}

.status-tags .el-tag {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: 12px;
  padding: 0 6px;
  height: 22px;
}

.action-buttons {
  display: flex;
  gap: 6px;
  flex-wrap: nowrap;
  justify-content: flex-start;
}

.action-buttons .el-button.is-circle {
  transition: all 0.3s ease;
}

.action-buttons .el-button.is-circle:hover {
  transform: translateY(-2px);
  box-shadow: var(--el-box-shadow-light);
}

.empty-state {
  padding: 40px 0;
}

/* 弹窗样式 - 紧凑多列布局，支持浅色/暗色主题 */
.model-dialog :deep(.el-dialog) {
  border-radius: 12px;
  overflow: visible;
  box-shadow: var(--el-box-shadow-dark);
  max-height: 84vh;
  display: flex;
  flex-direction: column;
  background-color: var(--el-bg-color);
}

/* 弹窗遮罩层主题适配 */
.model-dialog :deep(.el-overlay) {
  background-color: var(--el-overlay-color-lighter);
}

.model-dialog :deep(.el-dialog__body) {
  padding: 0;
  background-color: var(--el-bg-color);
  overflow-y: auto;
  flex: 1;
  min-height: 0;
}

/* 浅色主题下弹窗样式修复 */
.model-dialog :deep(.el-dialog__header) {
  flex-shrink: 0;
  background-color: var(--el-bg-color);
  border-bottom: 1px solid var(--el-border-color-lighter);
  padding: 16px 24px;
}

.model-dialog :deep(.el-dialog__footer) {
  flex-shrink: 0;
  background-color: var(--el-bg-color);
  border-top: 1px solid var(--el-border-color-lighter);
  padding: 16px 24px;
}

.model-form {
  padding: 16px 24px;
  box-sizing: border-box;
  background-color: var(--el-bg-color);
}

/* 表单提示样式 */
.form-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 4px;
  padding: 6px 10px;
  background-color: var(--el-color-info-light-9);
  border-left: 2px solid var(--el-color-info);
  border-radius: 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  line-height: 1.4;
}

.form-hint .el-icon {
  font-size: 13px;
  color: var(--el-color-info);
  flex-shrink: 0;
}

/* 表单分组样式 - 清晰的视觉分隔 */
.form-section {
  margin-bottom: 20px;
  padding: 16px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  background-color: var(--el-fill-color-lighter);
  transition: all 0.3s ease;
}

.form-section:hover {
  border-color: var(--el-border-color);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.form-section:last-child {
  margin-bottom: 0;
}

/* 分组标题样式 - 增强视觉层次 */
.section-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  margin-bottom: 16px;
  padding: 8px 12px;
  padding-left: 12px;
  border-left: 3px solid var(--el-color-primary);
  background-color: var(--el-bg-color);
  border-radius: 0 6px 6px 0;
  display: flex;
  align-items: center;
  gap: 8px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
}

/* 高级选项折叠样式 */
.advanced-section {
  margin-bottom: 20px;
  padding: 0;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  background-color: var(--el-fill-color-lighter);
  overflow: hidden;
}

.advanced-section:hover {
  border-color: var(--el-border-color);
}

.advanced-section :deep(.el-collapse) {
  border: none;
}

.advanced-section :deep(.el-collapse-item__header) {
  background-color: transparent;
  border: none;
  padding: 12px 16px;
  height: auto;
  line-height: 1.5;
  font-size: 14px;
}

.advanced-section :deep(.el-collapse-item__wrap) {
  border: none;
  background-color: transparent;
}

.advanced-section :deep(.el-collapse-item__content) {
  padding: 0 16px 16px 16px;
  background-color: transparent;
}

.advanced-section :deep(.el-collapse-item__arrow) {
  margin-right: 8px;
}

.collapse-title {
  margin-bottom: 0;
  cursor: pointer;
  padding: 0;
  border-left: none;
  background-color: transparent;
  box-shadow: none;
}

.collapse-title .el-icon {
  font-size: 16px;
  color: var(--el-color-primary);
}

/* 平台快捷信息条样式 */
.platform-quick-info {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 14px;
  margin-bottom: 14px;
  background: linear-gradient(
    135deg,
    var(--el-color-primary-light-9) 0%,
    var(--el-fill-color-light) 100%
  );
  border: 1px solid var(--el-border-color-lighter);
  border-left: 3px solid var(--el-color-primary);
  border-radius: 6px;
  transition: all 0.3s ease;
}

.platform-quick-info:hover {
  border-color: var(--el-color-primary-light-5);
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.1);
}

.quick-info-content {
  flex: 1;
  min-width: 0;
}

.quick-info-desc {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.quick-info-links {
  display: flex;
  gap: 6px;
  flex-shrink: 0;
}

.quick-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  font-size: 12px;
  color: var(--el-text-color-regular);
  background-color: var(--el-fill-color-blank);
  border: 1px solid var(--el-border-color);
  border-radius: 4px;
  text-decoration: none;
  transition: all 0.2s ease;
  white-space: nowrap;
}

.quick-link:hover {
  color: var(--el-color-primary);
  border-color: var(--el-color-primary);
  background-color: var(--el-color-primary-light-9);
}

.quick-link.primary {
  color: var(--el-color-white);
  background-color: var(--el-color-primary);
  border-color: var(--el-color-primary);
}

.quick-link.primary:hover {
  background-color: var(--el-color-primary-light-3);
  border-color: var(--el-color-primary-light-3);
}

.quick-link .el-icon {
  font-size: 12px;
}

/* 暗色主题 - 平台快捷信息条 */
.dark .platform-quick-info {
  background: linear-gradient(
    135deg,
    rgba(102, 126, 234, 0.1) 0%,
    var(--el-fill-color-dark) 100%
  );
  border-color: var(--el-border-color-darker);
}

.dark .platform-quick-info:hover {
  border-color: var(--el-color-primary);
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.15);
}

.dark .quick-info-desc {
  color: var(--el-text-color-secondary);
}

.dark .quick-link {
  background-color: var(--el-fill-color-dark);
  border-color: var(--el-border-color);
  color: var(--el-text-color-regular);
}

.dark .quick-link:hover {
  background-color: rgba(102, 126, 234, 0.15);
  border-color: var(--el-color-primary);
  color: var(--el-color-primary-light-3);
}

.dark .quick-link.primary {
  background-color: var(--el-color-primary);
  border-color: var(--el-color-primary);
  color: #ffffff;
}

.dark .quick-link.primary:hover {
  background-color: var(--el-color-primary-light-3);
  border-color: var(--el-color-primary-light-3);
}

/* 成本配置样式 */
.cost-item {
  margin-bottom: 12px;
}

.cost-input-wrapper {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
}

.cost-input-wrapper .el-input-number {
  flex: 1;
}

.cost-unit {
  font-size: 13px;
  color: var(--el-text-color-secondary);
  white-space: nowrap;
}

/* API配置区域紧凑样式 */
.api-hint {
  margin-bottom: 12px;
}

.api-endpoint-item {
  margin-top: 4px;
}

/* 平台信息面板紧凑版 - 在高级选项中使用 */
.platform-info-compact {
  margin-top: 8px;
}

/* 确保紧凑面板内的链接可点击 */
.platform-info-compact :deep(.compact-link) {
  pointer-events: auto;
  z-index: 1;
}

/* 选项区域样式 */
.options-section {
  margin-bottom: 0;
}

.options-section .el-checkbox {
  height: 36px;
  display: flex;
  align-items: center;
  padding: 0 8px;
  border-radius: 6px;
  transition: background-color 0.2s ease;
}

.options-section .el-checkbox:hover {
  background-color: var(--el-fill-color);
}

/* 弹窗底部按钮样式 - 一致的位置和间距 */
.dialog-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 4px 0;
}

.footer-left {
  display: flex;
  align-items: center;
}

.footer-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.dialog-footer .el-button {
  min-width: 100px;
  height: 36px;
  font-size: 14px;
  border-radius: 6px;
  transition: all 0.3s ease;
}

.dialog-footer .el-button:hover {
  transform: translateY(-1px);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.dialog-footer .el-button--success {
  min-width: 90px;
}

.dialog-footer .el-button--primary.is-plain {
  min-width: 110px;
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
  background-color: var(--el-mask-color);
}

/* 表单项间距优化 - 紧凑布局 */
.model-form .el-form-item {
  margin-bottom: 14px;
}

.model-form .el-form-item:last-child {
  margin-bottom: 0;
}

/* 表单验证错误样式 - 确保错误信息显示在字段下方 */
.model-form :deep(.el-form-item.is-error .el-input__wrapper) {
  box-shadow: 0 0 0 1px var(--el-color-danger) inset;
}

.model-form :deep(.el-form-item__error) {
  position: relative;
  padding-top: 4px;
  font-size: 12px;
  color: var(--el-color-danger);
  line-height: 1.4;
}

/* 错误状态下的输入框动画 */
.model-form :deep(.el-form-item.is-error .el-input__wrapper) {
  animation: shake 0.3s ease-in-out;
}

@keyframes shake {
  0%,
  100% {
    transform: translateX(0);
  }
  25% {
    transform: translateX(-4px);
  }
  75% {
    transform: translateX(4px);
  }
}

/* 对话框标题样式 */
:deep(.el-dialog__title) {
  font-size: 18px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

/* 优化关闭按钮 - 更明显 */
:deep(.el-dialog__headerbtn) {
  top: 16px;
  right: 16px;
  width: 40px;
  height: 40px;
  font-size: 20px;
  transition: all 0.3s ease;
  background-color: var(--el-fill-color-light);
  border-radius: 8px;
  border: 1px solid var(--el-border-color-lighter);
}

:deep(.el-dialog__headerbtn:hover) {
  background-color: var(--el-color-danger-light-9);
  border-color: var(--el-color-danger-light-7);
  transform: scale(1.1);
  box-shadow: var(--el-box-shadow-light);
}

:deep(.el-dialog__headerbtn .el-dialog__close) {
  color: var(--el-text-color-regular);
  transition: all 0.3s ease;
  font-weight: bold;
}

:deep(.el-dialog__headerbtn:hover .el-dialog__close) {
  color: var(--el-color-danger);
  transform: rotate(90deg);
}

/* 表单提示样式 */
.form-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 6px;
  padding: 8px 12px;
  background-color: var(--el-color-info-light-9);
  border-left: 3px solid var(--el-color-info);
  border-radius: 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  line-height: 1.5;
}

.form-hint .el-icon {
  font-size: 14px;
  color: var(--el-color-info);
  flex-shrink: 0;
}

/* 暗色主题适配 */
.dark .models-card {
  background-color: var(--el-bg-color);
}

.dark .section-title {
  color: var(--el-text-color-primary);
  border-left-color: var(--el-color-primary);
}

.dark :deep(.el-table__row:hover) {
  background-color: var(--el-fill-color-dark);
}

.dark :deep(.el-loading-mask) {
  background-color: var(--el-mask-color);
}

/* 暗色主题下弹窗样式 */
.dark .model-dialog :deep(.el-dialog) {
  background-color: var(--el-bg-color);
  border: 1px solid var(--el-border-color-darker);
}

.dark .model-dialog :deep(.el-dialog__header) {
  background-color: var(--el-bg-color);
  border-bottom-color: var(--el-border-color-darker);
}

.dark .model-dialog :deep(.el-dialog__footer) {
  background-color: var(--el-bg-color);
  border-top-color: var(--el-border-color-darker);
}

.dark .model-form {
  background-color: var(--el-bg-color);
}

/* 暗色主题下分组样式 */
.dark .form-section {
  background-color: var(--el-fill-color-dark);
  border-color: var(--el-border-color-darker);
}

.dark .form-section:hover {
  border-color: var(--el-border-color);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
}

.dark .section-title {
  background-color: var(--el-bg-color-overlay);
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.15);
}

/* 暗色主题下表单提示样式 */
.dark .form-hint {
  background-color: var(--el-color-info-dark-2);
  border-left-color: var(--el-color-info);
}

/* 暗色主题下的按钮优化 - 增强可见性 */
.dark .table-action-buttons .el-button.is-circle {
  background-color: var(--el-fill-color-light);
  border-color: var(--el-border-color-light);
}

.dark .table-action-buttons .el-button.is-circle:hover {
  background-color: var(--el-fill-color);
  border-color: var(--el-border-color);
}

.dark .table-action-buttons .el-button.is-circle.el-button--primary {
  background-color: var(--el-color-primary-light-9);
  border-color: var(--el-color-primary-light-7);
  color: var(--el-color-primary);
}

.dark .table-action-buttons .el-button.is-circle.el-button--primary:hover {
  background-color: var(--el-color-primary-light-8);
  border-color: var(--el-color-primary-light-5);
}

.dark .table-action-buttons .el-button.is-circle.el-button--warning {
  background-color: var(--el-color-warning-light-9);
  border-color: var(--el-color-warning-light-7);
  color: var(--el-color-warning);
}

.dark .table-action-buttons .el-button.is-circle.el-button--warning:hover {
  background-color: var(--el-color-warning-light-8);
  border-color: var(--el-color-warning-light-5);
}

.dark .table-action-buttons .el-button.is-circle.el-button--danger {
  background-color: var(--el-color-danger-light-9);
  border-color: var(--el-color-danger-light-7);
  color: var(--el-color-danger);
}

.dark .table-action-buttons .el-button.is-circle.el-button--danger:hover {
  background-color: var(--el-color-danger-light-8);
  border-color: var(--el-color-danger-light-5);
}

/* 暗色主题下按钮图标颜色增强 */
.dark .table-action-buttons .el-button.is-circle .el-icon {
  color: var(--el-text-color-regular);
}

.dark .table-action-buttons .el-button.is-circle:hover .el-icon {
  color: var(--el-text-color-primary);
}

.dark .table-action-buttons .el-button.is-circle.el-button--primary .el-icon {
  color: var(--el-color-primary);
}

.dark .table-action-buttons .el-button.is-circle.el-button--warning .el-icon {
  color: var(--el-color-warning);
}

.dark .table-action-buttons .el-button.is-circle.el-button--danger .el-icon {
  color: var(--el-color-danger);
}

/* 暗色主题下表单元素样式 */
.dark .model-form :deep(.el-input__wrapper) {
  background-color: var(--el-fill-color-blank);
  border-color: var(--el-border-color);
}

.dark .model-form :deep(.el-select .el-input__wrapper) {
  background-color: var(--el-fill-color-blank);
}

.dark .model-form :deep(.el-input-number .el-input__wrapper) {
  background-color: var(--el-fill-color-blank);
}

.dark .model-form :deep(.el-checkbox__inner) {
  background-color: var(--el-fill-color-blank);
  border-color: var(--el-border-color);
}

.dark .model-form :deep(.el-checkbox__input.is-checked .el-checkbox__inner) {
  background-color: var(--el-color-primary);
  border-color: var(--el-color-primary);
}

/* 暗色主题下表单验证错误样式 */
.dark .model-form :deep(.el-form-item.is-error .el-input__wrapper) {
  box-shadow: 0 0 0 1px var(--el-color-danger) inset;
}

.dark .model-form :deep(.el-form-item__error) {
  color: var(--el-color-danger);
}

/* 暗色主题下折叠面板样式 */
.dark .advanced-section :deep(.el-collapse-item__header) {
  background-color: transparent;
  color: var(--el-text-color-primary);
}

.dark .advanced-section :deep(.el-collapse-item__content) {
  background-color: transparent;
}

/* 浅色主题下确保MessageBox使用浅色样式 */
:deep(.el-message-box) {
  background-color: var(--el-bg-color) !important;
  border-color: var(--el-border-color) !important;
}

:deep(.el-message-box__header) {
  background-color: var(--el-bg-color) !important;
}

:deep(.el-message-box__title) {
  color: var(--el-text-color-primary) !important;
}

:deep(.el-message-box__content) {
  color: var(--el-text-color-regular) !important;
}

:deep(.el-message-box__message) {
  color: var(--el-text-color-regular) !important;
}

:deep(.el-message-box__btns .el-button) {
  background-color: var(--el-button-bg-color) !important;
  border-color: var(--el-button-border-color) !important;
  color: var(--el-button-text-color) !important;
}

:deep(.el-message-box__btns .el-button--primary) {
  background-color: var(--el-color-primary) !important;
  border-color: var(--el-color-primary) !important;
  color: var(--el-color-white) !important;
}

/* 浅色主题下输入框样式 */
.model-form :deep(.el-input__wrapper) {
  background-color: var(--el-fill-color-blank);
  border-color: var(--el-border-color);
  box-shadow: 0 0 0 1px var(--el-border-color) inset;
}

.model-form :deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px var(--el-border-color-hover) inset;
}

.model-form :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 1px var(--el-color-primary) inset;
}

.model-form :deep(.el-input__inner) {
  color: var(--el-text-color-regular);
}

.model-form :deep(.el-input__inner::placeholder) {
  color: var(--el-text-color-placeholder);
}

/* 浅色主题下选择器样式 */
.model-form :deep(.el-select .el-input__wrapper) {
  background-color: var(--el-fill-color-blank);
}

/* 浅色主题下数字输入框样式 */
.model-form :deep(.el-input-number .el-input__wrapper) {
  background-color: var(--el-fill-color-blank);
}

/* 浅色主题下复选框样式 */
.model-form :deep(.el-checkbox__label) {
  color: var(--el-text-color-regular);
}

/* 浅色主题下表单标签样式 */
.model-form :deep(.el-form-item__label) {
  color: var(--el-text-color-primary);
}

/* 帮助图标样式 */
.help-icon {
  font-size: 14px;
  color: var(--el-text-color-secondary);
  cursor: help;
  margin-left: 4px;
  transition: color 0.2s ease;
}

.help-icon:hover {
  color: var(--el-color-primary);
}

/* 标签内帮助图标样式 */
.form-label-with-help {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.label-help-icon {
  font-size: 13px;
  color: var(--el-text-color-placeholder);
  cursor: help;
  transition: color 0.2s ease;
}

.label-help-icon:hover {
  color: var(--el-color-primary);
}

/* 分组标题内帮助图标 */
.section-title .help-icon {
  font-size: 13px;
  margin-left: auto;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .model-dialog :deep(.el-dialog) {
    width: 95% !important;
    margin: 0 auto;
  }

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

  /* 移动端平台信息面板间距调整 */
  .platform-info-compact {
    margin-top: 6px;
  }

  .platform-info-compact :deep(.platform-info-compact-panel) {
    max-height: 70px;
  }

  /* 移动端模型参数改为单列 */
  .model-form .el-row .el-col {
    flex: 0 0 100%;
    max-width: 100%;
  }

  /* 移动端 footer 按钮布局 */
  .dialog-footer {
    flex-direction: column;
    gap: 10px;
  }

  .footer-left,
  .footer-right {
    width: 100%;
    justify-content: center;
  }

  .footer-right {
    flex-direction: column;
    gap: 8px;
  }

  .dialog-footer .el-button {
    width: 100%;
    min-width: unset;
  }
}
</style>
