<template>
  <div class="keywords-page page-background">
    <div class="page-track page-track--wide">
      <div class="page-container">
        <div class="main-content-area">
          <PageHeader
            title="关键词研究"
            subtitle="发现、追踪和优化关键词策略"
            :icon="Key"
            :stats="headerStats"
            :compact="true"
          />

          <!-- 关键词 + 问题地图 Tab -->
          <el-tabs v-model="activeView" class="keyword-tabs">
            <el-tab-pane label="关键词发现" name="keywords">
              <!-- 搜索区域 + 任务引导 -->
              <el-card class="search-card" shadow="never">
                <!-- P1: 空态三步引导 -->
                <div
                  v-if="!discoveredKeywords.length && !discovering"
                  class="search-guide"
                >
                  <div class="guide-step">
                    <span class="guide-num">1</span>
                    <span>输入种子关键词</span>
                  </div>
                  <span class="guide-arrow">→</span>
                  <div class="guide-step">
                    <span class="guide-num">2</span>
                    <span>发现候选关键词</span>
                  </div>
                  <span class="guide-arrow">→</span>
                  <div class="guide-step">
                    <span class="guide-num">3</span>
                    <span>加入追踪列表</span>
                  </div>
                </div>

                <el-form inline @submit.prevent="discoverKeywords">
                  <el-form-item label="种子关键词">
                    <el-input
                      v-model="seedKeyword"
                      placeholder="输入核心关键词开始发现"
                      style="width: 300px"
                      clearable
                      @keyup.enter="discoverKeywords"
                    />
                  </el-form-item>
                  <el-form-item>
                    <el-button
                      type="primary"
                      :loading="discovering"
                      :disabled="!seedKeyword.trim()"
                      @click="discoverKeywords"
                    >
                      <el-icon v-if="!discovering"><Search /></el-icon>
                      {{ discovering ? "正在发现..." : "发现关键词" }}
                    </el-button>
                  </el-form-item>
                </el-form>

                <!-- P2: 请求失败 Alert -->
                <el-alert
                  v-if="discoverError"
                  :title="discoverError"
                  type="error"
                  show-icon
                  :closable="true"
                  class="mt-2"
                  @close="discoverError = ''"
                >
                  <template #action>
                    <el-button size="small" @click="discoverKeywords"
                      >重试</el-button
                    >
                  </template>
                </el-alert>
              </el-card>

              <!-- B-S2 / N7 兜底：字段不全的行不渲染，这里如实说明隐藏了多少行 -->
              <el-alert
                v-if="droppedRows"
                data-testid="keyword-dropped-notice"
                class="dropped-notice"
                type="warning"
                show-icon
                :closable="false"
                :title="`本次返回的 ${droppedRows} 条结果缺少完整指标（关键词 / 搜索量 / 竞争度 / 意图 / CPC），已隐藏不展示`"
              >
                <div class="dropped-notice-hint">
                  不会展示只有「/月」或「¥」的半空行。若整批结果都被隐藏，通常是关键词数据源未配置或指标不全，可到「设置
                  → API 服务」检查后重试。
                </div>
              </el-alert>

              <!-- P1: 追踪中的关键词（表格） -->
              <el-card class="tracked-card" shadow="never">
                <template #header>
                  <div class="card-header">
                    <span>追踪中的关键词</span>
                    <div class="header-actions">
                      <el-button
                        size="small"
                        :loading="refreshingTracked"
                        @click="refreshTracked"
                      >
                        <el-icon><Refresh /></el-icon>
                        刷新
                      </el-button>
                      <el-tag type="info"
                        >{{ trackedKeywords.length }} 个</el-tag
                      >
                    </div>
                  </div>
                </template>

                <!-- P1: 追踪列表含更新时间，支持刷新和撤销 -->
                <el-table
                  v-if="trackedKeywords.length"
                  :data="trackedKeywords"
                  stripe
                  class="tracked-table"
                >
                  <el-table-column
                    label="关键词"
                    prop="keyword"
                    min-width="150"
                  />
                  <el-table-column
                    label="搜索量"
                    prop="search_volume"
                    width="120"
                    sortable
                  >
                    <template #default="{ row }">
                      <span class="kw-metric">{{
                        formatSearchVolume(row)
                      }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column label="趋势" prop="trend" width="100">
                    <template #default="{ row }">
                      <el-tag size="small" :type="getTrendType(row.trend)">
                        {{
                          row.trend === "rising"
                            ? "↑上升"
                            : row.trend === "declining"
                              ? "↓下降"
                              : "→稳定"
                        }}
                      </el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column
                    label="竞争度"
                    prop="competition"
                    width="100"
                  >
                    <template #default="{ row }">
                      <el-tag
                        size="small"
                        :type="getCompetitionType(row.competition)"
                        >{{ row.competition }}</el-tag
                      >
                    </template>
                  </el-table-column>
                  <el-table-column
                    label="最近更新"
                    prop="updated_at"
                    width="150"
                  >
                    <template #default="{ row }">{{
                      formatDate(row.updated_at)
                    }}</template>
                  </el-table-column>
                  <el-table-column label="操作" width="120" fixed="right">
                    <template #default="{ row }">
                      <el-button
                        size="small"
                        text
                        type="danger"
                        @click="removeTracked(row.id)"
                      >
                        移除
                      </el-button>
                    </template>
                  </el-table-column>
                </el-table>

                <el-empty
                  v-else
                  description="暂无追踪关键词"
                  :image-size="60"
                />
              </el-card>

              <!-- P1: 发现的关键词（可排序表格 + 批量选择） -->
              <el-card
                v-if="discoveredKeywords.length"
                class="discovered-card"
                shadow="never"
              >
                <template #header>
                  <div class="card-header">
                    <div class="header-left">
                      <span>相关关键词</span>
                      <span class="meta-count"
                        >{{ discoveredKeywords.length }} 个结果</span
                      >
                    </div>
                    <div class="header-actions">
                      <!-- P1: 批量加入追踪 -->
                      <el-button
                        v-if="selectedKeywords.length"
                        type="primary"
                        size="small"
                        @click="batchTrack"
                      >
                        批量追踪 ({{ selectedKeywords.length }})
                      </el-button>
                      <el-button size="small" text @click="clearDiscovered">
                        清除
                      </el-button>
                    </div>
                  </div>
                </template>

                <!-- P1: 排序说明 -->
                <div class="sort-hint">
                  <el-icon><InfoFilled /></el-icon>
                  默认按「机会」排序（高搜索量 + 低竞争度），点击列头可切换排序
                </div>

                <!-- P1: 移动端表格转卡片 -->
                <div class="discovered-view">
                  <!-- 桌面端表格 -->
                  <el-table
                    :data="sortedKeywords"
                    class="discovered-table desktop-only"
                    :row-key="(row: any) => row.keyword"
                    @selection-change="handleSelectionChange"
                  >
                    <el-table-column type="selection" width="40" />
                    <el-table-column
                      label="关键词"
                      prop="keyword"
                      min-width="150"
                      sortable
                    >
                      <template #default="{ row }">
                        <span class="kw-text">{{ row.keyword }}</span>
                      </template>
                    </el-table-column>
                    <el-table-column
                      label="搜索量"
                      prop="search_volume"
                      width="120"
                      sortable
                    >
                      <template #default="{ row }">
                        <span class="kw-metric">{{
                          formatSearchVolume(row)
                        }}</span>
                      </template>
                    </el-table-column>
                    <el-table-column
                      label="趋势"
                      prop="trend"
                      width="90"
                      sortable
                    >
                      <template #default="{ row }">
                        <el-tag size="small" :type="getTrendType(row.trend)">
                          {{ getTrendLabel(row.trend) }}
                        </el-tag>
                      </template>
                    </el-table-column>
                    <el-table-column
                      label="竞争度"
                      prop="competition"
                      width="90"
                      sortable
                    >
                      <template #default="{ row }">
                        <el-tag
                          size="small"
                          :type="getCompetitionType(row.competition)"
                        >
                          {{ getCompetitionLabel(row.competition) }}
                        </el-tag>
                      </template>
                    </el-table-column>
                    <el-table-column label="意图" prop="intent" width="90">
                      <template #default="{ row }">{{
                        getIntentLabel(row.intent)
                      }}</template>
                    </el-table-column>
                    <el-table-column label="CPC" prop="cpc" width="90" sortable>
                      <template #default="{ row }">
                        <span class="kw-metric">{{ formatCpc(row) }}</span>
                      </template>
                    </el-table-column>
                    <el-table-column
                      label="机会"
                      width="80"
                      sortable
                      sort-by="opportunity"
                    >
                      <template #default="{ row }">
                        <el-tag size="small" :type="getOpportunityType(row)">
                          {{ getOpportunityLabel(row) }}
                        </el-tag>
                      </template>
                    </el-table-column>
                    <el-table-column label="操作" width="100" fixed="right">
                      <template #default="{ row }">
                        <el-button
                          size="small"
                          type="primary"
                          @click="trackKeyword(row.keyword)"
                        >
                          添加追踪
                        </el-button>
                      </template>
                    </el-table-column>
                  </el-table>

                  <!-- P1: 移动端卡片视图 -->
                  <div class="mobile-cards mobile-only">
                    <div
                      v-for="kw in sortedKeywords"
                      :key="kw.keyword"
                      class="kw-card-mobile"
                    >
                      <div class="kw-card-header">
                        <el-checkbox
                          :model-value="selectedKeywords.includes(kw.keyword)"
                          @change="toggleSelect(kw.keyword)"
                        />
                        <span class="kw-text">{{ kw.keyword }}</span>
                        <el-tag size="small" :type="getOpportunityType(kw)">{{
                          getOpportunityLabel(kw)
                        }}</el-tag>
                      </div>
                      <div class="kw-card-meta">
                        <span>{{ formatSearchVolume(kw) }}</span>
                        <span>CPC {{ formatCpc(kw) }}</span>
                        <el-tag size="small" :type="getTrendType(kw.trend)">
                          {{ getTrendLabel(kw.trend) }}
                        </el-tag>
                        <el-tag
                          size="small"
                          :type="getCompetitionType(kw.competition)"
                        >
                          {{ getCompetitionLabel(kw.competition) }}
                        </el-tag>
                        <el-tag size="small" effect="plain">{{
                          getIntentLabel(kw.intent)
                        }}</el-tag>
                      </div>
                      <el-button
                        size="small"
                        type="primary"
                        class="kw-card-action"
                        @click="trackKeyword(kw.keyword)"
                      >
                        添加追踪
                      </el-button>
                    </div>
                  </div>
                </div>
              </el-card>
            </el-tab-pane>

            <!-- GEO 问题地图 Tab -->
            <el-tab-pane label="GEO 问题地图" name="questions">
              <el-card class="question-map-card" shadow="never">
                <template #header>
                  <div class="card-header">
                    <span>AI 会问的问题</span>
                    <!-- C-M3：「问题地图」是产品术语，页签下必须有一句常驻解释，
                       不能只在别处 tooltip 里出现，否则用户看到的是孤立术语。 -->
                    <span class="card-tip">
                      「GEO 问题地图」= 从种子关键词扩展的信息型问题清单， 即 AI
                      用户常见提问，按问题意图聚合，可用于 GEO 内容规划与选题
                    </span>
                  </div>
                </template>

                <!-- 问题地图搜索 -->
                <el-form inline @submit.prevent="discoverQuestions">
                  <el-form-item label="种子关键词">
                    <el-input
                      v-model="questionSeed"
                      placeholder="输入核心关键词"
                      style="width: 300px"
                      clearable
                    />
                  </el-form-item>
                  <el-form-item>
                    <el-button
                      type="primary"
                      :loading="discoveringQuestions"
                      :disabled="!questionSeed.trim()"
                      @click="discoverQuestions"
                    >
                      <el-icon v-if="!discoveringQuestions"><Search /></el-icon>
                      发现问题
                    </el-button>
                  </el-form-item>
                </el-form>

                <!-- 问题列表（按簇展示） -->
                <div
                  v-if="questionClusters.length || questionList.length"
                  class="question-list"
                >
                  <!-- F10: 簇统计 -->
                  <div v-if="questionStats.total > 0" class="question-stats">
                    <span>共 {{ questionStats.total }} 个问题</span>
                    <span class="stats-detail">
                      （规则扩展候选 {{ questionStats.rule_expansion_count }}
                      <span v-if="questionStats.ai_inferred_count">
                        · AI 推测 {{ questionStats.ai_inferred_count }}</span
                      >）
                    </span>
                    <el-checkbox
                      v-model="selectAllQuestions"
                      @change="toggleSelectAll"
                      >全选</el-checkbox
                    >
                  </div>

                  <!-- F10: AI 推测追问开关 -->
                  <div
                    v-if="questionClusters.length"
                    class="ai-inference-toggle"
                  >
                    <el-checkbox v-model="showAiInference"
                      >AI 推测追问</el-checkbox
                    >
                    <el-button
                      size="small"
                      :loading="aiInferring"
                      :disabled="!showAiInference"
                      @click="inferQuestions"
                    >
                      生成
                    </el-button>
                    <span class="ai-tip">AI 推测·未验证</span>
                    <!-- F10: 后端返回的推测免责声明 -->
                    <span
                      v-if="fanoutDisclaimer"
                      class="ai-disclaimer"
                      data-testid="fanout-disclaimer"
                    >
                      {{ fanoutDisclaimer }}
                    </span>
                  </div>

                  <!-- F10: 按簇显示问题 -->
                  <el-checkbox-group
                    v-if="questionClusters.length"
                    v-model="selectedQuestions"
                    class="question-checkboxes"
                  >
                    <div
                      v-for="cluster in questionClusters"
                      :key="cluster.cluster"
                      class="question-cluster"
                    >
                      <!-- 簇标题 -->
                      <div
                        class="cluster-header"
                        @click="toggleCluster(cluster.cluster)"
                      >
                        <el-icon
                          class="cluster-arrow"
                          :class="{
                            collapsed: collapsedClusters.has(cluster.cluster),
                          }"
                        >
                          <ArrowRight />
                        </el-icon>
                        <span class="cluster-label">{{ cluster.label }}</span>
                        <span class="cluster-count"
                          >（{{ cluster.questions.length }}）</span
                        >
                        <el-button
                          size="small"
                          link
                          @click.stop="selectCluster(cluster.cluster)"
                          >全选本簇</el-button
                        >
                      </div>

                      <!-- 簇内问题列表 -->
                      <div
                        v-if="!collapsedClusters.has(cluster.cluster)"
                        class="cluster-questions"
                      >
                        <el-card
                          v-for="q in cluster.questions"
                          :key="q.id"
                          class="question-item"
                        >
                          <el-checkbox :label="q.id">
                            <div class="question-content">
                              <div class="question-text">{{ q.text }}</div>
                              <div class="question-meta">
                                <el-tag
                                  v-if="q.source === 'keyword_expand'"
                                  size="small"
                                  effect="plain"
                                  type="info"
                                >
                                  规则扩展候选
                                </el-tag>
                                <el-tag
                                  v-if="q.source === 'ai_inferred'"
                                  size="small"
                                  effect="plain"
                                  type="warning"
                                >
                                  AI 推测·未验证
                                </el-tag>
                              </div>
                            </div>
                          </el-checkbox>
                        </el-card>
                      </div>
                    </div>
                  </el-checkbox-group>

                  <!-- 兼容旧结构（无簇数据时） -->
                  <el-checkbox-group
                    v-else-if="questionList.length"
                    v-model="selectedQuestions"
                    class="question-checkboxes"
                  >
                    <el-card
                      v-for="q in questionList"
                      :key="q.id"
                      class="question-item"
                    >
                      <el-checkbox :label="q.id">
                        <div class="question-content">
                          <div class="question-text">{{ q.text }}</div>
                          <div class="question-meta">
                            <el-tag size="small" effect="plain">{{
                              getIntentLabel(q.intent)
                            }}</el-tag>
                            <el-tag
                              v-if="q.priority"
                              size="small"
                              type="warning"
                              >高频</el-tag
                            >
                          </div>
                        </div>
                      </el-checkbox>
                    </el-card>
                  </el-checkbox-group>

                  <div class="question-actions">
                    <el-button
                      :disabled="!selectedQuestions.length"
                      @click="openSaveBriefDialog"
                    >
                      <el-icon><Document /></el-icon>
                      保存为 Brief
                    </el-button>
                    <el-button
                      :disabled="!selectedQuestions.length"
                      @click="copyMarkdown"
                    >
                      <el-icon><EditPen /></el-icon>
                      复制 Markdown
                    </el-button>
                  </div>

                  <!-- 手动添加问题 -->
                  <div class="add-question-form">
                    <el-input
                      v-model="newQuestionText"
                      placeholder="手动添加问题（如：如何选择跨境物流）"
                      style="width: 300px"
                      @keyup.enter="addManualQuestion"
                    />
                    <el-button
                      :disabled="!newQuestionText.trim()"
                      @click="addManualQuestion"
                    >
                      <el-icon><Plus /></el-icon>
                      添加问题
                    </el-button>
                  </div>
                </div>

                <el-empty
                  v-else
                  description="输入种子关键词开始发现 AI 问题"
                  :image-size="60"
                />
              </el-card>
            </el-tab-pane>
          </el-tabs>
        </div>
      </div>
    </div>

    <!-- 保存 Brief 弹窗 -->
    <el-dialog v-model="showBriefDialog" title="保存为 GEO Brief" width="500px">
      <el-form label-width="100px">
        <el-form-item label="Brief 标题" required>
          <el-input
            v-model="briefTitle"
            placeholder="如：跨境物流 · GEO Brief"
          />
        </el-form-item>
        <el-form-item label="目标平台">
          <el-select
            v-model="briefTargetPlatform"
            placeholder="选择发布平台（可选）"
            clearable
            style="width: 100%"
          >
            <el-option label="微信公众号" value="wechat" />
            <el-option label="微博" value="weibo" />
            <el-option label="小红书" value="xiaohongshu" />
            <el-option label="今日头条" value="toutiao" />
          </el-select>
        </el-form-item>
        <el-form-item label="已选问题">
          <span class="question-count"
            >{{ selectedQuestions.length }} 个问题</span
          >
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showBriefDialog = false">取消</el-button>
        <el-button type="primary" :loading="savingBrief" @click="saveBrief"
          >保存</el-button
        >
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from "vue";
import {
  Key,
  Search,
  Refresh,
  InfoFilled,
  EditPen,
  Document,
  Plus,
  ArrowRight,
} from "@element-plus/icons-vue";
import PageHeader from "@/components/PageHeader.vue";
import { seoKeywords } from "@/api/modules/seo";
import { geoBriefs } from "@/api/modules/geoBriefs";
import { ElMessage } from "element-plus";
import { showFriendlyError } from "@/utils/error-handler";
import { useRouter, useRoute } from "vue-router";
import {
  normalizeKeywordRows,
  formatSearchVolume,
  formatCpc,
  getIntentLabel,
  getCompetitionLabel,
  getTrendLabel,
  type KeywordRow,
} from "./composables/keywordRows";

