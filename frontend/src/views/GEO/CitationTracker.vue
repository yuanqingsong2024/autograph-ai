<template>
  <div class="citation-tracker page-background">
    <div class="page-track">
      <!-- 页面标题 -->
      <div class="page-title-bar">
        <h1>AI 引用追踪</h1>
        <p class="page-desc">
          通过公开网页检索观察你的内容是否被 AI
          平台引用。受平台能力限制，结果为观察线索，仅供参考。
        </p>
      </div>

      <!-- Playbook 使用说明 -->
      <el-collapse class="citation-playbook" model-value="[]">
        <el-collapse-item title="观察 vs 验证 · 使用说明" name="playbook">
          <div class="playbook-content">
            <div class="playbook-section">
              <h4>能做什么</h4>
              <ul>
                <li>通过公开网页检索观察你的内容是否被 AI 引用</li>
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
                <li>
                  「可引用性评分」衡量内容被引用的潜力（结构化、有引用价值）
                </li>
                <li>「引用观察」记录实际被引用的证据</li>
                <li>提高可引用性 ≠ 一定被引用，但有助于被考虑引用</li>
              </ul>
            </div>
            <div class="playbook-section">
              <h4>无 API Key 时</h4>
              <ul>
                <li>若检索服务暂时不可用，观察请求可能返回 503 错误</li>
                <li>此时请联系管理员确认检索服务配置后重试</li>
              </ul>
            </div>
          </div>
        </el-collapse-item>
      </el-collapse>

      <!-- KPI 卡片 -->
      <div v-if="stats" class="citation-kpi-grid">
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
                <span class="citation-kpi-value"
                  >{{ stats.citation_rate }}%</span
                >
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
              <span class="citation-kpi-value">{{
                stats.platform_stats?.length || 0
              }}</span>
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
                  <el-input
                    v-model="checkForm.title"
                    placeholder="输入内容标题"
                  />
                </el-form-item>
                <el-form-item label="内容 URL">
                  <el-input
                    v-model="checkForm.content_url"
                    placeholder="可选：已发布内容的链接（从发布记录「去观察引用」带入）"
                    data-testid="citation-content-url"
                  />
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
                  <!-- 免费档：单选（5 选 1），默认 perplexity，见设计文档 §9.2 F-3 -->
                  <el-radio-group
                    v-if="isFree"
                    v-model="checkForm.platform"
                    class="platform-radio-group"
                    data-testid="free-platform-radio"
                  >
                    <el-radio
                      v-for="p in freeTierOptions"
                      :key="p.id"
                      :value="p.id"
                    >
                      {{ p.name }}
                    </el-radio>
                  </el-radio-group>
                  <!-- 付费档：多选，留空 = 全平台（行为与改前一致，不得缩水） -->
                  <el-select
                    v-else
                    v-model="checkForm.platforms"
                    multiple
                    clearable
                    placeholder="全部平台（推荐）"
                    class="platform-multi-select"
                    data-testid="paid-platform-select"
                  >
                    <el-option
                      v-for="p in platforms"
                      :key="p.id"
                      :label="p.name"
                      :value="p.id"
                    />
                  </el-select>
                </el-form-item>
                <el-form-item v-if="isFree">
                  <div class="upgrade-hint" data-testid="upgrade-hint">
                    <el-icon><InfoFilled /></el-icon>
                    <span>{{ FREE_TIER_UPGRADE_HINT }}</span>
                  </div>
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
                  <el-button
                    type="primary"
                    :loading="checking"
                    @click="handleCheck"
                  >
                    {{ checking ? "检测中..." : "开始检测" }}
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

              <div v-if="summary" class="results-summary">
                <p>
                  追踪平台: <strong>{{ summary.total_tracked }}</strong> 个
                  <span v-if="totalPlatformsChecked" class="results-tier-hint">
                    （本次实际检测 {{ totalPlatformsChecked }} 个平台<template
                      v-if="tierApplied"
                    >
                      ·
                      {{
                        tierApplied === "free" ? "免费档单平台" : "付费档"
                      }}</template
                    >）
                  </span>
                </p>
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
                    <el-tag
                      :type="
                        row.was_cited
                          ? 'success'
                          : row.status === 'error'
                            ? 'danger'
                            : 'info'
                      "
                      size="small"
                    >
                      {{
                        row.was_cited
                          ? "已观察"
                          : row.status === "error"
                            ? "错误"
                            : "未观察"
                      }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="method" label="方法" width="100">
                  <template #default="{ row }">
                    {{ row.method || "-" }}
                  </template>
                </el-table-column>
                <el-table-column
                  prop="citation_position"
                  label="位置"
                  width="80"
                >
                  <template #default="{ row }">
                    {{ row.citation_position || "-" }}
                  </template>
                </el-table-column>
                <el-table-column
                  prop="citation_relevance"
                  label="相关性"
                  width="100"
                >
                  <template #default="{ row }">
                    <el-progress
                      v-if="row.citation_relevance"
                      :percentage="Math.round(row.citation_relevance * 100)"
                      :color="getProgressColor(row.citation_relevance)"
                    />
                    <span v-else>-</span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="citation_snippet"
                  label="观察片段"
                  min-width="200"
                >
                  <template #default="{ row }">
                    <div v-if="row.citation_snippet" class="snippet-text">
                      {{ row.citation_snippet }}
                    </div>
                    <span v-else class="text-muted">-</span>
                  </template>
                </el-table-column>
                <!-- C-S5：错误行必须给出原因，不能只标「错误」而无解释 -->
                <el-table-column
                  prop="error_message"
                  label="错误原因"
                  min-width="180"
                >
                  <template #default="{ row }">
                    <span v-if="row.status === 'error'" class="error-reason">
                      {{ row.error_message || "检测失败" }}
                    </span>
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
                  <el-select
                    v-model="trackFilter.status"
                    placeholder="全部"
                    clearable
                    style="width: 120px"
                  >
                    <el-option label="已观察" value="cited" />
                    <el-option label="未观察" value="not_cited" />
                    <el-option label="扫描中" value="scanned" />
                    <el-option label="错误" value="error" />
                  </el-select>
                </el-form-item>
                <el-form-item label="平台">
                  <el-select
                    v-model="trackFilter.platform"
                    placeholder="全部"
                    clearable
                    style="width: 150px"
                  >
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
            <el-table v-loading="loadingTracks" :data="tracks" stripe>
              <el-table-column
                prop="content_title"
                label="内容标题"
                min-width="200"
                show-overflow-tooltip
              />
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
              <el-table-column
                prop="citation_count"
                label="观察次数"
                width="100"
              >
                <template #default="{ row }">
                  {{ row.citation_count || 0 }}
                </template>
              </el-table-column>
              <el-table-column
                prop="last_cited_at"
                label="最近观察"
                width="160"
              >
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
                  <el-button
                    size="small"
                    type="primary"
                    link
                    @click="openVerifyDialog(row)"
                  >
                    标记验证
                  </el-button>
                  <el-button
                    size="small"
                    type="primary"
                    link
                    @click="viewTrackDetail(row)"
                  >
                    详情
                  </el-button>
                  <el-button
                    size="small"
                    type="warning"
                    link
                    @click="rescanTrack(row)"
                  >
                    重新扫描
                  </el-button>
                  <el-button
                    size="small"
                    type="danger"
                    link
                    @click="deleteTrack(row)"
                  >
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
                        <span class="platform-name">{{
                          ps.platform_name
                        }}</span>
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
                          <el-tag size="small">{{
                            citation.platform_name
                          }}</el-tag>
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
            <el-descriptions-item label="内容标题">{{
              selectedTrack.content_title
            }}</el-descriptions-item>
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
                  {{ row.was_cited ? "已观察" : "未观察" }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="citation_position" label="位置" width="80" />
            <el-table-column
              prop="search_query"
              label="搜索词"
              min-width="150"
            />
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
            <el-select
              v-model="verifyForm.platform_label"
              placeholder="选择平台"
              style="width: 100%"
            >
              <el-option label="Kimi" value="kimi" />
              <el-option label="豆包" value="doubao" />
              <el-option label="文心" value="wenxin" />
              <el-option label="DeepSeek" value="deepseek" />
              <el-option label="其他" value="other" />
            </el-select>
          </el-form-item>
          <el-form-item label="证据链接">
            <el-input
              v-model="verifyForm.evidence_url"
              placeholder="输入证据页面 URL（可选）"
            />
          </el-form-item>
          <el-form-item label="备注">
            <el-input
              v-model="verifyForm.notes"
              type="textarea"
              :rows="3"
              placeholder="输入备注说明（可选）"
            />
          </el-form-item>
          <el-form-item>
            <el-checkbox v-model="verifyForm.is_denied"
              >否定（此平台未引用）</el-checkbox
            >
          </el-form-item>
          <el-form-item>
            <span class="form-tip">证据链接或备注至少填写一项</span>
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="verifyDialogVisible = false">取消</el-button>
          <el-button
            type="primary"
            :loading="verifyLoading"
            @click="submitVerify"
            >提交验证</el-button
          >
        </template>
      </el-dialog>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from "vue";
import { useRoute } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  DataAnalysis,
  CircleCheck,
  TrendCharts,
  Monitor,
  InfoFilled,
} from "@element-plus/icons-vue";
import {
  checkCitation,
  getCitationPlatforms,
  getCitationTracks,
  getCitationTrackDetail,
  rescanCitationTrack,
  deleteCitationTrack,
  getCitationStats,
  verifyCitation,
} from "@/api/modules/citationTracker";
import type {
  AIPlatform,
  CitationTrack,
  CitationHistory,
  CitationCheckData,
  CitationCheckAllData,
  CitationCheckSingleData,
  CitationSummary,
  CitationTierApplied,
} from "@/api/modules/citationTracker";
import { useSeoStore } from "@/stores/seo";
import {
  FREE_TIER_DEFAULT_PLATFORM,
  FREE_TIER_PLATFORMS,
  FREE_TIER_UPGRADE_HINT,
} from "./citationPlatforms";
// N-C：检索服务「未配置 / 鉴权失败」的可操作文案
import { describeProviderConfigIssue } from "./citationProviderErrors";

// 状态
const activeTab = ref("check");
const checking = ref(false);
// C-M3：首屏 loading 初值 true —— loadTracks 在 onMounted 才触发，
// 初值 false 会让首帧先闪一次「暂无观察记录」空态再进表格骨架。
const loadingTracks = ref(true);
const detailDialogVisible = ref(false);

// 验证对话框状态
const verifyDialogVisible = ref(false);
const verifyForm = reactive({
  platform_label: "",
  evidence_url: "",
  notes: "",
  is_denied: false,
});
const verifyLoading = ref(false);

// 表单
const checkForm = reactive({
  title: "",
  content: "",
  // 内容 URL：从「发布记录 → 去观察引用」跳转带入的真实已发布链接（可选）。
  // /citation/check 契约当前未声明该字段，但后端 Pydantic 默认忽略未知字段，
  // 透传后向契约对齐（observe 接口已支持 content_url），不影响现有检测。
  content_url: "",
  // 免费档单选：默认 perplexity（与后端 FREE_TIER_DEFAULT_PLATFORM 一致）
  platform: FREE_TIER_DEFAULT_PLATFORM,
  // 付费档多选：留空 = 全平台（契约 §4.1：空列表等同不传）
  platforms: [] as string[],
  keywords: [] as string[],
});

// 数据
const platforms = ref<AIPlatform[]>([]);

/** 结果区统一行结构（单平台 / 全平台两种响应都映射到它） */
interface CheckResultRow {
  platform: string;
  platform_name: string;
  was_cited: boolean;
  status: "cited" | "not_cited" | "scanned" | "error";
  /** 该行检测失败的原因（后端 error_message）；仅 status='error' 行有值 */
  error_message?: string;
  method?: string;
  citation_position?: number;
  citation_relevance?: number;
  citation_snippet?: string;
  scanned_at: string;
}

const checkResults = ref<CheckResultRow[]>([]);
const summary = ref<CitationSummary | null>(null);
/** 后端实际检测的平台数（§4.2 total_platforms_checked） */
const totalPlatformsChecked = ref(0);
/** 后端最终应用的档位（§4.2 tier_applied） */
const tierApplied = ref<CitationTierApplied | null>(null);

const tracks = ref<CitationTrack[]>([]);
const tracksTotal = ref(0);
const stats = ref<any>(null);
const selectedTrack = ref<any>(null);
const trackHistory = ref<CitationHistory[]>([]);

// 筛选
const trackFilter = reactive({
  page: 1,
  page_size: 20,
  status: "",
  platform: "",
});

// ==========================================================================
// 档位判定（设计文档 §9.2 F-1 / ADR-003）
// seo store 的 planName 只用于 UI 呈现（决定单选还是多选），
// 绝不是权限依据：真正的放行/拒绝由后端 QuotaInfo.subject.plan 二次强制。
// 未加载/未知档时 planName 默认 "free" ⇒ 按最严档展示。
// ==========================================================================
const seoStore = useSeoStore();
const isFree = computed(() => seoStore.planName === "free");

// 免费档 5 选 1 选项：id 固定用后端 FREE_TIER_PLATFORMS 白名单（ADR-001），
// 名称优先复用 GET /citation/platforms 的下发值，缺失时用白名单内置名称。
// TODO(P-05)：ACP-02 在 /platforms 响应下发 tier.allowed_platforms 后改为直接消费。
const freeTierOptions = computed(() =>
  FREE_TIER_PLATFORMS.map((p) => ({
    id: p.id,
    name: platforms.value.find((bp) => bp.id === p.id)?.name ?? p.name,
  })),
);

// 加载平台列表
async function loadPlatforms() {
  try {
    const res = await getCitationPlatforms();
    if (res.data?.platforms) {
      platforms.value = res.data.platforms;
    }
  } catch (error) {
    console.error("加载平台列表失败:", error);
  }
}

// 加载统计数据
async function loadStats() {
  try {
    const res = await getCitationStats();
    if (res.data) {
      stats.value = res.data;
    }
  } catch (error) {
    console.error("加载统计失败:", error);
  }
}

// 加载追踪列表
async function loadTracks() {
  loadingTracks.value = true;
  try {
    const res = await getCitationTracks({
      page: trackFilter.page,
      page_size: trackFilter.page_size,
      status: trackFilter.status || undefined,
      platform: trackFilter.platform || undefined,
    });
    if (res.data) {
      tracks.value = res.data.tracks || [];
      tracksTotal.value = res.data.total || 0;
    }
  } catch (error) {
    console.error("加载追踪列表失败:", error);
  } finally {
    loadingTracks.value = false;
  }
}

// 重置筛选
function resetFilter() {
  trackFilter.status = "";
  trackFilter.platform = "";
  trackFilter.page = 1;
  loadTracks();
}

// ==========================================================================
// 引用检测（POST /citation/check）—— 设计文档 F-2 / ADR-002
// 改前调用 observeCitation（无平台维度且恒 503），改后走 check：
//   免费档：platforms 恒 1 个（默认 perplexity）
//   付费档：platforms 留空 = 全平台（行为与改前一致）
// ==========================================================================

/** 组装提交平台参数（契约 §4.1） */
function buildPlatformPayload(): { platforms: string[]; platform?: string } {
  if (isFree.value) {
    const pid = checkForm.platform || FREE_TIER_DEFAULT_PLATFORM;
    // platform 是契约兼容字段（§4.1）：ACP-02 未上线时旧后端已能按单平台执行，
    // 上线后 platforms 优先，两者语义等价，不构成新接口。
    return { platforms: [pid], platform: pid };
  }
  // 付费档：空数组等同不传 ⇒ 后端扫描全平台（14 个）
  return { platforms: checkForm.platforms.slice() };
}

/** 把 check 的两种响应结构（单平台 / 全平台）映射到统一结果行 */
function applyCheckResult(data: CitationCheckData): void {
  if (Array.isArray((data as CitationCheckAllData).results)) {
    const all = data as CitationCheckAllData;
    checkResults.value = all.results.map((r) => ({
      platform: r.platform,
      platform_name: r.platform_name,
      was_cited: r.was_cited,
      status: r.error_message ? "error" : r.was_cited ? "cited" : "not_cited",
      error_message: r.error_message,
      method: r.methodology?.method,
      citation_position: r.citation_position,
      citation_relevance: r.citation_relevance,
      citation_snippet: r.citation_snippet,
      scanned_at: r.scanned_at,
    }));
    summary.value = all.summary ?? {
      total_tracked: all.results.length,
      platforms_cited: [],
      total_citations: 0,
      citation_rate: 0,
    };
    totalPlatformsChecked.value =
      all.total_platforms_checked ?? all.results.length;
  } else {
    const single = data as CitationCheckSingleData;
    checkResults.value = [
      {
        platform: single.platform,
        platform_name: single.platform_name,
        was_cited: single.was_cited,
        status: single.error_message ? "error" : "scanned",
        error_message: single.error_message,
        method: single.methodology?.method,
        citation_position: single.citation_position,
        citation_relevance: single.citation_relevance,
        citation_snippet: single.citation_snippet,
        scanned_at: single.scanned_at,
      },
    ];
    summary.value = {
      total_tracked: single.total_platforms_checked ?? 1,
      platforms_cited: [],
      total_citations: 0,
      citation_rate: 0,
    };
    totalPlatformsChecked.value = single.total_platforms_checked ?? 1;
  }
  tierApplied.value = data.tier_applied ?? null;
}

/** 错误文案：后端 detail 可能是字符串或 {error_code, message}（契约 §4.3） */
function extractCheckError(error: unknown): string {
  const e = error as {
    response?: { data?: { detail?: unknown; message?: string } };
    message?: string;
  };
  const detail = e?.response?.data?.detail;
  if (typeof detail === "string" && detail) return detail;
  if (detail && typeof detail === "object") {
    const obj = detail as {
      error_code?: string;
      message?: string;
      code?: string;
    };
    // 400 FREE_TIER_SINGLE_PLATFORM 等业务错误：展示后端文案，不自行判断
    return obj.message || obj.error_code || obj.code || "检测失败";
  }
  return e?.response?.data?.message || e?.message || "检测失败";
}

/**
 * N-C：Jina 检索服务「未配置」的可操作文案。
 *
 * 缺陷根因：后端返回 503 + error_code=CITATION_PROVIDER_UNAVAILABLE（未配置 Key），
 * 但页面此前按「服务器错误 + 稍后重试」呈现 ⇒ 误导（未配置时重试永远不会成功）。
 *
 * 契约：未配置 / 鉴权失败 = **配置问题**（文案指向「去哪配」）；
 *       超时 / 5xx 上游故障 = 暂时故障（才适用「稍后重试」）。
 *
 * 判定与文案在 citationProviderErrors.ts（独立模块，便于单测）。
 */

// 检测
async function handleCheck() {
  if (!checkForm.content) {
    ElMessage.warning("请输入内容正文");
    return;
  }

  // 最多 5 个关键词
  const keywords = checkForm.keywords.slice(0, 5);
  const platformPayload = buildPlatformPayload();

  checking.value = true;
  try {
    const res = await checkCitation({
      content: checkForm.content,
      title: checkForm.title || "",
      // 透传内容 URL（来自发布记录带入的可选项）；空值不传
      ...(checkForm.content_url ? { content_url: checkForm.content_url } : {}),
      platforms: platformPayload.platforms,
      ...(platformPayload.platform
        ? { platform: platformPayload.platform }
        : {}),
      keywords,
    });

    if (res.data) {
      applyCheckResult(res.data);
      // C-S5：「错误」与「已完成」不得并存——只要有 error 行就不发成功 toast，
      // 改发带原因的错误提示（原因取自后端 error_message）。
      const errorRows = checkResults.value.filter((r) => r.status === "error");
      if (errorRows.length > 0) {
        const reason = errorRows[0].error_message || "检测失败";
        ElMessage.error(`检测未成功：${reason}`);
      } else if (isFree.value) {
        ElMessage.success(`已完成 ${platformPayload.platforms[0]} 单平台检测`);
      } else {
        ElMessage.success(
          `已完成 ${totalPlatformsChecked.value || checkResults.value.length} 个平台检测`,
        );
      }
    }
  } catch (error: unknown) {
    // 错误态可见，不假成功 toast
    // N-C：配置类失败（未配置 / 鉴权失败）给**可操作**文案；
    //      ⛔ 不用「服务器错误 + 稍后重试」（未配置时重试永远失败，是误导）。
    const configIssue = describeProviderConfigIssue(error);
    ElMessage.error(configIssue || extractCheckError(error));
  } finally {
    checking.value = false;
  }
}

// 查看详情
async function viewTrackDetail(track: CitationTrack) {
  try {
    const res = await getCitationTrackDetail(track.id);
    if (res.data) {
      selectedTrack.value = res.data.track;
      trackHistory.value = res.data.history || [];
      detailDialogVisible.value = true;
    }
  } catch (error) {
    ElMessage.error("加载详情失败");
  }
}

// 重新扫描
async function rescanTrack(track: CitationTrack) {
  try {
    await ElMessageBox.confirm("确定要重新扫描吗？", "确认", {
      type: "warning",
    });
    const res = await rescanCitationTrack(track.id);
    if (res.data) {
      ElMessage.success(res.data.was_cited ? "发现观察！" : "未发现观察");
      loadTracks();
      loadStats();
    }
  } catch (error: any) {
    if (error !== "cancel") {
      ElMessage.error("扫描失败");
    }
  }
}

// 删除追踪
async function deleteTrack(track: CitationTrack) {
  try {
    await ElMessageBox.confirm("确定要删除此追踪任务吗？", "确认", {
      type: "warning",
    });
    await deleteCitationTrack(track.id);
    ElMessage.success("删除成功");
    loadTracks();
    loadStats();
  } catch (error: any) {
    if (error !== "cancel") {
      ElMessage.error("删除失败");
    }
  }
}

// 打开验证对话框
function openVerifyDialog(track: CitationTrack) {
  selectedTrack.value = track;
  verifyForm.platform_label = track.platform_name || track.platform || "";
  verifyForm.evidence_url = "";
  verifyForm.notes = "";
  verifyForm.is_denied = false;
  verifyDialogVisible.value = true;
}

// 提交验证
async function submitVerify() {
  // 证据链接或备注至少填一个
  if (!verifyForm.evidence_url.trim() && !verifyForm.notes.trim()) {
    ElMessage.warning("证据链接或备注至少填写一项");
    return;
  }

  verifyLoading.value = true;
  try {
    // 调用真 API，status 映射：verified → user_verified，denied → rejected
    await verifyCitation(selectedTrack.value.id, {
      status: verifyForm.is_denied ? "rejected" : "user_verified",
      platform_label: verifyForm.platform_label || undefined,
      evidence_url: verifyForm.evidence_url.trim() || undefined,
      evidence_note: verifyForm.notes.trim() || undefined,
    });

    ElMessage.success("验证成功");
    verifyDialogVisible.value = false;
    // 成功后刷新列表
    loadTracks();
    loadStats();
  } catch (error: any) {
    // 失败时不改变本地状态，只显示错误
    ElMessage.error(
      error?.message || error?.response?.data?.detail || "验证失败",
    );
  } finally {
    verifyLoading.value = false;
  }
}

// 工具函数
function getStatusType(status: string): string {
  const map: Record<string, string> = {
    cited: "success", // 已观察（命中）
    not_cited: "info", // 未观察
    pending: "warning", // 待扫描
    scanned: "", // 已扫描
    error: "danger", // 错误
    verified: "success", // 已验证（命中）
    denied: "info", // 已否定
    user_verified: "success", // 用户已验证（命中）
    rejected: "info", // 已拒绝/否定
  };
  return map[status] || "";
}

function getStatusText(status: string): string {
  const map: Record<string, string> = {
    cited: "已观察",
    not_cited: "未观察",
    pending: "待扫描",
    scanned: "已扫描",
    error: "错误",
    verified: "已验证",
    denied: "已否定",
    user_verified: "已验证",
    rejected: "已拒绝",
  };
  return map[status] || status;
}

function getProgressColor(value: number): string {
  if (value >= 0.7) return "var(--color-success)";
  if (value >= 0.4) return "var(--color-warning)";
  return "#909399";
}

function formatTime(time: string | undefined): string {
  if (!time) return "-";
  return new Date(time).toLocaleString("zh-CN");
}

// 初始化
const route = useRoute();

/**
 * 读取路由 query，预填「引用观察」表单。
 * 来源：创作中心发布记录列表的「去观察引用」入口（P1-9-FE）。
 * 只在有 url/title 时预填，避免清空用户已输入内容。
 * ⛔ 这里只做预填，不在挂载时自动发起任何检测请求。
 */
function applyQueryPrefill() {
  const url = typeof route.query.url === "string" ? route.query.url : "";
  const title = typeof route.query.title === "string" ? route.query.title : "";
  if (url || title) {
    if (title) checkForm.title = title;
    if (url) checkForm.content_url = url;
    activeTab.value = "check";
  }
}

onMounted(() => {
  applyQueryPrefill();
  loadPlatforms();
  loadStats();
  loadTracks();
  // 档位仅用于 UI 呈现（决定单选/多选形态）；失败时 planName 保持默认 free 按最严档展示
  seoStore.fetchQuota();
});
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
  box-shadow:
    0 1px 2px rgba(60, 64, 67, 0.08),
    0 1px 3px 1px rgba(60, 64, 67, 0.06);
  transition:
    box-shadow 0.2s ease,
    border-color 0.2s ease;
}

