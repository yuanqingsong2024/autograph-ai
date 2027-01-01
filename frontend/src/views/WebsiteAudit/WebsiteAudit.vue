<template>
  <div class="website-audit page-background">
    <div class="page-track page-track--wide">
      <div class="website-audit-container">
        <div class="main-content-area">
          <PageHeader
            title="网站审计"
            subtitle="输入网站 URL，自动发现页面并进行 SEO/GEO 全站分析"
            :stats="headerStats"
            :compact="true"
          />
        </div>

        <!-- 主内容区域 -->
        <div class="main-content">
          <!-- 左侧：输入和状态区域 -->
          <div class="left-section">
            <!-- 开始审计表单 -->
            <el-card class="input-card" shadow="never">
              <template #header>
                <div class="card-header">
                  <span>开始新审计</span>
                </div>
              </template>
              <el-form
                ref="formRef"
                :model="form"
                label-position="top"
                :rules="rules"
              >
                <el-form-item label="网站 URL" prop="url">
                  <el-input
                    v-model="form.url"
                    placeholder="https://example.com"
                    clearable
                    class="audit-url-input"
                  >
                    <template #prefix>
                      <el-icon><Link /></el-icon>
                    </template>
                  </el-input>
                  <!-- B-S5 / B-G4 / B-G8：禁用原因用 inline 文字给在按钮旁，不依赖 tooltip -->
                  <div
                    v-if="urlError"
                    class="form-inline-hint"
                    :class="{ 'is-error': Boolean(form.url.trim()) }"
                  >
                    {{ urlError }}
                  </div>
                </el-form-item>
                <el-form-item label="最大页面数" prop="max_pages">
                  <el-input-number
                    v-model="form.max_pages"
                    :min="1"
                    :max="500"
                    :step="10"
                    style="width: 100%"
                  />
                  <div class="form-tip">限制爬取的页面数量，默认 50</div>
                  <!--
                  B-S5：校验与按钮启用状态**同源**（都读 maxPagesError）。
                  此前 max_pages 挂了 required 规则，async-validator 在 el-input-number 上的
                  触发时机与按钮 disabled 条件各算一套 ⇒ 出现「标 [invalid] 但按钮可用」的矛盾。
                  现在 rules 里去掉 max_pages，改由同一个 computed 驱动显式提示与 disabled，
                  两边不可能再不一致。
                -->
                  <div
                    v-if="maxPagesError"
                    class="form-inline-hint is-error"
                    data-test="audit-max-pages-error"
                  >
                    {{ maxPagesError }}
                  </div>
                </el-form-item>
                <el-form-item label="目标关键词（可选）">
                  <el-input
                    v-model="keywordInput"
                    placeholder="输入关键词后回车"
                    clearable
                    @keyup.enter="addKeyword"
                  />
                  <div v-if="form.target_keywords.length" class="keyword-tags">
                    <el-tag
                      v-for="(kw, idx) in form.target_keywords"
                      :key="idx"
                      closable
                      class="keyword-tag"
                      @close="removeKeyword(idx)"
                    >
                      {{ kw }}
                    </el-tag>
                  </div>
                </el-form-item>
                <el-form-item>
                  <el-button
                    type="primary"
                    :loading="loading"
                    :disabled="startDisabled"
                    style="width: 100%"
                    @click="handleStartAudit"
                  >
                    <el-icon><Search /></el-icon>
                    开始审计
                  </el-button>
                  <!-- B-S5：额度用尽时按钮旁明示重置时间（不只靠点下去才弹的 429） -->
                  <div
                    v-if="quotaBlockedReason"
                    class="form-inline-hint is-error"
                    role="alert"
                    data-test="audit-quota-blocked-reason"
                  >
                    {{ quotaBlockedReason }}
                  </div>
                </el-form-item>
              </el-form>
            </el-card>

            <!-- 当前审计状态 -->
            <el-card v-if="currentAudit" class="status-card" shadow="never">
              <template #header>
                <div class="card-header">
                  <span>审计进度 #{{ currentAudit.id }}</span>
                  <el-tag :type="getStatusType(currentAudit.status)">
                    {{ getStatusText(currentAudit.status) }}
                  </el-tag>
                </div>
              </template>
              <div class="status-info">
                <div class="status-url">{{ currentAudit.url }}</div>
                <p v-if="currentAudit.error_message" role="alert">
                  {{ currentAudit.error_message }}
                </p>
                <el-progress
                  v-if="currentAudit.status === 'running'"
                  :percentage="getProgressPercentage(currentAudit)"
                  :stroke-width="10"
                />
                <div class="status-stats">
                  <div class="stat-item">
                    <span class="stat-label">已分析</span>
                    <span class="stat-value"
                      >{{ currentAudit.analyzed_pages }} /
                      {{ currentAudit.total_pages }}</span
                    >
                  </div>
                  <div class="stat-item">
                    <span class="stat-label">SEO 均分</span>
                    <span class="stat-value">{{
                      currentAudit.seo_score_avg?.toFixed(1) || "-"
                    }}</span>
                  </div>
                  <div class="stat-item">
                    <span class="stat-label">GEO 均分</span>
                    <span class="stat-value">{{
                      currentAudit.geo_score_avg?.toFixed(1) || "-"
                    }}</span>
                  </div>
                </div>
                <div class="status-issues">
                  <el-tag type="danger" size="small"
                    >严重 {{ currentAudit.issues.critical }}</el-tag
                  >
                  <el-tag type="warning" size="small"
                    >警告 {{ currentAudit.issues.warning }}</el-tag
                  >
                  <el-tag type="info" size="small"
                    >建议 {{ currentAudit.issues.suggestion }}</el-tag
                  >
                </div>
              </div>
            </el-card>

            <!-- 审计历史 -->
            <el-card class="history-card" shadow="never">
              <template #header>
                <div class="card-header">
                  <span>审计历史</span>
                  <el-button
                    link
                    type="primary"
                    :loading="historyLoading"
                    @click="loadHistory"
                  >
                    刷新
                  </el-button>
                </div>
              </template>
              <div v-if="historyLoading" class="loading-placeholder">
                <el-skeleton :rows="3" animated />
              </div>
              <div v-else-if="history.length === 0" class="empty-history">
                <el-empty description="暂无审计记录" :image-size="60" />
              </div>
              <div v-else class="history-list">
                <div
                  v-for="item in history"
                  :key="item.id"
                  class="history-item"
                  :class="{ active: currentAudit?.id === item.id }"
                  @click="selectHistoryItem(item)"
                >
                  <div class="history-url">#{{ item.id }} · {{ item.url }}</div>
                  <div class="history-meta">
                    <el-tag :type="getStatusType(item.status)" size="small">
                      {{ getStatusText(item.status) }}
                    </el-tag>
                    <span class="history-date">{{
                      formatDate(item.created_at)
                    }}</span>
                  </div>
                  <div class="history-scores">
                    <span
                      v-if="item.seo_score_avg != null"
                      class="score-tag seo"
                    >
                      SEO: {{ item.seo_score_avg.toFixed(1) }}
                    </span>
                    <span
                      v-if="item.geo_score_avg != null"
                      class="score-tag geo"
                    >
                      GEO: {{ item.geo_score_avg.toFixed(1) }}
                    </span>
                  </div>
                </div>
              </div>
            </el-card>
          </div>

          <!-- 右侧：报告结果区域 -->
          <div class="right-section">
            <!-- 骨架屏 -->
            <SkeletonGrid
              v-if="loadingReport && !report"
              :count="4"
              :columns="2"
              :lines="4"
              show-header
            />

            <!-- 空状态 -->
            <el-empty
              v-else-if="!report && !currentAudit"
              description="选择或创建审计任务查看报告"
            />

            <!-- 审计报告 -->
            <div v-else-if="report" class="report-content">
              <!-- 概览卡片 -->
              <el-card class="overview-card" shadow="hover">
                <template #header>
                  <div class="card-header">
                    <span>审计概览</span>
                    <div class="card-actions">
                      <el-button
                        link
                        type="primary"
                        @click="handleRefreshReport"
                      >
                        <el-icon><Refresh /></el-icon>
                        刷新
                      </el-button>
                      <ReportExport :report-id="currentAudit?.id" />
                    </div>
                  </div>
                </template>
                <div class="overview-grid">
                  <div class="overview-item">
                    <div class="overview-icon seo">
                      <el-icon><Search /></el-icon>
                    </div>
                    <div class="overview-info">
                      <div class="overview-value">
                        {{ (report.scores?.seo_avg ?? 0).toFixed(1) }}
                      </div>
                      <div class="overview-label">SEO 平均分</div>
                    </div>
                  </div>
                  <div class="overview-item">
                    <div class="overview-icon geo">
                      <el-icon><Cpu /></el-icon>
                    </div>
                    <div class="overview-info">
                      <div class="overview-value">
                        {{ (report.scores?.geo_avg ?? 0).toFixed(1) }}
                      </div>
                      <div class="overview-label">GEO 平均分</div>
                    </div>
                  </div>
                  <div class="overview-item">
                    <div class="overview-icon pages">
                      <el-icon><Document /></el-icon>
                    </div>
                    <div class="overview-info">
                      <div class="overview-value">
                        {{ report.analyzed_pages }} / {{ report.total_pages }}
                      </div>
                      <div class="overview-label">已分析页面</div>
                    </div>
                  </div>
                  <div class="overview-item">
                    <div class="overview-icon health">
                      <el-icon><CircleCheck /></el-icon>
                    </div>
                    <div class="overview-info">
                      <div class="overview-value">
                        {{ report.summary?.overall_health ?? "N/A" }}
                      </div>
                      <div class="overview-label">健康状态</div>
                    </div>
                  </div>
                </div>
              </el-card>

              <!-- 修复行动卡 -->
              <el-card
                v-if="report.fix_categories?.length"
                class="fix-categories-card"
                shadow="hover"
              >
                <template #header>
                  <div class="card-header">
                    <span>🔧 先修哪类</span>
                    <span class="card-tip"
                      >按严重度和影响面排序，点击进入对应工具</span
                    >
                  </div>
                </template>
                <div class="fix-categories">
                  <div
                    v-for="cat in report.fix_categories"
                    :key="cat.category"
                    class="fix-category-card"
                    :class="`severity-${cat.severity_max}`"
                    @click="navigateToFix(cat)"
                  >
                    <div class="category-icon">
                      <el-icon
                        ><component :is="getCategoryIcon(cat.icon)"
                      /></el-icon>
                    </div>
                    <div class="category-info">
                      <div class="category-label">{{ cat.label }}</div>
                      <div class="category-meta">
                        <span class="issue-count"
                          >{{ cat.issue_count }} 个问题</span
                        >
                        <span class="affected-pages"
                          >影响 {{ cat.affected_pages_count }} 页面</span
                        >
                      </div>
                    </div>
                    <div class="category-action">
                      <el-tag
                        :type="getSeverityType(cat.severity_max)"
                        size="small"
                      >
                        {{ cat.severity_max }}
                      </el-tag>
                      <el-icon class="action-arrow"><ArrowRight /></el-icon>
                    </div>
                  </div>
                </div>
              </el-card>

              <!-- 问题汇总 -->
              <el-card class="issues-card" shadow="hover">
                <template #header>
                  <div class="card-header">
                    <span>问题汇总</span>
                    <el-tag type="danger"
                      >严重 {{ report.issues_summary.critical }}</el-tag
                    >
                    <el-tag type="warning"
                      >警告 {{ report.issues_summary.warning }}</el-tag
                    >
                    <el-tag type="info"
                      >建议 {{ report.issues_summary.suggestion }}</el-tag
                    >
                  </div>
                </template>
                <div class="top-issues">
                  <el-collapse
                    v-if="report.top_issues.length"
                    :accordion="false"
                  >
                    <el-collapse-item
                      v-for="issue in report.top_issues"
                      :key="issue.type"
                      :title="`${issue.type} (${issue.count})`"
                    >
                      <template #title>
                        <div class="issue-title">
                          <el-tag
                            :type="getSeverityType(issue.severity)"
                            size="small"
                          >
                            {{ issue.severity }}
                          </el-tag>
                          <span>{{ issue.type }}</span>
                          <span class="issue-count">({{ issue.count }})</span>
                        </div>
                      </template>
                      <div class="issue-content">
                        <p class="issue-desc">{{ issue.description }}</p>
                        <p class="issue-recommendation">
                          <strong>建议：</strong>{{ issue.recommendation }}
                        </p>
                        <div
                          v-if="issue.affected_urls.length"
                          class="affected-urls"
                        >
                          <strong>受影响页面：</strong>
                          <div
                            v-for="url in issue.affected_urls.slice(0, 5)"
                            :key="url"
                            class="affected-url"
                          >
                            {{ url }}
                          </div>
                          <div
                            v-if="issue.affected_urls.length > 5"
                            class="more-urls"
                          >
                            还有 {{ issue.affected_urls.length - 5 }} 个页面...
                          </div>
                        </div>
                      </div>
                    </el-collapse-item>
                  </el-collapse>
                  <el-empty v-else description="暂无问题" :image-size="60" />
                </div>
              </el-card>

              <!-- 页面列表 -->
              <el-card class="pages-card" shadow="hover">
                <template #header>
                  <div class="card-header">
                    <span>页面审计结果</span>
                    <div class="pages-toolbar">
                      <el-select
                        v-model="pageSortBy"
                        size="small"
                        style="width: 120px"
                        @change="loadPages"
                      >
                        <el-option label="SEO 分数" value="seo_score" />
                        <el-option label="GEO 分数" value="geo_score" />
                        <el-option label="字数" value="word_count" />
                      </el-select>
                      <el-select
                        v-model="pageOrder"
                        size="small"
                        style="width: 80px"
                        @change="loadPages"
                      >
                        <el-option label="升序" value="asc" />
                        <el-option label="降序" value="desc" />
                      </el-select>
                    </div>
                  </div>
                </template>
                <div v-if="pagesLoading" class="loading-placeholder">
                  <el-skeleton :rows="5" animated />
                </div>
                <div v-else class="pages-table">
                  <el-table
                    :data="pages"
                    stripe
                    style="width: 100%"
                    @row-click="handlePageRowClick"
                  >
                    <el-table-column
                      prop="url"
                      label="URL"
                      min-width="200"
                      show-overflow-tooltip
                    >
                      <template #default="{ row }">
                        <a
                          :href="row.url"
                          target="_blank"
                          class="page-link"
                          @click.stop
                        >
                          {{ row.url }}
                        </a>
                      </template>
                    </el-table-column>
                    <el-table-column
                      prop="title"
                      label="标题"
                      min-width="150"
                      show-overflow-tooltip
                    />
                    <el-table-column
                      prop="seo_score"
                      label="SEO"
                      width="80"
                      sortable
                    >
                      <template #default="{ row }">
                        <span :class="getScoreClass(row.seo_score)">
                          {{ row.seo_score?.toFixed(1) || "-" }}
                        </span>
                      </template>
                    </el-table-column>
                    <el-table-column
                      prop="geo_score"
                      label="GEO"
                      width="80"
                      sortable
                    >
                      <template #default="{ row }">
                        <span :class="getScoreClass(row.geo_score)">
                          {{ row.geo_score?.toFixed(1) || "-" }}
                        </span>
                      </template>
                    </el-table-column>
                    <el-table-column
                      prop="word_count"
                      label="字数"
                      width="80"
                      sortable
                    />
                    <el-table-column label="状态" width="100">
                      <template #default="{ row }">
                        <el-tag
                          :type="getHttpStatusType(row.http_status)"
                          size="small"
                        >
                          {{ row.http_status || "N/A" }}
                        </el-tag>
                      </template>
                    </el-table-column>
                  </el-table>
                  <div class="pagination-wrapper">
                    <el-pagination
                      v-model:current-page="page"
                      v-model:page-size="pageSize"
                      :total="pagesTotal"
                      :page-sizes="[10, 20, 50]"
                      layout="total, sizes, prev, pager, next"
                      @size-change="loadPages"
                      @current-change="loadPages"
                    />
                  </div>
                </div>
              </el-card>
            </div>
          </div>
        </div>

        <!-- 页面详情抽屉 -->
        <el-drawer
          v-model="pageDetailVisible"
          title="页面详细分析"
          size="60%"
          direction="rtl"
        >
          <div v-if="pageDetail" class="page-detail">
            <p v-if="pageDetail.error_message" role="alert">
              {{ pageDetail.error_message }}
            </p>
            <div class="detail-header">
              <a :href="pageDetail.url" target="_blank" class="detail-url">
                {{ pageDetail.url }}
              </a>
            </div>
            <div class="detail-scores">
              <el-card class="score-card">
                <div class="score-title">SEO 分数</div>
                <div
                  class="score-value"
                  :class="getScoreClass(pageDetail.seo_score)"
                >
                  {{ pageDetail.seo_score?.toFixed(1) || "-" }}
                </div>
              </el-card>
              <el-card class="score-card">
                <div class="score-title">GEO 分数</div>
                <div
                  class="score-value"
                  :class="getScoreClass(pageDetail.geo_score)"
                >
                  {{ pageDetail.geo_score?.toFixed(1) || "-" }}
                </div>
              </el-card>
            </div>
            <el-card class="detail-issues">
              <template #header>发现的问题</template>
              <div v-if="pageDetail.issues.length" class="issues-list">
                <div
                  v-for="(issue, idx) in pageDetail.issues"
                  :key="idx"
                  class="issue-item"
                >
                  <el-tag :type="getSeverityType(issue.severity)" size="small">
                    {{ issue.severity }}
                  </el-tag>
                  <span class="issue-message">{{ issue.message }}</span>
                </div>
              </div>
              <el-empty v-else description="暂无问题" :image-size="60" />
            </el-card>
          </div>
        </el-drawer>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onUnmounted, computed } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import {
  Search,
  Link,
  Cpu,
  Document,
  CircleCheck,
  Refresh,
} from "@element-plus/icons-vue";
import {
  websiteAudit,
  type AuditStatus,
  type AuditReport,
  type AuditFixCategory,
  type PageAuditResult,
  type PageDetail,
  type AuditHistoryItem,
} from "@/api/modules/websiteAudit";
import { fetchQuotaUsage, type QuotaFeatureUsage } from "@/api/modules/quota";
import { pickFeatureUsage, quotaExhaustedReason } from "@/utils/quota-display";
import SkeletonGrid from "@/components/SkeletonGrid.vue";
import ReportExport from "@/components/ReportExport/ReportExport.vue";
import PageHeader from "@/components/PageHeader.vue";

