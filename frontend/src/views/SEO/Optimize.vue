<template>
  <div class="seo-optimize page-background">
    <div class="page-track">
      <div class="seo-optimize-container">
        <div class="main-content-area">
          <PageHeader
            title="SEO 内容优化"
            subtitle="AI 驱动的内容优化，提升 SEO 与可读性，自动记录历史与配额"
            :stats="headerStats"
            :compact="true"
          />
        </div>

        <div class="optimize-layout">
          <!-- 左侧主区 -->
          <div class="optimize-main">
            <!-- 输入表单 -->
            <el-card class="input-card" shadow="never">
              <el-form :model="form" label-position="top">
                <el-form-item label="内容标题">
                  <el-input
                    v-model="form.title"
                    placeholder="输入内容标题"
                    clearable
                  />
                </el-form-item>
                <el-form-item label="关键词">
                  <el-input
                    v-model="form.keywords"
                    placeholder="关键词，用逗号分隔"
                    clearable
                  />
                </el-form-item>
                <el-form-item label="原始内容">
                  <el-input
                    v-model="form.content"
                    type="textarea"
                    :rows="8"
                    placeholder="粘贴或输入要优化的内容文本"
                    resize="vertical"
                  />
                </el-form-item>
                <el-form-item label="优化建议">
                  <el-input
                    v-model="form.suggestions"
                    type="textarea"
                    :rows="3"
                    placeholder="可参考的优化建议"
                  />
                </el-form-item>
                <el-form-item label="优化类型">
                  <el-select
                    v-model="form.optimization_type"
                    placeholder="选择优化方向"
                  >
                    <el-option
                      label="综合优化（SEO + 可读性）"
                      value="comprehensive"
                    />
                    <el-option label="仅 SEO 优化" value="seo" />
                    <el-option label="仅可读性优化" value="readability" />
                  </el-select>
                </el-form-item>
                <el-form-item>
                  <div class="action-row">
                    <el-button
                      type="primary"
                      :loading="seoStore.loadingOptimize"
                      :disabled="!form.content.trim()"
                      @click="handleOptimize"
                    >
                      <el-icon><MagicStick /></el-icon>
                      开始优化
                    </el-button>
                    <!-- B-G1：今日已用/上限，与右侧「SEO 配额」面板同源同口径 -->
                    <el-tag
                      v-if="seoStore.quota"
                      :type="seoStore.dailyRemaining > 0 ? 'success' : 'danger'"
                      size="default"
                      effect="plain"
                    >
                      今日已用 {{ dailyUsed }} / {{ seoStore.dailyLimit }} 次
                    </el-tag>
                  </div>
                </el-form-item>
              </el-form>
            </el-card>

            <!-- 优化结果 -->
            <div class="result-section">
              <SkeletonGrid
                v-if="seoStore.loadingOptimize && !seoStore.hasOptimizeResult"
                :count="2"
                :columns="2"
                :lines="6"
                show-header
              />
              <el-empty
                v-else-if="!seoStore.hasOptimizeResult"
                description="输入内容后点击「开始优化」查看结果"
              />
              <div v-else class="result-content">
                <!-- 分数对比 -->
                <el-card class="score-compare-card" shadow="hover">
                  <div class="score-compare">
                    <div class="compare-item">
                      <div class="compare-label">优化前</div>
                      <div
                        class="compare-score"
                        :class="
                          scoreClass(seoStore.optimizeResult.before_score)
                        "
                      >
                        {{ seoStore.optimizeResult.before_score }}
                      </div>
                    </div>
                    <el-icon class="compare-arrow"><Right /></el-icon>
                    <div class="compare-item">
                      <div class="compare-label">优化后</div>
                      <div
                        class="compare-score"
                        :class="scoreClass(seoStore.optimizeResult.after_score)"
                      >
                        {{ seoStore.optimizeResult.after_score }}
                      </div>
                    </div>
                    <div class="compare-improvement" :class="improvementClass">
                      <el-icon><CaretTop /></el-icon>
                      +{{ seoStore.optimizeResult.improvement }}
                    </div>
                  </div>
                  <div class="meta-row">
                    <el-tag size="small" type="info"
                      >模型：{{ seoStore.optimizeResult.model_used }}</el-tag
                    >
                    <el-tag size="small" type="info"
                      >Tokens：{{ seoStore.optimizeResult.tokens_used }}</el-tag
                    >
                    <el-tag size="small" type="info"
                      >费用：¥{{
                        (seoStore.optimizeResult.cost || 0).toFixed(4)
                      }}</el-tag
                    >
                  </div>
                </el-card>

                <!-- 内容对比 -->
                <div class="content-compare">
                  <el-card class="content-card" shadow="hover">
                    <template #header>
                      <span class="card-title">原始内容</span>
                    </template>
                    <el-input
                      type="textarea"
                      :rows="12"
                      readonly
                      :model-value="seoStore.optimizeResult.original_content"
                      resize="none"
                    />
                  </el-card>
                  <el-card class="content-card" shadow="hover">
                    <template #header>
                      <div class="card-header-row">
                        <span class="card-title">优化后内容</span>
                        <el-button text size="small" @click="copyOptimized">
                          <el-icon><DocumentCopy /></el-icon>
                          复制
                        </el-button>
                      </div>
                    </template>
                    <el-input
                      type="textarea"
                      :rows="12"
                      readonly
                      :model-value="seoStore.optimizeResult.optimized_content"
                      resize="none"
                    />
                  </el-card>
                </div>
              </div>
            </div>

            <!-- 历史记录 -->
            <div class="history-section">
              <div class="section-header">
                <h2 class="section-title">
                  <el-icon><Document /></el-icon>
                  优化历史
                </h2>
                <el-button
                  text
                  @click="refreshHistory"
                  :loading="seoStore.loadingHistory"
                >
                  <el-icon><Refresh /></el-icon>
                  刷新
                </el-button>
              </div>

              <SkeletonTable
                v-if="seoStore.loadingHistory && seoStore.history.length === 0"
                :rows="5"
                :columns="7"
                show-header
                :column-widths="[
                  '15%',
                  '15%',
                  '10%',
                  '10%',
                  '10%',
                  '15%',
                  '25%',
                ]"
              />
              <el-empty
                v-else-if="
                  !seoStore.loadingHistory && seoStore.history.length === 0
                "
                description="暂无优化历史"
              />
              <el-table
                v-else
                ref="historyTableRef"
                :data="seoStore.history"
                class="optimize-history"
                stripe
                @expand-change="onHistoryExpand"
              >
                <el-table-column prop="created_at" label="时间" min-width="140">
                  <template #default="{ row }">
                    {{ formatTime(row.created_at) }}
                  </template>
                </el-table-column>
                <el-table-column
                  prop="optimization_type"
                  label="类型"
                  min-width="100"
                >
                  <template #default="{ row }">
                    <el-tag size="small">{{
                      typeLabel(row.optimization_type)
                    }}</el-tag>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="before_score"
                  label="优化前"
                  width="80"
                />
                <el-table-column prop="after_score" label="优化后" width="80" />
                <el-table-column prop="improvement" label="改进" width="80">
                  <template #default="{ row }">
                    <span
                      :class="
                        row.improvement >= 0 ? 'improve-good' : 'improve-bad'
                      "
                    >
                      {{ row.improvement >= 0 ? "+" : "" }}{{ row.improvement }}
                    </span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="model_used"
                  label="模型"
                  min-width="120"
                  show-overflow-tooltip
                />
                <el-table-column label="操作" width="160" fixed="right">
                  <template #default="{ row }">
                    <el-button text size="small" @click="viewDetail(row.id)">
                      <el-icon><View /></el-icon>
                      详情
                    </el-button>
                    <el-button
                      text
                      size="small"
                      type="danger"
                      @click="handleDelete(row.id)"
                    >
                      <el-icon><Delete /></el-icon>
                      删除
                    </el-button>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </div>

          <!-- 右侧配额面板 -->
          <div class="optimize-side">
            <el-card class="quota-card" shadow="never">
              <template #header>
                <div class="card-header-row">
                  <span class="card-title">
                    <el-icon><Trophy /></el-icon>
                    SEO 配额
                  </span>
                  <el-button
                    text
                    size="small"
                    @click="seoStore.fetchQuota()"
                    :loading="seoStore.loadingQuota"
                  >
                    刷新
                  </el-button>
                </div>
              </template>
              <div
                v-if="seoStore.loadingQuota && !seoStore.quota"
                class="quota-skeleton"
              >
                <el-skeleton :rows="4" animated />
              </div>
              <div v-else-if="seoStore.quota" class="quota-body">
                <div class="plan-row">
                  <span class="plan-label">当前套餐</span>
                  <el-tag type="primary" effect="dark">{{ planLabel }}</el-tag>
                </div>
                <div class="quota-block">
                  <div class="quota-block-header">
                    <span>今日优化</span>
                    <span class="quota-remaining"
                      >{{ dailyUsed }} / {{ seoStore.dailyLimit }} 次 · 剩余
                      {{ seoStore.dailyRemaining }}</span
                    >
                  </div>
                  <el-progress
                    :percentage="dailyPercent"
                    :color="quotaColor(dailyPercent)"
                    :stroke-width="10"
                    :show-text="false"
                  />
                </div>
                <div class="quota-block">
                  <div class="quota-block-header">
                    <span>本月优化</span>
                    <span class="quota-remaining"
                      >{{ monthlyUsed }} / {{ seoStore.monthlyLimit }} 次 · 剩余
                      {{ seoStore.monthlyRemaining }}</span
                    >
                  </div>
                  <el-progress
                    :percentage="monthlyPercent"
                    :color="quotaColor(monthlyPercent)"
                    :stroke-width="10"
                    :show-text="false"
                  />
                </div>
                <el-alert
                  v-if="!seoStore.quota.seo_quota.within_limit"
                  type="warning"
                  :closable="false"
                  show-icon
                  title="配额已用尽，请升级套餐或等待重置"
                  class="quota-alert"
                />
              </div>
              <el-empty v-else description="暂无配额信息" :image-size="60" />
            </el-card>
          </div>
        </div>

        <!-- 详情弹窗 -->
        <el-dialog
          v-model="detailVisible"
          title="优化历史详情"
          width="70%"
          top="6vh"
          destroy-on-close
        >
          <div v-if="seoStore.loadingDetail" class="detail-skeleton">
            <el-skeleton :rows="8" animated />
          </div>
          <div v-else-if="seoStore.historyDetail" class="detail-body">
            <div class="detail-meta">
              <el-tag size="small">{{
                typeLabel(seoStore.historyDetail.optimization_type)
              }}</el-tag>
              <el-tag size="small" type="info">{{
                formatTime(seoStore.historyDetail.created_at)
              }}</el-tag>
              <el-tag size="small" type="info"
                >模型：{{ seoStore.historyDetail.model_used }}</el-tag
              >
            </div>
            <div class="detail-scores">
              <div class="detail-score-item">
                <div class="ds-label">综合分</div>
                <div>
                  {{ seoStore.historyDetail.before_score }} →
                  {{ seoStore.historyDetail.after_score }}
                </div>
              </div>
              <div class="detail-score-item">
                <div class="ds-label">SEO 分</div>
                <div>
                  {{ seoStore.historyDetail.before_seo_score }} →
                  {{ seoStore.historyDetail.after_seo_score }}
                </div>
              </div>
              <div class="detail-score-item">
                <div class="ds-label">可读性分</div>
                <div>
                  {{ seoStore.historyDetail.before_readability_score }} →
                  {{ seoStore.historyDetail.after_readability_score }}
                </div>
              </div>
            </div>
            <div class="detail-content-grid">
              <div class="detail-content-block">
                <div class="ds-label">原始内容</div>
                <el-input
                  type="textarea"
                  :rows="10"
                  readonly
                  :model-value="seoStore.historyDetail.original_content"
                  resize="none"
                />
              </div>
              <div class="detail-content-block">
                <div class="ds-label">优化后内容</div>
                <el-input
                  type="textarea"
                  :rows="10"
                  readonly
                  :model-value="seoStore.historyDetail.optimized_content"
                  resize="none"
                />
              </div>
            </div>
          </div>
        </el-dialog>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, nextTick } from "vue";