const router = useRouter();
const route = useRoute();

const seedKeyword = ref("");
const discovering = ref(false);
const discoveredKeywords = ref<KeywordRow[]>([]);
// B-S2 / N7：被剔除的不完整行数（后端字段缺失时如实计数，供空态说明用）
const droppedRows = ref(0);
const trackedKeywords = ref<any[]>([]);
const selectedKeywords = ref<string[]>([]);
const discoverError = ref("");
const refreshingTracked = ref(false);
const pendingRemove = ref<{
  id: number;
  keyword: string;
  timeout: ReturnType<typeof setTimeout>;
} | null>(null);

// 问题地图相关
// B-S6 / B-G5：从 ?tab=questions 进入时默认选中「GEO 问题地图」页签；
// el-tabs 在 keep-alive 下保留 v-model 状态，页签切换不会再丢种子词。
// 同时监听路由变化，让 keep-alive 下二次进入也能响应 ?tab=questions。
const activeView = ref(
  route.query.tab === "questions" ? "questions" : "keywords",
);
watch(
  () => route.query.tab,
  (tab) => {
    if (tab === "questions") activeView.value = "questions";
    else if (tab === "keywords") activeView.value = "keywords";
  },
);
const questionSeed = ref("");
const discoveringQuestions = ref(false);
const questionList = ref<any[]>([]);
const selectedQuestions = ref<string[]>([]);
const selectAllQuestions = ref(false);

