<template>
  <div class="rank-tracking-page page-background">
    <div class="page-track page-track--wide">
    <!-- 页面头部 -->
    <div class="page-title-bar">
      <div class="header-left">
        <h1 class="page-title">排名追踪</h1>
        <p class="page-desc">追踪关键词在搜索引擎中的排名变化</p>
      </div>
      <div class="header-actions">
        <el-button type="primary" @click="showCreateDialog = true">
          <el-icon><Plus /></el-icon>
          新建配置
        </el-button>
      </div>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-cards">
      <el-row :gutter="16">
        <el-col :span="6">
          <div class="stat-card">
            <div class="stat-icon tracking">
              <el-icon><DataLine /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ stats.totalConfigs }}</div>
              <div class="stat-label">追踪配置</div>
            </div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="stat-card">
            <div class="stat-icon keywords">
              <el-icon><Key /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ stats.totalKeywords }}</div>
              <div class="stat-label">追踪关键词</div>
            </div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="stat-card">
            <div class="stat-icon top10">
              <el-icon><TrendCharts /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ stats.top10Count }}</div>
              <div class="stat-label">TOP 10 关键词</div>
            </div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="stat-card">
            <div class="stat-icon avg">
              <el-icon><Histogram /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ stats.avgPosition || '-' }}</div>
              <div class="stat-label">平均排名</div>
            </div>
          </div>
        </el-col>
      </el-row>
    </div>

    <!-- 筛选栏 -->
    <div class="filter-bar">
      <el-input
        v-model="searchKeyword"
        placeholder="搜索配置名称或域名..."
        style="width: 300px"
        clearable
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>
      <el-select v-model="filterStatus" placeholder="状态" style="width: 120px">
        <el-option label="全部" value="" />
        <el-option label="活跃" value="active" />
        <el-option label="暂停" value="inactive" />
      </el-select>
    </div>

    <!-- 配置列表 -->
    <div class="config-list">
      <el-empty v-if="filteredConfigs.length === 0" description="暂无追踪配置">
        <el-button type="primary" @click="showCreateDialog = true">创建第一个配置</el-button>
      </el-empty>

      <div v-else class="config-grid">
        <div
          v-for="config in filteredConfigs"
          :key="config.id"
          class="config-card"
          @click="viewConfig(config)"
        >
          <div class="config-header">
            <div class="config-status" :class="{ active: config.is_active }">
              {{ config.is_active ? '活跃' : '暂停' }}
            </div>
            <el-dropdown trigger="click" @command="handleCommand($event, config)">
              <el-icon class="config-menu"><MoreFilled /></el-icon>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="edit">编辑</el-dropdown-item>
                  <el-dropdown-item command="check">立即检查</el-dropdown-item>
                  <el-dropdown-item command="toggle">
                    {{ config.is_active ? '暂停' : '启用' }}
                  </el-dropdown-item>
                  <el-dropdown-item command="delete" divided>删除</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>

          <div class="config-body">
            <h3 class="config-name">{{ config.name || config.domain }}</h3>
            <div class="config-domain">
              <el-icon><Link /></el-icon>
              {{ config.domain }}
            </div>

            <div class="config-meta">
              <div class="meta-item">
                <el-icon><Key /></el-icon>
                {{ config.keyword_count || 0 }} 关键词
              </div>
              <div class="meta-item">
                <el-icon><Monitor /></el-icon>
                {{ getDeviceLabel(config.devices) }}
              </div>
            </div>

            <div class="config-schedule">
              <el-icon><Clock /></el-icon>
              {{ getScheduleLabel(config.schedule_interval) }}
            </div>
          </div>

          <div class="config-footer">
            <div v-if="config.summary" class="summary-stats">
              <span class="stat top3">TOP3: {{ config.summary.top3 }}</span>
              <span class="stat top10">TOP10: {{ config.summary.top4to10 }}</span>
              <span class="stat top20">TOP20: {{ config.summary.top11to20 }}</span>
            </div>
            <div v-else class="no-data">暂无数据</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 创建/编辑配置对话框 -->
    <el-dialog
      v-model="showCreateDialog"
      :title="editingConfig ? '编辑配置' : '新建排名追踪配置'"
      width="600px"
    >
      <el-form ref="formRef" :model="formData" :rules="formRules" label-width="100px">
        <el-form-item label="配置名称" prop="name">
          <el-input v-model="formData.name" placeholder="如: 我的网站排名追踪" />
        </el-form-item>

        <el-form-item label="追踪域名" prop="domain">
          <el-input v-model="formData.domain" placeholder="example.com" />
        </el-form-item>

        <el-form-item label="地理位置">
          <el-select v-model="formData.location_code" placeholder="选择位置" clearable>
            <el-option label="中国 - 北京" value="2154" />
            <el-option label="中国 - 上海" value="2155" />
            <el-option label="中国 - 广州" value="2160" />
            <el-option label="美国" value="2840" />
            <el-option label="英国" value="28242" />
          </el-select>
        </el-form-item>

        <el-form-item label="语言">
          <el-select v-model="formData.language_code" placeholder="选择语言">
            <el-option label="中文" value="zh" />
            <el-option label="英文" value="en" />
          </el-select>
        </el-form-item>

        <el-form-item label="追踪设备">
          <el-radio-group v-model="formData.devices">
            <el-radio label="both">桌面 + 移动</el-radio>
            <el-radio label="desktop">仅桌面</el-radio>
            <el-radio label="mobile">仅移动</el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="检查频率">
          <el-radio-group v-model="formData.schedule_interval">
            <el-radio label="daily">每日</el-radio>
            <el-radio label="weekly">每周</el-radio>
            <el-radio label="monthly">每月</el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="SERP 深度">
          <el-input-number v-model="formData.serp_depth" :min="10" :max="500" :step="10" />
          <span class="form-tip">检查搜索结果的前多少条</span>
        </el-form-item>

        <el-form-item label="备注">
          <el-input v-model="formData.notes" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmit">
          {{ editingConfig ? '保存' : '创建' }}
        </el-button>
      </template>
    </el-dialog>
      </div><!-- /.page-track -->