// 页面头部统计
const headerStats = computed(() => [
  {
    value: currentAudit.value?.seo_score_avg?.toFixed(1) || "-",
    label: "SEO 均分",
    type: "success",
  },
  {
    value: currentAudit.value?.geo_score_avg?.toFixed(1) || "-",
    label: "GEO 均分",
    type: "primary",
  },
]);

const router = useRouter();

const formRef = ref();
const loading = ref(false);
const loadingReport = ref(false);
const historyLoading = ref(false);
const pagesLoading = ref(false);

// 表单
const form = reactive({
  url: "",
  max_pages: 50,
  target_keywords: [] as string[],
});
const keywordInput = ref("");

// 当前审计
const currentAudit = ref<AuditStatus | null>(null);
const report = ref<AuditReport | null>(null);

// 历史记录
const history = ref<AuditHistoryItem[]>([]);

// 页面列表
const page = ref(1);
const pageSize = ref(20);
const pagesTotal = ref(0);
const pages = ref<PageAuditResult[]>([]);
const pageSortBy = ref("seo_score");
const pageOrder = ref("asc");

// 页面详情
const pageDetailVisible = ref(false);
const pageDetail = ref<PageDetail | null>(null);

// 轮询定时器
let statusPollingTimer: ReturnType<typeof setInterval> | null = null;