// 保存为 Brief 相关
const showBriefDialog = ref(false);
const briefTitle = ref("");
const briefTargetPlatform = ref("");
const savingBrief = ref(false);

// 手动添加问题
const newQuestionText = ref("");

const headerStats = computed(() => [
  { value: trackedKeywords.value.length, label: "追踪中", type: "primary" },
  { value: discoveredKeywords.value.length, label: "已发现", type: "success" },
]);

// P1: 按「机会」排序（高搜索量 + 低竞争度）
const sortedKeywords = computed(() => {
  const competitionWeight: Record<string, number> = {
    low: 0,
    medium: 1,
    high: 2,
  };
  return [...discoveredKeywords.value].sort((a, b) => {
    const aScore =
      (a.search_volume as number) * (2 - competitionWeight[a.competition] / 2);
    const bScore =
      (b.search_volume as number) * (2 - competitionWeight[b.competition] / 2);
    return bScore - aScore;
  });
});

// P1: 机会标签
function getOpportunityType(kw: any): string {
  const vol = kw.search_volume as number;
  const comp = competitionWeight[kw.competition];
  const score = vol * (2 - comp / 2);
  if (score > 5000) return "success";
  if (score > 2000) return "warning";
  return "info";
}

function getOpportunityLabel(kw: any): string {
  const vol = kw.search_volume as number;
  const score = vol * (2 - competitionWeight[kw.competition] / 2);
  if (score > 5000) return "高";
  if (score > 2000) return "中";
  return "低";
}

