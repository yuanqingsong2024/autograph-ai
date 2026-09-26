<template>
  <div class="workflows-page page-background">

    <div class="page-track page-track--wide">

    <!-- 页面头部 -->
    <el-card class="page-header-card" shadow="never">
      <div class="page-title-bar">
        <div class="header-left">
          <h2 class="page-title">
            <el-icon><Connection /></el-icon>
            工作流自动化
          </h2>
          <el-tag type="info" size="small">{{ workflowList.length }} 个工作流</el-tag>
        </div>
        <div class="header-right">
          <el-button type="primary" @click="showCreateDialog">
            <el-icon><Plus /></el-icon> 新建工作流
          </el-button>
          <el-button @click="loadWorkflows">
            <el-icon><Refresh /></el-icon> 刷新
          </el-button>
        </div>
      </div>
    </el-card>

    <!-- 工作流卡片列表 -->
    <div v-loading="loading" class="workflow-grid">
      <el-empty v-if="!loading && workflowList.length === 0" description="暂无工作流，快来创建第一个吧">
        <el-button type="primary" @click="showCreateDialog">
          <el-icon><Plus /></el-icon> 立即创建
        </el-button>
      </el-empty>

      <div
        v-for="wf in workflowList"
        :key="wf.id"
        class="workflow-card"
        @click="openEditor(wf)"
      >
        <div class="card-header">
          <div class="card-title-row">
            <el-icon class="flow-icon"><Connection /></el-icon>
            <span class="card-title">{{ wf.name }}</span>
          </div>
          <el-dropdown trigger="click" @command="(cmd: string) => handleCommand(cmd, wf)">
            <el-button class="more-btn" text circle size="small" @click.stop>
              <el-icon><MoreFilled /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="edit">
                  <el-icon><Edit /></el-icon> 编辑
                </el-dropdown-item>
                <el-dropdown-item command="run" :disabled="!wf.is_active">
                  <el-icon><VideoPlay /></el-icon> 执行
                </el-dropdown-item>
                <el-dropdown-item command="history">
                  <el-icon><Clock /></el-icon> 执行记录
                </el-dropdown-item>
                <el-dropdown-item command="delete" divided>
                  <el-icon><Delete /></el-icon> 删除
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>

        <p class="card-desc">{{ wf.description || '暂无描述' }}</p>

        <div class="card-footer">
          <el-tag :type="wf.is_active ? 'success' : 'info'" size="small">
            {{ wf.is_active ? '已启用' : '已停用' }}
          </el-tag>
          <span class="card-time">{{ formatTime(wf.updated_at) }}</span>
        </div>
      </div>
    </div>

    <!-- 新建/编辑工作流对话框 -->
    <el-dialog
      v-model="createDialogVisible"
      :title="editingWorkflow ? '编辑工作流' : '新建工作流'"
      width="600px"
      :close-on-click-modal="false"
    >
      <el-form :model="formData" label-width="80px">
        <el-form-item label="名称" required>
          <el-input v-model="formData.name" placeholder="例如：每日热点采集并生成文章" maxlength="200" show-word-limit />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="formData.description" type="textarea" :rows="3" placeholder="描述工作流的用途" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSave">
          {{ editingWorkflow ? '保存修改' : '创建并进入编辑器' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- DAG 编辑器对话框 -->
    <el-dialog
      v-model="editorVisible"
      :title="`编辑工作流 — ${currentWorkflow?.name || ''}`"
      fullscreen
      :close-on-click-modal="false"
      class="editor-dialog"
    >
      <WorkflowEditor
        v-if="editorVisible && currentWorkflow"
        :workflow="currentWorkflow"
        @save="handleEditorSave"
        @run="handleRunWorkflow"
      />
    </el-dialog>

    <!-- 执行记录抽屉 -->
    <el-drawer v-model="historyDrawerVisible" title="执行记录" size="500px">
      <div v-loading="loadingRuns">
        <el-timeline v-if="runHistory.length > 0">
          <el-timeline-item
            v-for="run in runHistory"
            :key="run.id"
            :type="getRunStatusType(run.status)"
            :timestamp="run.created_at"
            placement="top"
          >
            <div class="run-item">
              <div class="run-header">
                <el-tag :type="getRunStatusType(run.status)" size="small">
                  {{ getRunStatusLabel(run.status) }}
                </el-tag>
                <span v-if="run.current_node" class="run-current">
                  当前节点: {{ run.current_node }}
                </span>
              </div>
              <p v-if="run.error" class="run-error">{{ run.error }}</p>
              <div class="run-time">
                <span v-if="run.started_at">开始: {{ run.started_at }}</span>
                <span v-if="run.completed_at"> | 结束: {{ run.completed_at }}</span>
              </div>
            </div>
          </el-timeline-item>
        </el-timeline>
        <el-empty v-else description="暂无执行记录" />
      </div>
    </el-drawer>
  
    </div>
</div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import {
  Connection, Plus, Refresh, MoreFilled, Edit,
  VideoPlay, Clock, Delete
} from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { workflows as workflowApi } from '@/api/modules/workflows'
import WorkflowEditor from './components/WorkflowEditor.vue'

// ---- 数据 ----
const loading = ref(false)
const saving = ref(false)
const workflowList = ref<any[]>([])
const createDialogVisible = ref(false)
const editorVisible = ref(false)
const historyDrawerVisible = ref(false)
const loadingRuns = ref(false)
const runHistory = ref<any[]>([])
const editingWorkflow = ref<any>(null)
const currentWorkflow = ref<any>(null)
const formData = ref({ name: '', description: '' })

// ---- 加载 ----
const loadWorkflows = async () => {
  loading.value = true
  try {
    const res = await workflowApi.list()
    workflowList.value = res.data?.data || []
  } catch (e: any) {
    ElMessage.error('加载工作流列表失败')
  } finally {
    loading.value = false
  }
}

onMounted(loadWorkflows)

// ---- 创建/编辑 ----
const showCreateDialog = () => {
  editingWorkflow.value = null
  formData.value = { name: '', description: '' }
  createDialogVisible.value = true
}

const handleSave = async () => {
  if (!formData.value.name.trim()) {
    ElMessage.warning('请输入工作流名称')
    return
  }
  saving.value = true
  try {
    if (editingWorkflow.value) {
      await workflowApi.update(editingWorkflow.value.id, {
        name: formData.value.name,
        description: formData.value.description
      })
      ElMessage.success('工作流已更新')
      createDialogVisible.value = false
      loadWorkflows()
    } else {
      // 创建时提供一个空 DAG
      const res = await workflowApi.create({
        name: formData.value.name,
        description: formData.value.description,
        dag_config: { nodes: [{ id: 'start', type: 'collect', label: '数据采集' }], edges: [] }
      })
      ElMessage.success('工作流已创建')
      createDialogVisible.value = false
      await loadWorkflows()
      // 自动打开编辑器
      const newId = res.data?.data?.id
      if (newId) {
        const detail = await workflowApi.get(newId)
        currentWorkflow.value = detail.data?.data
        editorVisible.value = true
      }
    }
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '操作失败')
  } finally {
    saving.value = false
  }
}

// ---- 编辑器 ----
const openEditor = async (wf: any) => {
  try {
    const res = await workflowApi.get(wf.id)
    currentWorkflow.value = res.data?.data
    editorVisible.value = true
  } catch {
    ElMessage.error('加载工作流失败')
  }
}

const handleEditorSave = async (dagConfig: any) => {
  if (!currentWorkflow.value) return
  try {
    await workflowApi.update(currentWorkflow.value.id, { dag_config: dagConfig })
    ElMessage.success('DAG 配置已保存')
    loadWorkflows()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '保存失败')
  }
}