// 表单验证规则
// ⚠️ B-S5：max_pages 不在这里挂规则。它的校验改由下方 maxPagesError 这个 computed
//    统一提供，按钮 disabled 也读同一个值 —— 校验与启用状态不可能再各算一套。
const rules = {
  url: [
    { required: true, message: "请输入网站 URL", trigger: "blur" },
    {
      validator: (rule: any, value: any, callback: any) => {
        if (value && !isValidUrl(value)) {
          callback(new Error("请输入有效的 URL"));
        } else {
          callback();
        }
      },
      trigger: "blur",
    },
  ],
};

// URL 校验原因（inline 可见文字，与按钮 disabled 同源）
const urlError = computed(() => {
  if (!form.url.trim()) return "请输入网站 URL 后再开始审计";
  if (!isValidUrl(form.url))
    return "URL 格式不正确，需以 http:// 或 https:// 开头";
  return "";
});

// B-S5：最大页面数校验 —— 与按钮启用状态同源。
// 合法区间 1–500（含端点，整数）；填 5 属于合法值，不得标 invalid。
const maxPagesError = computed(() => {
  const value = Number(form.max_pages);
  if (
    form.max_pages === null ||
    form.max_pages === undefined ||
    Number.isNaN(value)
  ) {
    return "请输入最大页面数";
  }
  if (!Number.isInteger(value) || value < 1 || value > 500) {
    return "最大页面数需为 1–500 之间的整数";
  }
  return "";
});