const competitionWeight: Record<string, number> = {
  low: 0,
  medium: 1,
  high: 2,
};

function getCompetitionType(competition: string): string {
  const types: Record<string, string> = {
    high: "danger",
    medium: "warning",
    low: "success",
  };
  return types[competition] || "info";
}

function getTrendType(trend?: string): string {
  const types: Record<string, string> = {
    rising: "success",
    declining: "danger",
    stable: "info",
  };
  return (trend && types[trend]) || "info";
}

// P1: 批量选择
function handleSelectionChange(rows: any[]) {
  selectedKeywords.value = rows.map((r: any) => r.keyword);
}

function toggleSelect(keyword: string) {
  const idx = selectedKeywords.value.indexOf(keyword);
  if (idx >= 0) {
    selectedKeywords.value.splice(idx, 1);
  } else {
    selectedKeywords.value.push(keyword);
  }
}

// P1: 批量追踪
async function batchTrack() {
  for (const kw of selectedKeywords.value) {
    await trackKeyword(kw);
  }
  selectedKeywords.value = [];
}

// P1: 清除发现结果
function clearDiscovered() {
  discoveredKeywords.value = [];
  droppedRows.value = 0;
  selectedKeywords.value = [];
  discoverError.value = "";
}

// P2: 请求失败 Alert
async function discoverKeywords() {
  if (!seedKeyword.value.trim()) return;
  discoverError.value = "";
  discovering.value = true;
  try {
    const res = await seoKeywords.discover(seedKeyword.value);
    if (res?.success || res?.code === 200) {
      // B-S2 / N7：逐行校验五项指标，字段不全的行直接丢弃（不渲染半空行）。
      // 旧后端透传字符串数组时，这里会得到 rows=0、dropped=N ⇒ 页面给可读空态，
      // ⛔ 绝不把字符串数组渲染成「/月」「¥」空壳。
      const { rows, dropped } = normalizeKeywordRows(res.data?.keywords);
      discoveredKeywords.value = rows;
      droppedRows.value = dropped;
      // 后端未配置数据源时的可读原因（BE-R1：success=false + missing_config + next_action）
      const missing: string[] = Array.isArray(res.data?.missing_config)
        ? res.data.missing_config
        : [];
      if (!rows.length) {
        if (missing.length) {
          discoverError.value =
            `关键词数据源未配置（缺少 ${missing.join("、")}）` +
            (res.data?.next_action ? `：${res.data.next_action}` : "");
        } else if (!dropped) {
          discoverError.value = "未找到相关关键词，请尝试其他种子词";
        }
      }
    } else {
      discoverError.value = res?.message || "发现关键词失败";
    }
  } catch (error: any) {
    discoverError.value = error?.message || "网络错误，请检查连接后重试";
  } finally {
    discovering.value = false;
  }
}