</div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, reactive } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import {
  Plus, DataLine, Key, TrendCharts, Histogram, Search,
  MoreFilled, Link, Monitor, Clock
} from '@element-plus/icons-vue'
import { rankTracking } from '@/api'

// Types
interface RankTrackingConfig {
  id: number
  name?: string
  domain: string
  devices: string
  schedule_interval: string
  is_active: boolean
  keyword_count: number
  summary?: {
    top3: number
    top4to10: number
    top11to20: number
  }
}

// State
const configs = ref<RankTrackingConfig[]>([])
const searchKeyword = ref('')
const filterStatus = ref('')
const showCreateDialog = ref(false)
const editingConfig = ref<RankTrackingConfig | null>(null)
const submitting = ref(false)
const formRef = ref<FormInstance>()

const formData = reactive({
  name: '',
  domain: '',
  location_code: '',
  location_name: '',
  language_code: 'zh',
  devices: 'both' as const,
  schedule_interval: 'weekly' as const,
  serp_depth: 100,
  notes: ''
})

const formRules: FormRules = {
  domain: [
    { required: true, message: '请输入追踪域名', trigger: 'blur' }
  ]
}

// Computed
const filteredConfigs = computed(() => {
  return configs.value.filter(config => {
    const matchKeyword = !searchKeyword.value || 
      config.name?.includes(searchKeyword.value) || 
      config.domain.includes(searchKeyword.value)
    const matchStatus = !filterStatus.value || 
      (filterStatus.value === 'active' && config.is_active) ||
      (filterStatus.value === 'inactive' && !config.is_active)
    return matchKeyword && matchStatus
  })
})

const stats = computed(() => {
  const totalConfigs = configs.value.length
  const totalKeywords = configs.value.reduce((sum, c) => sum + (c.keyword_count || 0), 0)
  const top10Count = configs.value.reduce((sum, c) => {
    return sum + (c.summary?.top3 || 0) + (c.summary?.top4to10 || 0)
  }, 0)
  
  return { totalConfigs, totalKeywords, top10Count, avgPosition: null }
})

// Methods
function getDeviceLabel(devices: string): string {
  const map: Record<string, string> = {
    desktop: '桌面端',
    mobile: '移动端',
    both: '桌面+移动'
  }
  return map[devices] || devices
}

function getScheduleLabel(schedule: string): string {
  const map: Record<string, string> = {
    daily: '每日检查',
    weekly: '每周检查',
    monthly: '每月检查'
  }
  return map[schedule] || schedule
}

async function loadConfigs() {
  try {
    const res = await rankTracking.getRankTrackingConfigs() as any
    if (res.success) {
      configs.value = res.data?.configs || []
    }
  } catch (error) {
    ElMessage.error('加载配置失败')
  }
}

function viewConfig(config: RankTrackingConfig) {
  // TODO: 导航到详情页
  console.log('View config:', config)
}

function handleCommand(command: string, config: RankTrackingConfig) {
  switch (command) {
    case 'edit':
      editConfig(config)
      break
    case 'check':
      triggerCheck(config)
      break
    case 'toggle':
      toggleConfig(config)
      break
    case 'delete':
      deleteConfig(config)
      break
  }
}