// B-S5 / B-G4：额度前置查询 —— 额度用尽时按钮旁直接给重置时间
const auditQuota = ref<QuotaFeatureUsage | null>(null);
const quotaBlockedReason = computed(() =>
  quotaExhaustedReason(auditQuota.value, "网站审计"),
);

/** 按钮禁用原因（优先级：额度 > URL > 最大页面数） */
const startDisabledReason = computed(() => {
  if (quotaBlockedReason.value) return quotaBlockedReason.value;
  if (urlError.value) return urlError.value;
  if (maxPagesError.value) return maxPagesError.value;
  return "";
});

/** 校验/额度与按钮启用状态同源：任一原因成立即禁用 */
const startDisabled = computed(
  () => loading.value || Boolean(startDisabledReason.value),
);

async function loadQuota() {
  const usage = await fetchQuotaUsage();
  auditQuota.value = pickFeatureUsage(usage, "website_audit");
}

// URL 验证
function isValidUrl(url: string): boolean {
  try {
    const parsed = new URL(url);
    return ["http:", "https:"].includes(parsed.protocol);
  } catch {
    return false;
  }
}

// 关键词管理
function addKeyword() {
  const kw = keywordInput.value.trim();
  if (kw && !form.target_keywords.includes(kw)) {
    form.target_keywords.push(kw);
    keywordInput.value = "";
  }
}