// 问题地图功能

// F10: 问题簇数据结构
interface QuestionCluster {
  cluster: string;
  label: string;
  questions: {
    id: string;
    text: string;
    source: string;
  }[];
}

// F10: 问题簇状态
const questionClusters = ref<QuestionCluster[]>([]);
const questionStats = ref({
  total: 0,
  rule_expansion_count: 0,
  ai_inferred_count: 0,
});
const collapsedClusters = ref<Set<string>>(new Set());
const showAiInference = ref(false);
const aiInferring = ref(false);
// F10: 后端返回的推测免责声明（用作列表区提示文案）
const fanoutDisclaimer = ref("");

async function discoverQuestions() {
  if (!questionSeed.value.trim()) return;
  discoveringQuestions.value = true;
  // F10: 重置簇状态
  showAiInference.value = false;
  questionClusters.value = [];
  collapsedClusters.value = new Set();

  try {
    // 调用关键词扩展 API 获取问题
    const res = await seoKeywords.expand(questionSeed.value);

    // F10: 处理簇数据
    if (res?.data?.question_clusters) {
      questionClusters.value = res.data.question_clusters.map(
        (cluster: any) => ({
          cluster: cluster.cluster,
          label: cluster.label,
          questions: cluster.questions.map((q: any, i: number) => ({
            id: `q-${cluster.cluster}-${i}`,
            text: q.text || q,
            source: q.source || "rule_expansion",
          })),
        }),
      );

      // 更新统计
      if (res.data.question_stats) {
        questionStats.value = res.data.question_stats;
      }
    }

    // 兼容旧结构（无簇数据时）
    if (!questionClusters.value.length && res?.data?.categories?.question) {
      questionList.value = res.data.categories.question.map(
        (q: string, i: number) => ({
          id: `q-${i}`,
          text: q,
          intent: "informational",
          priority: i < 5,
        }),
      );
    } else {
      questionList.value = [];
    }
  } catch (error: any) {
    ElMessage.error(error?.message || "发现问题失败");
    questionClusters.value = [];
    questionList.value = [];
  } finally {
    discoveringQuestions.value = false;
  }
}

