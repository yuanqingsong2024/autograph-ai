<template>
  <div class="geo-monitor page-background">

    <div class="page-track page-track--wide">

    <div class="page-container">
      <div class="main-content-area">
        <PageHeader
          title="AI 搜索监控"
          subtitle="追踪品牌在各 AI 搜索平台的引用情况"
          :icon="Aim"
          :stats="headerStats"
          :compact="true"
        />

        <!-- 检查工具 -->
        <el-card class="check-card" shadow="never">
          <template #header>
            <span>快速检查</span>
          </template>
          <el-form inline>
            <el-form-item label="品牌名称">
              <el-input v-model="checkForm.brand" placeholder="输入品牌名称" style="width: 200px" />
            </el-form-item>
            <el-form-item label="平台">
              <el-select v-model="checkForm.platform" placeholder="选择平台" style="width: 150px">
                <el-option label="全部平台" value="all" />
                <el-option label="豆包" value="doubao" />
                <el-option label="文心一言" value="wenxin" />
                <el-option label="通义千问" value="qwen" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="checkBrand" :loading="checking">
                <el-icon><Search /></el-icon>
                检查引用
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>

        <!-- 平台配置 -->
        <el-card class="platforms-card" shadow="never">
          <template #header>
            <div class="card-header">
              <span>AI 平台配置</span>
              <el-button size="small" @click="loadPlatforms">
                <el-icon><Refresh /></el-icon>
                刷新状态
              </el-button>
            </div>
          </template>
          <div class="platforms-grid">
            <div
              v-for="p in platforms"
              :key="p.id"
              class="platform-card"
              :class="{ disabled: p.status === 'coming_soon' }"
            >
              <div class="platform-icon">{{ getPlatformIcon(p.id) }}</div>
              <div class="platform-info">
                <span class="platform-name">{{ p.name }}</span>
                <span class="platform-provider">{{ p.provider }}</span>
              </div>
              <div class="platform-status">
                <el-tag
                  :type="getStatusType(p.status)"
                  size="small"
                >
                  {{ getStatusLabel(p.status) }}
                </el-tag>
              </div>
            </div>
          </div>
        </el-card>

        <!-- 检查结果 -->
        <el-card v-if="checkResult" class="result-card" shadow="never">
          <template #header>
            <span>检查结果</span>
          </template>
          <div class="result-content">
            <div class="result-summary">
              <el-tag :type="checkResult.mentioned ? 'success' : 'info'" size="large">
                {{ checkResult.mentioned ? '✓ 发现引用' : '✗ 未发现引用' }}
              </el-tag>
              <span class="result-count">
                共发现 {{ checkResult.total_mentions }} 次提及
              </span>
            </div>
            <div v-if="checkResult.mentions?.length" class="mentions-list">
              <div
                v-for="(m, index) in checkResult.mentions"
                :key="index"
                class="mention-item"
              >
                <div class="mention-header">
                  <el-tag size="small" type="info">{{ m.query }}</el-tag>
                  <el-tag :type="m.sentiment === 'positive' ? 'success' : m.sentiment === 'negative' ? 'danger' : 'info'" size="small">
                    {{ m.sentiment }}
                  </el-tag>
                </div>
                <div class="mention-detail">
                  <span>位置: {{ m.position }}</span>
                  <a v-if="m.url" :href="m.url" target="_blank" class="mention-link">
                    查看原文
                  </a>
                </div>
              </div>
            </div>
          </div>
        </el-card>
      </div>
    </div>
  
    </div>
</div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { Aim, Search, Refresh } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import { geoDashboard } from '@/api/modules/geoDashboard'

const checking = ref(false)
const checkResult = ref<any>(null)

const platforms = ref<any[]>([])

const checkForm = reactive({
  brand: 'Autograph',
  platform: 'all'
})

const headerStats = computed(() => [
  { value: platforms.value.filter(p => p.status === 'active').length, label: '可用平台', type: 'success' },
  { value: platforms.value.filter(p => p.status === 'coming_soon').length, label: '即将上线', type: 'warning' }
])

function getPlatformIcon(id: string): string {
  const icons: Record<string, string> = {
    doubao: '🍅',
    wenxin: '🖌️',
    kimi: '🌙',
    claude: '🔮',
    yuanbao: '💎',
    spark: '✨',
    tiangong: '🏛️',
    metaso: '🔍',
    perplexity: '🔭',
  }
  return icons[id] || '🤖'
}

function getStatusType(status: string): string {
  const types: Record<string, string> = {
    active: 'success',
    inactive: 'warning',
    coming_soon: 'info'
  }
  return types[status] || 'info'
}

function getStatusLabel(status: string): string {
  const labels: Record<string, string> = {
    active: '可用',
    inactive: '停用',
    coming_soon: '即将上线'
  }
  return labels[status] || status
}

async function loadPlatforms() {
  try {
    const res = await geoDashboard.getPlatforms()
    if (res.code === 200) {
      platforms.value = res.data?.platforms || []
    }
  } catch (error) {
    console.error('加载平台失败:', error)
  }
}

async function checkBrand() {
  if (!checkForm.brand) return
  checking.value = true
  try {
    const res = await geoDashboard.checkBrand(checkForm.brand, checkForm.platform)
    if (res.code === 200) {
      checkResult.value = res.data
    }
  } catch (error) {
    console.error('检查失败:', error)
  } finally {
    checking.value = false
  }
}

onMounted(() => {
  loadPlatforms()
})
</script>

<style scoped lang="scss">
.geo-monitor {
  min-height: 100vh;
  padding: var(--page-padding, 12px);
}

.page-container {
  /* width/padding owned by .page-track--wide */
  width: 100%;
  max-width: none;
  margin: 0;
}

.main-content-area {
  max-width: none;
  margin-left: 0;
  margin-right: 0;
  padding-left: 0;
  padding-right: 0;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: var(--page-gap, 12px);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

/* 平台网格 */
.platforms-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 16px;
}

.platform-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: var(--el-fill-color-light);
  border-radius: 12px;
  transition: all 0.2s ease;

  &:hover:not(.disabled) {
    background: var(--el-fill-color);
  }

  &.disabled {
    opacity: 0.6;
  }
}

.platform-icon {
  font-size: 28px;
}

.platform-info {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.platform-name {
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.platform-provider {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

/* 检查结果 */
.result-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.result-summary {
  display: flex;
  align-items: center;
  gap: 16px;
}

.result-count {
  font-size: 14px;
  color: var(--el-text-color-secondary);
}

.mentions-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.mention-item {
  padding: 12px 16px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
}

.mention-header {
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
}

.mention-detail {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.mention-link {
  color: var(--el-color-primary);
  text-decoration: none;

  &:hover {
    text-decoration: underline;
  }
}
</style>