import { useWorkflowStore } from "@/stores/workflow";
import { ElMessage } from "element-plus";
import {
  MagicStick,
  Right,
  CaretTop,
  DocumentCopy,
  Document,
  Refresh,
  View,
  Delete,
  Trophy,
} from "@element-plus/icons-vue";
import SkeletonGrid from "@/components/SkeletonGrid.vue";
import SkeletonTable from "@/components/SkeletonTable.vue";
import PageHeader from "@/components/PageHeader.vue";
import { applyStaggerAnimation } from "@/composables/useStaggerAnimation";
import { useSeoStore } from "@/stores/seo";
import { getPlanName } from "@/utils/planNames";

const seoStore = useSeoStore();
const workflowStore = useWorkflowStore();

// 页面头部统计
// B-G1：header 与右侧「SEO 配额」面板同源——都用 seoStore.dailyRemaining / dailyLimit
const headerStats = computed(() => [
  {
    value:
      seoStore.dailyRemaining != null
        ? `${seoStore.dailyRemaining}/${seoStore.dailyLimit}`
        : "-",
    label: "今日剩余",
    type: "success",
  },
  { value: planLabel.value, label: "当前套餐", type: "primary" },
]);

const form = reactive({
  title: "",
  content: "",
  keywords: "",
  suggestions: "",
  optimization_type: "comprehensive",
});