// F10: 切换簇折叠
function toggleCluster(clusterId: string) {
  if (collapsedClusters.value.has(clusterId)) {
    collapsedClusters.value.delete(clusterId);
  } else {
    collapsedClusters.value.add(clusterId);
  }
}

// F10: 全选本簇
function selectCluster(clusterId: string) {
  const cluster = questionClusters.value.find((c) => c.cluster === clusterId);
  if (cluster) {
    const ids = cluster.questions.map((q) => q.id);
    // 添加未选中的
    for (const id of ids) {
      if (!selectedQuestions.value.includes(id)) {
        selectedQuestions.value.push(id);
      }
    }
  }
}

// F10: AI 推测追问 —— 调用后端 POST /api/v1/keywords/questions/fanout。
// 契约：成功返回 {success, data:{items:[{cluster,text,source,verified}], disclaimer}}；
// 失败（503 未配模型 / 502 模型输出无效）必须明确报错且不写入任何兜底示例问题。
async function inferQuestions() {
  if (!questionClusters.value.length) return;
  aiInferring.value = true;
  try {
    // 簇 ID 列表：取当前已加载簇（与后端 FANOUT_CLUSTER_LABELS 同一套），不自造。
    const clusterIds = questionClusters.value.map((c) => c.cluster);
    // 已有问题文本数组（去重用）：展平所有簇已有问题，传 text 而非 id。
    const existingQuestions = questionClusters.value.flatMap((c) =>
      c.questions.map((q) => q.text),
    );

    const res = await seoKeywords.fanoutQuestions({
      seed_keyword: questionSeed.value,
      clusters: clusterIds,
      existing_questions: existingQuestions,
    });

    const data = res?.data;
    const items: any[] = data?.items || [];
    // disclaimer 作为提示文案展示（「由模型推测生成，未经搜索数据验证」）
    if (data?.disclaimer) fanoutDisclaimer.value = data.disclaimer;

    // 逐条写入对应簇；source/text 均取后端返回，不编造文案。
    let added = 0;
    for (const item of items) {
      const cluster = questionClusters.value.find(
        (c) => c.cluster === item.cluster,
      );
      if (!cluster) continue;
      cluster.questions.push({
        id: `q-ai-${cluster.cluster}-${cluster.questions.length}`,
        text: item.text,
        source: item.source || "ai_inferred",
      });
      added++;
    }

    // 统计：AI 推测数 = 各簇 source 为 ai_inferred 的总数（真实统计，非写死）
    questionStats.value.ai_inferred_count = questionClusters.value.reduce(
      (acc, c) =>
        acc + c.questions.filter((q) => q.source === "ai_inferred").length,
      0,
    );
    showAiInference.value = true;
    ElMessage.success(`AI 推测完成，新增 ${added} 个问题（标注为未验证）`);
  } catch (error: any) {
    // 后端原因读取（service 走 client.ts 拦截器 reject axios error）：
    // - FastAPI 原生 HTTPException 响应体：{ detail: "..." }
    // - 本项目全局异常处理器（main.py http_exception_handler）包装后：{ status:"error", error_code, message, timestamp }
    //   此时 detail 缺失，业务文案在 message。两者都读，兼容两种契约。
    // 失败绝不静默：明确提示用户，且不写入任何示例/兜底问题。
    const detail =
      error?.response?.data?.detail || error?.response?.data?.message;
    ElMessage.error(detail || error?.message || "AI 推测失败");
  } finally {
    aiInferring.value = false;
  }
}

function toggleSelectAll(val: boolean) {
  if (val) {
    // 全选所有簇的问题
    selectedQuestions.value = questionClusters.value.flatMap((c) =>
      c.questions.map((q) => q.id),
    );
    if (questionList.value.length) {
      selectedQuestions.value = [
        ...selectedQuestions.value,
        ...questionList.value.map((q: any) => q.id),
      ];
    }
  } else {
    selectedQuestions.value = [];
  }
}

// 保存为 Brief 弹窗
function openSaveBriefDialog() {
  if (!selectedQuestions.value.length) return;
  briefTitle.value = `${questionSeed.value} · GEO Brief`;
  briefTargetPlatform.value = "";
  showBriefDialog.value = true;
}

