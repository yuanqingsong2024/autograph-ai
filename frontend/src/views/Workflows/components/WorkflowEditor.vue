<template>
  <div class="workflow-editor">
    <!-- 顶部工具栏 -->
    <div class="editor-toolbar">
      <div class="toolbar-left">
        <el-button-group>
          <el-button size="small" @click="handleSave">
            <el-icon><Upload /></el-icon> 保存
          </el-button>
          <el-button size="small" type="success" @click="handleRun">
            <el-icon><VideoPlay /></el-icon> 立即执行
          </el-button>
        </el-button-group>
        <el-tag type="info" size="small" style="margin-left: 12px;">
          {{ nodes.length }} 个节点 · {{ edges.length }} 条连线
        </el-tag>
      </div>
      <div class="toolbar-right">
        <el-button size="small" text @click="showJsonPreview = !showJsonPreview">
          <el-icon><View /></el-icon> {{ showJsonPreview ? '隐藏' : '查看' }} JSON
        </el-button>
      </div>
    </div>

    <div class="editor-body">
      <!-- 左侧节点面板 -->
      <div class="node-palette">
        <h4 class="palette-title">节点类型</h4>
        <div
          v-for="nt in nodeTypes"
          :key="nt.type"
          class="palette-item"
          draggable="true"
          @dragstart="onDragStart($event, nt)"
        >
          <span class="palette-dot" :style="{ background: nt.color }"></span>
          <span class="palette-label">{{ nt.label }}</span>
        </div>
      </div>

      <!-- 中间画布 -->
      <div
        class="canvas"
        @drop="onDrop"
        @dragover.prevent
      >
        <!-- 连线 SVG 层 -->
        <svg class="edges-layer" :width="canvasWidth" :height="canvasHeight">
          <line
            v-for="(edge, idx) in edgeLines"
            :key="idx"
            :x1="edge.x1" :y1="edge.y1"
            :x2="edge.x2" :y2="edge.y2"
            stroke="var(--el-color-primary-light-3)"
            stroke-width="2"
            marker-end="url(#arrowhead)"
          />
          <defs>
            <marker id="arrowhead" markerWidth="10" markerHeight="7"
              refX="10" refY="3.5" orient="auto">
              <polygon points="0 0, 10 3.5, 0 7" fill="var(--el-color-primary)" />
            </marker>
          </defs>
          <!-- 正在连线中 -->
          <line
            v-if="connecting"
            :x1="connectStart.x" :y1="connectStart.y"
            :x2="connectEnd.x" :y2="connectEnd.y"
            stroke="var(--el-color-warning)"
            stroke-width="2"
            stroke-dasharray="5,5"
          />
        </svg>

        <!-- 节点层 -->
        <div
          v-for="node in nodes"
          :key="node.id"
          class="canvas-node"
          :class="{ selected: selectedNode?.id === node.id }"
          :style="{ left: node.x + 'px', top: node.y + 'px', borderColor: getNodeColor(node.type) }"
          @mousedown="startDragNode($event, node)"
          @click.stop="selectNode(node)"
        >
          <div class="node-header" :style="{ background: getNodeColor(node.type) }">
            <span class="node-type-label">{{ getNodeLabel(node.type) }}</span>
            <el-button class="node-delete" text size="small" @click.stop="removeNode(node.id)">
              <el-icon><Close /></el-icon>
            </el-button>
          </div>
          <div class="node-body">
            <span class="node-name">{{ node.label || node.id }}</span>
          </div>
          <!-- 输出锚点 -->
          <div
            class="anchor anchor-out"
            @mousedown.stop="startConnect($event, node)"
          ></div>
          <!-- 输入锚点 -->
          <div
            class="anchor anchor-in"
            @mouseup.stop="endConnect(node)"
          ></div>
        </div>
      </div>

      <!-- 右侧属性面板 -->
      <div class="props-panel">
        <template v-if="selectedNode">
          <h4 class="panel-title">节点属性</h4>
          <el-form label-position="top" size="small">
            <el-form-item label="节点 ID">
              <el-input v-model="selectedNode.id" disabled />
            </el-form-item>
            <el-form-item label="标签">
              <el-input v-model="selectedNode.label" placeholder="节点显示名" />
            </el-form-item>
            <el-form-item label="类型">
              <el-select v-model="selectedNode.type" style="width: 100%">
                <el-option
                  v-for="nt in nodeTypes"
                  :key="nt.type"
                  :label="nt.label"
                  :value="nt.type"
                />
              </el-select>
            </el-form-item>

            <!-- 动态参数 -->
            <el-divider>参数配置</el-divider>
            <template v-for="(schema, key) in getNodeParamsSchema(selectedNode.type)" :key="key">
              <el-form-item :label="schema.label">
                <el-input
                  v-if="schema.type === 'string'"
                  v-model="selectedNode.params[key]"
                  :placeholder="schema.default || ''"
                />
                <el-input-number
                  v-else-if="schema.type === 'number'"
                  v-model="selectedNode.params[key]"
                  :min="0"
                  style="width: 100%"
                />
                <el-select
                  v-else-if="schema.type === 'array'"
                  v-model="selectedNode.params[key]"
                  multiple filterable allow-create
                  default-first-option
                  placeholder="输入后回车添加"
                  style="width: 100%"
                />
              </el-form-item>
            </template>
          </el-form>
        </template>
        <div v-else class="empty-props">
          <el-icon :size="32"><InfoFilled /></el-icon>
          <p>点击节点查看属性</p>
          <p class="hint">从左侧拖拽节点到画布</p>
        </div>
      </div>
    </div>

    <!-- JSON 预览 -->
    <el-drawer v-model="showJsonPreview" title="DAG JSON 配置" size="500px">
      <pre class="json-preview">{{ dagJsonPretty }}</pre>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import {
  Upload, VideoPlay, View, Close, InfoFilled
} from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