function removeKeyword(index: number) {
  form.target_keywords.splice(index, 1);
}

// 开始审计
async function handleStartAudit() {
  // B-G4：与按钮 disabled 同源。走到这里仍可能被程序化触发（回车等），
  // 必须把原因说给用户，而不是静默 return（此前 validate 回调里 `if (!valid) return` 就是静默）。
  if (startDisabledReason.value) {
    ElMessage.warning(startDisabledReason.value);
    return;
  }

  // 先同步置 loading 再发请求：任何等待都必须先有可见反馈
  loading.value = true;
  try {
    const res = await websiteAudit.startAudit({
      url: form.url,
      max_pages: form.max_pages,
      target_keywords:
        form.target_keywords.length > 0 ? form.target_keywords : undefined,
    });

    resetSelection();
    currentAudit.value = {
      id: res.data.report_id,
      url: res.data.url,
      domain: res.data.domain,
      status: res.data.status,
      total_pages: 0,
      analyzed_pages: 0,
      seo_score_avg: 0,
      geo_score_avg: 0,
      issues: {
        critical: 0,
        warning: 0,
        suggestion: 0,
      },
      started_at: null,
      completed_at: null,
      error_message: null,
    };
    ElMessage.success("审计任务已启动");
    startStatusPolling();
    loadHistory();
    void loadQuota();
  } catch (error: any) {
    // B-S5：失败原因必须可读。优先用后端 message / detail，避免只给「启动审计失败」一句。
    const raw = error?.response?.data ?? error?.data ?? error;
    const detail =
      typeof raw === "string"
        ? raw
        : raw?.message || raw?.detail || error?.message || "";
    ElMessage.error(
      detail
        ? `启动审计失败：${detail}`
        : "启动审计失败，请稍后重试或联系管理员",
    );
    // 429 = 额度已用尽：立刻回读配额，让按钮旁的重置时间当场出现
    if (error?.response?.status === 429) await loadQuota();
  } finally {
    loading.value = false;
  }
}