// 保存 Brief 到后端
async function saveBrief() {
  if (!briefTitle.value.trim()) {
    ElMessage.warning("请输入 Brief 标题");
    return;
  }
  savingBrief.value = true;
  try {
    // 簇模式（questionClusters）+ 旧结构（questionList）都要能取到已选问题；
    // source 如实保留（ai_inferred / keyword_expand / manual），不得一律写成 keyword_expand。
    const allQuestions = [
      ...questionClusters.value.flatMap((c) => c.questions),
      ...questionList.value,
    ];
    const selected = allQuestions.filter((q: any) =>
      selectedQuestions.value.includes(q.id),
    );
    const questions = selected.map((q: any, i: number) => ({
      id: `q-${i}`,
      text: q.text,
      source: (q.source || "keyword_expand") as
        "ai_inferred" | "keyword_expand" | "manual" | "question_set",
      notes: "",
      order: i,
    }));
    await geoBriefs.create({
      title: briefTitle.value.trim(),
      seed_keyword: questionSeed.value,
      target_platform: briefTargetPlatform.value || undefined,
      questions,
      guidelines: [
        "开头使用 Answer Block 格式回答核心问题",
        "包含数据和统计信息（注明来源）",
        "添加 FAQ Section 覆盖相关问题",
      ],
    });
    showBriefDialog.value = false;
    ElMessage.success({ message: "已保存为 Brief", duration: 3000 });
    // 跳转到 Brief 列表
    router.push("/seo/briefs");
  } catch (error: any) {
    ElMessage.error(error?.message || "保存失败");
  } finally {
    savingBrief.value = false;
  }
}

// 添加手动问题
function addManualQuestion() {
  if (!newQuestionText.value.trim()) return;
  const newId = `q-manual-${Date.now()}`;
  questionList.value.push({
    id: newId,
    text: newQuestionText.value.trim(),
    intent: "informational",
    priority: false,
    source: "manual",
  });
  selectedQuestions.value.push(newId);
  newQuestionText.value = "";
}

// 复制 Markdown 到剪贴板
function copyMarkdown() {
  if (!selectedQuestions.value.length) return;
  const allQuestions = [
    ...questionClusters.value.flatMap((c) => c.questions),
    ...questionList.value,
  ];
  const selected = allQuestions.filter((q: any) =>
    selectedQuestions.value.includes(q.id),
  );
  const brief = `# GEO 内容 Brief

## 目标关键词
${questionSeed.value}

## 用户问题
${selected.map((q: any, i: number) => `${i + 1}. ${q.text}`).join("\n")}

## 内容建议
- 开头使用 Answer Block 格式回答核心问题
- 包含数据和统计信息
- 添加 FAQ Section 覆盖相关问题
`;
  navigator.clipboard
    .writeText(brief)
    .then(() => {
      ElMessage.success("GEO Brief 已复制到剪贴板，可粘贴到创作中心使用");
    })
    .catch(() => {
      ElMessage.error("复制失败，请手动复制");
    });
}

async function trackKeyword(keyword: string) {
  try {
    await seoKeywords.addTracked(keyword);
    ElMessage.success(`「${keyword}」已加入追踪`);
    await loadTrackedKeywords();
  } catch (error: any) {
    // P1b：关键词追踪超限 = 403 PLAN_LIMIT_EXCEEDED（资源总量型：存量个数上限，
    // 文案「最多支持 N 个」，非频次型 429 QUOTA_EXCEEDED）→ 走 showFriendlyError
    // 按 error_code 分流 → 中文提示 + 「升级套餐」按钮（error-handler 已接线）
    showFriendlyError(error, { context: "添加关键词追踪" });
  }
}

// P1: 移除撤销（5秒窗口）
async function removeTracked(id: number) {
  const item = trackedKeywords.value.find((k) => k.id === id);
  if (!item) return;

  // 从列表移除
  trackedKeywords.value = trackedKeywords.value.filter((k) => k.id !== id);

  // 5秒撤销窗口
  const removed: typeof pendingRemove.value = {
    id,
    keyword: item.keyword,
    timeout: setTimeout(async () => {
      try {
        await seoKeywords.removeTracked(id);
      } catch {
        // ignore
      }
      if (pendingRemove.value?.id === id) {
        pendingRemove.value = null;
      }
    }, 5000),
  };
  pendingRemove.value = removed;

  ElMessage({
    message: `「${item.keyword}」已移除，5秒内可撤销`,
    type: "warning",
    duration: 5000,
    onClose: () => {
      if (pendingRemove.value?.id === id) {
        clearTimeout(pendingRemove.value.timeout);
        pendingRemove.value = null;
      }
    },
  });
}

// P1: 刷新追踪列表
async function refreshTracked() {
  refreshingTracked.value = true;
  await loadTrackedKeywords();
  refreshingTracked.value = false;
  ElMessage.success("刷新成功");
}

// P1: 格式化时间
function formatDate(dateStr: string): string {
  if (!dateStr) return "-";
  const d = new Date(dateStr);
  const now = new Date();
  const diff = now.getTime() - d.getTime();
  if (diff < 60000) return "刚刚";
  if (diff < 3600000) return `${Math.floor(diff / 60000)} 分钟前`;
  if (diff < 86400000) return `${Math.floor(diff / 3600000)} 小时前`;
  return d.toLocaleDateString("zh-CN");
}

async function loadTrackedKeywords() {
  try {
    const res = await seoKeywords.getTracked();
    if (res?.success || res?.code === 200) {
      trackedKeywords.value = res.data?.keywords || [];
    }
  } catch (error) {
    console.error("加载追踪关键词失败:", error);
  }
}

onMounted(() => {
  loadTrackedKeywords();
});
</script>

