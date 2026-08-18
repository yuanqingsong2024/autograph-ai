<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElCard, ElButton, ElTag, ElProgress, ElEmpty, ElTooltip, ElMessage, ElDrawer } from 'element-plus'
import { Link, Setting, Refresh, Check, Warning, Document, Open } from '@element-plus/icons-vue'
import { getAllApiConfigs, getSetupGuide, checkApiStatus, PROVIDER_INFO, type ApiConfig, type SetupGuide, type ApiStatus } from '@/api/modules/seoApiConfig'

// 状态
const loading = ref(false)
const apiConfigs = ref<ApiConfig[]>([])
const selectedGuide = ref<SetupGuide | null>(null)
const guideDrawerVisible = ref(false)
const statusLoading = ref<Record<string, boolean>>({})

// 计算属性
const configuredCount = computed(() => apiConfigs.value.filter(c => c.api_key_set).length)
const totalCount = computed(() => apiConfigs.value.length)

const configStatus = computed(() => {
  if (configuredCount.value === 0) return 'unconfigured'
  if (configuredCount.value < totalCount.value) return 'partial'
  return 'complete'
})

// 获取配置状态
async function fetchConfigs() {
  loading.value = true
  try {
    const res = await getAllApiConfigs() as any
    if (res.success) {
      apiConfigs.value = res.data
    }
  } catch (error) {
    console.error('获取 API 配置失败:', error)
  } finally {
    loading.value = false
  }
}

// 检查 API 状态
async function checkStatus(provider: string) {
  statusLoading.value[provider] = true
  try {
    const res = await checkApiStatus(provider) as any
    if (res.success) {
      const status = res.data
      if (status.success && status.status === 'healthy') {
        ElMessage.success(`${PROVIDER_INFO[provider]?.name || provider} API 连接正常`)
      } else {
        ElMessage.warning(status.message || `${PROVIDER_INFO[provider]?.name || provider} API 状态异常`)
      }
      // 刷新配置列表
      await fetchConfigs()
    }
  } catch (error) {
    ElMessage.error(`检查状态失败: ${error}`)
  } finally {
    statusLoading.value[provider] = false
  }
}

// 获取配置指南
async function openSetupGuide(provider: string) {
  try {
    const res = await getSetupGuide(provider) as any
    if (res.success) {
      selectedGuide.value = res.data
      guideDrawerVisible.value = true
    }
  } catch (error) {
    ElMessage.error(`获取配置指南失败: ${error}`)
  }
}

// 刷新配额信息
async function refreshQuota() {
  await fetchConfigs()
  ElMessage.success('配额信息已刷新')
}

// 获取进度条类型
function getProgressType(config: ApiConfig) {
  if (!config.api_key_set) return 'exception'
  if (!config.is_enabled) return 'warning'
  return 'success'
}

// 初始化
onMounted(() => {
  fetchConfigs()
})
</script>

