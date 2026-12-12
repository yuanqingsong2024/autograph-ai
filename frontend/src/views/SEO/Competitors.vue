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

        <!-- B-G7：统计卡 —— 三项指标全部由真实列表数据派生（无数据时显示「—」，不写死 0） -->
        <div class="stats-row" data-test="competitors-stats">
          <el-card class="stat-card" shadow="never">
            <div class="stat-value" data-test="stat-total">{{ stats.total }}</div>
            <div class="stat-label">竞品总数</div>
            <div class="stat-hint">已添加的竞品网站数量</div>
          </el-card>
          <el-card class="stat-card" shadow="never">
            <div class="stat-value" data-test="stat-weekly">{{ stats.analyzedThisWeek }}</div>
            <div class="stat-label">本周分析</div>
            <div class="stat-hint">近 7 天内有分析记录的竞品数</div>
          </el-card>
          <el-card class="stat-card" shadow="never">
            <div class="stat-value" data-test="stat-da">{{ stats.avgDomainAuthority }}</div>
            <div class="stat-label">平均域名权重</div>
            <div class="stat-hint">
              {{ stats.daSampleCount > 0 ? `基于 ${stats.daSampleCount} 个有数据的竞品` : '暂无域名权重数据' }}
            </div>
          </el-card>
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

          <!-- B-G7 / B-M2：空状态下给引导说明，替代「下半屏大面积空白」 -->
          <div v-if="!loading && competitors.length === 0" class="empty-guidance" data-test="competitors-empty">
            <el-icon><InfoFilled /></el-icon>
            <div class="empty-guidance-body">
              <div class="empty-guidance-title">还没有添加任何竞品</div>
              <ol class="empty-guidance-steps">
                <li>点击右上角「添加竞品」，填入竞品名称与网址（需以 http:// 或 https:// 开头）。</li>
                <li>添加后点该行的「分析」，系统会抓取域名权重、外链与页面指标。</li>
                <li>数据回来后，上方「本周分析」「平均域名权重」会同步更新，并可与自己的站点做对比。</li>
              </ol>
            </div>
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
import { seoCompetitors } from '@/api/modules/seo'

const loading = ref(false)
const adding = ref(false)
const showAddDialog = ref(false)
const competitors = ref<any[]>([])

const addForm = reactive({
  name: '',
  url: ''
})

// B-G4：可用按钮提交失败必须给可读原因，不再静默
const addErrors = reactive({ name: '', url: '' })

const headerStats = computed(() => [
  { value: competitors.value.length, label: '竞品数', type: 'primary' }
]);

/**
 * B-G7：统计卡数据 —— 全部由真实列表派生，不写死任何常量。
 *
 * - total：列表长度
 * - analyzedThisWeek：last_analyzed 落在近 7 天内的条数（无时间戳的不计）
 * - avgDomainAuthority：对有数值的 domain_authority 取平均；无样本时显示「—」
 *   （显示 0.0 会被读成「权重真的是 0」，与「没有数据」混为一谈）
 */
const stats = computed(() => {
  const rows = competitors.value;
  const now = Date.now();
  const WEEK_MS = 7 * 24 * 60 * 60 * 1000;

  const analyzedThisWeek = rows.filter((row) => {
    if (!row?.last_analyzed) return false;
    const ts = new Date(row.last_analyzed).getTime();
    if (Number.isNaN(ts)) return false;
    return now - ts <= WEEK_MS;
  }).length;

  const daValues = rows
    .map((row) => Number(row?.domain_authority))
    .filter((value) => Number.isFinite(value) && value > 0);

  const avgDa =
    daValues.length > 0
      ? (daValues.reduce((sum, value) => sum + value, 0) / daValues.length).toFixed(1)
      : '—';

  return {
    total: rows.length,
    analyzedThisWeek,
    avgDomainAuthority: avgDa,
    daSampleCount: daValues.length,
  };
});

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

/* B-G7：统计卡 —— 三列自适应，窄屏回落为单列 */
.stats-row {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--page-gap, 12px);

  @media (max-width: 900px) {
    grid-template-columns: minmax(0, 1fr);
  }
}

.stat-card {
  border-radius: var(--radius-md, 12px);
  text-align: center;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  line-height: 1.2;
  color: var(--el-text-color-primary);
}

.stat-label {
  margin-top: 4px;
  font-size: 14px;
  color: var(--el-text-color-regular);
}

.stat-hint {
  margin-top: 2px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.competitors-card {
  border-radius: var(--radius-md, 12px);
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
  align-items: flex-start;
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
    margin-top: 2px;
  }
}

.empty-guidance-title {
  font-weight: 600;
  color: var(--el-text-color-regular);
}

.empty-guidance-steps {
  margin: 6px 0 0;
  padding-left: 18px;
  line-height: 1.7;
}
</style>