// ---- 执行 ----
const handleRunWorkflow = async (wfOrId?: any) => {
  const id = typeof wfOrId === 'number' ? wfOrId :
    (wfOrId?.id ?? currentWorkflow.value?.id)
  if (!id) return
  try {
    await workflowApi.run(id)
    ElMessage.success('工作流已启动执行')
  } catch (e: any) {
    ElMessage.error('启动失败: ' + (e?.response?.data?.detail || ''))
  }
}

const loadRunHistory = async (wfId: number) => {
  loadingRuns.value = true
  try {
    const res = await workflowApi.runs(wfId)
    runHistory.value = res.data?.data || []
  } catch {
    ElMessage.error('加载执行记录失败')
  } finally {
    loadingRuns.value = false
  }
}

// ---- 操作命令 ----
const handleCommand = async (cmd: string, wf: any) => {
  switch (cmd) {
    case 'edit':
      editingWorkflow.value = wf
      formData.value = { name: wf.name, description: wf.description || '' }
      createDialogVisible.value = true
      break
    case 'run':
      await handleRunWorkflow(wf)
      break
    case 'history':
      historyDrawerVisible.value = true
      loadRunHistory(wf.id)
      break
    case 'delete':
      ElMessageBox.confirm('删除后不可恢复，是否继续？', '删除工作流', {
        type: 'warning',
        confirmButtonText: '确认删除',
        cancelButtonText: '取消'
      }).then(async () => {
        await workflowApi.remove(wf.id)
        ElMessage.success('已删除')
        loadWorkflows()
      }).catch(() => {})
      break
  }
}

// ---- 工具函数 ----
const formatTime = (t: string) => {
  if (!t || t === 'None') return '-'
  return t.replace('T', ' ').slice(0, 19)
}

const getRunStatusType = (s: string) => {
  const map: Record<string, string> = {
    success: 'success', failed: 'danger', running: 'warning', pending: 'info'
  }
  return (map[s] || 'info') as any
}

const getRunStatusLabel = (s: string) => {
  const map: Record<string, string> = {
    success: '成功', failed: '失败', running: '执行中', pending: '等待中', cancelled: '已取消'
  }
  return map[s] || s
}
</script>

<style scoped>
.workflows-page {
  /* width/padding owned by .page-track--wide */
  width: 100%;
  max-width: none;
  padding: 0;
  margin: 0;
}

.page-header-card {
  margin-bottom: 20px;
  border-radius: 12px;
}

.page-title-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.page-title {
  margin: 0;
  font-size: 20px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.workflow-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 16px;
}

.workflow-card {
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 12px;
  padding: 20px;
  cursor: pointer;
  transition: all 0.3s ease;
}

.workflow-card:hover {
  border-color: var(--el-color-primary);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
  transform: translateY(-2px);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.card-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.flow-icon {
  color: var(--el-color-primary);
  font-size: 20px;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
}

.card-desc {
  color: var(--el-text-color-secondary);
  font-size: 13px;
  margin: 12px 0;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.card-time {
  font-size: 12px;
  color: var(--el-text-color-placeholder);
}

.run-item {
  padding: 8px 0;
}

.run-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.run-current {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.run-error {
  color: var(--el-color-danger);
  font-size: 12px;
  margin: 4px 0;
}

.run-time {
  font-size: 12px;
  color: var(--el-text-color-placeholder);
}

.editor-dialog :deep(.el-dialog__body) {
  padding: 0;
  height: calc(100vh - 50px);
  overflow: hidden;
}
</style>
