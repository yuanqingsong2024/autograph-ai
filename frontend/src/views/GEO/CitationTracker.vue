<template>
  <div class="citation-tracker page-background">

    <div class="page-track">

    <!-- 页面标题 -->
    <div class="page-title-bar">
      <h1>AI 引用追踪</h1>
      <p class="page-desc">基于公开网页检索（Jina Reader 代理）做引用线索检测。各平台 <code>supports_citation_check</code> 目前均为 false，并非各平台官方引用接口。结果仅供参考。</p>
    </div>

    <!-- Playbook 使用说明 -->
    <el-collapse class="citation-playbook" model-value="[]">
      <el-collapse-item title="观察 vs 验证 · 使用说明" name="playbook">
        <div class="playbook-content">
          <div class="playbook-section">
            <h4>能做什么</h4>
            <ul>
              <li>通过网页检索（Jina Reader）观察你的内容是否被 AI 引用</li>
              <li>记录观察到的引用片段和位置</li>
              <li>人工标记验证：提供证据链接确认某平台确实引用了你的内容</li>
            </ul>
          </div>
          <div class="playbook-section">
            <h4>不能做什么</h4>
            <ul>
              <li>这不依赖各平台官方引用接口</li>
              <li>观察结果 ≠ 各平台官方引用数据</li>
              <li>无法保证覆盖所有 AI 模型的引用情况</li>
            </ul>
          </div>
          <div class="playbook-section">
            <h4>与可引用性评分的关系</h4>
            <ul>
              <li>「可引用性评分」衡量内容被引用的潜力（结构化、有引用价值）</li>
              <li>「引用观察」记录实际被引用的证据</li>
              <li>提高可引用性 ≠ 一定被引用，但有助于被考虑引用</li>
            </ul>
          </div>
          <div class="playbook-section">
            <h4>无 API Key 时</h4>
            <ul>
              <li>若未配置 Jina Reader API Key，观察请求可能返回 503 错误</li>
              <li>此时请配置有效的 Jina API Key 后重试</li>
            </ul>
          </div>
        </div>
      </el-collapse-item>
    </el-collapse>

    <!-- KPI 卡片 -->
    <div class="citation-kpi-grid" v-if="stats">
      <div class="citation-kpi-card">
        <div class="citation-kpi-content">
          <div class="citation-kpi-icon citation-kpi-icon--tracks">
            <el-icon><DataAnalysis /></el-icon>
          </div>
          <div class="citation-kpi-info">
            <span class="citation-kpi-value">{{ stats.total_tracks }}</span>
            <span class="citation-kpi-label">追踪总数</span>
          </div>
        </div>
      </div>
      <div class="citation-kpi-card">
        <div class="citation-kpi-content">
          <div class="citation-kpi-icon citation-kpi-icon--cited">
            <el-icon><CircleCheck /></el-icon>
          </div>
          <div class="citation-kpi-info">
            <span class="citation-kpi-value">{{ stats.cited_tracks }}</span>
            <span class="citation-kpi-label">已观察</span>
          </div>
        </div>
      </div>
      <div class="citation-kpi-card">
        <div class="citation-kpi-content">
          <div class="citation-kpi-icon citation-kpi-icon--rate">
            <el-icon><TrendCharts /></el-icon>
          </div>
          <div class="citation-kpi-info">
            <el-tooltip content="用户验证的引用占总追踪比例">
              <span class="citation-kpi-value">{{ stats.citation_rate }}%</span>
            </el-tooltip>
            <span class="citation-kpi-label">观察命中率</span>
          </div>
        </div>
      </div>
      <div class="citation-kpi-card">
        <div class="citation-kpi-content">
          <div class="citation-kpi-icon citation-kpi-icon--platforms">
            <el-icon><Monitor /></el-icon>
          </div>
          <div class="citation-kpi-info">
            <span class="citation-kpi-value">{{ stats.platform_stats?.length || 0 }}</span>
            <span class="citation-kpi-label">监测平台</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 标签页 -->
    <el-tabs v-model="activeTab" class="main-tabs">
      <!-- 引用观察 -->
      <el-tab-pane label="引用观察" name="check">
        <div class="check-section">
          <el-card class="input-card">
            <template #header>
              <div class="card-header">
                <span>输入内容进行引用观察</span>
              </div>
            </template>
            
            <el-form :model="checkForm" label-width="100px">
              <el-form-item label="内容标题">
                <el-input v-model="checkForm.title" placeholder="输入内容标题" />
              </el-form-item>
              <el-form-item label="内容正文">
                <el-input
                  v-model="checkForm.content"
                  type="textarea"
                  :rows="8"
                  placeholder="输入要检测的内容正文..."
                />
              </el-form-item>
              <el-form-item label="选择平台">
                <el-select
                  v-model="checkForm.platform"
                  placeholder="全部平台（推荐）"
                  clearable
                  style="width: 200px"
                >
                  <el-option label="全部平台" value="" />
                  <el-option
                    v-for="p in platforms"
                    :key="p.id"
                    :label="p.name"
                    :value="p.id"
                  />
                </el-select>
              </el-form-item>
              <el-form-item label="自定义关键词">
                <el-select
                  v-model="checkForm.keywords"
                  multiple
                  filterable
                  allow-create
                  default-first-option
                  placeholder="输入关键词后按回车添加"
                  style="width: 100%"
                />
              </el-form-item>
              <el-form-item>
                <el-button type="primary" @click="handleCheck" :loading="checking">
                  {{ checking ? '检测中...' : '开始检测' }}
                </el-button>
              </el-form-item>
            </el-form>
          </el-card>

          <!-- 检测结果 -->
          <el-card v-if="checkResults.length > 0" class="results-card">
            <template #header>
              <div class="card-header">
                <span>检测结果</span>
              </div>
            </template>
            
            <div class="results-summary" v-if="summary">
              <p>追踪平台: <strong>{{ summary.total_tracked }}</strong> 个</p>
            </div>

            <el-table :data="checkResults" stripe class="results-table">
              <el-table-column prop="platform_name" label="平台" width="120">
                <template #default="{ row }">
                  <el-tag :type="row.was_cited ? 'success' : 'info'">
                    {{ row.platform_name }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="status" label="状态" width="100">
                <template #default="{ row }">
                  <el-tag :type="row.was_cited ? 'success' : row.status === 'error' ? 'danger' : 'info'" size="small">
                    {{ row.was_cited ? '已观察' : row.status === 'error' ? '错误' : '未观察' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="method" label="方法" width="100">
                <template #default="{ row }">
                  {{ row.method || '-' }}
                </template>
              </el-table-column>
              <el-table-column prop="citation_position" label="位置" width="80">
                <template #default="{ row }">
                  {{ row.citation_position || '-' }}
                </template>
              </el-table-column>
              <el-table-column prop="citation_relevance" label="相关性" width="100">
                <template #default="{ row }">
                  <el-progress
                    v-if="row.citation_relevance"
                    :percentage="Math.round(row.citation_relevance * 100)"
                    :color="getProgressColor(row.citation_relevance)"
                  />
                  <span v-else>-</span>
                </template>
              </el-table-column>
              <el-table-column prop="citation_snippet" label="观察片段" min-width="200">
                <template #default="{ row }">
                  <div v-if="row.citation_snippet" class="snippet-text">
                    {{ row.citation_snippet }}
                  </div>
                  <span v-else class="text-muted">-</span>
                </template>
              </el-table-column>
              <el-table-column prop="scanned_at" label="检测时间" width="160">
                <template #default="{ row }">
                  {{ formatTime(row.scanned_at) }}
                </template>
              </el-table-column>
            </el-table>
          </el-card>
        </div>
      </el-tab-pane>

      <!-- 追踪任务 -->
      <el-tab-pane label="追踪任务" name="tracks">
        <div class="tracks-section">
          <!-- 筛选和操作 -->
          <div class="tracks-toolbar">
            <el-form inline>
              <el-form-item label="状态">
                <el-select v-model="trackFilter.status" placeholder="全部" clearable style="width: 120px">
                  <el-option label="已观察" value="cited" />
                  <el-option label="未观察" value="not_cited" />
                  <el-option label="扫描中" value="scanned" />
                  <el-option label="错误" value="error" />
                </el-select>
              </el-form-item>
              <el-form-item label="平台">
                <el-select v-model="trackFilter.platform" placeholder="全部" clearable style="width: 150px">
                  <el-option
                    v-for="p in platforms"
                    :key="p.id"
                    :label="p.name"
                    :value="p.id"
                  />
                </el-select>
              </el-form-item>
              <el-form-item>
                <el-button @click="loadTracks">筛选</el-button>
                <el-button @click="resetFilter">重置</el-button>
              </el-form-item>
            </el-form>
          </div>

          <!-- 追踪列表 -->
          <el-table :data="tracks" v-loading="loadingTracks" stripe>
            <el-table-column prop="content_title" label="内容标题" min-width="200" show-overflow-tooltip />
            <el-table-column prop="platform_name" label="平台" width="120">
              <template #default="{ row }">
                <el-tag>{{ row.platform_name }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="citation_status" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.citation_status)">
                  {{ getStatusText(row.citation_status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="citation_count" label="观察次数" width="100">
              <template #default="{ row }">
                {{ row.citation_count || 0 }}
              </template>
            </el-table-column>
            <el-table-column prop="last_cited_at" label="最近观察" width="160">
              <template #default="{ row }">
                {{ formatTime(row.last_cited_at) }}
              </template>
            </el-table-column>
            <el-table-column prop="last_scan_at" label="最近扫描" width="160">
              <template #default="{ row }">
                {{ formatTime(row.last_scan_at) }}
              </template>
            </el-table-column>
            <el-table-column label="操作" width="200" fixed="right">
              <template #default="{ row }">
                <el-button size="small" type="primary" link @click="openVerifyDialog(row)">
                  标记验证
                </el-button>
                <el-button size="small" type="primary" link @click="viewTrackDetail(row)">
                  详情
                </el-button>
                <el-button size="small" type="warning" link @click="rescanTrack(row)">
                  重新扫描
                </el-button>
                <el-button size="small" type="danger" link @click="deleteTrack(row)">
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <!-- 分页 -->
          <div class="pagination-wrapper">
            <el-pagination
              v-model:current-page="trackFilter.page"
              :page-size="trackFilter.page_size"
              :total="tracksTotal"
              layout="total, prev, pager, next"
              @current-change="loadTracks"
            />
          </div>
        </div>
      </el-tab-pane>

      <!-- 平台统计 -->
      <el-tab-pane label="平台统计" name="stats">
        <div class="stats-section">
          <el-row :gutter="20">
            <el-col :span="12">
              <el-card>
                <template #header>
                  <span>各平台观察情况</span>
                </template>
                <div v-if="stats?.platform_stats" class="platform-stats">
                  <div
                    v-for="ps in stats.platform_stats"
                    :key="ps.platform"
                    class="platform-stat-item"
                  >
                    <div class="platform-stat-header">
                      <span class="platform-name">{{ ps.platform_name }}</span>
                      <span class="platform-rate">{{ ps.rate }}%</span>
                    </div>
                    <el-progress
                      :percentage="ps.rate"
                      :color="getProgressColor(ps.rate / 100)"
                      :show-text="false"
                    />
                    <div class="platform-stat-detail">
                      已观察 {{ ps.cited }} / 总追踪 {{ ps.total }}
                    </div>
                  </div>
                </div>
              </el-card>
            </el-col>
            <el-col :span="12">
              <el-card>
                <template #header>
                  <span>最近观察</span>
                </template>
                <el-timeline v-if="stats?.recent_citations?.length">
                  <el-timeline-item
                    v-for="citation in stats.recent_citations"
                    :key="citation.id"
                    :timestamp="formatTime(citation.last_cited_at)"
                    placement="top"
                  >
                    <el-card class="citation-item">
                      <h4>{{ citation.content_title }}</h4>
                      <p>
                        <el-tag size="small">{{ citation.platform_name }}</el-tag>
                      </p>
                    </el-card>
                  </el-timeline-item>
                </el-timeline>
                <el-empty v-else description="暂无观察记录" />
              </el-card>
            </el-col>
          </el-row>
        </div>
      </el-tab-pane>
    </el-tabs>

    <!-- 追踪详情对话框 -->
    <el-dialog v-model="detailDialogVisible" title="追踪详情" width="800px">
      <div v-if="selectedTrack" class="track-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="内容标题">{{ selectedTrack.content_title }}</el-descriptions-item>
          <el-descriptions-item label="监测平台">
            <el-tag>{{ selectedTrack.platform_name }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="观察状态">
            <el-tag :type="getStatusType(selectedTrack.citation_status)">
              {{ getStatusText(selectedTrack.citation_status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="累计观察次数">
            {{ selectedTrack.citation_count || 0 }}
          </el-descriptions-item>
          <el-descriptions-item label="首次观察时间">
            {{ formatTime(selectedTrack.first_cited_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="最近观察时间">
            {{ formatTime(selectedTrack.last_cited_at) }}
          </el-descriptions-item>
        </el-descriptions>

        <h4 style="margin-top: 20px">观察片段</h4>
        <el-card v-if="selectedTrack.citation_snippet" class="snippet-card">
          {{ selectedTrack.citation_snippet }}
        </el-card>
        <el-empty v-else description="暂无观察片段" />

        <h4 style="margin-top: 20px">历史记录</h4>
        <el-table :data="trackHistory" stripe size="small">
          <el-table-column prop="scanned_at" label="扫描时间" width="160">
            <template #default="{ row }">
              {{ formatTime(row.scanned_at) }}
            </template>
          </el-table-column>
          <el-table-column prop="was_cited" label="结果" width="100">
            <template #default="{ row }">
              <el-tag :type="row.was_cited ? 'success' : 'info'" size="small">
                {{ row.was_cited ? '已观察' : '未观察' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="citation_position" label="位置" width="80" />
          <el-table-column prop="search_query" label="搜索词" min-width="150" />
        </el-table>
      </div>
    </el-dialog>

    <!-- 验证对话框 -->
    <el-dialog v-model="verifyDialogVisible" title="标记验证" width="500px">
      <el-form :model="verifyForm" label-width="100px">
        <el-form-item label="内容标题">
          <span>{{ selectedTrack?.content_title }}</span>
        </el-form-item>
        <el-form-item label="平台标签" required>
          <el-select v-model="verifyForm.platform_label" placeholder="选择平台" style="width: 100%">
            <el-option label="Kimi" value="kimi" />
            <el-option label="豆包" value="doubao" />
            <el-option label="文心" value="wenxin" />
            <el-option label="DeepSeek" value="deepseek" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="证据链接">
          <el-input v-model="verifyForm.evidence_url" placeholder="输入证据页面 URL（可选）" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="verifyForm.notes" type="textarea" :rows="3" placeholder="输入备注说明（可选）" />
        </el-form-item>
        <el-form-item>
          <el-checkbox v-model="verifyForm.is_denied">否定（此平台未引用）</el-checkbox>
        </el-form-item>
        <el-form-item>
          <span class="form-tip">证据链接或备注至少填写一项</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="verifyDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="verifyLoading" @click="submitVerify">提交验证</el-button>
      </template>
    </el-dialog>

  </div>
</div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { DataAnalysis, CircleCheck, TrendCharts, Monitor } from '@element-plus/icons-vue'
import {
  observeCitation,
  getCitationPlatforms,
  getCitationTracks,
  getCitationTrackDetail,
  rescanCitationTrack,
  deleteCitationTrack,
  getCitationStats,
  createCitationTrack,
  verifyCitation,
} from '@/api/modules/citationTracker'
import type { AIPlatform, CitationTrack, CitationHistory } from '@/api/modules/citationTracker'

// 状态
const activeTab = ref('check')
const checking = ref(false)
const loadingTracks = ref(false)
const detailDialogVisible = ref(false)

// 验证对话框状态
const verifyDialogVisible = ref(false)
const verifyForm = reactive({
  platform_label: '',
  evidence_url: '',
  notes: '',
  is_denied: false,
})
const verifyLoading = ref(false)

// 表单
const checkForm = reactive({
  title: '',
  content: '',
  platform: '',
  keywords: [] as string[],
})

// 数据
const platforms = ref<AIPlatform[]>([])
const checkResults = ref<any[]>([])
const summary = ref<any>(null)
const tracks = ref<CitationTrack[]>([])
const tracksTotal = ref(0)
const stats = ref<any>(null)
const selectedTrack = ref<any>(null)
const trackHistory = ref<CitationHistory[]>([])

// 筛选
const trackFilter = reactive({
  page: 1,
  page_size: 20,
  status: '',
  platform: '',
})

// 加载平台列表
async function loadPlatforms() {
  try {
    const res = await getCitationPlatforms()
    if (res.data?.platforms) {
      platforms.value = res.data.platforms
    }
  } catch (error) {
    console.error('加载平台列表失败:', error)
  }
}

// 加载统计数据
async function loadStats() {
  try {
    const res = await getCitationStats()
    if (res.data) {
      stats.value = res.data
    }
  } catch (error) {
    console.error('加载统计失败:', error)
  }
}

// 加载追踪列表
async function loadTracks() {
  loadingTracks.value = true
  try {
    const res = await getCitationTracks({
      page: trackFilter.page,
      page_size: trackFilter.page_size,
      status: trackFilter.status || undefined,
      platform: trackFilter.platform || undefined,
    })
    if (res.data) {
      tracks.value = res.data.tracks || []
      tracksTotal.value = res.data.total || 0
    }
  } catch (error) {
    console.error('加载追踪列表失败:', error)
  } finally {
    loadingTracks.value = false
  }
}

// 重置筛选
function resetFilter() {
  trackFilter.status = ''
  trackFilter.platform = ''
  trackFilter.page = 1
  loadTracks()
}

// 检测观察
async function handleCheck() {
  if (!checkForm.content) {
    ElMessage.warning('请输入内容正文')
    return
  }

  // 最多 5 个关键词
  const keywords = checkForm.keywords.slice(0, 5)

  checking.value = true
  try {
    const res = await observeCitation({
      content_title: checkForm.title || '未命名内容',
      content_url: undefined, // 用户未填则不传
      tracking_keywords: keywords,
    })

    if (res.data) {
      const observation = res.data.observation
      // 构造单条结果用于结果区展示
      checkResults.value = [{
        platform_name: observation.provider || 'AI 平台',
        was_cited: observation.status === 'observed',
        citation_position: undefined,
        citation_relevance: observation.confidence === 'high' ? 1 : observation.confidence === 'low' ? 0.5 : undefined,
        citation_snippet: observation.snippet || undefined,
        scanned_at: observation.observed_at || new Date().toISOString(),
        method: observation.method,
        status: observation.status,
        matched_by: observation.matched_by,
        matched_url: observation.matched_url,
      }]
      summary.value = {
        total_tracked: 1,
      }
      // 展示 disclaimer
      if (res.data.disclaimer) {
        ElMessage.info(res.data.disclaimer)
      }
      // 观察结果文案
      if (observation.status === 'observed') {
        ElMessage.success('发现引用线索')
      } else if (observation.status === 'not_observed') {
        ElMessage.warning('未发现引用线索')
      } else {
        // error 态：后端会 throw，这里捕获后直接显示 error.message
        ElMessage.error('观察失败')
      }
    }
  } catch (error: any) {
    // 错误态可见，不假成功 toast
    const msg = error?.response?.data?.detail || error?.message || '观察失败'
    ElMessage.error(msg)
  } finally {
    checking.value = false
  }
}

// 查看详情
async function viewTrackDetail(track: CitationTrack) {
  try {
    const res = await getCitationTrackDetail(track.id)
    if (res.data) {
      selectedTrack.value = res.data.track
      trackHistory.value = res.data.history || []
      detailDialogVisible.value = true
    }
  } catch (error) {
    ElMessage.error('加载详情失败')
  }
}

// 重新扫描
async function rescanTrack(track: CitationTrack) {
  try {
    await ElMessageBox.confirm('确定要重新扫描吗？', '确认', {
      type: 'warning',
    })
    const res = await rescanCitationTrack(track.id)
    if (res.data) {
      ElMessage.success(res.data.was_cited ? '发现观察！' : '未发现观察')
      loadTracks()
      loadStats()
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error('扫描失败')
    }
  }
}

// 删除追踪
async function deleteTrack(track: CitationTrack) {
  try {
    await ElMessageBox.confirm('确定要删除此追踪任务吗？', '确认', {
      type: 'warning',
    })
    await deleteCitationTrack(track.id)
    ElMessage.success('删除成功')
    loadTracks()
    loadStats()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

// 打开验证对话框
function openVerifyDialog(track: CitationTrack) {
  selectedTrack.value = track
  verifyForm.platform_label = track.platform_name || track.platform || ''
  verifyForm.evidence_url = ''
  verifyForm.notes = ''
  verifyForm.is_denied = false
  verifyDialogVisible.value = true
}

// 提交验证
async function submitVerify() {
  // 证据链接或备注至少填一个
  if (!verifyForm.evidence_url.trim() && !verifyForm.notes.trim()) {
    ElMessage.warning('证据链接或备注至少填写一项')
    return
  }

  verifyLoading.value = true
  try {
    // 调用真 API，status 映射：verified → user_verified，denied → rejected
    await verifyCitation(selectedTrack.value.id, {
      status: verifyForm.is_denied ? 'rejected' : 'user_verified',
      platform_label: verifyForm.platform_label || undefined,
      evidence_url: verifyForm.evidence_url.trim() || undefined,
      evidence_note: verifyForm.notes.trim() || undefined,
    })

    ElMessage.success('验证成功')
    verifyDialogVisible.value = false
    // 成功后刷新列表
    loadTracks()
    loadStats()
  } catch (error: any) {
    // 失败时不改变本地状态，只显示错误
    ElMessage.error(error?.message || error?.response?.data?.detail || '验证失败')
  } finally {
    verifyLoading.value = false
  }
}

// 工具函数
function getStatusType(status: string): string {
  const map: Record<string, string> = {
    cited: 'success',        // 已观察（命中）
    not_cited: 'info',       // 未观察
    pending: 'warning',      // 待扫描
    scanned: '',             // 已扫描
    error: 'danger',        // 错误
    verified: 'success',     // 已验证（命中）
    denied: 'info',         // 已否定
    user_verified: 'success', // 用户已验证（命中）
    rejected: 'info',        // 已拒绝/否定
  }
  return map[status] || ''
}

function getStatusText(status: string): string {
  const map: Record<string, string> = {
    cited: '已观察',
    not_cited: '未观察',
    pending: '待扫描',
    scanned: '已扫描',
    error: '错误',
    verified: '已验证',
    denied: '已否定',
    user_verified: '已验证',
    rejected: '已拒绝',
  }
  return map[status] || status
}

function getProgressColor(value: number): string {
  if (value >= 0.7) return 'var(--color-success)'
  if (value >= 0.4) return 'var(--color-warning)'
  return '#909399'
}

function formatTime(time: string | undefined): string {
  if (!time) return '-'
  return new Date(time).toLocaleString('zh-CN')
}

// 初始化
onMounted(() => {
  loadPlatforms()
  loadStats()
  loadTracks()
})
</script>

<style scoped>
.citation-tracker {
  /* width/padding owned by .page-track */
  width: 100%;
  max-width: none;
  padding: 0;
}

.page-title-bar {
  width: 100%;
  max-width: none;
  box-sizing: border-box;
  margin-bottom: 12px;
}

.page-title-bar h1 {
  font-size: 22px;
  font-weight: 500;
  color: #202124;
  margin: 0 0 6px;
  line-height: 1.3;
  letter-spacing: -0.01em;
}

.page-desc {
  margin: 0;
  color: #5f6368;
  font-size: 13px;
  line-height: 1.5;
}

.page-desc code {
  padding: 1px 5px;
  border-radius: 4px;
  background: #f1f3f4;
  color: #3c4043;
  font-size: 12px;
}

/* Playbook */
.citation-playbook {
  margin-bottom: 16px;
}

.citation-playbook .el-collapse-item__header {
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.playbook-content {
  padding: 4px 0;
}

.playbook-section {
  margin-bottom: 16px;
}

.playbook-section:last-child {
  margin-bottom: 0;
}

.playbook-section h4 {
  margin: 0 0 8px 0;
  font-size: 14px;
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.playbook-section ul {
  margin: 0;
  padding-left: 20px;
}

.playbook-section li {
  margin-bottom: 4px;
  font-size: 13px;
  color: var(--el-text-color-regular);
  line-height: 1.5;
}

.playbook-section li:last-child {
  margin-bottom: 0;
}

/* KPI — unique citation-kpi-* (escape global .stat-card/.stat-icon) */
.citation-kpi-grid {
  display: grid;
  width: 100%;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
  margin-bottom: 16px;
}

@media (max-width: 900px) {
  .citation-kpi-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 520px) {
  .citation-kpi-grid {
    grid-template-columns: 1fr;
  }
}

.citation-kpi-card {
  position: relative;
  display: flex;
  align-items: center;
  box-sizing: border-box;
  width: 100%;
  min-height: 88px;
  padding: 16px 16px 16px 20px;
  overflow: visible;
  border: 1px solid #e8eaed;
  border-radius: 12px;
  background: #fff;
  box-shadow: 0 1px 2px rgba(60, 64, 67, 0.08), 0 1px 3px 1px rgba(60, 64, 67, 0.06);
  transition: box-shadow 0.2s ease, border-color 0.2s ease;
}

.citation-kpi-card::before {
  content: '';
  position: absolute;
  z-index: 1;
  left: 0;
  top: 14px;
  bottom: 14px;
  width: 4px;
  border-radius: 0 3px 3px 0;
  background: #4285f4;
}

.citation-kpi-card:nth-child(1)::before { background: #4285f4; }
.citation-kpi-card:nth-child(2)::before { background: #34a853; }
.citation-kpi-card:nth-child(3)::before { background: #fbbc05; }
.citation-kpi-card:nth-child(4)::before { background: #ea4335; }

.citation-kpi-card:hover {
  border-color: #dadce0;
  box-shadow: 0 1px 3px rgba(60, 64, 67, 0.12), 0 4px 8px rgba(60, 64, 67, 0.08);
}

.citation-kpi-content {
  display: flex;
  align-items: center;
  gap: 14px;
  width: 100%;
}

.citation-kpi-icon {
  display: flex;
  flex: 0 0 52px;
  align-items: center;
  justify-content: center;
  width: 52px;
  height: 52px;
  min-width: 52px;
  min-height: 52px;
  border-radius: 50%;
  background: #e8f0fe;
  box-shadow: inset 0 0 0 1px rgba(66, 133, 244, 0.08);
}

.citation-kpi-icon .el-icon {
  font-size: 24px;
  color: #1a73e8;
}

.citation-kpi-icon--tracks {
  background: #e8f0fe;
  box-shadow: inset 0 0 0 1px rgba(66, 133, 244, 0.08);
}
.citation-kpi-icon--tracks .el-icon { color: #4285f4; }

.citation-kpi-icon--cited {
  background: #e6f4ea;
  box-shadow: inset 0 0 0 1px rgba(52, 168, 83, 0.1);
}
.citation-kpi-icon--cited .el-icon { color: #34a853; }

.citation-kpi-icon--rate {
  background: #fef7e0;
  box-shadow: inset 0 0 0 1px rgba(251, 188, 5, 0.12);
}
.citation-kpi-icon--rate .el-icon { color: #f9ab00; }

.citation-kpi-icon--platforms {
  background: #fce8e6;
  box-shadow: inset 0 0 0 1px rgba(234, 67, 53, 0.1);
}
.citation-kpi-icon--platforms .el-icon { color: #ea4335; }

.citation-kpi-info {
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  justify-content: center;
  gap: 2px;
  min-width: 0;
  overflow: visible;
}

.citation-kpi-value {
  color: #202124;
  font-size: 26px;
  font-weight: 500;
  line-height: 1.2;
  letter-spacing: -0.02em;
  white-space: nowrap;
}

.citation-kpi-label {
  display: block;
  color: #5f6368;
  font-size: 13px;
  font-weight: 500;
  line-height: 1.35;
  white-space: normal;
  overflow: visible;
  word-break: keep-all;
}

html.dark .citation-kpi-card {
  background: var(--surface-card, #292a2d);
  border-color: #3c4043;
  box-shadow: none;
}

html.dark .citation-kpi-value {
  color: var(--text-ink, #e8eaed);
}

html.dark .citation-kpi-label,
html.dark .page-desc {
  color: var(--text-muted, #9aa0a6);
}

html.dark .page-title-bar h1 {
  color: var(--text-ink, #e8eaed);
}

html.dark .page-desc code {
  background: #3c4043;
  color: #e8eaed;
}

.main-tabs {
  background: var(--surface-card, var(--el-bg-color));
  padding: 20px;
  border-radius: var(--radius-sm, 8px);
}

.input-card,
.results-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.results-summary {
  background: var(--surface-muted, var(--el-fill-color-light));
  padding: 16px;
  border-radius: var(--radius-xs, 4px);
  margin-bottom: 16px;
}

.results-summary p {
  margin: 4px 0;
}

.results-table {
  margin-top: 16px;
}

.snippet-text {
  max-height: 80px;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 13px;
  color: var(--el-text-color-regular);
}

.text-muted {
  color: var(--el-text-color-placeholder);
}

.tracks-toolbar {
  margin-bottom: 16px;
}

.pagination-wrapper {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}

.platform-stats {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.platform-stat-item {
  padding: 8px 0;
}

.platform-stat-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.platform-name {
  font-weight: 500;
}

.platform-rate {
  color: var(--color-success);
  font-weight: bold;
}

.platform-stat-detail {
  font-size: 12px;
  color: var(--text-muted, var(--el-text-color-secondary));
  margin-top: 4px;
}

.citation-item h4 {
  margin: 0 0 8px 0;
  font-size: 14px;
}

.snippet-card {
  background: var(--surface-muted, var(--el-fill-color-light));
  padding: 12px;
  font-size: 13px;
  line-height: 1.6;
  border-radius: 4px;
  max-height: 150px;
  overflow: auto;
}

.form-tip {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.track-detail {
  padding: 10px 0;
}
</style>