<style scoped lang="scss">
.keywords-page {
  min-height: 100vh;
  padding: 0;
  box-sizing: border-box;
}

.page-container {
  /* width/padding owned by .page-track--wide */
  width: 100%;
  max-width: none;
  margin: 0;
  padding: 0;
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
  gap: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.meta-count {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

/* B-S2 / N7：字段不全行被隐藏时的说明（含配置指引） */
.dropped-notice {
  margin-bottom: 12px;
}

.dropped-notice-hint {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.kw-metric {
  font-variant-numeric: tabular-nums;
}

/* P1: 空态三步引导 */
.search-guide {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
  padding: 8px 12px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm);
}

.guide-step {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.guide-num {
  width: 20px;
  height: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--action-primary);
  color: #fff;
  border-radius: 50%;
  font-size: 11px;
  font-weight: 600;
}

.guide-arrow {
  color: var(--el-text-color-placeholder);
  font-size: 12px;
}

.mt-2 {
  margin-top: 8px;
}

/* P1: 排序提示 */
.sort-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 12px;
  margin-bottom: 12px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm);
}

/* P1: 桌面/移动端响应式 */
.desktop-only {
  display: block;
}

.mobile-only {
  display: none;
}

@media (max-width: 767px) {
  .keywords-page {
    padding: 16px 12px 24px;
  }

  .desktop-only {
    display: none;
  }

  .mobile-only {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  .search-guide {
    flex-wrap: wrap;
    justify-content: center;
  }

  .guide-arrow {
    display: none;
  }

  .guide-step {
    font-size: 12px;
  }
}

/* P1: 追踪列表表格 */
.tracked-table {
  :deep(.el-table__row) {
    transition: opacity 0.3s;
  }
}

/* 追踪列表 */
.tracked-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.tracked-item {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 12px 16px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm, 8px);
}

.kw-rank {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  font-weight: 700;
  font-size: 14px;

  &.rank-up {
    background: var(--el-color-success-light-9);
    color: var(--el-color-success);
  }
  &.rank-down {
    background: var(--el-color-danger-light-9);
    color: var(--el-color-danger);
  }
  &.rank-stable {
    background: var(--el-fill-color);
    color: var(--el-text-color-secondary);
  }
}

.kw-info {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.kw-text {
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.kw-volume {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.kw-change {
  font-weight: 600;

  &.change-up {
    color: var(--el-color-success);
  }
  &.change-down {
    color: var(--el-color-danger);
  }
  &.change-stable {
    color: var(--el-text-color-secondary);
  }
}

/* P1: 发现结果视图 */
.discovered-view {
  overflow: visible;
}

.discovered-table {
  :deep(.el-table__header th) {
    font-weight: 600;
    font-size: 12px;
  }

  :deep(.el-table__cell) {
    padding: 8px 0;
  }
}

/* P1: 移动端卡片 */
.mobile-cards {
  flex-direction: column;
}

.kw-card-mobile {
  padding: 12px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-md);
}

.kw-card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;

  .kw-text {
    flex: 1;
    font-weight: 600;
    font-size: 14px;
    color: var(--el-text-color-primary);
  }
}

.kw-card-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-bottom: 8px;
}

.kw-card-action {
  width: 100%;
}

/* 发现网格（保留兼容） */
.discovered-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: 16px;
}

.kw-card {
  padding: 16px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-md, 12px);
  cursor: pointer;
  transition: all 0.2s ease;

  &:hover {
    background: var(--el-fill-color);
    transform: translateY(-2px);
  }
}

.kw-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;

  .kw-text {
    font-size: 15px;
    font-weight: 600;
  }
}

.kw-meta {
  display: flex;
  gap: 16px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-bottom: 12px;
}

.kw-intent {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

/* 问题地图样式 */
.keyword-tabs {
  margin-bottom: 16px;
}

.question-map-card {
  margin-bottom: 16px;
}

.card-tip {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-left: 8px;
}

.question-list {
  margin-top: 16px;
}

.question-stats {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  padding: 12px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
}

.question-checkboxes {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

/* F10: 问题簇样式 */
.question-cluster {
  margin-bottom: 8px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: var(--radius-md, 12px);
  overflow: hidden;
}

.cluster-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
  background: var(--el-fill-color-light);
  cursor: pointer;
  transition: background 0.2s;

  &:hover {
    background: var(--el-fill-color);
  }
}

.cluster-arrow {
  font-size: 14px;
  color: var(--el-text-color-secondary);
  transition: transform 0.2s;

  &.collapsed {
    transform: rotate(0deg);
  }

  &:not(.collapsed) {
    transform: rotate(90deg);
  }
}

.cluster-label {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.cluster-count {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-left: auto;
}

.cluster-questions {
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

/* F10: AI 推测追问样式 */
.ai-inference-toggle {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
  padding: 12px 16px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
}

.ai-tip {
  font-size: 12px;
  color: var(--el-color-warning);
  margin-left: auto;
}

.ai-disclaimer {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.question-item {
  margin-bottom: 0;
}

.question-item :deep(.el-card__body) {
  padding: 12px;
}

.question-content {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.question-text {
  font-size: 14px;
  color: var(--el-text-color-primary);
  line-height: 1.5;
}

.question-meta {
  display: flex;
  gap: 8px;
}

.question-actions {
  display: flex;
  justify-content: center;
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid var(--el-border-color-lighter);
}
</style>