<template>
  <div class="seo-api-config">
    <!-- 头部 -->
    <div class="config-header">
      <div class="header-left">
        <h2>SEO API 配置</h2>
        <p class="subtitle">管理排名追踪、内容提取等 SEO 功能所需的 API 密钥</p>
      </div>
      <div class="header-right">
        <el-button :icon="Refresh" @click="fetchConfigs" :loading="loading">
          刷新状态
        </el-button>
      </div>
    </div>

    <!-- 状态概览 -->
    <el-card class="status-overview" shadow="never">
      <div class="status-grid">
        <div class="status-item">
          <span class="status-label">已配置</span>
          <span class="status-value success">{{ configuredCount }}</span>
        </div>
        <div class="status-item">
          <span class="status-label">未配置</span>
          <span class="status-value">{{ totalCount - configuredCount }}</span>
        </div>
        <div class="status-item">
          <span class="status-label">总计</span>
          <span class="status-value">{{ totalCount }}</span>
        </div>
        <div class="status-item status-badge">
          <el-tag :type="configStatus === 'complete' ? 'success' : configStatus === 'partial' ? 'warning' : 'danger'">
            {{ configStatus === 'complete' ? '✓ 配置完成' : configStatus === 'partial' ? '⚠ 部分配置' : '✗ 未配置' }}
          </el-tag>
        </div>
      </div>
    </el-card>

    <!-- API 列表 -->
    <div class="api-list" v-loading="loading">
      <el-card 
        v-for="config in apiConfigs" 
        :key="config.provider"
        class="api-card"
        :class="{ 'is-configured': config.api_key_set }"
      >
        <template #header>
          <div class="card-header">
            <div class="api-info">
              <span class="api-icon">{{ PROVIDER_INFO[config.provider]?.icon || '🔌' }}</span>
              <div class="api-name">
                <h3>{{ PROVIDER_INFO[config.provider]?.name || config.name }}</h3>
                <span class="api-desc">{{ PROVIDER_INFO[config.provider]?.description || config.description }}</span>
              </div>
            </div>
            <div class="api-status">
              <el-tag 
                :type="config.api_key_set ? 'success' : 'info'"
                size="small"
              >
                {{ config.api_key_set ? '已配置' : '未配置' }}
              </el-tag>
            </div>
          </div>
        </template>

        <!-- 配额信息 -->
        <div class="quota-section" v-if="config.api_key_set && config.monthly_quota">
          <div class="quota-header">
            <span class="quota-label">月度配额</span>
            <span class="quota-value">
              {{ config.monthly_used || 0 }} / {{ config.monthly_quota }}
            </span>
          </div>
          <el-progress
            :percentage="config.monthly_quota > 0 
              ? Math.round(((config.monthly_used || 0) / config.monthly_quota) * 100) 
              : 0"
            :status="getProgressType(config)"
            :stroke-width="8"
          />
          <div class="quota-footer">
            <span class="remaining">剩余: {{ config.quota_remaining || config.monthly_quota }}</span>
          </div>
        </div>

        <!-- 功能特性 -->
        <div class="features-section" v-if="PROVIDER_INFO[config.provider]?.features">
          <div class="feature-list">
            <el-tag
              v-for="feature in PROVIDER_INFO[config.provider]?.features"
              :key="feature"
              size="small"
              effect="plain"
              class="feature-tag"
            >
              {{ feature }}
            </el-tag>
          </div>
        </div>

        <!-- 操作按钮 -->
        <div class="card-actions">
          <el-button 
            size="small" 
            :icon="Setting"
            @click="openSetupGuide(config.provider)"
          >
            {{ config.api_key_set ? '重新配置' : '配置' }}
          </el-button>
          <el-button 
            v-if="config.api_key_set"
            size="small" 
            :icon="Refresh"
            :loading="statusLoading[config.provider]"
            @click="checkStatus(config.provider)"
          >
            检查状态
          </el-button>
          <el-tooltip 
            v-if="PROVIDER_INFO[config.provider]?.website"
            content="访问官网"
            placement="top"
          >
            <el-button 
              size="small" 
              :icon="Open"
              tag="a"
              :href="PROVIDER_INFO[config.provider]?.website"
              target="_blank"
            />
          </el-tooltip>
        </div>
      </el-card>

      <!-- 空状态 -->
      <el-empty 
        v-if="!loading && apiConfigs.length === 0" 
        description="暂无 SEO API 配置"
      />
    </div>

    <!-- 配置指南抽屉 -->
    <el-drawer
      v-model="guideDrawerVisible"
      :title="`${selectedGuide?.name || ''} 配置指南`"
      size="500px"
      direction="rtl"
    >
      <div class="guide-content" v-if="selectedGuide">
        <!-- 状态 -->
        <div class="guide-status">
          <el-tag 
            :type="selectedGuide.is_configured ? 'success' : 'warning'"
            size="large"
          >
            {{ selectedGuide.is_configured ? '✓ 已配置' : '✗ 未配置' }}
          </el-tag>
        </div>

        <!-- 链接 -->
        <div class="guide-links">
          <a :href="selectedGuide.website" target="_blank" class="website-link">
            <el-icon><Link /></el-icon>
            访问官网: {{ selectedGuide.website }}
          </a>
        </div>

        <!-- 定价信息 -->
        <div class="guide-pricing">
          <h4>定价信息</h4>
          <p><strong>定价模式:</strong> {{ selectedGuide.pricing }}</p>
          <p><strong>免费额度:</strong> {{ selectedGuide.free_tier }}</p>
        </div>

        <!-- 配置步骤 -->
        <div class="guide-steps">
          <h4>配置步骤</h4>
          <el-steps direction="vertical" :space="60" :active="selectedGuide.is_configured ? selectedGuide.steps.length : 0">
            <el-step 
              v-for="step in selectedGuide.steps" 
              :key="step.step"
              :title="step.action"
            >
              <template #description>
                <div class="step-content">
                  <a 
                    v-if="step.url" 
                    :href="step.url" 
                    target="_blank"
                    class="step-link"
                  >
                    {{ step.url }}
                  </a>
                  <code v-if="step.code" class="step-code">{{ step.code }}</code>
                </div>
              </template>
            </el-step>
          </el-steps>
        </div>

        <!-- 环境变量说明 -->
        <div class="guide-env">
          <h4>环境变量</h4>
          <p class="env-note">
            配置完成后，需要在 <code>.env</code> 文件中添加相应的环境变量，
            然后重启服务使配置生效。
          </p>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<style scoped lang="scss">