const detailVisible = ref(false);
const historyTableRef = ref();

// 套餐名映射走单一事实源（utils/planNames.ts），新 id 体系 free/pro/agency/enterprise
const planLabel = computed(() => getPlanName(seoStore.planName));

const dailyPercent = computed(() => {
  const limit = seoStore.dailyLimit;
  const remaining = seoStore.dailyRemaining;
  if (!limit) return 0;
  return Math.round(((limit - remaining) / limit) * 100);
});

const monthlyPercent = computed(() => {
  const limit = seoStore.monthlyLimit;
  const remaining = seoStore.monthlyRemaining;
  if (!limit) return 0;
  return Math.round(((limit - remaining) / limit) * 100);
});

// B-G1：已用次数与「剩余」共用同一份 quota 数据，口径自洽：
//   已用 = limit - remaining；上限 = limit；剩余 = remaining。
const dailyUsed = computed(() => {
  const limit = seoStore.dailyLimit;
  const remaining = seoStore.dailyRemaining;
  if (limit == null || remaining == null) return 0;
  return Math.max(0, limit - remaining);
});
const monthlyUsed = computed(() => {
  const limit = seoStore.monthlyLimit;
  const remaining = seoStore.monthlyRemaining;
  if (limit == null || remaining == null) return 0;
  return Math.max(0, limit - remaining);
});

