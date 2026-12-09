<template>
  <div class="briefs-page page-background">
    <div class="page-track page-track--wide">
      <div class="page-container">
        <div class="main-content-area">

          <PageHeader
            title="GEO Brief"
            subtitle="管理内容 Brief，从问题规划到生成"
            :icon="Document"
            :stats="headerStats"
            :compact="true"
          />

          <!-- 搜索和筛选 -->
          <el-card class="briefs-toolbar" shadow="never">
            <el-form inline @submit.prevent="loadBriefs">
              <el-form-item label="搜索">
                <el-input
                  v-model="searchQuery"
                  placeholder="搜索标题或种子关键词"
                  clearable
                  @clear="loadBriefs"
                  style="width: 200px"
                />
              </el-form-item>
              <el-form-item label="状态">
                <el-select
                  v-model="statusFilter"
                  placeholder="全部状态"
                  clearable
                  @change="loadBriefs"
                  style="width: 120px"
                >
                  <el-option label="草稿" value="draft" />
                  <el-option label="就绪" value="ready" />
                  <el-option label="已生成" value="used" />
                </el-select>
              </el-form-item>
              <el-form-item>
                <el-button type="primary" @click="loadBriefs">
                  <el-icon><Search /></el-icon>
                  搜索
                </el-button>
              </el-form-item>
            </el-form>
          </el-card>

          <!-- Brief 列表 -->
          <el-card class="briefs-list-card" shadow="never">
            <template #header>
              <div class="card-header">
                <span>Brief 列表</span>
                <!-- B-S6：「新建 Brief」打开本页抽屉式新建表单，不再跳到 /seo/keywords -->
                <el-button type="primary" @click="openEditor()">
                  <el-icon><Plus /></el-icon>
                  新建 Brief
                </el-button>
              </div>
            </template>

            <!-- 加载状态 -->
            <div v-if="loading" class="loading-state">
              <el-skeleton :rows="5" animated />
            </div>

            <!-- 空状态 -->
            <el-empty v-else-if="!briefs.length" description="还没有 Brief，点击「新建 Brief」开始">
              <el-button type="primary" @click="openEditor()">
                新建第一个 Brief
              </el-button>
            </el-empty>

            <!-- 列表 -->
            <el-table
              v-else
              :data="briefs"
              stripe
              @row-click="openEditor"
              style="cursor: pointer"
            >
              <el-table-column label="标题" prop="title" min-width="200">
                <template #default="{ row }">
                  <div class="brief-title">
                    <span>{{ row.title }}</span>
                    <el-tag size="small" :type="statusType(row.status)">
                      {{ statusLabel(row.status) }}
                    </el-tag>
                  </div>
                </template>
              </el-table-column>
              <el-table-column label="种子关键词" prop="seed_keyword" width="150" />
              <el-table-column label="问题数" prop="question_count" width="80" align="center" />
              <el-table-column label="目标平台" width="100">
                <template #default="{ row }">
                  {{ platformLabel(row.target_platform) }}
                </template>
              </el-table-column>
              <el-table-column label="更新时间" prop="updated_at" width="180">
                <template #default="{ row }">
                  {{ formatDate(row.updated_at) }}
                </template>
              </el-table-column>
              <el-table-column label="操作" width="180" fixed="right">
                <template #default="{ row }">
                  <el-button size="small" @click.stop="openEditor(row)">编辑</el-button>
                  <el-button size="small" type="primary" @click.stop="sendToCreation(row)">
                    生成
                  </el-button>
                  <el-button size="small" type="danger" @click.stop="confirmDelete(row)">
                    删除
                  </el-button>
                </template>
              </el-table-column>
            </el-table>

            <!-- 分页 -->
            <div class="pagination" v-if="total > pageSize">
              <el-pagination
                v-model:current-page="currentPage"
                :page-size="pageSize"
                :total="total"
                layout="prev, pager, next"
                @current-change="loadBriefs"
              />
            </div>
          </el-card>

        </div>
      </div>
    </div>

    <!-- Brief 编辑抽屉 -->
    <BriefEditorDrawer
      v-model="showEditor"
      :brief-id="currentBriefId"
      :initial-data="currentBriefData"
      @saved="onBriefSaved"
      @deleted="onBriefDeleted"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { Document, Search, Plus } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import { geoBriefs, type GeoBriefSummary } from '@/api/modules/geoBriefs'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

