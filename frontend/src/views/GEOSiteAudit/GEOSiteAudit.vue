<template>
  <div class="geo-site-audit page-background">
    <div class="page-track page-track--wide">
      <div class="geo-site-audit-container">
        <div class="main-content-area">
          <PageHeader
            title="GEO 网站审计"
            subtitle="系统化分析网站 GEO 表现，发现优化机会，对比竞品差距"
            :stats="headerStats"
            :compact="true"
          />
        </div>

        <!-- 主内容区域 -->
        <div class="main-content">
          <!-- 左侧：工具面板 -->
          <div class="left-section">
            <!-- 网站审计 -->
            <el-card class="tool-card" shadow="never">
              <template #header>
                <div class="card-header">
                  <span>网站 GEO 审计</span>
                </div>
              </template>
              <el-form :model="auditForm" label-position="top">
                <el-form-item label="网站 URL">
                  <el-input
                    v-model="auditForm.url"
                    placeholder="https://example.com"
                    clearable
                  >
                    <template #prefix>
                      <el-icon><Link /></el-icon>
                    </template>
                  </el-input>
                </el-form-item>
                <el-form-item label="最大页面数">
                  <el-input-number
                    v-model="auditForm.max_pages"
                    :min="5"
                    :max="200"
                    style="width: 100%"
                  />
                </el-form-item>
                <el-form-item label="内容类型">
                  <el-select
                    v-model="auditForm.content_type"
                    style="width: 100%"
                  >
                    <el-option label="文章" value="article" />
                    <el-option label="教程" value="tutorial" />
                    <el-option label="产品" value="product" />
                    <el-option label="新闻" value="news" />
                  </el-select>
                </el-form-item>
                <el-form-item label="目标平台">
                  <el-select
                    v-model="auditForm.target_platforms"
                    multiple
                    placeholder="选择目标平台"
                    style="width: 100%"
                  >
                    <el-option label="豆包" value="doubao" />
                    <el-option label="ChatGPT" value="chatgpt" />
                    <el-option label="Claude" value="claude" />
                    <el-option label="Gemini" value="gemini" />
                    <el-option label="Perplexity" value="perplexity" />
                  </el-select>
                </el-form-item>
                <el-button
                  type="primary"
                  :loading="auditLoading"
                  style="width: 100%"
                  @click="handleAudit"
                >
                  <el-icon v-if="!auditLoading"><Search /></el-icon>
                  开始审计
                </el-button>
              </el-form>
            </el-card>

            <!-- 竞品对比 -->
            <el-card class="tool-card" shadow="never" style="margin-top: 16px">
              <template #header>
                <div class="card-header">
                  <span>竞品 GEO 对比</span>
                </div>
              </template>
              <el-form :model="compareForm" label-position="top">
                <el-form-item label="你的网站">
                  <el-input
                    v-model="compareForm.your_url"
                    placeholder="https://yoursite.com"
                    clearable
                  />
                </el-form-item>
                <el-form-item label="竞争对手（每行一个）">
                  <el-input
                    v-model="compareForm.competitor_urls"
                    type="textarea"
                    :rows="3"
                    placeholder="https://competitor1.com&#10;https://competitor2.com"
                  />
                </el-form-item>
                <el-button
                  type="warning"
                  :loading="compareLoading"
                  style="width: 100%"
                  @click="handleCompare"
                >
                  <el-icon v-if="!compareLoading"><DataLine /></el-icon>
                  开始对比
                </el-button>
              </el-form>
            </el-card>
          </div>

          <!-- 右侧：结果展示 -->
          <div class="right-section">
            <!-- 审计失败态：明确报错，不留空白/undefined -->
            <el-card v-if="auditError" class="result-card" shadow="never">
              <template #header>
                <div class="card-header">
                  <span>审计失败</span>
                </div>
              </template>
              <el-result
                icon="error"
                title="网站审计失败"
                :sub-title="auditError"
              >
                <template #extra>
                  <el-button type="primary" @click="handleAudit"
                    >重试</el-button
                  >
                </template>
              </el-result>
            </el-card>

            <!-- 审计结果 -->
            <template v-if="auditResult">
              <!-- 概览卡片 -->
              <el-card class="result-card" shadow="never">
                <template #header>
                  <div class="card-header">
                    <span>审计概览</span>
                    <div class="card-actions">
                      <!-- 后端 /website summary 无 overall_grade，按 GEO 总分分档展示，避免读到 undefined -->
                      <el-tag
                        :type="getScoreType(auditResult.summary.avg_geo_score)"
                      >
                        {{
                          getScoreGradeLabel(auditResult.summary.avg_geo_score)
                        }}
                      </el-tag>
                      <el-button
                        size="small"
                        type="primary"
                        :loading="exporting"
                        @click="exportReport"
                      >
                        <el-icon v-if="!exporting"><Download /></el-icon>
                        导出报告
                      </el-button>
                    </div>
                  </div>
                </template>
                <div class="overview-grid">
                  <div class="overview-item">
                    <div class="overview-icon geo">
                      <el-icon><Cpu /></el-icon>
                    </div>
                    <div class="overview-info">
                      <div class="overview-value">
                        {{ auditResult.summary.avg_geo_score }}
                      </div>
                      <div class="overview-label">GEO 总分</div>
                    </div>
                  </div>
                  <div class="overview-item">
                    <div class="overview-icon pages">
                      <el-icon><Document /></el-icon>
                    </div>
                    <div class="overview-info">
                      <div class="overview-value">
                        {{ auditResult.summary.pages_analyzed }}/{{
                          auditResult.summary.total_pages
                        }}
                      </div>
                      <div class="overview-label">分析页面</div>
                    </div>
                  </div>
                  <div class="overview-item">
                    <div class="overview-icon issues">
                      <el-icon><Warning /></el-icon>
                    </div>
                    <div class="overview-info">
                      <div class="overview-value">
                        {{ auditResult.summary.issues_summary.critical }}
                      </div>
                      <div class="overview-label">严重问题</div>
                    </div>
                  </div>
                </div>
              </el-card>

              <!-- 维度得分 -->
              <el-card class="result-card" shadow="never">
                <template #header>
                  <div class="card-header">
                    <span>各维度得分</span>
                  </div>
                </template>
                <!-- 来源说明：本页分数来自 GEO 站点审计分析器，≠ 可引用性评分（对齐 EEATChecklist 先例） -->
                <div class="dimension-source-disclaimer">
                  <el-icon><InfoFilled /></el-icon>
                  <span>{{ GEO_AUDIT_SOURCE_DISCLAIMER }}</span>
                </div>
                <div class="dimension-scores">
                  <div class="dimension-item">
                    <span class="dimension-label">{{
                      GEO_DIMENSION_LABELS.eeat
                    }}</span>
                    <span
                      v-if="dimensionSourceNote('eeat')"
                      class="dimension-source-note"
                      >{{ dimensionSourceNote("eeat") }}</span
                    >
                    <el-progress
                      :percentage="auditResult.summary.dimension_avgs.eeat"
                      :color="
                        getScoreColor(auditResult.summary.dimension_avgs.eeat)
                      "
                    />
                  </div>
                  <div class="dimension-item">
                    <span class="dimension-label">{{
                      GEO_DIMENSION_LABELS.answerability
                    }}</span>
                    <span
                      v-if="dimensionSourceNote('answerability')"
                      class="dimension-source-note"
                      >{{ dimensionSourceNote("answerability") }}</span
                    >
                    <el-progress
                      :percentage="
                        auditResult.summary.dimension_avgs.answerability
                      "
                      :color="
                        getScoreColor(
                          auditResult.summary.dimension_avgs.answerability,
                        )
                      "
                    />
                  </div>
                  <div class="dimension-item">
                    <span class="dimension-label">{{
                      GEO_DIMENSION_LABELS.structure
                    }}</span>
                    <span
                      v-if="dimensionSourceNote('structure')"
                      class="dimension-source-note"
                      >{{ dimensionSourceNote("structure") }}</span
                    >
                    <el-progress
                      :percentage="auditResult.summary.dimension_avgs.structure"
                      :color="
                        getScoreColor(
                          auditResult.summary.dimension_avgs.structure,
                        )
                      "
                    />
                  </div>
                  <div class="dimension-item">
                    <span class="dimension-label">{{
                      GEO_DIMENSION_LABELS.readability
                    }}</span>
                    <span
                      v-if="dimensionSourceNote('readability')"
                      class="dimension-source-note"
                      >{{ dimensionSourceNote("readability") }}</span
                    >
                    <el-progress
                      :percentage="
                        auditResult.summary.dimension_avgs.readability
                      "
                      :color="
                        getScoreColor(
                          auditResult.summary.dimension_avgs.readability,
                        )
                      "
                    />
                  </div>
                </div>
              </el-card>

              <!-- 修复清单（fix_list） -->
              <el-card class="result-card" shadow="never">
                <template #header>
                  <div class="card-header">
                    <span>修复清单</span>
                    <div class="fix-list-header-actions">
                      <el-tag type="info"
                        >{{ auditResult.fix_list?.length || 0 }} 条</el-tag
                      >
                      <el-tooltip
                        v-if="auditResult.ranking_rule"
                        :content="auditResult.ranking_rule"
                        placement="top"
                        effect="light"
                      >
                        <el-icon class="ranking-info-icon"
                          ><InfoFilled
                        /></el-icon>
                      </el-tooltip>
                    </div>
                  </div>
                </template>
                <!-- 有修复项 -->
                <div v-if="auditResult.fix_list?.length" class="fix-list">
                  <div
                    v-for="(item, index) in auditResult.fix_list"
                    :key="index"
                    class="fix-item"
                  >
                    <div class="fix-item-header">
                      <el-tag
                        :type="getFixPriorityType(item.priority)"
                        size="small"
                      >
                        {{ getFixPriorityLabel(item.priority) }}
                      </el-tag>
                      <el-tag type="info" size="small" plain>
                        {{ item.dimension_label }}
                      </el-tag>
                      <!-- 代理维度加来源说明：可答性(E-E-A-T)由引用分/实体分代理 -->
                      <el-tag
                        v-if="isProxyDimension(item.dimension)"
                        type="warning"
                        size="small"
                        effect="plain"
                        >代理</el-tag
                      >
                      <span
                        v-if="fixlistDimensionProxyNote(item.dimension)"
                        class="fix-item-proxy-note"
                        >{{ fixlistDimensionProxyNote(item.dimension) }}</span
                      >
                      <span class="fix-item-impact"
                        >影响 {{ item.affected_pages }} /
                        {{ item.pages_analyzed }} 个页面</span
                      >
                    </div>
                    <div class="fix-item-message">{{ item.message }}</div>
                    <div
                      v-if="item.evidence_pages?.length"
                      class="fix-item-evidence"
                    >
                      <span class="evidence-label">证据页面：</span>
                      <el-link
                        v-for="(pageUrl, pIdx) in item.evidence_pages"
                        :key="pIdx"
                        :href="pageUrl"
                        target="_blank"
                        type="primary"
                        :underline="false"
                        class="evidence-link"
                      >
                        {{ getUrlPath(pageUrl) }}
                      </el-link>
                    </div>
                    <div class="fix-item-actions">
                      <el-button
                        type="primary"
                        size="small"
                        @click="navigateToFix(item)"
                      >
                        去修 →
                      </el-button>
                    </div>
                  </div>
                </div>
                <!-- 空态 -->
                <el-empty
                  v-else
                  description="未发现可归类的问题"
                  :image-size="80"
                >
                  <template #image>
                    <el-icon :size="48" color="#909399"
                      ><CircleCheckFilled
                    /></el-icon>
                  </template>
                </el-empty>
              </el-card>

              <!-- 问题页面（后端 /website 返回 pages=page_results，无 top_issues） -->
              <el-card
                v-if="problemPages.length"
                class="result-card"
                shadow="never"
              >
                <template #header>
                  <div class="card-header">
                    <span>问题页面</span>
                  </div>
                </template>
                <el-table :data="problemPages" stripe>
                  <el-table-column
                    prop="title"
                    label="页面标题"
                    min-width="200"
                  >
                    <template #default="{ row }">
                      <el-link :href="row.url" target="_blank" type="primary">{{
                        row.title || getUrlPath(row.url)
                      }}</el-link>
                    </template>
                  </el-table-column>
                  <el-table-column
                    prop="geo_score"
                    label="GEO 分数"
                    width="100"
                  >
                    <template #default="{ row }">
                      <el-tag :type="getScoreType(row.geo_score)">{{
                        row.geo_score
                      }}</el-tag>
                    </template>
                  </el-table-column>
                </el-table>
              </el-card>
            </template>

            <!-- 竞品对比结果 -->
            <template v-if="compareResult">
              <el-card class="result-card" shadow="never">
                <template #header>
                  <div class="card-header">
                    <span>竞品对比</span>
                  </div>
                </template>
                <div class="compare-summary">
                  <div class="compare-item your-site">
                    <h4>你的网站</h4>
                    <div class="compare-score">
                      {{ compareResult.comparison_summary.your_geo_score }}
                    </div>
                    <div class="compare-label">GEO 分数</div>
                  </div>
                  <div class="compare-vs">VS</div>
                  <div class="compare-item competitors">
                    <h4>竞争对手平均</h4>
                    <div class="compare-score">
                      {{
                        compareResult.comparison_summary
                          .average_competitor_score
                      }}
                    </div>
                    <div class="compare-label">GEO 分数</div>
                  </div>
                </div>
                <el-divider />
                <div class="compare-rank">
                  <el-tag type="success" size="large">{{
                    compareResult.comparison_summary.rank
                  }}</el-tag>
                  <span
                    >在
                    {{ compareResult.comparison_summary.competitor_count + 1 }}
                    个网站中排名</span
                  >
                </div>
              </el-card>

              <el-card
                v-if="compareResult.recommendations?.length"
                class="result-card"
                shadow="never"
              >
                <template #header>
                  <div class="card-header">
                    <span>竞品超越建议</span>
                  </div>
                </template>
                <el-timeline>
                  <el-timeline-item
                    v-for="(rec, index) in compareResult.recommendations"
                    :key="index"
                    :type="getPriorityType(rec.priority)"
                  >
                    <div class="recommendation-item">
                      <div class="rec-header">
                        <el-tag
                          :type="getPriorityType(rec.priority)"
                          size="small"
                          >{{ getPriorityLabel(rec.priority) }}</el-tag
                        >
                        <strong>{{ rec.title }}</strong>
                      </div>
                      <p>{{ rec.description }}</p>
                      <div class="rec-action">{{ rec.action }}</div>
                      <div v-if="rec.estimated_impact" class="rec-impact">
                        {{ rec.estimated_impact }}
                      </div>
                    </div>
                  </el-timeline-item>
                </el-timeline>
              </el-card>
            </template>

            <!-- 初始状态（C-G3：原先 el-empty 只占右上角，右栏下方留 ~711px 死空白 ⇒
               改为撑满右栏的引导块，把空白转成「审计会产出什么」的说明）。
               两套用例口径并存（重复实现，按「两份断言都要成立」落地）：
               外层 .result-placeholder + data-testid="result-placeholder"（FE-R1a），
               内层 data-testid="site-audit-empty-guide"（FE-R2b）。 -->
            <div
              v-if="
                !auditLoading && !auditResult && !compareResult && !auditError
              "
              class="result-placeholder"
              data-testid="result-placeholder"
            >
              <el-icon class="result-placeholder__icon" :size="48"
                ><Cpu
              /></el-icon>
              <p class="result-placeholder__title">
                输入网站 URL 开始 GEO 审计
              </p>
              <div class="empty-guide" data-testid="site-audit-empty-guide">
                <p class="result-placeholder__desc">
                  审计完成后，这里会给出 GEO
                  总分、五个维度得分、问题页面清单与修复建议。
                </p>
                <p class="empty-guide__desc">
                  审计会抓取站点页面，从
                  E-E-A-T、可回答性、结构、可读性四个维度打分，
                  并给出可执行的修复清单与问题页面排名。
                </p>
                <p class="empty-guide__hint">
                  建议先从首页开始；页面数越多耗时越长。
                </p>
              </div>
              <ul class="result-placeholder__steps">
                <li>在左侧填写网站 URL（必填），可选目标平台与内容类型</li>
                <li>点「开始审计」，结果按维度分档展示，可导出报告</li>
                <li>填「竞争对手」可再跑一次竞品 GEO 对比</li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import {
  Cpu,
  Search,
  Link,
  DataLine,
  Document,
  Warning,
  Download,
  InfoFilled,
  CircleCheckFilled,
} from "@element-plus/icons-vue";
import {
  geoAuditApi,
  type WebsiteAuditRequest,
  type CompetitorCompareRequest,
  type FixItem,
  getPriorityLabel,
  exportAuditReport,
} from "@/api/modules/geoAudit";
import PageHeader from "@/components/PageHeader.vue";
import {
  GEO_DIMENSION_LABELS,
  GEO_DIMENSION_SOURCE_NOTES,
  GEO_FIXLIST_DIMENSION_PROXY_NOTES,
  GEO_AUDIT_SOURCE_DISCLAIMER,
} from "./geoSiteAuditConstants";