.seo-api-config {
  padding: 24px;
  max-width: 1200px;
  margin: 0 auto;
}

.config-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 24px;

  .header-left {
    h2 {
      margin: 0 0 8px 0;
      font-size: 24px;
      font-weight: 600;
    }

    .subtitle {
      margin: 0;
      color: var(--el-text-color-secondary);
      font-size: 14px;
    }
  }
}

.status-overview {
  margin-bottom: 24px;

  .status-grid {
    display: flex;
    gap: 32px;
    align-items: center;
  }

  .status-item {
    display: flex;
    flex-direction: column;
    gap: 4px;

    .status-label {
      font-size: 12px;
      color: var(--el-text-color-secondary);
    }

    .status-value {
      font-size: 28px;
      font-weight: 600;

      &.success {
        color: var(--el-color-success);
      }
    }
  }
}

.api-list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
  gap: 20px;
}

.api-card {
  transition: all 0.3s;

  &:hover {
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  }

  &.is-configured {
    border-left: 3px solid var(--el-color-success);
  }

  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
  }

  .api-info {
    display: flex;
    gap: 12px;
    align-items: flex-start;

    .api-icon {
      font-size: 32px;
      line-height: 1;
    }

    .api-name {
      h3 {
        margin: 0 0 4px 0;
        font-size: 16px;
        font-weight: 600;
      }

      .api-desc {
        font-size: 12px;
        color: var(--el-text-color-secondary);
      }
    }
  }
}

.quota-section {
  margin-bottom: 16px;

  .quota-header {
    display: flex;
    justify-content: space-between;
    margin-bottom: 8px;

    .quota-label {
      font-size: 12px;
      color: var(--el-text-color-secondary);
    }

    .quota-value {
      font-size: 12px;
      font-weight: 500;
    }
  }

  .quota-footer {
    display: flex;
    justify-content: flex-end;
    margin-top: 4px;

    .remaining {
      font-size: 11px;
      color: var(--el-text-color-secondary);
    }
  }
}

.features-section {
  margin-bottom: 16px;

  .feature-list {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .feature-tag {
    font-size: 11px;
  }
}

.card-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

// 配置指南抽屉
.guide-content {
  padding: 0 16px;

  .guide-status {
    margin-bottom: 16px;
  }

  .guide-links {
    margin-bottom: 20px;

    .website-link {
      display: flex;
      align-items: center;
      gap: 8px;
      color: var(--el-color-primary);
      text-decoration: none;
      font-size: 14px;

      &:hover {
        text-decoration: underline;
      }
    }
  }

  .guide-pricing {
    margin-bottom: 24px;
    padding: 12px;
    background: var(--el-fill-color-light);
    border-radius: 8px;

    h4 {
      margin: 0 0 8px 0;
      font-size: 14px;
      font-weight: 600;
    }

    p {
      margin: 4px 0;
      font-size: 13px;
    }
  }

  .guide-steps {
    margin-bottom: 24px;

    h4 {
      margin: 0 0 16px 0;
      font-size: 14px;
      font-weight: 600;
    }

    .step-content {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }

    .step-link {
      font-size: 12px;
      color: var(--el-color-primary);
    }

    .step-code {
      font-size: 12px;
      background: var(--el-fill-color);
      padding: 4px 8px;
      border-radius: 4px;
      font-family: monospace;
    }
  }

  .guide-env {
    h4 {
      margin: 0 0 8px 0;
      font-size: 14px;
      font-weight: 600;
    }

    .env-note {
      font-size: 13px;
      color: var(--el-text-color-secondary);
      line-height: 1.6;

      code {
        background: var(--el-fill-color);
        padding: 2px 6px;
        border-radius: 4px;
        font-family: monospace;
        font-size: 12px;
      }
    }
  }
}
</style>
