<template>
  <div class="geo-citability page-background">
    <div class="page-track">
      <div class="geo-citability-container">
        <!-- 页头 -->
        <header class="geo-citability-header">
          <div class="header-left">
            <h1 class="page-title">
              <el-icon class="title-icon"><Aim /></el-icon>
              可引用性评分
            </h1>
            <p class="page-subtitle">
              评估内容被 AI 搜索引擎引用的可能性（可引用性评分）
            </p>
          </div>
        </header>

        <!-- 输入区 -->
        <div class="input-section">
          <el-card class="input-card">
            <template #header>
              <div class="card-header">
                <span>分析内容</span>
              </div>
            </template>
            <el-tabs v-model="inputType" class="input-tabs">
              <el-tab-pane label="URL 分析" name="url">
                <div class="input-form">
                  <el-input
                    v-model="inputUrl"
                    placeholder="输入要分析的 URL，例如 https://example.com/article"
                    size="large"
                    clearable
                  >
                    <template #prefix>
                      <el-icon><Link /></el-icon>
                    </template>
                  </el-input>
                  <el-button
                    type="primary"
                    size="large"
                    :loading="loading"
                    :disabled="!inputUrl.trim()"
                    @click="analyzeUrl()"
                  >
                    <el-icon v-if="!loading"><Search /></el-icon>
                    开始分析
                  </el-button>
                </div>
              </el-tab-pane>
              <el-tab-pane label="文本分析" name="text">
                <div class="input-form vertical">
                  <el-input
                    v-model="inputText"
                    type="textarea"
                    :rows="6"
                    placeholder="粘贴要分析的文章内容或摘要..."
                    size="large"
                  />
                  <el-button
                    type="primary"
                    size="large"
                    :loading="loading"
                    :disabled="!inputText.trim()"
                    @click="analyzeText()"
                  >
                    <el-icon v-if="!loading"><Document /></el-icon>
                    开始分析
                  </el-button>
                </div>
              </el-tab-pane>
            </el-tabs>
          </el-card>
        </div>

        <!-- 加载状态 -->
        <div v-if="loading" class="loading-section">
          <el-icon class="loading-spinner"><Loading /></el-icon>
          <span>正在分析内容，请稍候...</span>
        </div>

        <!-- 错误状态 -->
        <div v-else-if="error" class="error-section">
          <el-result icon="error" :title="errorTitle" :sub-title="errorMessage">
            <template #extra>
              <el-button type="primary" @click="retry">重试</el-button>
            </template>
          </el-result>
        </div>

        <!-- 结果展示 -->
        <div v-else-if="result" class="result-section">
          <!-- F5: 缓存标签 -->
          <div v-if="isCached" class="cached-badge">
            <el-tag type="info" effect="plain">
              <el-icon><Clock /></el-icon>
              缓存结果（{{ cachedMinutes }}分钟前）
            </el-tag>
            <el-button type="primary" size="small" link @click="forceReanalyze">
              强制复测
            </el-button>
          </div>

          <!-- F5: 对比卡片 -->
          <div v-if="compareResult" class="compare-section">
            <el-card class="compare-card">
              <template #header>
                <div class="card-header">
                  <span>与上次对比</span>
                  <span class="compare-time">{{
                    compareResult.target.analyzed_at
                  }}</span>
                </div>
              </template>
              <div class="compare-grid">
                <div class="compare-item compare-score">
                  <div class="compare-label">总分</div>
                  <div class="compare-values">
                    <span class="base-value">{{
                      compareResult.base.score
                    }}</span>
                    <span
                      class="delta"
                      :class="getDeltaClass(compareResult.delta.score)"
                    >
                      {{ compareResult.delta.score > 0 ? "+" : ""
                      }}{{ compareResult.delta.score }}
                    </span>
                    <span class="target-value">{{
                      compareResult.target.score
                    }}</span>
                  </div>
                </div>
                <div
                  v-for="dim in compareDimensions"
                  :key="dim.key"
                  class="compare-item"
                >
                  <div class="compare-label">{{ dim.name }}</div>
                  <div class="compare-values">
                    <span class="base-value">{{
                      compareResult.delta.dimensions[dim.key]?.base
                    }}</span>
                    <span
                      class="delta"
                      :class="
                        getDeltaClass(
                          compareResult.delta.dimensions[dim.key]?.delta,
                        )
                      "
                    >
                      {{
                        formatDelta(
                          compareResult.delta.dimensions[dim.key]?.delta,
                        )
                      }}
                    </span>
                    <span class="target-value">{{
                      compareResult.delta.dimensions[dim.key]?.target
                    }}</span>
                  </div>
                </div>
              </div>
              <div
                v-if="compareResult.suggestions.resolved.length"
                class="compare-suggestions"
              >
                <el-tag type="success" size="small"
                  >已解决:
                  {{ compareResult.suggestions.resolved.join(", ") }}</el-tag
                >
              </div>
              <div
                v-if="compareResult.suggestions.new.length"
                class="compare-suggestions"
              >
                <el-tag type="warning" size="small"
                  >新增问题:
                  {{ compareResult.suggestions.new.join(", ") }}</el-tag
                >
              </div>
              <div v-if="!compareResult.comparable" class="compare-warning">
                <el-tag type="info" size="small">{{
                  compareResult.notes[0]
                }}</el-tag>
              </div>
            </el-card>
          </div>

          <!-- 总分卡片 -->
          <div class="score-overview">
            <el-card class="total-score-card">
              <div class="score-display">
                <div class="score-circle" :class="scoreGradeClass">
                  <span class="score-value">{{ result.score }}</span>
                  <span class="score-max">/100</span>
                </div>
                <div class="score-info">
                  <div class="score-grade" :class="scoreGradeClass">
                    {{ citabilityGradeLabel(result.grade) }}
                  </div>
                  <div class="score-label">可引用性评分</div>
                  <div class="score-meta">
                    字数: {{ result.word_count }} 字（后端口径） | 可引用句:
                    {{ result.quotable_sentences?.length || 0 }}
                  </div>
                  <div
                    class="score-formula"
                    data-testid="citability-score-formula"
                  >
                    总分 = 各维贡献分之和 = {{ contributionFormula }}
                  </div>
                </div>
              </div>
            </el-card>
          </div>

          <!-- 五维分析 -->
          <div class="breakdown-section">
            <h2 class="section-title">
              <el-icon><DataAnalysis /></el-icon>
              五维分析
            </h2>
            <div class="breakdown-grid">
              <el-card
                v-for="(dim, key) in breakdownItems"
                :key="key"
                class="breakdown-card"
                :class="{
                  'high-score': dim.score >= 70,
                  'low-score': dim.score < 50,
                }"
              >
                <div class="breakdown-header">
                  <span class="dimension-name">{{ dim.name }}</span>
                  <span
                    class="dimension-score"
                    :class="getScoreClass(dim.score)"
                    >{{ dim.score }}分</span
                  >
                </div>
                <div class="breakdown-bar">
                  <div
                    class="bar-fill"
                    :style="{ width: dim.score + '%' }"
                    :class="getScoreClass(dim.score)"
                  ></div>
                </div>
                <div class="breakdown-weight">权重: {{ dim.weight }}%</div>
                <div
                  v-if="dim.facts && dim.facts.length"
                  class="breakdown-facts"
                >
                  <div v-for="fact in dim.facts" :key="fact" class="fact-tag">
                    {{ fact }}
                  </div>
                </div>
                <div class="breakdown-explain">
                  {{ dim.explanation }}
                </div>
              </el-card>
            </div>
          </div>

          <!-- 改分行动清单 -->
          <div class="suggestions-section">
            <h2 class="section-title">
              <el-icon><List /></el-icon>
              改分行动清单
              <span class="suggestion-count"
                >{{ result.suggestions?.length || 0 }} 项建议</span
              >
            </h2>
            <div class="suggestions-list">
              <el-card
                v-for="(suggestion, index) in sortedSuggestions"
                :key="index"
                class="suggestion-card"
                :class="`priority-${suggestion.priority}`"
              >
                <template #header>
                  <div class="suggestion-header">
                    <el-checkbox
                      v-model="suggestion.checked"
                      @change="updateProgress"
                    />
                    <span class="suggestion-title">{{ suggestion.title }}</span>
                    <el-tag
                      :type="getPriorityType(suggestion.priority)"
                      size="small"
                    >
                      {{ getPriorityLabel(suggestion.priority) }}
                    </el-tag>
                    <el-tag
                      v-if="formatImpact(suggestion)"
                      size="small"
                      effect="plain"
                    >
                      影响: {{ formatImpact(suggestion) }}
                    </el-tag>
                  </div>
                </template>
                <div class="suggestion-body">
                  <p class="suggestion-desc">{{ suggestion.description }}</p>
                  <div class="suggestion-category">
                    <el-tag size="small" effect="plain">{{
                      suggestionCategoryLabel(suggestion.category)
                    }}</el-tag>
                  </div>

                  <!-- 深链行动按钮 -->
                  <div
                    v-if="getActionLinks(suggestion).length"
                    class="suggestion-actions"
                  >
                    <el-divider content-position="left">去修复</el-divider>
                    <div class="action-buttons">
                      <el-button
                        v-for="action in getActionLinks(suggestion)"
                        :key="action.key"
                        :type="action.type"
                        size="small"
                        @click="navigateToAction(action)"
                      >
                        <el-icon><component :is="action.icon" /></el-icon>
                        {{ action.label }}
                      </el-button>
                    </div>
                  </div>

                  <!-- 示例 -->
                  <div v-if="suggestion.example" class="suggestion-example">
                    <el-divider content-position="left">修改示例</el-divider>
                    <div class="example-content">
                      <div
                        v-if="suggestion.example.before"
                        class="example-item"
                      >
                        <div class="example-label example-bad">❌ 修改前</div>
                        <div class="example-text">
                          {{ suggestion.example.before }}
                        </div>
                      </div>
                      <div v-if="suggestion.example.after" class="example-item">
                        <div class="example-label example-good">✅ 修改后</div>
                        <div class="example-text">
                          {{ suggestion.example.after }}
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </el-card>
            </div>

            <!-- 进度 -->
            <div class="progress-summary">
              <el-progress
                :percentage="progressPercentage"
                :color="progressColor"
                :stroke-width="10"
              />
              <span class="progress-text">
                已完成 {{ completedCount }} / {{ totalCount }} 项建议
              </span>
            </div>
          </div>

          <!-- 可引用句子 -->
          <div
            v-if="result.quotable_sentences?.length"
            class="quotable-section"
          >
            <h2 class="section-title">
              <el-icon><DocumentCopy /></el-icon>
              可引用句子 ({{ result.quotable_sentences.length }})
            </h2>
            <el-card>
              <div class="quotable-list">
                <div
                  v-for="(sentence, index) in result.quotable_sentences"
                  :key="index"
                  class="quotable-item"
                >
                  <span class="quotable-index">{{ index + 1 }}</span>
                  <span class="quotable-text">{{ sentence }}</span>
                  <el-button
                    size="small"
                    text
                    @click="copyToClipboard(sentence)"
                  >
                    <el-icon><CopyDocument /></el-icon>
                  </el-button>
                </div>
              </div>
            </el-card>
          </div>

          <!-- F5: 复测与历史操作 -->
          <div class="analyze-actions">
            <el-button type="primary" size="large" @click="retestAnalyze">
              <el-icon><Refresh /></el-icon>
              复测
            </el-button>
            <el-button size="large" @click="showHistory = true">
              <el-icon><Clock /></el-icon>
              历史记录
            </el-button>
          </div>

          <!-- 再次分析 -->
          <div class="re-analyze">
            <el-button size="large" @click="resetResult">
              <el-icon><RefreshLeft /></el-icon>
              重新分析
            </el-button>
          </div>
        </div>

        <!-- 空状态 -->
        <div v-else class="empty-state">
          <el-result
            icon="info"
            title="输入 URL 或文本开始分析"
            sub-title="我们将从五个维度评估内容的 AI 可引用性潜力"
          >
            <template #extra>
              <div class="empty-tips">
                <h4>分析维度</h4>
                <ul>
                  <li>
                    <strong>Answer Block 潜力</strong>：内容是否容易被选为 AI
                    回答片段
                  </li>
                  <li>
                    <strong>自包含性</strong
                    >：内容是否完整，无需外部链接即可理解
                  </li>
                  <li>
                    <strong>结构化程度</strong>：标题、列表、表格等结构元素
                  </li>
                  <li><strong>数据统计</strong>：是否包含具体数据和统计信息</li>
                  <li><strong>权威性</strong>：作者、内容来源的权威性信号</li>
                </ul>
              </div>
            </template>
          </el-result>
        </div>
      </div>
    </div>

    <!-- Schema 生成器抽屉 -->
    <SchemaGeneratorDrawer
      ref="schemaDrawerRef"
      v-model="showSchemaDrawer"
      :prefill="schemaPrefill"
      title="从可引用性评分生成 Schema"
      size="650px"
      @generate="handleSchemaGenerate"
    />

    <!-- F5: 历史记录抽屉 -->
    <el-drawer v-model="showHistory" title="评分历史" size="600px">
      <div v-if="historyLoading" class="history-loading">
        <el-icon class="loading-spinner"><Loading /></el-icon>
        <span>加载中...</span>
      </div>
      <div v-else-if="historyList.length === 0" class="history-empty">
        <el-empty description="暂无历史记录" />
        <p class="first-test-hint">这是该 URL 的第一次评分，修改后可复测对比</p>
      </div>
      <div v-else class="history-list">
        <el-table
          :data="historyList"
          style="width: 100%"
          @selection-change="
            (val: any[]) => (selectedRuns = val.map((v: any) => v.id))
          "
        >
          <el-table-column type="selection" width="55" />
          <el-table-column prop="analyzed_at" label="时间" width="160">
            <template #default="{ row }">
              {{ new Date(row.analyzed_at).toLocaleString() }}
            </template>
          </el-table-column>
          <el-table-column prop="score" label="总分" width="80">
            <template #default="{ row }">
              <span :class="getScoreClass(row.score)">{{ row.score }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="grade" label="等级" width="60">
            <template #default="{ row }">
              {{ citabilityGradeLabel(row.grade) }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="80">
            <template #default="{ row }">
              <el-button
                type="danger"
                size="small"
                link
                @click="deleteHistoryRun(row.id)"
              >
                删除
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        <div class="history-actions">
          <el-button
            type="primary"
            :disabled="selectedRuns.length !== 2"
            @click="compareSelectedRuns"
          >
            对比选中记录
          </el-button>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from "vue";
import { useRouter, useRoute } from "vue-router";
import { ElMessage } from "element-plus";
import {
  Aim,
  Link,
  Search,
  Document,
  Loading,
  DataAnalysis,
  List,
  DocumentCopy,
  CopyDocument,
  RefreshLeft,
  Clock, // F5: 历史
  Refresh, // F5: 复测
} from "@element-plus/icons-vue";
import {
  geoScore,
  type GEOScoreResult,
  type GEOBreakdown,
} from "@/api/modules/seoGrowth";
import { geoSchema, type GenerateSchemaRequest } from "@/api/modules/geoSchema";
import { tryTakeHandoff } from "@/utils/handoff";
import SchemaGeneratorDrawer from "@/components/SchemaGeneratorDrawer.vue";
import {
  formatImpactByUnit,
  citabilitySuggestionCategoryLabel,
  sumContributions,
  hasExplicitDateSignal,
} from "./citabilityDisplay";
import {
  citabilityGradeLabel,
  CITABILITY_AUTHORITY_NAME,
} from "./geoCopyLabels";

const router = useRouter();

// Schema 抽屉状态
const showSchemaDrawer = ref(false);
const schemaPrefill = ref({});
const schemaDrawerRef = ref<InstanceType<typeof SchemaGeneratorDrawer> | null>(
  null,
);

// Schema 生成：抽屉内表单 emit generate 后由父组件调用 API 并把结果回填
async function handleSchemaGenerate(payload: GenerateSchemaRequest) {
  try {
    const res = await geoSchema.generate(payload);
    if (res.success && res.data) {
      schemaDrawerRef.value?.setResult(res.data);
    } else {
      schemaDrawerRef.value?.setError(res.message || "生成失败");
    }
  } catch (error: any) {
    const message =
      error.response?.data?.detail || error.message || "生成失败，请稍后重试";
    schemaDrawerRef.value?.setError(message);
  }
}

// 输入状态
const inputType = ref<"url" | "text">("url");
const inputUrl = ref("");
const inputText = ref("");

// 结果状态
const loading = ref(false);
const error = ref(false);
const errorTitle = ref("");
const errorMessage = ref("");
// 前端运行时形态：suggestions 增加前端本地 checked 状态（API 本身不含）
type UiSuggestion = GEOScoreResult["suggestions"][number] & {
  checked?: boolean;
};
type UiScoreResult = Omit<GEOScoreResult, "suggestions"> & {
  suggestions: UiSuggestion[];
};
const result = ref<UiScoreResult | null>(null);

/**
 * N-A：建议影响度展示 —— 按后端 impact_unit 选单位。
 *
 * 根因：页面此前无条件用 formatImpactPercent 把 impact 渲染成「5%」，而后端
 * geo_score.py 明确 impact_unit="score_points"、impact_note 要求「+{impact} 分」
 * ⇒ 前端必须按 impact_unit 选单位，⛔ 不得把分数渲染成百分比。
 *
 * 单位来源优先级：单条建议的 impact_unit → 响应级 impact_unit → 未知。
 */
function formatImpact(suggestion: {
  impact?: number;
  impact_unit?: string;
}): string | null {
  const unit = suggestion?.impact_unit ?? result.value?.impact_unit ?? null;
  return formatImpactByUnit(suggestion?.impact, unit);
}

/**
 * N-B：建议分类码 → 中文文案。
 * ⛔ 不得把未映射的机器码（structure / statistics / answer_block）直接丢给用户看。
 */
function suggestionCategoryLabel(category: string | undefined | null): string {
  return citabilitySuggestionCategoryLabel(category);
}

// F5: 缓存状态
const isCached = ref(false);
const cachedMinutes = ref(0);

// F5: 对比结果
const compareResult = ref<any>(null);

// F5: 对比维度配置
const compareDimensions = [
  { key: "answerBlock", name: "答案块" },
  { key: "selfContainment", name: "自包含" },
  { key: "structure", name: "结构" },
  { key: "statistics", name: "数据" },
  { key: "authority", name: CITABILITY_AUTHORITY_NAME },
];

// F5: 历史抽屉
const showHistory = ref(false);
const historyList = ref<any[]>([]);
const historyLoading = ref(false);
const selectedRuns = ref<number[]>([]);

// F5: 对比卡片 Delta 格式化
function getDeltaClass(delta: number): string {
  if (delta > 0) return "delta-positive";
  if (delta < 0) return "delta-negative";
  return "delta-zero";
}

function formatDelta(delta: number | undefined): string {
  if (delta === undefined || delta === null) return "—";
  if (delta === 0) return "—";
  return delta > 0 ? `+${delta.toFixed(1)}` : delta.toFixed(1);
}

// F5: 加载对比结果
async function loadCompareResult(targetRunId: number) {
  const baseRunId = result.value?.previous_run_id;
  if (baseRunId == null) return;
  try {
    const response = await geoScore.compare({
      base_run_id: baseRunId,
      target_run_id: targetRunId,
    });
    if (response.success) {
      compareResult.value = response.data;
    }
  } catch (err) {
    console.warn("历史加载失败（不影响本次结果）", err);
  }
}

// F5: 强制复测
async function forceReanalyze() {
  if (inputType.value === "url" && inputUrl.value) {
    try {
      const response = await geoScore.analyze({
        url: inputUrl.value,
        force_refresh: true,
      });
      if (response.success) {
        result.value = response.data;
        isCached.value = false;
        compareResult.value = null;
        if (response.data.previous_run_id) {
          await loadCompareResult(response.data.run_id || 0);
        }
      }
    } catch (err: any) {
      error.value = true;
      errorTitle.value = "复测失败";
      errorMessage.value = err.message || "无法完成复测";
    }
  }
}

// F5: 复测（不清除结果，直接用当前输入重新分析）
async function retestAnalyze() {
  if (inputType.value === "url" && inputUrl.value) {
    await analyzeUrl(true);
  } else if (inputType.value === "text" && inputText.value) {
    await analyzeText(true);
  }
}

// F5: 加载历史记录
async function loadHistory() {
  historyLoading.value = true;
  try {
    const params: any = {};
    if (inputType.value === "url" && inputUrl.value) {
      params.url = inputUrl.value;
    }
    if (params.url) {
      const response = await geoScore.history(params);
      if (response.success) {
        historyList.value = response.data.items;
      }
    }
  } catch (err) {
    console.warn("历史加载失败", err);
  } finally {
    historyLoading.value = false;
  }
}

// F5: 对比选中的记录
async function compareSelectedRuns() {
  if (selectedRuns.value.length !== 2) {
    ElMessage.warning("请选择两条记录进行对比");
    return;
  }
  try {
    const [base_id, target_id] = selectedRuns.value;
    const response = await geoScore.compare({
      base_run_id: base_id,
      target_run_id: target_id,
    });
    if (response.success) {
      compareResult.value = response.data;
      showHistory.value = false;
      ElMessage.success("对比完成");
    }
  } catch (err: any) {
    ElMessage.error(err.message || "对比失败");
  }
}

// F5: 删除历史记录
async function deleteHistoryRun(runId: number) {
  try {
    await geoScore.deleteRun(runId);
    historyList.value = historyList.value.filter((r) => r.id !== runId);
    ElMessage.success("已删除");
  } catch (err: any) {
    ElMessage.error(err.message || "删除失败");
  }
}

// 五维配置（键限定为 GEOBreakdown 的维度键，保证 breakdown[key] 索引类型安全）
const dimensionConfig: Record<
  keyof GEOBreakdown,
  { name: string; weight: number; key: string; explanation: string }
> = {
  answerBlock: {
    name: "答案块潜力",
    weight: 30,
    key: "answer_block",
    explanation: "内容是否容易被 AI 选为直接引用片段",
  },
  selfContainment: {
    name: "自包含性",
    weight: 25,
    key: "self_containment",
    explanation: "内容是否完整，无需外部链接即可理解",
  },
  structure: {
    name: "结构化程度",
    weight: 20,
    key: "structure",
    explanation: "标题、列表、表格等结构元素的完整性",
  },
  statistics: {
    name: "数据统计",
    weight: 15,
    key: "statistics",
    explanation: "是否包含具体数据和统计信息",
  },
  authority: {
    name: CITABILITY_AUTHORITY_NAME,
    weight: 10,
    key: "authority",
    explanation:
      "作者资质、内容来源的权威性信号（与内容质量四维中的「权威」不同维度）",
  },
};

// 五维数据
const breakdownItems = computed(() => {
  if (!result.value?.breakdown) return [];

  const items = [];
  const breakdown = result.value.breakdown;
  const typedKeys = Object.keys(dimensionConfig) as (keyof GEOBreakdown)[];
  for (const key of typedKeys) {
    const config = dimensionConfig[key];
    const dimData = breakdown[key] || {};
    items.push({
      key,
      name: config.name,
      weight: config.weight,
      score: dimData.score || 0,
      facts: extractFacts(dimData),
      explanation: config.explanation,
    });
  }

  return items;
});

// C-S7：总分算式（可直接在页面验证）= 各维【原始贡献分】之和（后端口径）
// 注意：后端 total 不是「权重% × 维度百分比」，各维 score 已是贡献分（满分 30/25/20/15/10）
const contributionFormula = computed(() => {
  if (!breakdownItems.value.length) return "—";
  const parts = breakdownItems.value.map((it) => `${it.name} ${it.score}`);
  return `${parts.join(" + ")} = ${sumContributions(breakdownItems.value)}`;
});

// 提取事实字段
function extractFacts(dimData: any): string[] {
  if (!dimData) return [];
  const facts: string[] = [];

  // 根据维度提取相关事实
  if (dimData.definitions_found)
    facts.push(`定义: ${dimData.definitions_found} 个`);
  if (dimData.statistics_count)
    facts.push(`统计: ${dimData.statistics_count} 处`);
  if (dimData.structure_score) facts.push(`结构分: ${dimData.structure_score}`);
  if (dimData.has_lists) facts.push("有列表结构");
  if (dimData.has_tables) facts.push("有表格");
  if (dimData.has_headings) facts.push(`${dimData.has_headings} 个标题`);
  if (dimData.pronoun_ratio !== undefined)
    facts.push(`代词比例: ${(dimData.pronoun_ratio * 100).toFixed(1)}%`);
  if (dimData.external_links) facts.push(`外链: ${dimData.external_links} 个`);
  if (dimData.word_count) facts.push(`字数: ${dimData.word_count}`);

  return facts;
}

// 排序后的建议
const sortedSuggestions = computed(() => {
  if (!result.value?.suggestions) return [];

  const priorityOrder: Record<string, number> = { high: 0, medium: 1, low: 2 };

  return [...result.value.suggestions]
    .filter((s: any) => {
      // C-S7：无日期的粘贴文本不得判「已 365 天未更新」。
      // 后端在缺 date_modified 时把 days_since 默认为 365 并据此生成新鲜度建议；
      // 前端在确认本次输入不含任何日期信号时屏蔽该建议（后端口径修复归 BE-4）。
      if (
        s.category === "freshness" &&
        !hasExplicitDateSignal(inputText.value)
      ) {
        return false;
      }
      return true;
    })
    .sort((a, b) => {
      // 先按优先级排序
      const priorityDiff =
        (priorityOrder[a.priority] || 2) - (priorityOrder[b.priority] || 2);
      if (priorityDiff !== 0) return priorityDiff;
      // 再按影响度排序
      return (b.impact || 0) - (a.impact || 0);
    });
});

// 进度计算
const totalCount = computed(() => result.value?.suggestions?.length || 0);
const completedCount = computed(() => {
  if (!result.value?.suggestions) return 0;
  return result.value.suggestions.filter((s: any) => s.checked).length;
});
const progressPercentage = computed(() => {
  if (totalCount.value === 0) return 0;
  return Math.round((completedCount.value / totalCount.value) * 100);
});
const progressColor = computed(() => {
  if (progressPercentage.value >= 80) return "var(--color-success)";
  if (progressPercentage.value >= 50) return "var(--color-warning)";
  return "var(--el-color-primary, #409eff)";
});

// 分数等级样式
const scoreGradeClass = computed(() => {
  const score = result.value?.score || 0;
  if (score >= 80) return "grade-excellent";
  if (score >= 60) return "grade-good";
  if (score >= 40) return "grade-average";
  return "grade-poor";
});

function getScoreClass(score: number): string {
  if (score >= 70) return "score-high";
  if (score >= 50) return "score-medium";
  return "score-low";
}

function getPriorityType(priority: string): string {
  switch (priority) {
    case "high":
      return "danger";
    case "medium":
      return "warning";
    default:
      return "info";
  }
}

function getPriorityLabel(priority: string): string {
  switch (priority) {
    case "high":
      return "高优先级";
    case "medium":
      return "中优先级";
    default:
      return "低优先级";
  }
}

// 获取行动链接
function getActionLinks(suggestion: any): any[] {
  const links: any[] = [];

  // B5 修复：schema 建议改为打开抽屉而非跳页
  if (
    suggestion.category?.includes("schema") ||
    suggestion.title?.toLowerCase().includes("schema")
  ) {
    // 判断建议类型，预填合适的 Schema 类型
    const suggestedType = suggestion.title?.toLowerCase().includes("faq")
      ? "FAQPage"
      : suggestion.title?.toLowerCase().includes("article")
        ? "Article"
        : "FAQPage";

    links.push({
      key: "schema",
      label: "生成 Schema",
      icon: "DocumentChecked",
      type: "primary",
      // action 字段标识用抽屉打开
      action: "openSchemaDrawer",
      prefill: {
        type: suggestedType,
        url: inputUrl.value || undefined,
        source: "citability",
      },
    });
  }

  if (
    suggestion.category?.includes("answer") ||
    suggestion.title?.toLowerCase().includes("answer")
  ) {
    links.push({
      key: "answer",
      label: "优化 Answer Block",
      icon: "EditPen",
      type: "success",
      path: "/geo/optimize",
      query: { tab: "answer" },
    });
  }

  if (
    suggestion.category?.includes("structure") ||
    suggestion.title?.toLowerCase().includes("structure")
  ) {
    links.push({
      key: "structure",
      label: "优化内容结构",
      icon: "List",
      type: "warning",
      path: "/geo/optimize",
      query: {},
    });
  }

  if (suggestion.category?.includes("content")) {
    links.push({
      key: "content",
      label: "AI 内容创作",
      icon: "EditPen",
      type: "primary",
      path: "/workspace",
      query: {},
    });
  }

  // 默认链接到优化页
  if (links.length === 0) {
    links.push({
      key: "optimize",
      label: "去优化",
      icon: "Promotion",
      type: "default",
      path: "/geo/optimize",
      query: { url: inputUrl.value },
    });
  }

  return links;
}

function navigateToAction(action: any) {
  // B5 修复：识别 openSchemaDrawer 动作，打开抽屉
  if (action.action === "openSchemaDrawer") {
    schemaPrefill.value = action.prefill || {};
    showSchemaDrawer.value = true;
    return;
  }

  router.push({
    path: action.path,
    query: action.query,
  });
}

function updateProgress() {
  // 进度更新逻辑
}

// 分析 URL
// FIX-R3：入参类型防御 —— 模板必须写 `analyzeUrl()`（带括号）。
// 若写成 `@click="analyzeUrl"`（无括号），Vue 会把 MouseEvent 当作第一个实参传入，
// ⇒ force_refresh 收到 MouseEvent ⇒ 后端 422（QA-R2 N-新3 P0）。
// 这里的 `typeof` 防御保证即便将来又漏了括号，也不会把事件对象发给后端。
async function analyzeUrl(forceRefresh: unknown = false) {
  if (!inputUrl.value.trim()) return;

  const forceRefreshFlag =
    typeof forceRefresh === "boolean" ? forceRefresh : false;

  loading.value = true;
  error.value = false;
  result.value = null;
  compareResult.value = null;

  try {
    // F5: 改为 JSON body 格式
    const response = await geoScore.analyze({
      url: inputUrl.value,
      force_refresh: forceRefreshFlag,
    });
    if (response.success) {
      const data = response.data;
      result.value = data;
      // F5: 处理缓存标签
      isCached.value = response.cached === true;
      if (response.cached && data.analyzed_at) {
        const cachedTime = new Date(data.analyzed_at).getTime();
        const now = Date.now();
        cachedMinutes.value = Math.floor((now - cachedTime) / 60000);
      }
      // F5: 初始化 checked 状态（本地状态，不进入 API 类型）
      if (data.suggestions) {
        result.value = {
          ...data,
          suggestions: data.suggestions.map((s: UiSuggestion) => ({
            ...s,
            checked: false,
          })),
        };
      }
      // F5: 加载对比结果
      if (data.previous_run_id) {
        await loadCompareResult(data.run_id || 0);
      }
    }
  } catch (err: any) {
    error.value = true;
    errorTitle.value = "分析失败";
    errorMessage.value =
      err.message || "无法获取分析结果，请检查 URL 是否可访问";
  } finally {
    loading.value = false;
  }
}

// 分析文本
// FIX-R3：入参类型防御 —— 同 analyzeUrl，模板必须写 `analyzeText()`（带括号）。
async function analyzeText(forceRefresh: unknown = false) {
  if (!inputText.value.trim()) return;

  // FIX-R3：forceRefresh 目前未被正文接口消费，但保留类型防御，
  // 防止将来模板再写成无括号绑定时把 MouseEvent 混进请求参数。
  const forceRefreshFlag =
    typeof forceRefresh === "boolean" ? forceRefresh : false;
  void forceRefreshFlag;

  loading.value = true;
  error.value = false;
  result.value = null;
  compareResult.value = null;

  try {
    // F5: 添加 label 用于复测对比（默认取标题或前20字）
    const label =
      inputText.value.substring(0, 20) +
      (inputText.value.length > 20 ? "..." : "");
    const response = await geoScore.analyzeText({
      content: inputText.value,
      label,
    });
    if (response.success) {
      const data = response.data;
      result.value = data;
      // F5: 初始化 checked 状态（本地状态，不进入 API 类型）
      if (data.suggestions) {
        result.value = {
          ...data,
          suggestions: data.suggestions.map((s: UiSuggestion) => ({
            ...s,
            checked: false,
          })),
        };
      }
      // F5: 正文模式暂不支持缓存标签
      isCached.value = false;
    }
  } catch (err: any) {
    error.value = true;
    errorTitle.value = "分析失败";
    errorMessage.value = err.message || "无法分析文本内容";
  } finally {
    loading.value = false;
  }
}

function retry() {
  error.value = false;
  if (inputType.value === "url") {
    analyzeUrl();
  } else {
    analyzeText();
  }
}

function resetResult() {
  result.value = null;
  inputUrl.value = "";
  inputText.value = "";
}

function copyToClipboard(text: string) {
  navigator.clipboard.writeText(text).then(() => {
    ElMessage.success("已复制到剪贴板");
  });
}

onMounted(() => {
  // F3: 消费 URL 参数预填充
  // 优先级：handoff > url query
  const route = useRoute();

  // 优先处理 handoff（正文模式）
  const handoffKey = route.query.handoff as string | undefined;
  if (handoffKey) {
    const payload = tryTakeHandoff(handoffKey);
    if (payload) {
      // 切换到正文模式并填入正文
      inputType.value = "text";
      inputText.value = payload.content || "";
      // 不自动触发分析（用户点分析才消耗配额）
      return;
    }
  }

  // 其次处理 url query（URL 模式）
  const urlParam = route.query.url as string | undefined;
  if (urlParam) {
    inputType.value = "url";
    inputUrl.value = urlParam;
  }
});

// F5: 监听历史抽屉打开
watch(showHistory, (val) => {
  if (val) {
    selectedRuns.value = [];
    loadHistory();
  }
});
</script>

<style scoped lang="scss">
.geo-citability {
  min-height: 100vh;
  background: var(--surface-sunken, var(--el-fill-color-light));
}

.geo-citability-container {
  /* width/padding owned by .page-track */
  width: 100%;
  max-width: none;
  margin: 0;
}

.page-title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0 0 8px 0;
  font-size: 24px;
  font-weight: 600;
  color: var(--text-primary, var(--el-text-color-primary));
}

.title-icon {
  font-size: 24px;
  color: var(--action-primary, var(--el-color-primary));
}

.page-subtitle {
  margin: 0;
  font-size: 14px;
  color: var(--text-secondary, #6b7280);
}

/* 输入区 */
.input-section {
  margin-bottom: 24px;
}

.input-card {
  border-radius: 12px;
}

.card-header {
  font-weight: 600;
}

.input-tabs {
  margin-top: 16px;
}

.input-form {
  display: flex;
  gap: 12px;
  align-items: flex-start;

  &.vertical {
    flex-direction: column;
    gap: 16px;
  }
}

/* 加载状态 */
.loading-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  gap: 16px;
  color: var(--text-secondary, #6b7280);

  .loading-spinner {
    font-size: 32px;
    animation: rotate 1s linear infinite;
  }
}

@keyframes rotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

/* 结果区域 */
.result-section {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

/* 总分卡片 */
.score-overview {
  margin-bottom: 8px;
}

.total-score-card {
  border-radius: 12px;
}

.score-display {
  display: flex;
  align-items: center;
  gap: 32px;
  padding: 16px;
}

.score-circle {
  width: 120px;
  height: 120px;
  border-radius: 50%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  font-weight: 700;

  &.grade-excellent {
    background: linear-gradient(
      135deg,
      var(--color-success) 0%,
      var(--color-success-light, #85ce61) 100%
    );
    color: white;
  }

  &.grade-good {
    background: linear-gradient(
      135deg,
      var(--el-color-primary, #409eff) 0%,
      var(--color-primary-light, #66b1ff) 100%
    );
    color: white;
  }

  &.grade-average {
    background: linear-gradient(135deg, var(--color-warning) 0%, #ebb563 100%);
    color: white;
  }

  &.grade-poor {
    background: linear-gradient(135deg, var(--color-danger) 0%, #f78989 100%);
    color: white;
  }
}

.score-value {
  font-size: 36px;
  line-height: 1;
}

.score-max {
  font-size: 14px;
  opacity: 0.8;
}

.score-info {
  flex: 1;
}

.score-grade {
  font-size: 28px;
  font-weight: 700;
  margin-bottom: 8px;

  &.grade-excellent {
    color: var(--color-success);
  }
  &.grade-good {
    color: var(--el-color-primary, #409eff);
  }
  &.grade-average {
    color: var(--color-warning);
  }
  &.grade-poor {
    color: var(--color-danger);
  }
}

.score-label {
  font-size: 14px;
  color: var(--text-secondary, #6b7280);
  margin-bottom: 4px;
}

.score-meta {
  font-size: 12px;
  color: var(--text-muted, #9ca3af);
}

/* 五维分析 */
.breakdown-section {
  margin-bottom: 8px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 18px;
  font-weight: 600;
  margin: 0 0 16px 0;
  color: var(--text-primary, var(--el-text-color-primary));

  .suggestion-count {
    font-size: 14px;
    font-weight: 400;
    color: var(--text-secondary, #6b7280);
    margin-left: auto;
  }
}

.breakdown-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 16px;
}

.breakdown-card {
  border-radius: 10px;
  transition:
    transform 0.2s,
    box-shadow 0.2s;

  &:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  }

  &.high-score {
    border-left: 3px solid var(--color-success);
  }

  &.low-score {
    border-left: 3px solid var(--color-danger);
  }
}

.breakdown-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.dimension-name {
  font-weight: 600;
  font-size: 14px;
  color: var(--text-primary, var(--el-text-color-primary));
}

.dimension-score {
  font-weight: 700;
  font-size: 16px;

  &.score-high {
    color: var(--color-success);
  }
  &.score-medium {
    color: var(--color-warning);
  }
  &.score-low {
    color: var(--color-danger);
  }
}

.breakdown-bar {
  height: 8px;
  background: var(--el-border-color-light);
  border-radius: 4px;
  overflow: hidden;
  margin-bottom: 8px;

  .bar-fill {
    height: 100%;
    border-radius: 4px;
    transition: width 0.3s ease;

    &.score-high {
      background: linear-gradient(
        90deg,
        var(--color-success),
        var(--color-success-light, #85ce61)
      );
    }
    &.score-medium {
      background: linear-gradient(90deg, var(--color-warning), #ebb563);
    }
    &.score-low {
      background: linear-gradient(90deg, var(--color-danger), #f78989);
    }
  }
}

.breakdown-weight {
  font-size: 12px;
  color: var(--text-muted, #9ca3af);
  margin-bottom: 8px;
}

.breakdown-facts {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-bottom: 8px;
}

.fact-tag {
  font-size: 11px;
  padding: 2px 6px;
  background: var(--surface-card, #fff);
  border: 1px solid var(--border-subtle, var(--el-border-color-light));
  border-radius: 4px;
  color: var(--text-secondary, #6b7280);
}

.breakdown-explain {
  font-size: 12px;
  color: var(--text-muted, #9ca3af);
  line-height: 1.4;
}

/* 建议清单 */
.suggestions-section {
  margin-bottom: 8px;
}

.suggestions-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.suggestion-card {
  border-radius: 10px;

  &.priority-high {
    border-left: 4px solid var(--color-danger);
  }

  &.priority-medium {
    border-left: 4px solid var(--color-warning);
  }
}

.suggestion-header {
  display: flex;
  align-items: center;
  gap: 12px;
}

.suggestion-title {
  flex: 1;
  font-weight: 600;
}

.suggestion-body {
  padding: 0 16px 16px;
}

.suggestion-desc {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: var(--text-secondary, #6b7280);
  line-height: 1.5;
}

.suggestion-category {
  margin-bottom: 12px;
}

.suggestion-actions {
  margin-top: 12px;
}

.action-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.suggestion-example {
  margin-top: 16px;
}

/* F5: 缓存标签 */
.cached-badge {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  margin-bottom: 16px;
  background: var(--surface-sunken, var(--el-fill-color-light));
  border-radius: 8px;
  border: 1px solid var(--border-subtle, var(--el-border-color-light));
}

/* F5: 对比卡片 */
.compare-section {
  margin-bottom: 24px;
}

.compare-card {
  background: linear-gradient(
    135deg,
    var(--surface-card, #fff) 0%,
    var(--surface-raised, #f9fafb) 100%
  );
}

.compare-card .card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.compare-time {
  font-size: 12px;
  color: var(--text-muted, #9ca3af);
}

.compare-grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 16px;
  margin-bottom: 16px;
}

.compare-item {
  text-align: center;
}

.compare-label {
  font-size: 12px;
  color: var(--text-secondary, #6b7280);
  margin-bottom: 8px;
}

.compare-values {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 8px;
}

.base-value,
.target-value {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary, var(--el-text-color-primary));
}

.delta {
  font-size: 16px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 4px;

  &.delta-positive {
    color: var(--color-success, #67c23a);
    background: rgba(103, 194, 58, 0.1);
  }

  &.delta-negative {
    color: var(--color-danger, #f56c6c);
    background: rgba(245, 108, 108, 0.1);
  }

  &.delta-zero {
    color: var(--text-muted, #9ca3af);
    background: var(--surface-sunken, var(--el-fill-color-light));
  }
}

.compare-suggestions {
  margin-top: 12px;
}

.compare-warning {
  margin-top: 12px;
}

/* F5: 复测按钮组 */
.analyze-actions {
  display: flex;
  gap: 12px;
  margin: 24px 0;
  padding: 16px;
  background: var(--surface-sunken, var(--el-fill-color-light));
  border-radius: 8px;
}

/* F5: 历史抽屉 */
.history-loading,
.history-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px 0;
  gap: 16px;
}

.first-test-hint {
  color: var(--text-muted, #9ca3af);
  font-size: 14px;
  text-align: center;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.history-actions {
  display: flex;
  justify-content: flex-end;
  padding-top: 16px;
  border-top: 1px solid var(--border-subtle, var(--el-border-color-light));
}

.example-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.example-item {
  padding: 12px;
  border-radius: 8px;
  background: var(--surface-sunken, var(--el-fill-color-light));
}

.example-label {
  font-size: 12px;
  font-weight: 600;
  margin-bottom: 4px;

  &.example-bad {
    color: var(--color-danger);
  }
  &.example-good {
    color: var(--color-success);
  }
}

.example-text {
  font-size: 13px;
  color: var(--text-primary, var(--el-text-color-primary));
  line-height: 1.5;
}

/* 进度 */
.progress-summary {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px;
  background: var(--surface-card, #fff);
  border-radius: 10px;
  margin-top: 16px;

  .el-progress {
    flex: 1;
  }
}

.progress-text {
  font-size: 14px;
  color: var(--text-secondary, #6b7280);
  white-space: nowrap;
}

/* 可引用句子 */
.quotable-section {
  margin-bottom: 8px;
}

.quotable-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.quotable-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px;
  background: var(--surface-sunken, var(--el-fill-color-light));
  border-radius: 8px;
}

.quotable-index {
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--action-primary, var(--el-color-primary));
  color: white;
  border-radius: 50%;
  font-size: 12px;
  font-weight: 600;
  flex-shrink: 0;
}

.quotable-text {
  flex: 1;
  font-size: 14px;
  color: var(--text-primary, var(--el-text-color-primary));
  line-height: 1.5;
}

/* 重新分析 */
.re-analyze {
  display: flex;
  justify-content: center;
  padding: 24px;
}

/* 空状态 */
.empty-state {
  padding: 40px 20px;
}

.empty-tips {
  text-align: left;
  max-width: 500px;

  h4 {
    margin: 0 0 12px 0;
    font-size: 16px;
    color: var(--text-primary, var(--el-text-color-primary));
  }

  ul {
    margin: 0;
    padding-left: 20px;
    color: var(--text-secondary, #6b7280);

    li {
      margin-bottom: 8px;
      line-height: 1.5;
    }
  }
}

/* 响应式 */
@media (max-width: 768px) {
  .score-display {
    flex-direction: column;
    text-align: center;
  }

  .breakdown-grid {
    grid-template-columns: 1fr;
  }

  .suggestion-header {
    flex-wrap: wrap;
  }

  .action-buttons {
    flex-direction: column;
  }
}
</style>