const improvementClass = computed(() => {
  const imp = seoStore.optimizeResult?.improvement ?? 0;
  return imp > 0 ? "improve-good" : imp < 0 ? "improve-bad" : "improve-flat";
});

onMounted(() => {
  const seed = workflowStore.consumeTopicDraftSeed();
  if (seed) {
    form.title = seed.suggestedTitle || "";
    form.content = seed.generatedContent || seed.summary || "";
    form.keywords = (seed.keywords || []).join(", ");
    form.suggestions = (seed.geoSuggestions || []).join("\n");
  }
  seoStore.fetchQuota();
  seoStore.fetchHistory({ limit: 20, offset: 0 }).then(() => {
    nextTick(() => applyTableStagger());
  });
});

function applyTableStagger() {
  nextTick(() => {
    if (seoStore.history.length > 0) {
      applyStaggerAnimation(".optimize-history .el-table__row", {
        type: "fade",
        delay: 0.03,
        maxItems: 15,
      });
    }
  });
}

function refreshHistory() {
  seoStore
    .fetchHistory({ limit: 20, offset: 0 })
    .then(() => applyTableStagger());
}

async function handleOptimize() {
  const ok = await seoStore.runOptimize({
    content: form.content,
    optimization_type: form.optimization_type,
  });
  if (ok) {
    // 优化成功后刷新历史，使新记录出现
    seoStore
      .fetchHistory({ limit: 20, offset: 0 })
      .then(() => applyTableStagger());
  }
}

async function viewDetail(id) {
  detailVisible.value = true;
  await seoStore.fetchHistoryDetail(id);
}