// ---- Props & Emits ----
interface WorkflowData {
  id: number;
  name: string;
  dag_config?: { nodes: any[]; edges: any[] };
}

const props = defineProps<{ workflow: WorkflowData }>()
const emit = defineEmits<{
  (e: 'save', dagConfig: { nodes: any[]; edges: any[] }): void
  (e: 'run', id: number): void
}>()

// ---- 节点类型定义 ----
const nodeTypes = ref<any[]>([
  { type: 'collect', label: '数据采集', color: '#10B981', icon: 'Collection', params_schema: { platforms: { type: 'array', label: '目标平台' }, keywords: { type: 'array', label: '关键词' }, max_count: { type: 'number', label: '最大采集数', default: 10 } } },
  { type: 'ai_generate', label: 'AI 文本生成', color: '#3B82F6', icon: 'MagicStick', params_schema: { prompt: { type: 'string', label: '提示词' }, model_id: { type: 'string', label: '模型' }, source_node: { type: 'string', label: '上游节点 ID' }, max_tokens: { type: 'number', label: '最大 Token', default: 2000 } } },
  { type: 'ai_image', label: 'AI 图片生成', color: '#EF4444', icon: 'Picture', params_schema: { prompt: { type: 'string', label: '图片提示词' }, model_id: { type: 'string', label: '模型' }, size: { type: 'string', label: '尺寸', default: '1024x1024' }, source_node: { type: 'string', label: '上游节点 ID' } } },
  { type: 'filter', label: '数据过滤', color: '#10B981', icon: 'Filter', params_schema: { source_node: { type: 'string', label: '上游节点 ID' }, min_content_length: { type: 'number', label: '最小内容长度', default: 0 }, must_contain: { type: 'string', label: '必须包含关键词' } } },
  { type: 'save', label: '保存素材库', color: '#9CA3AF', icon: 'FolderAdd', params_schema: { source_node: { type: 'string', label: '上游节点 ID' }, tags: { type: 'array', label: '自动标签' } } },
  { type: 'publish', label: '发布', color: '#B37FEB', icon: 'Promotion', params_schema: { platforms: { type: 'array', label: '目标平台' }, source_node: { type: 'string', label: '上游节点 ID' } } },
])

// ---- 画布数据 ----
const nodes = ref<any[]>([])
const edges = ref<any[]>([])
const selectedNode = ref<any>(null)
const showJsonPreview = ref(false)
const canvasWidth = 2000
const canvasHeight = 1200