// 切换任务后丢弃旧报告、页面、详情以及未返回的请求。
let selection = 0;
let pageRequest = 0;
let detailRequest = 0;
function resetSelection() {
  stopStatusPolling();
  selection++;
  pageRequest++;
  detailRequest++;
  page.value = 1;
  pages.value = [];
  pagesTotal.value = 0;
  report.value = null;
  pageDetail.value = null;
  pageDetailVisible.value = false;
  loadingReport.value = pagesLoading.value = false;
}

function startStatusPolling() {
  stopStatusPolling();
  const version = selection;
  let pending = false;
  statusPollingTimer = setInterval(async () => {
    if (pending || version !== selection || !currentAudit.value) return;
    pending = true;
    const auditId = currentAudit.value.id;
    try {
      const { data } = await websiteAudit.getStatus(auditId);
      if (version !== selection || data?.id !== auditId) return;
      currentAudit.value = data;
      if (["completed", "partial", "failed"].includes(data.status)) {
        stopStatusPolling();
        void loadHistory();
        void loadQuota();
        if (data.status !== "failed") await loadReport();
      }
    } catch (error) {
      console.error("轮询状态失败", error);
    } finally {
      pending = false;
    }
  }, 3000);
}

function stopStatusPolling() {
  if (statusPollingTimer) {
    clearInterval(statusPollingTimer);
    statusPollingTimer = null;
  }
}

// 加载报告
async function loadReport() {
  if (!currentAudit.value) return;

  const version = selection;
  loadingReport.value = true;
  try {
    const res = await websiteAudit.getReport(currentAudit.value.id);
    if (version !== selection || res.data.id !== currentAudit.value?.id) return;
    report.value = res.data;
    await loadPages();
  } catch (error) {
    console.error("加载报告失败", error);
  } finally {
    if (version === selection) loadingReport.value = false;
  }
}

// 刷新报告
async function handleRefreshReport() {
  await loadReport();
}

// 加载页面列表
async function loadPages() {
  if (!currentAudit.value) return;

  const request = ++pageRequest;
  pagesLoading.value = true;
  try {
    const res = await websiteAudit.getPages(currentAudit.value.id, {
      page: page.value,
      page_size: pageSize.value,
      sort_by: pageSortBy.value as any,
      order: pageOrder.value as any,
    });

    if (request !== pageRequest) return;
    pages.value = res.data.pages;
    pagesTotal.value = res.data.pagination.total;
  } catch (error) {
    console.error("加载页面列表失败", error);
  } finally {
    if (request === pageRequest) pagesLoading.value = false;
  }
}

// 加载历史
async function loadHistory() {
  historyLoading.value = true;
  try {
    const res = await websiteAudit.getHistory({ page_size: 10 });
    history.value = res.data.reports;
  } catch (error) {
    console.error("加载历史失败", error);
  } finally {
    historyLoading.value = false;
  }
}