async function handleDelete(id) {
  const ok = await seoStore.deleteHistoryById(id);
  if (ok) {
    applyTableStagger();
  }
}

function onHistoryExpand() {
  // 预留：行展开懒加载
}

function copyOptimized() {
  const text = seoStore.optimizeResult?.optimized_content || "";
  if (navigator.clipboard) {
    navigator.clipboard.writeText(text).then(() => ElMessage.success("已复制"));
  } else {
    ElMessage.info("当前环境不支持复制");
  }
}

function scoreClass(score) {
  if (score >= 80) return "score-good";
  if (score >= 60) return "score-mid";
  return "score-bad";
}

function quotaColor(percent) {
  if (percent >= 100) return "#ef4444";
  if (percent >= 80) return "#f59e0b";
  return "#10b981";
}

function typeLabel(type) {
  if (type === "seo") return "SEO 优化";
  if (type === "readability") return "可读性优化";
  return "综合优化";
}

function formatTime(iso) {
  if (!iso) return "-";
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso;
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}
</script>

<style scoped lang="scss">
.seo-optimize {
  min-height: 100vh;
}

/* B-M3：失败 Toast 不遮挡右侧「配额使用情况」卡片、文案不换行挤压。
   只在本页 .seo-optimize 容器内生效，通过 :deep 影响挂到 body 的 el-message 节点。 */
.seo-optimize {
  :deep(.el-message) {
    max-width: 460px;
    white-space: nowrap;
    word-break: keep-all;
    top: 20px;
  }
}

.seo-optimize-container {
  /* width/padding owned by .page-track */
  width: 100%;
  max-width: none;
  margin: 0;
  padding: 0;
}

.optimize-layout {
  display: grid;
  grid-template-columns: 1fr 320px;
  gap: 24px;
  align-items: start;
}

.input-card {
  margin-bottom: 24px;
}

.action-row {
  display: flex;
  align-items: center;
  gap: 16px;
}

.result-section {
  min-height: 200px;
  margin-bottom: 24px;
}

.score-compare-card {
  margin-bottom: 20px;
}

.score-compare {
  display: flex;
  align-items: center;
  gap: 32px;
  margin-bottom: 16px;
}

.compare-item {
  text-align: center;
}

.compare-label {
  font-size: 13px;
  color: var(--el-text-color-secondary);
  margin-bottom: 8px;
}

.compare-score {
  font-size: 32px;
  font-weight: 700;
}

.compare-arrow {
  font-size: 24px;
  color: var(--el-text-color-secondary);
}

.compare-improvement {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 20px;
  font-weight: 700;
}

.score-good {
  color: var(--el-color-success);
}

.score-mid {
  color: var(--el-color-warning);
}

.score-bad {
  color: var(--el-color-danger);
}

.meta-row {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.content-compare {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.content-card {
  display: flex;
  flex-direction: column;
}

.card-title {
  font-weight: 600;
}

.card-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.history-section {
  margin-top: 8px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 18px;
  font-weight: 600;
  margin: 0;
}

.optimize-history {
  width: 100%;
}

.improve-good {
  color: var(--el-color-success);
  font-weight: 600;
}

.improve-bad {
  color: var(--el-color-danger);
  font-weight: 600;
}

/* 右侧配额面板 */
.quota-card {
  position: sticky;
  top: 24px;
}

.quota-body {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.plan-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.plan-label {
  color: var(--el-text-color-secondary);
  font-size: 14px;
}

.quota-block {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.quota-block-header {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
}

.quota-remaining {
  font-weight: 600;
}

.quota-alert {
  margin-top: 4px;
}

/* 详情弹窗 */
.detail-body {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.detail-meta {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.detail-scores {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

.detail-score-item {
  text-align: center;
  padding: 12px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm, 8px);
}

.ds-label {
  font-size: 13px;
  color: var(--el-text-color-secondary);
  margin-bottom: 6px;
}

.detail-content-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

@media (max-width: 992px) {
  .optimize-layout {
    grid-template-columns: 1fr;
  }
  .quota-card {
    position: static;
  }
  .content-compare,
  .detail-content-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .detail-scores {
    grid-template-columns: 1fr;
  }
}
</style>