const router = useRouter();

/** 维度条来源标注（代理关系）：answerability/eeat 为代理项，返回其来源说明文案 */
function dimensionSourceNote(key: string): string {
  return GEO_DIMENSION_SOURCE_NOTES[key] ?? "";
}

/** 修复清单维度是否为代理维度（answerability=citation_score、eeat=entity_score） */
function isProxyDimension(dimension: string): boolean {
  return dimension in GEO_FIXLIST_DIMENSION_PROXY_NOTES;
}

/** 修复清单维度标签旁的代理说明：仅代理维度（answerability/eeat）返回文案 */
function fixlistDimensionProxyNote(dimension: string): string {
  return GEO_FIXLIST_DIMENSION_PROXY_NOTES[dimension] ?? "";
}

// 页面头部统计
const headerStats = computed(() => [
  {
    value: auditResult.value?.summary?.avg_geo_score ?? "-",
    label: "GEO 得分",
    type: "success",
  },
]);

// 审计失败信息（非空时渲染明确失败态，不留空白/undefined）
const auditError = ref<string | null>(null);

// 问题页面：后端 /website 返回 pages（=page_results），按 GEO 分数升序取最低的若干条
const problemPages = computed<any[]>(() => {
  const pages: any[] = auditResult.value?.pages || [];
  return [...pages]
    .sort((a, b) => (a.geo_score ?? 0) - (b.geo_score ?? 0))
    .slice(0, 10);
});

