<template>
  <div class="keywords-page page-background">
    <div class="page-container">
      <div class="main-content-area">
        <PageHeader
          title="关键词研究"
          subtitle="发现、追踪和优化关键词策略"
          :icon="Key"
          :stats="headerStats"
          :compact="true"
        />

        <!-- 搜索区域 -->
        <el-card class="search-card" shadow="never">
          <el-form inline>
            <el-form-item label="种子关键词">
              <el-input
                v-model="seedKeyword"
                placeholder="输入核心关键词开始发现"
                style="width: 300px"
                clearable
              />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="discoverKeywords" :loading="discovering">
                <el-icon><Search /></el-icon>
                发现关键词
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>

        <!-- 追踪中的关键词 -->
        <el-card class="tracked-card" shadow="never">
          <template #header>
            <div class="card-header">
              <span>追踪中的关键词</span>
              <el-tag type="info">{{ trackedKeywords.length }} 个</el-tag>
            </div>
          </template>
          
          <div v-if="trackedKeywords.length" class="tracked-list">
            <div
              v-for="kw in trackedKeywords"
              :key="kw.id"
              class="tracked-item"
            >
              <div class="kw-rank" :class="getRankClass(kw.change)">
                {{ kw.current_rank }}
              </div>
              <div class="kw-info">
                <span class="kw-text">{{ kw.keyword }}</span>
                <span class="kw-volume">{{ kw.search_volume }} 搜索/月</span>
              </div>
              <div class="kw-change" :class="getChangeClass(kw.change)">
                {{ kw.change }}
              </div>
              <el-button size="small" text type="danger" @click="removeTracked(kw.id)">
                移除
              </el-button>
            </div>
          </div>
          <el-empty v-else description="暂无追踪关键词" :image-size="60" />
        </el-card>

        <!-- 发现的关键词 -->
        <el-card v-if="discoveredKeywords.length" class="discovered-card" shadow="never">
          <template #header>
            <div class="card-header">
              <span>相关关键词</span>
              <el-button size="small" text @click="discoveredKeywords = []">
                清除
              </el-button>
            </div>
          </template>
          
          <div class="discovered-grid">
            <div
              v-for="kw in discoveredKeywords"
              :key="kw.keyword"
              class="kw-card"
              @click="selectKeyword(kw)"
            >
              <div class="kw-header">
                <span class="kw-text">{{ kw.keyword }}</span>
                <el-tag :type="getCompetitionType(kw.competition)" size="small">
                  {{ kw.competition }}
                </el-tag>
              </div>
              <div class="kw-meta">
                <span>搜索量: {{ kw.search_volume }}/月</span>
                <span>CPC: ¥{{ kw.cpc }}</span>
              </div>
              <div class="kw-intent">
                <el-tag size="small" type="info">{{ getIntentLabel(kw.intent) }}</el-tag>
                <el-tag size="small" :type="getTrendType(kw.trend)">
                  {{ kw.trend === 'rising' ? '↑上升' : kw.trend === 'declining' ? '↓下降' : '→稳定' }}
                </el-tag>
              </div>
              <el-button 
                size="small" 
                type="primary" 
                @click.stop="trackKeyword(kw.keyword)"
              >
                添加追踪
              </el-button>
            </div>
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { Key, Search } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import { seoKeywords } from '@/api/modules/seo'

const seedKeyword = ref('')
const discovering = ref(false)
const discoveredKeywords = ref<any[]>([])
const trackedKeywords = ref<any[]>([])

const headerStats = computed(() => [
  { value: trackedKeywords.value.length, label: '追踪中', type: 'primary' },
  { value: discoveredKeywords.value.length, label: '已发现', type: 'success' }
])

function getRankClass(change: string): string {
  if (change.startsWith('+')) return 'rank-up'
  if (change.startsWith('-')) return 'rank-down'
  return 'rank-stable'
}

function getChangeClass(change: string): string {
  if (change.startsWith('+')) return 'change-up'
  if (change.startsWith('-')) return 'change-down'
  return 'change-stable'
}

function getCompetitionType(competition: string): string {
  const types: Record<string, string> = { high: 'danger', medium: 'warning', low: 'success' }
  return types[competition] || 'info'
}

function getTrendType(trend: string): string {
  const types: Record<string, string> = { rising: 'success', declining: 'danger', stable: 'info' }
  return types[trend] || 'info'
}

function getIntentLabel(intent: string): string {
  const labels: Record<string, string> = {
    navigational: '导航型',
    informational: '信息型',
    transactional: '交易型',
    commercial: '商业型'
  }
  return labels[intent] || intent
}

async function discoverKeywords() {
  if (!seedKeyword.value) return
  discovering.value = true
  try {
    const res = await seoKeywords.discover(seedKeyword.value)
    if (res.code === 200) {
      discoveredKeywords.value = res.data?.keywords || []
    }
  } catch (error) {
    console.error('发现关键词失败:', error)
  } finally {
    discovering.value = false
  }
}

async function trackKeyword(keyword: string) {
  try {
    await seoKeywords.addTracked(keyword)
    loadTrackedKeywords()
  } catch (error) {
    console.error('添加追踪失败:', error)
  }
}

async function removeTracked(id: number) {
  try {
    await seoKeywords.removeTracked(id)
    loadTrackedKeywords()
  } catch (error) {
    console.error('移除失败:', error)
  }
}

function selectKeyword(kw: any) {
  console.log('选中关键词:', kw)
}

async function loadTrackedKeywords() {
  try {
    const res = await seoKeywords.getTracked()
    if (res.code === 200) {
      trackedKeywords.value = res.data?.keywords || []
    }
  } catch (error) {
    console.error('加载追踪关键词失败:', error)
  }
}

onMounted(() => {
  loadTrackedKeywords()
})
</script>

<style scoped lang="scss">
.keywords-page {
  min-height: 100vh;
  padding: var(--page-padding, 12px);
}

.page-container {
  max-width: 1400px;
  margin: 0 auto;
}

.main-content-area {
  display: flex;
  flex-direction: column;
  gap: var(--page-gap, 12px);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

/* 追踪列表 */
.tracked-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.tracked-item {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 12px 16px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm, 8px);
}

.kw-rank {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  font-weight: 700;
  font-size: 14px;
  
  &.rank-up { background: var(--el-color-success-light-9); color: var(--el-color-success); }
  &.rank-down { background: var(--el-color-danger-light-9); color: var(--el-color-danger); }
  &.rank-stable { background: var(--el-fill-color); color: var(--el-text-color-secondary); }
}

.kw-info {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.kw-text {
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.kw-volume {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.kw-change {
  font-weight: 600;
  
  &.change-up { color: var(--el-color-success); }
  &.change-down { color: var(--el-color-danger); }
  &.change-stable { color: var(--el-text-color-secondary); }
}

/* 发现网格 */
.discovered-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: 16px;
}

.kw-card {
  padding: 16px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-md, 12px);
  cursor: pointer;
  transition: all 0.2s ease;
  
  &:hover {
    background: var(--el-fill-color);
    transform: translateY(-2px);
  }
}

.kw-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  
  .kw-text {
    font-size: 15px;
    font-weight: 600;
  }
}

.kw-meta {
  display: flex;
  gap: 16px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-bottom: 12px;
}

.kw-intent {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}
</style>