// 动态导入编辑器抽屉
import BriefEditorDrawer from './components/BriefEditorDrawer.vue'

const router = useRouter()

const loading = ref(false)
const briefs = ref<GeoBriefSummary[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const searchQuery = ref('')
const statusFilter = ref('')

// 编辑器相关
const showEditor = ref(false)
const currentBriefId = ref<number | null>(null)
const currentBriefData = ref<any>(null)

const headerStats = computed(() => [
  { value: total.value, label: '总计', type: 'primary' }
])

// 加载 Brief 列表
async function loadBriefs() {
  loading.value = true
  try {
    const res = await geoBriefs.list({
      page: currentPage.value,
      page_size: pageSize.value,
      q: searchQuery.value || undefined,
      status: statusFilter.value as any || undefined,
    })
    briefs.value = res.data.items
    total.value = res.data.total
  } catch (error: any) {
    ElMessage.error(error?.message || '加载失败')
  } finally {
    loading.value = false
  }
}

// B-S6：「去问题地图」保留跳转语义，由 Keywords 页签 ?tab=questions 真正选中「GEO 问题地图」
function goToKeywords() {
  router.push('/seo/keywords?tab=questions')
}

// 打开编辑器
async function openEditor(row?: GeoBriefSummary) {
  if (row) {
    currentBriefId.value = row.id
    currentBriefData.value = null
  } else {
    currentBriefId.value = null
    currentBriefData.value = null
  }
  showEditor.value = true
}

// 确认删除
async function confirmDelete(row: GeoBriefSummary) {
  try {
    await ElMessageBox.confirm(
      `确定要删除 Brief「${row.title}」吗？此操作不可恢复。`,
      '删除确认',
      { type: 'warning' }
    )
    await geoBriefs.delete(row.id)
    ElMessage.success('已删除')
    loadBriefs()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error?.message || '删除失败')
    }
  }
}

// 发送到创作中心
async function sendToCreation(row: GeoBriefSummary) {
  try {
    const res = await geoBriefs.generateSeed(row.id)
    const seed = res.data

    // 保存到 workflow store
    const workflowStore = useWorkflowStore()
    workflowStore.setTopicDraftSeed({
      sourceTopic: seed.sourceTopic,
      suggestedTitle: seed.suggestedTitle,
      summary: seed.summary,
      keywords: seed.keywords,
      geoSuggestions: seed.geoSuggestions,
      additionalRequirements: seed.additionalRequirements,
      briefId: seed.briefId,
    })

    ElMessage.success({ message: '已发送到创作中心', duration: 2000 })
    router.push('/creation-center?tab=generation')
  } catch (error: any) {
    ElMessage.error(error?.message || '操作失败')
  }
}

// 状态变化处理
function onBriefSaved() {
  showEditor.value = false
  loadBriefs()
}

function onBriefDeleted() {
  showEditor.value = false
  loadBriefs()
}

// 状态标签
function statusType(status: string) {
  const map: Record<string, string> = {
    draft: 'info',
    ready: 'success',
    used: 'warning'
  }
  return map[status] || 'info'
}

function statusLabel(status: string) {
  const map: Record<string, string> = {
    draft: '草稿',
    ready: '就绪',
    used: '已生成'
  }
  return map[status] || status
}

function platformLabel(platform: string | null) {
  const map: Record<string, string> = {
    wechat: '微信',
    weibo: '微博',
    xiaohongshu: '小红书',
    toutiao: '头条'
  }
  return platform ? map[platform] || platform : '-'
}

function formatDate(dateStr: string) {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

// 临时 mock workflow store（后续接入实际 store）
function useWorkflowStore() {
  return {
    setTopicDraftSeed: (seed: any) => {
      localStorage.setItem('topic_draft_seed', JSON.stringify(seed))
    }
  }
}

onMounted(() => {
  loadBriefs()
})
</script>

<style scoped>
.briefs-page {
  min-height: 100vh;
}

.briefs-toolbar {
  margin-bottom: 16px;
}

.briefs-list-card {
  margin-bottom: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.brief-title {
  display: flex;
  align-items: center;
  gap: 8px;
}

.loading-state {
  padding: 20px;
}

.pagination {
  margin-top: 16px;
  display: flex;
  justify-content: center;
}
</style>