// 最近一次审计的实际请求参数（导出 PDF 需重放同一请求，后端无 audit id）
let lastAuditRequest: WebsiteAuditRequest | null = null;

// 表单数据
const auditForm = reactive({
  url: "",
  max_pages: 50,
  content_type: "article",
  target_platforms: [] as string[],
});

const compareForm = reactive({
  your_url: "",
  competitor_urls: "",
});

// 加载状态
const auditLoading = ref(false);
const compareLoading = ref(false);
const exporting = ref(false);

// 结果数据
const auditResult = ref<any>(null);
const compareResult = ref<any>(null);

// 处理网站审计
async function handleAudit() {
  if (!auditForm.url.trim()) {
    ElMessage.warning("请输入网站 URL");
    return;
  }

  auditLoading.value = true;
  auditError.value = null;
  try {
    const request: WebsiteAuditRequest = {
      url: auditForm.url.trim(),
      max_pages: auditForm.max_pages,
      content_type: auditForm.content_type,
      target_platforms:
        auditForm.target_platforms.length > 0
          ? auditForm.target_platforms
          : undefined,
    };
    lastAuditRequest = request;
    const response = await geoAuditApi.auditWebsite(request);
    auditResult.value = response.data;
    ElMessage.success(
      `审计完成，共分析 ${response.data.summary.pages_analyzed} 个页面`,
    );
  } catch (error: any) {
    const msg = error.response?.data?.detail || error.message || "审计失败";
    auditError.value = msg;
    ElMessage.error(msg);
  } finally {
    auditLoading.value = false;
  }
}

