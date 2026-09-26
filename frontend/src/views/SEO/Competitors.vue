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
              <el-button type="primary" @click="showAddDialog = true">
                <el-icon><Plus /></el-icon>
                添加竞品
              </el-button>
            </div>
          </template>
          
          <el-table :data="competitors" v-loading="loading" stripe>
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
        </el-card>

        <!-- 添加竞品弹窗 -->
        <el-dialog v-model="showAddDialog" title="添加竞品" width="500px">
          <el-form :model="addForm" label-position="top">
            <el-form-item label="竞品名称" required>
              <el-input v-model="addForm.name" placeholder="如：竞品A" />
            </el-form-item>
            <el-form-item label="网站 URL" required>
              <el-input v-model="addForm.url" placeholder="https://example.com" />
            </el-form-item>
          </el-form>
          <template #footer>
            <el-button @click="showAddDialog = false">取消</el-button>
            <el-button type="primary" @click="handleAdd">添加</el-button>
          </template>
        </el-dialog>
      </div>
    </div>
  
    </div>
</div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue'
import { User, Plus, Link } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import { seoCompetitors } from '@/api/modules/seo'

const loading = ref(false)
const showAddDialog = ref(false)
const competitors = ref<any[]>([])

const addForm = reactive({
  name: '',
  url: ''
})

const headerStats = computed(() => [
  { value: competitors.value.length, label: '竞品数', type: 'primary' }
])

function formatNumber(num: number): string {
  if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M'
  if (num >= 1000) return (num / 1000).toFixed(1) + 'K'
  return String(num)
}

async function loadCompetitors() {
  loading.value = true
  try {
    const res = await seoCompetitors.list()
    if (res.code === 200) {
      competitors.value = res.data?.competitors || []
    }
  } catch (error) {
    console.error('加载竞品失败:', error)
  } finally {
    loading.value = false
  }
}

async function handleAdd() {
  if (!addForm.name || !addForm.url) return
  try {
    await seoCompetitors.add(addForm.name, addForm.url)
    showAddDialog.value = false
    addForm.name = ''
    addForm.url = ''
    loadCompetitors()
  } catch (error) {
    console.error('添加失败:', error)
  }
}

async function analyzeCompetitor(row: any) {
  try {
    await seoCompetitors.analyze(row.id)
    loadCompetitors()
  } catch (error) {
    console.error('分析失败:', error)
  }
}

async function compareWith(row: any) {
  console.log('对比:', row)
}

async function deleteCompetitor(row: any) {
  try {
    await seoCompetitors.delete(row.id)
    loadCompetitors()
  } catch (error) {
    console.error('删除失败:', error)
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
</style>