// ---- 初始化 ----
onMounted(() => {
  if (props.workflow?.dag_config) {
    const cfg = props.workflow.dag_config
    nodes.value = (cfg.nodes || []).map((n: any, i: number) => ({
      id: n.id,
      type: n.type,
      label: n.label || '',
      params: n.params || {},
      x: n.x ?? 80 + i * 220,
      y: n.y ?? 100 + (i % 3) * 120,
    }))
    edges.value = (cfg.edges || []).map((e: any) => ({
      source: e.source,
      target: e.target,
    }))
  }
})

// ---- 拖拽新建节点 ----
let draggedType: any = null
const onDragStart = (e: DragEvent, nt: any) => {
  draggedType = nt
  e.dataTransfer!.effectAllowed = 'copy'
}

const onDrop = (e: DragEvent) => {
  if (!draggedType) return
  const canvas = (e.currentTarget as HTMLElement).getBoundingClientRect()
  const x = e.clientX - canvas.left
  const y = e.clientY - canvas.top
  const id = `${draggedType.type}_${Date.now().toString(36)}`
  nodes.value.push({
    id,
    type: draggedType.type,
    label: draggedType.label,
    params: {},
    x, y
  })
  draggedType = null
}

// ---- 拖拽移动节点 ----
let dragNode: any = null
let dragOffset = { x: 0, y: 0 }

const startDragNode = (e: MouseEvent, node: any) => {
  dragNode = node
  dragOffset = { x: e.clientX - node.x, y: e.clientY - node.y }
  const onMove = (me: MouseEvent) => {
    node.x = me.clientX - dragOffset.x
    node.y = me.clientY - dragOffset.y
  }
  const onUp = () => {
    dragNode = null
    window.removeEventListener('mousemove', onMove)
    window.removeEventListener('mouseup', onUp)
  }
  window.addEventListener('mousemove', onMove)
  window.addEventListener('mouseup', onUp)
}

// ---- 连线 ----
const connecting = ref(false)
const connectStart = ref({ x: 0, y: 0 })
const connectEnd = ref({ x: 0, y: 0 })
let connectSourceNode: any = null

const startConnect = (e: MouseEvent, node: any) => {
  connectSourceNode = node
  connecting.value = true
  // 计算连线起点的坐标（节点的底部中心）
  connectStart.value = { x: node.x + 80, y: node.y + 70 }
  connectEnd.value = { x: node.x + 80, y: node.y + 70 }

  const onMove = (me: MouseEvent) => {
    const canvas = document.querySelector('.canvas')!.getBoundingClientRect()
    connectEnd.value = { x: me.clientX - canvas.left, y: me.clientY - canvas.top }
  }
  const onUp = () => {
    connecting.value = false
    connectSourceNode = null
    window.removeEventListener('mousemove', onMove)
    window.removeEventListener('mouseup', onUp)
  }
  window.addEventListener('mousemove', onMove)
  window.addEventListener('mouseup', onUp)
}

const endConnect = (targetNode: any) => {
  if (!connectSourceNode || connectSourceNode.id === targetNode.id) return
  // 避免重复连线
  const exists = edges.value.some(
    (e: any) => e.source === connectSourceNode.id && e.target === targetNode.id
  )
  if (!exists) {
    edges.value.push({ source: connectSourceNode.id, target: targetNode.id })
  }
  connecting.value = false
  connectSourceNode = null
}

// ---- 选择/删除节点 ----
const selectNode = (node: any) => {
  selectedNode.value = node
}

const removeNode = (nodeId: string) => {
  nodes.value = nodes.value.filter((n: any) => n.id !== nodeId)
  edges.value = edges.value.filter((e: any) => e.source !== nodeId && e.target !== nodeId)
  if (selectedNode.value?.id === nodeId) selectedNode.value = null
}

// ---- 连线坐标计算 ----
const edgeLines = computed(() => {
  const nodeMap: Record<string, any> = {}
  nodes.value.forEach((n: any) => { nodeMap[n.id] = n })
  return edges.value
    .filter((e: any) => nodeMap[e.source] && nodeMap[e.target])
    .map((e: any) => {
      const s = nodeMap[e.source]
      const t = nodeMap[e.target]
      return {
        x1: s.x + 80, y1: s.y + 70,
        x2: t.x + 80, y2: t.y,
      }
    })
})