// 导出报告：后端真实端点为 POST /geo-audit/report（接收审计请求体，返回 PDF 流）
// 无 audit id 概念，因此判据改用最近一次审计请求 + 已有审计结果
async function exportReport() {
  if (!auditResult.value?.summary || !lastAuditRequest) {
    ElMessage.warning("暂无审计结果可导出");
    return;
  }

  exporting.value = true;
  try {
    const blob = await exportAuditReport(lastAuditRequest);

    // 创建下载链接
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `geo-audit-report-${Date.now()}.pdf`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.URL.revokeObjectURL(url);

    ElMessage.success("报告下载成功");
  } catch (error: any) {
    ElMessage.error("导出失败，请重试");
  } finally {
    exporting.value = false;
  }
}

// 处理竞品对比
async function handleCompare() {
  if (!compareForm.your_url.trim()) {
    ElMessage.warning("请输入你的网站 URL");
    return;
  }

  const competitors = compareForm.competitor_urls
    .split("\n")
    .map((u) => u.trim())
    .filter((u) => u.length > 0);

  if (competitors.length === 0) {
    ElMessage.warning("请至少输入一个竞争对手 URL");
    return;
  }

  compareLoading.value = true;
  try {
    const request: CompetitorCompareRequest = {
      your_url: compareForm.your_url.trim(),
      competitor_urls: competitors,
    };
    const response = await geoAuditApi.compareCompetitors(request);
    compareResult.value = response.data;
    ElMessage.success("竞品对比完成");
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || "对比失败");
  } finally {
    compareLoading.value = false;
  }
}