// 选择历史项
async function selectHistoryItem(item: AuditHistoryItem) {
  resetSelection();
  currentAudit.value = {
    id: item.id,
    url: item.url,
    domain: item.domain,
    status: item.status as any,
    total_pages: item.total_pages,
    analyzed_pages: item.analyzed_pages,
    seo_score_avg: item.seo_score_avg,
    geo_score_avg: item.geo_score_avg,
    issues: {
      critical: item.issues_critical,
      warning: item.issues_warning,
      suggestion: item.issues_suggestion,
    },
    started_at: item.created_at,
    completed_at: item.completed_at,
    error_message: item.error_message ?? null,
  };

  if (["completed", "partial"].includes(item.status)) {
    await loadReport();
  } else if (item.status !== "failed") {
    startStatusPolling();
  }
}

// 页面行点击
async function handlePageRowClick(row: PageAuditResult) {
  if (!currentAudit.value) return;

  try {
    const request = ++detailRequest;
    const res = await websiteAudit.getPageDetail(currentAudit.value.id, row.id);
    if (request !== detailRequest) return;
    pageDetail.value = res.data;
    pageDetailVisible.value = true;
  } catch (error) {
    console.error("加载页面详情失败", error);
  }
}

// 辅助函数
function getStatusType(status: string): string {
  const map: Record<string, string> = {
    pending: "info",
    running: "warning",
    completed: "success",
    partial: "warning",
    failed: "danger",
  };
  return map[status] || "info";
}

function getStatusText(status: string): string {
  const map: Record<string, string> = {
    pending: "等待中",
    running: "进行中",
    completed: "已完成",
    partial: "部分完成",
    failed: "失败",
  };
  return map[status] || status;
}

function getProgressPercentage(audit: AuditStatus): number {
  if (!audit.total_pages) return 0;
  return Math.round((audit.analyzed_pages / audit.total_pages) * 100);
}

function getSeverityType(severity: string): string {
  const map: Record<string, string> = {
    critical: "danger",
    warning: "warning",
    suggestion: "info",
  };
  return map[severity] || "info";
}

function getScoreClass(score: number | null): string {
  if (score === null) return "";
  if (score >= 80) return "score-good";
  if (score >= 60) return "score-medium";
  return "score-bad";
}

// 类别图标映射
function getCategoryIcon(icon: string): string {
  const map: Record<string, string> = {
    Setting: "Setting",
    Document: "Document",
    DataLine: "DataLine",
    User: "User",
    Connection: "Connection",
  };
  return map[icon] || "Setting";
}

// 导航到修复工具
function navigateToFix(cat: AuditFixCategory) {
  if (cat.path) {
    router.push({
      path: cat.path,
      query: { from: "audit" },
    });
  }
}

function getHttpStatusType(status: string | null): string {
  if (!status) return "info";
  if (status.startsWith("2")) return "success";
  if (status.startsWith("4")) return "danger";
  if (status.startsWith("5")) return "danger";
  return "info";
}