// ---- 工具函数 ----
const getNodeColor = (type: string) => {
  const nt = nodeTypes.value.find((n: any) => n.type === type)
  return nt?.color || '#9CA3AF'
}

const getNodeLabel = (type: string) => {
  const nt = nodeTypes.value.find((n: any) => n.type === type)
  return nt?.label || type
}

const getNodeParamsSchema = (type: string) => {
  const nt = nodeTypes.value.find((n: any) => n.type === type)
  return nt?.params_schema || {}
}

// ---- 输出 DAG 配置 ----
const buildDagConfig = () => ({
  nodes: nodes.value.map((n: any) => ({
    id: n.id,
    type: n.type,
    label: n.label,
    params: n.params,
    x: n.x,
    y: n.y,
  })),
  edges: edges.value.map((e: any) => ({
    source: e.source,
    target: e.target,
  })),
})

const dagJsonPretty = computed(() => JSON.stringify(buildDagConfig(), null, 2))

const handleSave = () => {
  emit('save', buildDagConfig())
}

const handleRun = () => {
  handleSave()
  emit('run', props.workflow.id)
}
</script>

<style scoped>
.workflow-editor {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: var(--el-fill-color-blank);
}

.editor-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 16px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  background: var(--el-bg-color);
}

.editor-body {
  display: flex;
  flex: 1;
  overflow: hidden;
}

/* 左侧节点面板 */
.node-palette {
  width: 160px;
  border-right: 1px solid var(--el-border-color-lighter);
  padding: 12px;
  background: var(--el-bg-color);
  overflow-y: auto;
}

.palette-title {
  margin: 0 0 12px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.palette-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 8px;
  cursor: grab;
  margin-bottom: 6px;
  transition: background 0.2s;
  font-size: 13px;
}

.palette-item:hover {
  background: var(--el-fill-color-light);
}

.palette-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
}

/* 中间画布 */
.canvas {
  flex: 1;
  position: relative;
  overflow: auto;
  background:
    linear-gradient(90deg, var(--el-border-color-extra-light) 1px, transparent 1px),
    linear-gradient(var(--el-border-color-extra-light) 1px, transparent 1px);
  background-size: 20px 20px;
}

.edges-layer {
  position: absolute;
  top: 0;
  left: 0;
  pointer-events: none;
}

.canvas-node {
  position: absolute;
  width: 160px;
  background: var(--el-bg-color);
  border: 2px solid var(--el-border-color);
  border-radius: 10px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  cursor: move;
  user-select: none;
  transition: box-shadow 0.2s;
}

.canvas-node:hover,
.canvas-node.selected {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
}

.canvas-node.selected {
  border-width: 3px;
}

.node-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 4px 8px;
  border-radius: 8px 8px 0 0;
  color: #fff;
  font-size: 11px;
  font-weight: 600;
}

.node-delete {
  color: #fff !important;
  padding: 0;
}

.node-body {
  padding: 8px 10px;
  font-size: 13px;
}

.node-name {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 锚点 */
.anchor {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: var(--el-color-primary);
  border: 2px solid #fff;
  position: absolute;
  cursor: crosshair;
  z-index: 10;
}

.anchor-out {
  bottom: -6px;
  left: 50%;
  transform: translateX(-50%);
}

.anchor-in {
  top: -6px;
  left: 50%;
  transform: translateX(-50%);
}

/* 右侧属性面板 */
.props-panel {
  width: 260px;
  border-left: 1px solid var(--el-border-color-lighter);
  padding: 16px;
  background: var(--el-bg-color);
  overflow-y: auto;
}

.panel-title {
  margin: 0 0 12px;
  font-size: 14px;
}

.empty-props {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 200px;
  color: var(--el-text-color-placeholder);
  text-align: center;
}

.empty-props .hint {
  font-size: 12px;
  margin-top: 4px;
}

/* JSON 预览 */
.json-preview {
  background: var(--el-fill-color-darker);
  color: var(--el-color-success);
  padding: 16px;
  border-radius: 8px;
  font-size: 12px;
  line-height: 1.6;
  white-space: pre-wrap;
  overflow: auto;
  max-height: calc(100vh - 120px);
}
</style>