// 工具函数
function getScoreType(score: number): string {
  if (score >= 80) return "success";
  if (score >= 60) return "warning";
  return "danger";
}

function getScoreColor(score: number): string {
  if (score >= 80) return "#10B981";
  if (score >= 60) return "#F59E0B";
  return "#EF4444";
}

/** 后端 /website summary 无 overall_grade，按 GEO 总分分档给出中文档位标签 */
function getScoreGradeLabel(score: number | undefined | null): string {
  if (typeof score !== "number" || Number.isNaN(score)) return "—";
  if (score >= 80) return "优秀";
  if (score >= 60) return "良好";
  if (score >= 40) return "待改进";
  return "较差";
}

function getPriorityType(priority: string): string {
  const types: Record<string, string> = {
    critical: "danger",
    high: "warning",
    medium: "primary",
    low: "info",
  };
  return types[priority] || "info";
}

/** 获取修复清单优先级类型 */
function getFixPriorityType(priority: string): string {
  const types: Record<string, string> = {
    high: "danger",
    medium: "warning",
    low: "info",
  };
  return types[priority] || "info";
}

/** 获取修复清单优先级标签 */
function getFixPriorityLabel(priority: string): string {
  const labels: Record<string, string> = {
    high: "高",
    medium: "中",
    low: "低",
  };
  return labels[priority] || priority;
}