function formatDate(dateStr: string): string {
  const date = new Date(dateStr);
  return date.toLocaleDateString("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

onMounted(() => {
  loadHistory();
  loadQuota();
});

onUnmounted(() => {
  resetSelection();
});
</script>

<style scoped>
.website-audit {
  min-height: 100vh;
  background: var(
    --surface-page,
    var(--page-background, var(--el-fill-color-light))
  );
}

.website-audit-container {
  /* width/padding owned by .page-track--wide */
  width: 100%;
  max-width: none;
  margin: 0;
  padding: 0;
}

.main-content {
  display: grid;
  grid-template-columns: 400px 1fr;
  gap: 20px;
  margin-top: 20px;
}

.left-section {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.right-section {
  min-width: 0;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  font-weight: 600;
}

.card-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.form-tip {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 4px;
}

/* B-S5 / B-G8：占位示例网址必须用浅色 placeholder，与真实值区分 */
.audit-url-input :deep(input::placeholder),
.audit-url-input :deep(input::-webkit-input-placeholder) {
  color: var(--el-text-color-placeholder, #a8abb2);
  opacity: 1;
}

/* B-S5 / B-G4：禁用原因 inline 提示，放在按钮旁可见处 */
.form-inline-hint {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 4px;
}

.form-inline-hint.is-error {
  color: var(--el-color-danger);
}

.keyword-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 8px;
}

.keyword-tag {
  margin: 0;
}

.status-info {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.status-url {
  font-size: 14px;
  color: var(--text-strong);
  word-break: break-all;
}

.status-stats {
  display: flex;
  gap: 16px;
}

.stat-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.stat-label {
  font-size: 12px;
  color: var(--text-muted);
}

.stat-value {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-strong);
}

.status-issues {
  display: flex;
  gap: 8px;
}

.empty-history {
  padding: 20px 0;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.history-item {
  padding: 12px;
  border: 1px solid var(--border-subtle);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.history-item:hover {
  border-color: var(--action-primary);
  background: var(--surface-sunken);
}

.history-item.active {
  border-color: var(--action-primary);
  background: var(--color-primary-light-9, var(--el-color-primary-light-9));
}

.history-url {
  font-size: 14px;
  color: var(--text-strong);
  margin-bottom: 8px;
  word-break: break-all;
}

.history-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.history-date {
  font-size: 12px;
  color: var(--text-muted);
}

.history-scores {
  display: flex;
  gap: 8px;
}

.score-tag {
  font-size: 12px;
  padding: 2px 6px;
  border-radius: 4px;
}

.score-tag.seo {
  background: var(--color-primary-light-9, var(--el-color-primary-light-9));
  color: var(--status-info);
}

.score-tag.geo {
  background: color-mix(
    in srgb,
    var(--status-success) 12%,
    var(--surface-card)
  );
  color: var(--status-success);
}

.loading-placeholder {
  padding: 20px 0;
}

.report-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.overview-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.overview-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.overview-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}

.overview-icon.seo {
  background: linear-gradient(
    135deg,
    var(--action-primary) 0%,
    var(--action-primary-active) 100%
  );
  color: white;
}

.overview-icon.geo {
  background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
  color: white;
}

.overview-icon.pages {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: white;
}

.overview-icon.health {
  background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
  color: white;
}

.overview-value {
  font-size: 24px;
  font-weight: 700;
  color: var(--text-strong);
}

.overview-label {
  font-size: 12px;
  color: var(--text-muted);
}

.issue-title {
  display: flex;
  align-items: center;
  gap: 8px;
}

.issue-count {
  color: var(--text-muted);
  font-size: 12px;
}

.issue-content {
  padding: 12px 0;
}

.issue-desc {
  margin: 0 0 8px;
  color: var(--text-secondary);
}

.issue-recommendation {
  margin: 0;
  color: var(--text-strong);
}

.affected-urls {
  margin-top: 8px;
  font-size: 13px;
}

.affected-url {
  color: var(--action-primary);
  word-break: break-all;
  padding: 2px 0;
}

.more-urls {
  color: var(--text-muted);
  font-style: italic;
}

.pages-toolbar {
  display: flex;
  gap: 8px;
}

.pages-table {
  min-height: 200px;
}

.page-link {
  color: var(--action-primary);
  text-decoration: none;
}

.page-link:hover {
  text-decoration: underline;
}

.pagination-wrapper {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}

.score-good {
  color: var(--status-success);
  font-weight: 600;
}

.score-medium {
  color: var(--status-warning);
  font-weight: 600;
}

.score-bad {
  color: var(--status-danger);
  font-weight: 600;
}

.page-detail {
  padding: 0 20px;
}

.detail-header {
  margin-bottom: 20px;
}

.detail-url {
  color: var(--action-primary);
  font-size: 14px;
  word-break: break-all;
}

.detail-scores {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}

.score-card {
  text-align: center;
}

.score-title {
  font-size: 14px;
  color: var(--text-muted);
  margin-bottom: 8px;
}

.score-value {
  font-size: 36px;
  font-weight: 700;
}

.detail-issues {
  margin-bottom: 20px;
}

.issues-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.issue-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
}

.issue-message {
  flex: 1;
  color: var(--text-secondary);
}

@media (max-width: 1200px) {
  .main-content {
    grid-template-columns: 1fr;
  }

  .overview-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .overview-grid {
    grid-template-columns: 1fr;
  }
}

/* 修复行动卡样式 */
.fix-categories-card {
  margin-bottom: 16px;
}

.card-tip {
  font-size: 12px;
  color: var(--text-muted);
  margin-left: 8px;
}

.fix-categories {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 16px;
}

.fix-category-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px;
  background: var(--surface-card);
  border: 1px solid var(--border-subtle);
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.2s ease;

  &:hover {
    border-color: var(--action-primary);
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(102, 126, 234, 0.15);
  }

  &.severity-critical {
    border-left: 4px solid var(--status-danger);
  }

  &.severity-warning {
    border-left: 4px solid var(--status-warning);
  }

  &.severity-suggestion {
    border-left: 4px solid var(--text-muted);
  }
}

.category-icon {
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--surface-sunken);
  border-radius: 12px;
  font-size: 24px;
  color: var(--action-primary);
}

.category-info {
  flex: 1;
}

.category-label {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 4px;
}

.category-meta {
  font-size: 13px;
  color: var(--text-secondary);
  display: flex;
  gap: 12px;

  .issue-count {
    color: var(--text-primary);
  }

  .affected-pages {
    color: var(--text-muted);
  }
}

.category-action {
  display: flex;
  align-items: center;
  gap: 8px;
}

.action-arrow {
  font-size: 16px;
  color: var(--text-muted);
}
</style>