.citation-kpi-card::before {
  content: "";
  position: absolute;
  z-index: 1;
  left: 0;
  top: 14px;
  bottom: 14px;
  width: 4px;
  border-radius: 0 3px 3px 0;
  background: #4285f4;
}

.citation-kpi-card:nth-child(1)::before {
  background: #4285f4;
}
.citation-kpi-card:nth-child(2)::before {
  background: #34a853;
}
.citation-kpi-card:nth-child(3)::before {
  background: #fbbc05;
}
.citation-kpi-card:nth-child(4)::before {
  background: #ea4335;
}

.citation-kpi-card:hover {
  border-color: #dadce0;
  box-shadow:
    0 1px 3px rgba(60, 64, 67, 0.12),
    0 4px 8px rgba(60, 64, 67, 0.08);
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
.citation-kpi-icon--tracks .el-icon {
  color: #4285f4;
}

.citation-kpi-icon--cited {
  background: #e6f4ea;
  box-shadow: inset 0 0 0 1px rgba(52, 168, 83, 0.1);
}
.citation-kpi-icon--cited .el-icon {
  color: #34a853;
}

.citation-kpi-icon--rate {
  background: #fef7e0;
  box-shadow: inset 0 0 0 1px rgba(251, 188, 5, 0.12);
}
.citation-kpi-icon--rate .el-icon {
  color: #f9ab00;
}

.citation-kpi-icon--platforms {
  background: #fce8e6;
  box-shadow: inset 0 0 0 1px rgba(234, 67, 53, 0.1);
}
.citation-kpi-icon--platforms .el-icon {
  color: #ea4335;
}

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

/* 免费档平台单选 + 升级提示（设计文档 F-3 / F-5） */
.platform-radio-group {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 20px;
}

.platform-multi-select {
  width: 100%;
  max-width: 520px;
}

.upgrade-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  max-width: 520px;
  padding: 8px 12px;
  border: 1px dashed rgba(230, 162, 60, 0.55);
  border-radius: 8px;
  background: rgba(230, 162, 60, 0.08);
  color: #b88230;
  font-size: 13px;
  line-height: 1.4;
}

.results-tier-hint {
  color: var(--el-text-color-secondary);
  font-size: 12px;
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

.error-reason {
  color: var(--el-color-danger);
  font-size: 13px;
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