/** 导航到修复页面 */
function navigateToFix(item: FixItem) {
  const { route, query } = item.fix_target;
  // 后端 fix_target.route 已返回完整路径（如 /geo/schema, /geo/eeat, /geo/citability）
  if (query) {
    router.push({ path: route, query });
  } else {
    router.push(route);
  }
}

/** 获取 URL 路径名（用于模板显示） */
function getUrlPath(url: string): string {
  try {
    return new URL(url).pathname || url;
  } catch {
    return url;
  }
}
</script>

<style scoped>
.geo-site-audit {
  min-height: 100vh;
  padding: 0;
}

.geo-site-audit-container {
  /* width/padding owned by .page-track--wide */
  width: 100%;
  max-width: none;
  margin: 0;
}

.page-header-compact {
  padding: 32px 24px;
}

.header-title-compact {
  font-size: 28px;
}

.header-subtitle-compact {
  font-size: 14px;
}

.main-content {
  display: grid;
  grid-template-columns: 380px 1fr;
  gap: 24px;
  padding: 24px;
}

.left-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.right-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
  /* C-G3：结果区不再撑出半屏空白 —— 空态高度由内容决定 */
  min-height: 0;
}

/* C-G3：结果区引导块撑满右栏高度，把「半屏空白」变成有内容的引导区 */
.result-placeholder {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: center;
  gap: 8px;
  padding: 32px;
  border: 1px dashed var(--el-border-color);
  border-radius: var(--radius-md, 12px);
  background: var(--el-fill-color-blank);
  color: var(--el-text-color-secondary);
}

