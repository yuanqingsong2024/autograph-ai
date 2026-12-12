<template>
  <div class="competitors-page page-background">

    <div class="page-track page-track--wide">

    <div class="page-container">
      <div class="main-content-area">
        <PageHeader
          title="竞品分析"
          subtitle="追踪竞争对手网站的 SEO 表现，发现差距和机会"
          :icon="User"
          :stats="headerStats"
          :compact="true"
        />

        <!-- B-G7：竞品统计卡 —— 数据来自 /seo/dashboard/competitor-overview（真实接口，
             与 SEO 仪表盘「竞品分析」卡同源）；接口失败时显示读取失败而非 0 -->
        <div class="competitor-stats-row" data-testid="competitor-stats-row">
          <div class="competitor-stat-card">
            <div class="stat-value">{{ statsAvailable ? stats.total_competitors : "—" }}</div>
            <div class="stat-label">竞品总数</div>
          </div>
          <div class="competitor-stat-card">
            <div class="stat-value">{{ statsAvailable ? stats.analyzed_this_week : "—" }}</div>
            <div class="stat-label">本周分析</div>
          </div>
          <div class="competitor-stat-card">
            <div class="stat-value">{{ statsAvailable ? stats.avg_domain_authority.toFixed(1) : "—" }}</div>
            <div class="stat-label">平均域名权重</div>
          </div>
          <div class="competitor-stat-card">
            <div class="stat-value stat-value--text">
              {{ stats.top_competitor ? stats.top_competitor.name : "暂无" }}
            </div>
            <div class="stat-label">最强竞品</div>
          </div>
        </div>

        <div v-if="!statsAvailable && !loading" class="stats-unavailable" data-testid="competitor-stats-unavailable">
          <el-icon><InfoFilled /></el-icon>
          <span>竞品统计数据读取失败，上方指标暂不可用。竞品列表不受影响。</span>
        </div>

        <!-- 竞品列表 -->
        <el-card class="competitors-card" shadow="never">
          <template #header>
            <div class="card-header">
              <span>竞争对手</span>
              <el-button type="primary" @click="openAddDialog">
                <el-icon><Plus /></el-icon>
                添加竞品
              </el-button>
            </div>
          </template>

          <!-- B-G7：空表用中文说明文案；不再出现英文 No Data -->
          <el-table
            :data="competitors"
            v-loading="loading"
            stripe
            :empty-text="loading ? '加载中…' : '暂无竞品，点击右上角「添加竞品」开始追踪'"
          >
            <el-table-column prop="name" label="竞品名称" min-width="150">
              <template #default="{ row }">
                <div class="competitor-name">
                  <el-icon><Link /></el-icon>
                  <span>{{ row.name }}</span>
                </div>
                <div class="competitor-url">{{ row.url }}</div>
              </template>
            </el-table-column>
            <el-table-column prop="domain_authority" label="域名权重" width="120">
              <template #default="{ row }">
                <el-tag :type="row.domain_authority > 60 ? 'success' : row.domain_authority > 40 ? 'warning' : 'info'">
                  DA {{ row.domain_authority }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="backlinks" label="外链数" width="120" align="center">
              <template #default="{ row }">
                {{ formatNumber(row.backlinks) }}
              </template>
            </el-table-column>
            <el-table-column prop="last_analyzed" label="最后分析" width="150">
              <template #default="{ row }">
                {{ row.last_analyzed || '未分析' }}
              </template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="100" align="center">
              <template #default="{ row }">
                <el-tag v-if="row.status === 'analyzing'" type="warning">分析中</el-tag>
                <el-tag v-else-if="row.status === 'error'" type="danger">失败</el-tag>
                <el-tag v-else type="success">正常</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="200" align="center">
              <template #default="{ row }">
                <el-button size="small" @click="analyzeCompetitor(row)">分析</el-button>
                <el-button size="small" type="primary" plain @click="compareWith(row)">对比</el-button>
                <el-button size="small" type="danger" plain @click="deleteCompetitor(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>

          <!-- B-G7：空状态下给引导说明，覆盖 headerStats 的 0/0/0.0 -->
          <div v-if="!loading && competitors.length === 0" class="empty-guidance">
            <el-icon><InfoFilled /></el-icon>
            <span>
              当前竞品总数 {{ competitors.length }}。添加竞品后系统会自动抓取域名权重、外链数据，并在「本周分析」中显示统计。
            </span>
          </div>
        </el-card>

        <!-- 添加竞品弹窗 -->
        <el-dialog v-model="showAddDialog" title="添加竞品" width="500px">
          <el-form :model="addForm" label-position="top">
            <el-form-item label="竞品名称" required :error="addErrors.name">
              <el-input v-model="addForm.name" placeholder="如：竞品A" @blur="validateAddForm" />
            </el-form-item>
            <el-form-item label="网站 URL" required :error="addErrors.url">
              <el-input v-model="addForm.url" placeholder="https://example.com" @blur="validateAddForm" />
            </el-form-item>
          </el-form>
          <template #footer>
            <el-button @click="showAddDialog = false">取消</el-button>
            <el-button type="primary" :loading="adding" @click="handleAdd">添加</el-button>
          </template>
        </el-dialog>
      </div>
    </div>

    </div>
</div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { User, Plus, Link, InfoFilled } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import { seoCompetitors, seoDashboard } from '@/api/modules/seo'

const loading = ref(false)
const adding = ref(false)
const showAddDialog = ref(false)
const competitors = ref<any[]>([])

/**
 * B-G7：竞品统计卡数据 —— 读 `/seo/dashboard/competitor-overview` 真实接口。
 *
 * ⛔ 接口失败时 **不显示 0**（0 会被误读成「一个竞品都没有」），
 * 而是 statsAvailable=false ⇒ 卡片显示「—」+ 一行可见的读取失败说明。
 */
const stats = reactive({
  total_competitors: 0,
  analyzed_this_week: 0,
  avg_domain_authority: 0,
  top_competitor: null as any,
})
const statsAvailable = ref(false)

const addForm = reactive({
  name: '',
  url: ''
})

// B-G4：可用按钮提交失败必须给可读原因，不再静默
const addErrors = reactive({ name: '', url: '' })

// B-G7：页头「竞品数」与统计卡**同源**，避免同一个数字出现两个来源。
// 统计接口可用时取它的 total_competitors（与后端 count_competitors 同源）；
// 接口不可用时退回列表长度（列表本身是真实数据），但绝不写死。
const headerStats = computed(() => [
  {
    value: statsAvailable.value ? stats.total_competitors : competitors.value.length,
    label: '竞品数',
    type: 'primary',
  },
])

function formatNumber(num: number): string {
  if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M'
  if (num >= 1000) return (num / 1000).toFixed(1) + 'K'
  return String(num)
}

function openAddDialog() {
  addErrors.name = ''
  addErrors.url = ''
  showAddDialog.value = true
}

function validateAddForm(): boolean {
  addErrors.name = addForm.name.trim() ? '' : '请填写竞品名称'
  if (!addForm.url.trim()) {
    addErrors.url = '请填写竞品网址'
  } else {
    try {
      const parsed = new URL(addForm.url.trim())
      addErrors.url = ['http:', 'https:'].includes(parsed.protocol)
        ? ''
        : '网址需以 http:// 或 https:// 开头'
    } catch {
      addErrors.url = '网址格式不正确'
    }
  }
  return !addErrors.name && !addErrors.url
}

async function loadCompetitors() {
  loading.value = true
  try {
    const res = await seoCompetitors.list()
    if (res?.success || res?.code === 200) {
      competitors.value = res.data?.competitors || []
    } else {
      ElMessage.error(res?.message || '加载竞品列表失败')
    }
  } catch (error: any) {
    ElMessage.error(error?.message || '加载竞品列表失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

/**
 * B-G7：加载竞品统计（独立于列表，单卡失败不影响列表渲染）
 */
async function loadStats() {
  try {
    const res = await seoDashboard.getCompetitorOverview()
    if ((res?.success || res?.code === 200) && res.data) {
      Object.assign(stats, res.data)
      statsAvailable.value = true
    } else {
      statsAvailable.value = false
    }
  } catch (error) {
    // 读不到就如实标记不可用，不写 0
    statsAvailable.value = false
  }
}

async function handleAdd() {
  if (!validateAddForm()) return
  adding.value = true
  try {
    await seoCompetitors.add(addForm.name.trim(), addForm.url.trim())
    ElMessage.success('竞品已添加')
    showAddDialog.value = false
    addForm.name = ''
    addForm.url = ''
    await loadCompetitors()
    await loadStats()
  } catch (error: any) {
    // B-G4：提交失败必须给可读原因，不再静默
    const raw = error?.response?.data ?? error?.data ?? error
    const detail =
      typeof raw === 'string'
        ? raw
        : raw?.message || raw?.detail || error?.message || ''
    ElMessage.error(detail ? `添加竞品失败：${detail}` : '添加竞品失败，请稍后重试')
  } finally {
    adding.value = false
  }
}

async function analyzeCompetitor(row: any) {
  try {
    await seoCompetitors.analyze(row.id)
    ElMessage.success(`已开始分析「${row.name}」`)
    await loadCompetitors()
  } catch (error: any) {
    const raw = error?.response?.data ?? error?.data ?? error
    const detail =
      typeof raw === 'string'
        ? raw
        : raw?.message || raw?.detail || error?.message || ''
    ElMessage.error(detail ? `分析失败：${detail}` : '分析失败，请稍后重试')
  }
}

function compareWith(row: any) {
  ElMessage.info(`「${row.name}」的对比功能即将上线`)
}

async function deleteCompetitor(row: any) {
  try {
    await seoCompetitors.delete(row.id)
    ElMessage.success('竞品已删除')
    await loadCompetitors()
    await loadStats()
  } catch (error: any) {
    const raw = error?.response?.data ?? error?.data ?? error
    const detail =
      typeof raw === 'string'
        ? raw
        : raw?.message || raw?.detail || error?.message || ''
    ElMessage.error(detail ? `删除失败：${detail}` : '删除失败，请稍后重试')
  }
}

onMounted(() => {
  loadCompetitors()
  loadStats()
})
</script>

<style scoped lang="scss">
.competitors-page {
  min-height: 100vh;
  /* width/padding owned by .page-track */
  padding: 0;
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

.competitors-card {
  border-radius: var(--radius-md, 12px);
}

/* B-G7：竞品统计卡 */
.competitor-stats-row {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.competitor-stat-card {
  padding: 14px 16px;
  border-radius: var(--radius-md, 12px);
  border: 1px solid var(--el-border-color-lighter);
  background: var(--el-bg-color);

  .stat-value {
    font-size: 22px;
    font-weight: 600;
    line-height: 1.2;
    color: var(--el-text-color-primary);
  }

  .stat-value--text {
    font-size: 15px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .stat-label {
    margin-top: 4px;
    font-size: 12px;
    color: var(--el-text-color-secondary);
  }
}

/* B-G7：统计读取失败时的可见说明 */
.stats-unavailable {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: var(--radius-sm, 8px);
  background: var(--el-fill-color-light);
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

@media (max-width: 900px) {
  .competitor-stats-row {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

.competitor-name {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.competitor-url {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-top: 4px;
}

/* B-G7 / B-M2：空状态引导文案，替代「下半屏大面积空白」 */
.empty-guidance {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
  padding: 12px 16px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm, 8px);
  color: var(--el-text-color-secondary);
  font-size: 13px;

  .el-icon {
    color: var(--el-color-primary);
    flex-shrink: 0;
  }
}
</style>