function editConfig(config: RankTrackingConfig) {
  editingConfig.value = config
  Object.assign(formData, {
    name: config.name || '',
    domain: config.domain,
    devices: config.devices,
    schedule_interval: config.schedule_interval,
    serp_depth: 100,
    notes: ''
  })
  showCreateDialog.value = true
}

async function triggerCheck(config: RankTrackingConfig) {
  try {
    const res = await rankTracking.triggerRankCheck(config.id) as any
    if (res.success) {
      ElMessage.success('排名检查已触发')
    }
  } catch (error) {
    ElMessage.error('触发检查失败')
  }
}

async function toggleConfig(config: RankTrackingConfig) {
  try {
    const res = await rankTracking.updateConfig(config.id, {
      is_active: !config.is_active
    }) as any
    if (res.success) {
      ElMessage.success(config.is_active ? '已暂停' : '已启用')
      loadConfigs()
    }
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

async function deleteConfig(config: RankTrackingConfig) {
  try {
    await ElMessageBox.confirm('确定要删除这个追踪配置吗？', '确认删除', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    const res = await rankTracking.deleteConfig(config.id) as any
    if (res.success) {
      ElMessage.success('删除成功')
      loadConfigs()
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

async function handleSubmit() {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    
    submitting.value = true
    try {
      if (editingConfig.value) {
        const res = await rankTracking.updateConfig(editingConfig.value.id, formData) as any
        if (res.success) {
          ElMessage.success('配置已更新')
          showCreateDialog.value = false
          loadConfigs()
        }
      } else {
        const res = await rankTracking.createConfig(formData) as any
        if (res.success) {
          ElMessage.success('配置已创建')
          showCreateDialog.value = false
          loadConfigs()
        }
      }
    } catch (error) {
      ElMessage.error('操作失败')
    } finally {
      submitting.value = false
    }
  })
}

onMounted(() => {
  loadConfigs()
})
</script>

<style scoped lang="scss">
.rank-tracking-page {
  /* width/padding owned by .page-track--wide */
  width: 100%;
  max-width: none;
  padding: 0;
}

.page-title-bar {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 24px;
}

.page-title {
  font-size: 24px;
  font-weight: 600;
  margin: 0 0 8px 0;
}

.page-desc {
  color: var(--text-muted);
  margin: 0;
}

.stats-cards {
  margin-bottom: 24px;
}

.stat-card {
  background: var(--surface-card);
  border-radius: var(--radius-sm, 8px);
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: var(--radius-md, 12px);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  
  &.tracking { background: #e6f7ff; color: #1890ff; }
  &.keywords { background: #f6ffed; color: #52c41a; }
  &.top10 { background: #fff7e6; color: #faad14; }
  &.avg { background: #f9f0ff; color: #722ed1; }
}

.stat-value {
  font-size: 28px;
  font-weight: 600;
  color: var(--text-strong);
}

.stat-label {
  color: var(--text-muted);
  font-size: 14px;
}

.filter-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 24px;
}

.config-list {
  min-height: 400px;
}

.config-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 16px;
}

.config-card {
  background: var(--surface-card);
  border-radius: var(--radius-sm, 8px);
  padding: 20px;
  cursor: pointer;
  transition: all 0.3s;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
  
  &:hover {
    transform: translateY(-4px);
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
  }
}

.config-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.config-status {
  font-size: 12px;
  padding: 2px 8px;
  border-radius: var(--radius-xs, 4px);
  background: #f5f5f5;
  color: var(--text-muted);
  
  &.active {
    background: #f6ffed;
    color: #52c41a;
  }
}

.config-menu {
  cursor: pointer;
  &:hover { color: #1890ff; }
}

.config-body {
  margin-bottom: 16px;
}

.config-name {
  font-size: 18px;
  font-weight: 600;
  margin: 0 0 8px 0;
}

.config-domain {
  display: flex;
  align-items: center;
  gap: 4px;
  color: #606266;
  font-size: 14px;
  margin-bottom: 12px;
}

.config-meta {
  display: flex;
  gap: 16px;
  margin-bottom: 8px;
  
  .meta-item {
    display: flex;
    align-items: center;
    gap: 4px;
    font-size: 13px;
    color: var(--text-muted);
  }
}

.config-schedule {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: var(--text-muted);
}

.config-footer {
  padding-top: 12px;
  border-top: 1px solid #f0f0f0;
}

.summary-stats {
  display: flex;
  gap: 12px;
  
  .stat {
    font-size: 13px;
    font-weight: 500;
    
    &.top3 { color: #52c41a; }
    &.top10 { color: #1890ff; }
    &.top20 { color: #faad14; }
  }
}

.no-data {
  color: #c0c4cc;
  font-size: 13px;
  text-align: center;
}

.form-tip {
  margin-left: 8px;
  color: var(--text-muted);
  font-size: 12px;
}
</style>