.result-placeholder__icon {
  color: var(--el-text-color-placeholder);
}

.result-placeholder__title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.result-placeholder__desc {
  margin: 0;
  font-size: 13px;
  line-height: 1.6;
}

.result-placeholder__steps {
  margin: 4px 0 0;
  padding-left: 20px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 13px;
  line-height: 1.6;
  color: var(--el-text-color-regular);
}

.tool-card,
.result-card {
  background: rgba(255, 255, 255, 0.95);
  border-radius: 12px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.card-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.overview-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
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
  color: white;
  font-size: 20px;
}

.overview-icon.geo {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.overview-icon.pages {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.overview-icon.issues {
  background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
}

.overview-value {
  font-size: 24px;
  font-weight: bold;
}

.overview-label {
  font-size: 12px;
  color: #666;
}

.dimension-scores {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.dimension-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.dimension-label {
  width: 100px;
  font-size: 14px;
  color: #666;
}

/* 维度条旁的代理来源标注：不干扰读数，仅小字提示来源 */
.dimension-source-note {
  flex: 0 0 auto;
  font-size: 12px;
  color: #909399;
  white-space: nowrap;
}

/* 修复清单代理维度的「代理」徽标旁的来源说明小字 */
.fix-item-proxy-note {
  font-size: 12px;
  color: #909399;
}

/* 来源说明一句话：本页分数来自 GEO 站点审计分析器，≠ 可引用性评分 */
.dimension-source-disclaimer {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 16px;
  padding: 8px 12px;
  font-size: 13px;
  color: #909399;
  background: #f5f7fa;
  border-radius: 4px;
}

.dimension-item :deep(.el-progress) {
  flex: 1;
}

.suggestions-list {
  max-height: 400px;
  overflow-y: auto;
}

.suggestion-item {
  padding: 8px 0;
}

.suggestion-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.suggestion-title {
  font-weight: 500;
}

.suggestion-desc {
  margin: 4px 0;
  font-size: 13px;
  color: #666;
}

.suggestion-meta {
  display: flex;
  gap: 16px;
  font-size: 12px;
  color: #999;
}

/* 修复清单样式 */
.fix-list {
  max-height: 500px;
  overflow-y: auto;
}

.fix-list-header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.ranking-info-icon {
  cursor: help;
  color: var(--el-text-color-secondary);
}

.fix-item {
  padding: 12px 0;
  border-bottom: 1px solid var(--el-border-color-lighter, #ebeef5);
}

.fix-item:last-child {
  border-bottom: none;
}

.fix-item-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.fix-item-impact {
  font-size: 12px;
  color: var(--el-text-color-secondary, #909399);
  margin-left: auto;
}

.fix-item-message {
  font-size: 14px;
  color: var(--el-text-color-primary, #303133);
  margin-bottom: 8px;
  line-height: 1.5;
}

.fix-item-evidence {
  background: var(--el-fill-color-lightest, #f5f7fa);
  border-radius: 6px;
  padding: 8px 12px;
  margin-bottom: 8px;
  display: flex;
  align-items: flex-start;
  gap: 8px;
  flex-wrap: wrap;
}

.evidence-label {
  font-size: 12px;
  color: var(--el-text-color-secondary, #909399);
  flex-shrink: 0;
}

.evidence-link {
  font-size: 12px;
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.fix-item-actions {
  display: flex;
  justify-content: flex-end;
}

.fix-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
  flex-wrap: wrap;
}

.fix-issue-key {
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.fix-description {
  margin: 4px 0 8px 0;
  font-size: 13px;
  color: var(--el-text-color-regular);
  line-height: 1.5;
}

.evidence-pages {
  background: var(--el-fill-color-lightest, #f5f7fa);
  border-radius: 6px;
  padding: 8px 12px;
  margin: 8px 0;
}

.evidence-header {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-bottom: 6px;
}

.evidence-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.evidence-page {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.evidence-url {
  font-size: 12px;
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.fix-actions {
  margin-top: 8px;
}

.ranking-info {
  margin-left: 4px;
  cursor: help;
}

.compare-summary {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 32px;
}

.compare-item {
  text-align: center;
  padding: 16px;
  border-radius: 12px;
}

.compare-item.your-site {
  background: linear-gradient(135deg, #e8f4fd 0%, #d4edfc 100%);
}

.compare-item.competitors {
  background: linear-gradient(135deg, #fff3e6 0%, #ffe4cc 100%);
}

.compare-item h4 {
  margin: 0 0 8px 0;
  font-size: 14px;
  color: #666;
}

.compare-score {
  font-size: 36px;
  font-weight: bold;
  color: #333;
}

.compare-label {
  font-size: 12px;
  color: #999;
}

.compare-vs {
  font-size: 24px;
  font-weight: bold;
  color: #ccc;
}

.compare-rank {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
}

.recommendation-item {
  padding: 8px 0;
}

.rec-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.rec-action {
  font-size: 13px;
  color: #666;
  margin-top: 4px;
}

.rec-impact {
  font-size: 12px;
  color: #10b981;
  margin-top: 4px;
}

.citation-summary {
  display: flex;
  justify-content: space-around;
}

.citation-results {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.citation-platform {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.platform-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.platform-name {
  font-weight: 500;
}

@media (max-width: 1024px) {
  .main-content {
    grid-template-columns: 1fr;
  }
}
/* C-G3：空态收敛 —— 引导文案与说明，避免结果区半屏留白 */
.empty-guide {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-width: 520px;
  margin: 0 auto;
  text-align: center;
}

.empty-guide__desc,
.empty-guide__hint {
  margin: 0;
  font-size: 13px;
  line-height: 1.7;
  color: var(--el-text-color-secondary);
}

.empty-guide__hint {
  font-size: 12px;
  color: var(--el-text-color-placeholder);
}
</style>
