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

        <!-- 竞品列表 -->
        <el-card class="competitors-card" shadow="never">
          <template #header>
            <div class="card-header">
              <span>竞争对手</span>
              <div class="header-actions">
                <el-button
                  data-testid="competitor-refresh"
                  :loading="loading"
                  @click="refreshList"
                >
                  <el-icon><Refresh /></el-icon>
                  刷新
                </el-button>
                <el-button type="primary" @click="openAddDialog">
                  <el-icon><Plus /></el-icon>
                  添加竞品
                </el-button>
              </div>
            </div>
          </template>

          <!-- B-S4 / N9：列表行数与后端总数不一致时如实提示，不静默 -->
          <el-alert
            v-if="listMismatched"
            data-testid="competitor-list-mismatch"
            class="list-mismatch"
            type="warning"
            show-icon
            :closable="false"
            :title="`列表显示 ${competitors.length} 条，但后端总数是 ${listTotal ?? '未知'} 条`"
          >
            <div class="list-mismatch-hint">
              刷新可能未取全数据（列表默认按分页返回）。请点「刷新」重新拉取后再确认新增/覆盖是否生效。
            </div>
          </el-alert>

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
            <el-button type="primary" :loading="adding" @click="handleAdd()">添加</el-button>
          </template>
        </el-dialog>
      </div>
    </div>

    </div>
</div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { User, Plus, Link, InfoFilled, Refresh } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import { seoCompetitors } from '@/api/modules/seo'
import {
  readCompetitorAddResult,
  isCompetitorAlreadyExistsError,
  readCompetitorExistsInfo,
  checkListConsistency,
} from './composables/competitorAdd'

const loading = ref(false)
const adding = ref(false)
const showAddDialog = ref(false)
const competitors = ref<any[]>([])
// B-S4 / N9：后端 /list 的 total 与列表同源，用于「刷新后列表与总数一致」校验
const listTotal = ref<number | null>(null)
// consistent / mismatch / unknown（后端未回传 total 时无法校验）
const listStatus = ref<'consistent' | 'mismatch' | 'unknown'>('unknown')
const listMismatched = computed(() => listStatus.value === 'mismatch')

const addForm = reactive({
  name: '',
  url: ''
})

// B-G4：可用按钮提交失败必须给可读原因，不再静默
const addErrors = reactive({ name: '', url: '' })

const headerStats = computed(() => [
  { value: competitors.value.length, label: '竞品数', type: 'primary' }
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

/** B-S4 / N9：手动刷新列表（新增/覆盖后核对列表与总数是否一致） */
async function refreshList() {
  await loadCompetitors()
  if (listStatus.value === 'consistent') {
    ElMessage.success(`列表已刷新，共 ${competitors.value.length} 条`)
  }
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
      // B-S4 / N9：列表行数与 total 不一致时如实提示（⛔ 不静默当成刷新成功）
      const check = checkListConsistency(res.data?.total, competitors.value.length)
      listTotal.value = check.total
      listStatus.value = check.status
    } else {
      ElMessage.error(res?.message || '加载竞品列表失败')
    }
  } catch (error: any) {
    ElMessage.error(error?.message || '加载竞品列表失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

async function handleAdd(overwrite = false) {
  if (!validateAddForm()) return
  adding.value = true
  try {
    const res = await seoCompetitors.add(addForm.name.trim(), addForm.url.trim(), overwrite)
    // B-S4 / N9：只认后端状态标 —— 仅 created / updated 才报成功，
    // ⛔ 不再无条件 ElMessage.success('竞品已添加')
    const { outcome } = readCompetitorAddResult(res)
    if (outcome === 'created') {
      ElMessage.success('竞品已添加')
    } else if (outcome === 'updated') {
      ElMessage.success('竞品名称已更新')
    } else {
      // 成功响应却没有状态标：如实说明，不谎报「已添加」
      ElMessage.warning('后端未返回添加结果状态，请刷新列表确认是否已保存')
    }
    showAddDialog.value = false
    addForm.name = ''
    addForm.url = ''
    await loadCompetitors()
  } catch (error: any) {
    // B-S4 / N9：同 URL 已存在 → 后端 409 + error_code=COMPETITOR_ALREADY_EXISTS，
    // 弹「已存在」并给覆盖/取消选择；覆盖 = 带 overwrite=true 重新提交（只改名称）。
    if (isCompetitorAlreadyExistsError(error)) {
      const info = readCompetitorExistsInfo(error)
      const existingName = info.name || info.domain || '该竞品'
      try {
        await ElMessageBox.confirm(
          `竞品「${existingName}」已在您的列表中。是否用「${addForm.name.trim()}」覆盖它的名称？`,
          '竞品已存在',
          {
            type: 'warning',
            confirmButtonText: '覆盖名称',
            cancelButtonText: '取消',
            distinguishCancelAndClose: true,
          },
        )
      } catch {
        // 取消 / 关闭：保持弹窗与输入不变，让用户改完再提交
        ElMessage.info('已取消，未修改竞品名称')
        return
      }
      // 用户确认覆盖 → 再次提交（overwrite=true）
      await submitOverwrite()
      return
    }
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

/** 覆盖名称：带 overwrite=true 重新提交，成功后关弹窗并刷新列表 */
async function submitOverwrite() {
  try {
    const res = await seoCompetitors.add(addForm.name.trim(), addForm.url.trim(), true)
    const { outcome } = readCompetitorAddResult(res)
    if (outcome === 'updated') {
      ElMessage.success('竞品名称已更新')
    } else if (outcome === 'created') {
      ElMessage.success('竞品已添加')
    } else {
      ElMessage.warning('后端未返回更新结果状态，请刷新列表确认是否已保存')
    }
    showAddDialog.value = false
    addForm.name = ''
    addForm.url = ''
    await loadCompetitors()
  } catch (error: any) {
    const raw = error?.response?.data ?? error?.data ?? error
    const detail =
      typeof raw === 'string' ? raw : raw?.message || raw?.detail || error?.message || ''
    ElMessage.error(detail ? `覆盖名称失败：${detail}` : '覆盖名称失败，请稍后重试')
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

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* B-S4 / N9：列表与总数不一致时的可见说明 */
.list-mismatch {
  margin-bottom: 12px;
}

.list-mismatch-hint {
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
