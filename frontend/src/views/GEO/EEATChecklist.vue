<template>
  <div class="eeat-checklist-page page-background">
    <div class="page-track page-track--wide">
      <div class="checklist-container">
        <PageHeader
          title="E-E-A-T 评估"
          subtitle="结构化检测内容质量，四维度评分 + 清单追踪"
          :icon="Checked"
          :compact="true"
        />

        <!-- 说明文字 -->
        <div class="eeat-notice">
          <el-icon><InfoFilled /></el-icon>
          <span
            >规则检测结果，≠ Google 评分，≠
            可引用性评分中的「来源权威性」维度</span
          >
        </div>

        <!-- Tab 切换 -->
        <el-tabs v-model="activeTab" class="main-tabs">
          <!-- 新建检测 Tab -->
          <el-tab-pane label="新建检测" name="analyze">
            <div class="analyze-layout">
              <!-- 左侧：输入区 -->
              <div class="input-panel">
                <el-card shadow="never" class="input-card">
                  <template #header>
                    <div class="panel-header">
                      <span>待检测内容</span>
                      <el-tooltip
                        content="支持粘贴网页内容、博客文章或产品描述"
                      >
                        <el-icon><QuestionFilled /></el-icon>
                      </el-tooltip>
                    </div>
                  </template>

                  <el-form :model="form" label-position="top">
                    <!-- 内容标题 -->
                    <el-form-item label="内容标题（可选）">
                      <el-input
                        v-model="form.title"
                        placeholder="例如：如何选择家用净水器"
                        clearable
                        :disabled="analyzing"
                      />
                    </el-form-item>

                    <!-- 来源 URL -->
                    <el-form-item label="来源 URL（可选）">
                      <el-input
                        v-model="form.url"
                        placeholder="https://example.com/article"
                        clearable
                        :disabled="analyzing"
                      />
                    </el-form-item>

                    <!-- 页面 HTML（可选，用于解析 JSON-LD 机构/作者信号） -->
                    <el-collapse class="metadata-collapse">
                      <el-collapse-item
                        title="页面 HTML（可选 · 解析 JSON-LD 机构/作者信号）"
                        name="html"
                      >
                        <el-form-item>
                          <el-input
                            v-model="form.html"
                            type="textarea"
                            :rows="6"
                            placeholder='粘贴网页源码（含 &lt;script type="application/ld+json"&gt;）。填写后优先用 HTML 解析机构/作者信号；否则若填了来源 URL 会尝试抓取。仅作信号展示，不影响评分。'
                            :disabled="analyzing"
                          />
                        </el-form-item>
                      </el-collapse-item>
                    </el-collapse>

                    <!-- 元数据折叠 -->
                    <el-collapse class="metadata-collapse">
                      <el-collapse-item title="元数据（可选）" name="metadata">
                        <el-form-item label="作者">
                          <el-input
                            v-model="form.metadata.author"
                            placeholder="作者姓名"
                            clearable
                            :disabled="analyzing"
                          />
                        </el-form-item>
                        <el-form-item label="作者简介">
                          <el-input
                            v-model="form.metadata.author_bio"
                            type="textarea"
                            :rows="2"
                            placeholder="作者的资质、经验和背景介绍"
                            clearable
                            :disabled="analyzing"
                          />
                        </el-form-item>
                        <el-form-item label="发布日期">
                          <el-date-picker
                            v-model="form.metadata.publish_date"
                            type="date"
                            placeholder="选择日期"
                            format="YYYY-MM-DD"
                            value-format="YYYY-MM-DD"
                            :disabled="analyzing"
                            style="width: 100%"
                          />
                        </el-form-item>
                        <el-form-item label="所属机构">
                          <el-input
                            v-model="form.metadata.organization"
                            placeholder="机构名称"
                            clearable
                            :disabled="analyzing"
                          />
                        </el-form-item>
                      </el-collapse-item>
                    </el-collapse>

                    <!-- 正文内容 -->
                    <el-form-item label="正文内容" required>
                      <el-input
                        v-model="form.content"
                        type="textarea"
                        :rows="12"
                        placeholder="请粘贴待检测的文章内容或产品描述..."
                        show-word-limit
                        :disabled="analyzing"
                      />
                    </el-form-item>
                  </el-form>

                  <!-- 操作按钮 -->
                  <div class="action-buttons">
                    <el-tooltip
                      :disabled="form.content.trim().length >= 200"
                      content="正文太短，建议 ≥ 200 字"
                      placement="top"
                    >
                      <el-button
                        type="primary"
                        :loading="analyzing"
                        :disabled="form.content.trim().length < 200"
                        @click="handleAnalyze"
                      >
                        {{ analyzing ? "检测中..." : "开始检测" }}
                      </el-button>
                    </el-tooltip>
                    <el-button :disabled="analyzing" @click="resetForm"
                      >重置</el-button
                    >
                    <el-button
                      :disabled="analyzing || !form.content.trim()"
                      @click="handleCreateChecklist"
                    >
                      <el-icon><FolderAdd /></el-icon>
                      保存到清单
                    </el-button>
                  </div>
                </el-card>
              </div>

              <!-- 右侧：结果区 -->
              <div class="result-panel">
                <!-- 加载态 -->
                <div v-if="analyzing" class="result-loading">
                  <el-icon class="is-loading" :size="32"><Loading /></el-icon>
                  <span>正在分析 E-E-A-T...</span>
                </div>

                <!-- 分析结果 -->
                <template v-else-if="analysisResult">
                  <el-card shadow="never" class="result-card">
                    <template #header>
                      <div class="result-header">
                        <span>检测结果</span>
                        <el-tag
                          :type="getGradeType(analysisResult.grade)"
                          size="small"
                        >
                          {{ analysisResult.grade }}
                        </el-tag>
                      </div>
                    </template>

                    <!-- 总分 -->
                    <div class="overall-score">
                      <div
                        class="score-circle"
                        :class="getScoreClass(analysisResult.overall_score)"
                      >
                        <span class="score-value">{{
                          analysisResult.overall_score.toFixed(1)
                        }}</span>
                        <span class="score-unit">/100</span>
                      </div>
                      <div class="score-info">
                        <div class="score-label">E-E-A-T 综合评分</div>
                        <div class="score-engine">
                          引擎: {{ analysisResult.engine }}
                          {{ analysisResult.engine_version }}
                        </div>
                      </div>
                    </div>

                    <!-- 四维度评分 -->
                    <div class="dimensions-grid">
                      <div
                        v-for="(dim, key) in analysisResult.dimensions"
                        :key="key"
                        class="dimension-card"
                        :class="`dimension-${key}`"
                      >
                        <div class="dim-header">
                          <span class="dim-label">{{
                            getDimensionLabel(key)
                          }}</span>
                          <el-tag
                            size="small"
                            :type="getLevelType(dim.level)"
                            >{{ dim.level }}</el-tag
                          >
                        </div>
                        <div class="dim-score">{{ dim.score }}</div>
                        <el-progress
                          :percentage="dim.score"
                          :show-text="false"
                          :stroke-width="6"
                          :color="getDimColor(dim.score)"
                        />
                        <!-- 证据预览 -->
                        <div v-if="dim.evidence.length" class="dim-evidence">
                          <span class="evidence-label">证据片段:</span>
                          <span class="evidence-text">{{
                            dim.evidence[0]?.text
                          }}</span>
                        </div>
                      </div>
                    </div>

                    <!-- 改进建议 -->
                    <div v-if="suggestions.length" class="suggestions-section">
                      <h4>改进建议</h4>
                      <div class="suggestion-list">
                        <div
                          v-for="(s, i) in suggestions"
                          :key="i"
                          class="suggestion-item"
                          :class="`priority-${s.priority}`"
                        >
                          <el-tag
                            size="small"
                            :type="getPriorityType(s.priority)"
                            class="priority-tag"
                          >
                            {{
                              s.priority === "high"
                                ? "高"
                                : s.priority === "medium"
                                  ? "中"
                                  : "低"
                            }}
                          </el-tag>
                          <div class="suggestion-content">
                            <div class="suggestion-title">{{ s.title }}</div>
                            <div class="suggestion-action">{{ s.action }}</div>
                            <div v-if="s.example" class="suggestion-example">
                              示例: {{ s.example }}
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>

                    <!-- JSON-LD 机构/作者信号（仅展示，不影响评分） -->
                    <div
                      v-if="analysisResult.jsonld_signals"
                      class="jsonld-signals"
                    >
                      <h4>机构 / 作者信号（来自页面 JSON-LD）</h4>
                      <div
                        v-if="analysisResult.jsonld_signals.status === 'ok'"
                        class="signals-body"
                      >
                        <div
                          v-if="
                            analysisResult.jsonld_signals.organizations?.length
                          "
                          class="signal-group"
                        >
                          <div class="signal-group-label">
                            机构（Organization）
                          </div>
                          <div
                            v-for="(org, i) in analysisResult.jsonld_signals
                              .organizations"
                            :key="`org-${i}`"
                            class="signal-item"
                          >
                            <div v-if="org.name" class="signal-name">
                              {{ org.name }}
                            </div>
                            <div v-if="org.url" class="signal-field">
                              URL: {{ org.url }}
                            </div>
                            <div v-if="org.logo" class="signal-field">
                              Logo: {{ org.logo }}
                            </div>
                          </div>
                        </div>
                        <div
                          v-if="analysisResult.jsonld_signals.persons?.length"
                          class="signal-group"
                        >
                          <div class="signal-group-label">作者（Person）</div>
                          <div
                            v-for="(p, i) in analysisResult.jsonld_signals
                              .persons"
                            :key="`person-${i}`"
                            class="signal-item"
                          >
                            <div v-if="p.name" class="signal-name">
                              {{ p.name }}
                            </div>
                            <div v-if="p.jobTitle" class="signal-field">
                              职位: {{ p.jobTitle }}
                            </div>
                            <div v-if="p.url" class="signal-field">
                              URL: {{ p.url }}
                            </div>
                            <div v-if="p.worksFor" class="signal-field">
                              所属: {{ p.worksFor }}
                            </div>
                          </div>
                        </div>
                      </div>
                      <div v-else class="signals-empty">
                        未检出结构化机构信息
                        <span
                          v-if="analysisResult.jsonld_signals.reason"
                          class="signals-reason"
                        >
                          （{{ analysisResult.jsonld_signals.reason }}）
                        </span>
                      </div>
                      <div class="signals-note">
                        该信号仅作展示，不计入上方 E-E-A-T 评分。
                      </div>
                    </div>

                    <!-- 声明 -->
                    <div v-if="analysisResult.disclaimer" class="disclaimer">
                      {{ analysisResult.disclaimer }}
                    </div>
                  </el-card>

                  <!-- 清单项状态（点击"保存到清单"后显示） -->
                  <el-card
                    v-if="savedChecklistId"
                    shadow="never"
                    class="checklist-card"
                  >
                    <template #header>
                      <div class="panel-header">
                        <span>清单追踪</span>
                        <el-button
                          size="small"
                          text
                          type="primary"
                          @click="viewChecklist"
                        >
                          查看完整清单 →
                        </el-button>
                      </div>
                    </template>
                    <div class="checklist-progress">
                      <span>已完成 {{ doneCount }} / {{ totalItems }} 项</span>
                      <el-progress
                        :percentage="Math.round((doneCount / totalItems) * 100)"
                        :show-text="false"
                        :stroke-width="8"
                      />
                    </div>
                    <div class="checklist-actions">
                      <el-button size="small" @click="goToMyChecklists"
                        >在清单视图中继续</el-button
                      >
                    </div>
                  </el-card>
                </template>

                <!-- 空态（C-G3：撑满结果栏 + 引导文案，替代原先「上半个空态 + 下半屏空白」）。
                     两套用例口径并存（重复实现，按「两份断言都要成立」落地）：
                     外层 data-testid="eeat-result-empty" + .result-empty__steps 分步指引（FE-R1a），
                     内层 data-testid="eeat-empty-guide" 维度说明（FE-R2b）。 -->
                <div
                  v-else
                  class="result-empty"
                  data-testid="eeat-result-empty"
                >
                  <el-empty
                    description="输入内容后点击「开始检测」查看分析结果"
                    :image-size="80"
                  >
                    <div class="empty-guide" data-testid="eeat-empty-guide">
                      <p class="empty-guide__desc">
                        E-E-A-T
                        会从经验（Experience）、专业（Expertise）、权威（Authoritativeness）、
                        可信（Trustworthiness）四个维度评估内容，并给出可执行的改进建议。
                      </p>
                      <p class="empty-guide__hint">
                        左侧粘贴待评估内容，或从已有内容中选择一条后开始检测。
                      </p>
                    </div>
                  </el-empty>
                  <ul class="result-empty__steps">
                    <li>
                      在左侧粘贴正文（建议 ≥ 200 字），按需补充标题、URL
                      与元数据
                    </li>
                    <li>点「开始检测」，得到四维度评分、等级与改进建议</li>
                    <li>点「保存到清单」可把结果纳入清单追踪</li>
                  </ul>
                </div>
              </div>
            </div>
          </el-tab-pane>

          <!-- 我的清单 Tab -->
          <el-tab-pane label="我的清单" name="checklists">
            <!-- 筛选栏 -->
            <div class="filter-bar">
              <el-input
                v-model="searchQuery"
                placeholder="搜索标题或 URL"
                clearable
                style="width: 240px"
                @input="handleSearch"
              >
                <template #prefix>
                  <el-icon><Search /></el-icon>
                </template>
              </el-input>
              <el-select
                v-model="filterSource"
                placeholder="来源"
                clearable
                style="width: 140px"
                @change="loadChecklists"
              >
                <el-option label="手动创建" value="manual" />
                <el-option label="内容库" value="content" />
              </el-select>
            </div>

            <!-- 清单列表 -->
            <div
              v-if="!loadingChecklists && checklists.length"
              class="checklist-grid"
            >
              <el-card
                v-for="item in checklists"
                :key="item.id"
                shadow="hover"
                class="checklist-item"
                @click="openChecklist(item.id)"
              >
                <template #header>
                  <div class="checklist-item-header">
                    <span class="checklist-title">{{
                      item.title || item.url || "未命名清单"
                    }}</span>
                    <el-tag
                      size="small"
                      :type="
                        item.done_count === item.total_items
                          ? 'success'
                          : 'info'
                      "
                    >
                      {{ item.done_count }}/{{ item.total_items }}
                    </el-tag>
                  </div>
                </template>
                <div class="checklist-meta">
                  <span v-if="item.url" class="meta-url">{{ item.url }}</span>
                  <span v-else-if="item.source" class="meta-source"
                    >来源: {{ item.source }}</span
                  >
                </div>
                <!-- 评分预览 -->
                <div v-if="item.overall_score" class="score-preview">
                  <div class="mini-scores">
                    <span class="mini-score" title="Experience"
                      >E: {{ item.experience_score?.toFixed(0) || "-" }}</span
                    >
                    <span class="mini-score" title="Expertise"
                      >X: {{ item.expertise_score?.toFixed(0) || "-" }}</span
                    >
                    <span class="mini-score" title="Authoritativeness"
                      >A:
                      {{
                        item.authoritativeness_score?.toFixed(0) || "-"
                      }}</span
                    >
                    <span class="mini-score" title="Trustworthiness"
                      >T:
                      {{ item.trustworthiness_score?.toFixed(0) || "-" }}</span
                    >
                  </div>
                  <el-progress
                    :percentage="item.overall_score"
                    :show-text="false"
                    :stroke-width="4"
                    :color="getDimColor(item.overall_score)"
                  />
                </div>
                <div class="checklist-footer">
                  <span class="checklist-time">
                    <el-icon><Clock /></el-icon>
                    {{ formatTime(item.updated_at || item.created_at) }}
                  </span>
                  <el-button
                    size="small"
                    text
                    type="danger"
                    @click.stop="handleDelete(item.id)"
                  >
                    删除
                  </el-button>
                </div>
              </el-card>
            </div>

            <!-- 加载态 -->
            <div v-else-if="loadingChecklists" class="loading-state">
              <el-icon class="is-loading" :size="24"><Loading /></el-icon>
              <span>加载中...</span>
            </div>

            <!-- 空态 -->
            <el-empty
              v-else
              description="暂无清单，点击「新建检测」创建"
              :image-size="80"
            />

            <!-- 分页 -->
            <div v-if="totalItems > pageSize" class="pagination-wrapper">
              <el-pagination
                v-model:current-page="currentPage"
                :page-size="pageSize"
                :total="totalItems"
                layout="prev, pager, next"
                @current-change="loadChecklists"
              />
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, watch, onUnmounted } from "vue";
import {
  Checked,
  QuestionFilled,
  FolderAdd,
  Loading,
  Search,
  Clock,
  InfoFilled,
} from "@element-plus/icons-vue";
import PageHeader from "@/components/PageHeader.vue";
import {
  analyzeEEAT,
  listChecklists,
  createChecklist,
  deleteChecklist,
  type EEATAnalysis,
  type EEATChecklist,
  type AnalyzeParams,
} from "@/api/modules/geoEeat";
import { ElMessage, ElMessageBox } from "element-plus";
import { useRouter, useRoute } from "vue-router";

const router = useRouter();
const route = useRoute();

// Tab 状态
const activeTab = ref("analyze");

// 表单状态
const form = reactive({
  title: "",
  url: "",
  html: "",
  content: "",
  metadata: {
    author: "",
    author_bio: "",
    publish_date: "",
    organization: "",
  },
});

// 分析状态
const analyzing = ref(false);
const analysisResult = ref<EEATAnalysis | null>(null);
const savedChecklistId = ref<number | null>(null);
const doneCount = ref(0);
const totalItems = ref(0);

// 清单列表状态
const loadingChecklists = ref(true);
const checklists = ref<EEATChecklist[]>([]);
const searchQuery = ref("");
const filterSource = ref("");
const currentPage = ref(1);
const pageSize = ref(12);

// 合并建议（去重 + 优先级排序）
//
// C-G5：E-E-A-T 建议里 experience 维度会重复出现同一条建议（后端四个维度各自
// 产出 suggestions，experience 条目在两个维度里都挂了一份）。这里按
// 「维度 + 标题 + 动作」归一化签名去重，并保留首次出现的那条（顺序稳定）。
const suggestions = computed(() => {
  if (!analysisResult.value) return [];
  const all: Array<{
    dimension: string;
    priority: string;
    title: string;
    action: string;
    example?: string;
  }> = [];
  for (const [dimKey, dim] of Object.entries(analysisResult.value.dimensions)) {
    for (const s of dim?.suggestions ?? []) {
      // 用维度内实际归属补齐 dimension，便于签名区分「同文案不同维度」
      all.push({
        ...s,
        dimension: (s as { dimension?: string }).dimension || dimKey,
      });
    }
  }

  // 归一化签名：只看「标题 + 动作」，**不含维度**。
  //
  // 缺陷形态是：同一条 experience 建议同时挂在 experience 与另一个维度下，
  // 界面上就出现两行一模一样的「Experience 经验 / <同一句建议>」。
  // 若把维度并入签名，这种重复就判不出来，所以这里刻意不包含维度。
  // 展示维度取首次出现的那条，避免同一建议在列表里重复占位。
  const signatureOf = (s: { title: string; action: string }) =>
    `${s.title}|${s.action}`
      .replace(/[\s，,。.、：:；;！!？?（）()【】]+/g, "")
      .toLowerCase();

  const seen = new Set<string>();
  const deduped = all.filter((s) => {
    const sig = signatureOf(s);
    if (seen.has(sig)) return false;
    seen.add(sig);
    return true;
  });

  // 按优先级排序
  const priorityOrder: Record<string, number> = { high: 0, medium: 1, low: 2 };
  return deduped
    .sort(
      (a, b) =>
        (priorityOrder[a.priority] ?? 3) - (priorityOrder[b.priority] ?? 3),
    )
    .slice(0, 6);
});

// 维度标签映射
function getDimensionLabel(key: string): string {
  const labels: Record<string, string> = {
    experience: "Experience 经验",
    expertise: "Expertise 专业",
    authoritativeness: "Authoritativeness 权威",
    trustworthiness: "Trustworthiness 可信",
  };
  return labels[key] || key;
}

// 等级类型映射
function getLevelType(level: string): string {
  if (level.includes("High")) return "success";
  if (level.includes("Medium")) return "warning";
  return "info";
}

// 评分颜色
function getDimColor(score: number): string {
  if (score >= 80) return "var(--el-color-success)";
  if (score >= 60) return "var(--el-color-warning)";
  return "var(--el-color-danger)";
}

// 等级标签颜色
function getGradeType(grade: string): string {
  if (grade.startsWith("A")) return "success";
  if (grade.startsWith("B")) return "warning";
  if (grade.startsWith("C")) return "info";
  return "danger";
}

// 分数样式类
function getScoreClass(score: number): string {
  if (score >= 80) return "score-high";
  if (score >= 60) return "score-medium";
  return "score-low";
}

// 优先级类型
function getPriorityType(priority: string): string {
  if (priority === "high") return "danger";
  if (priority === "medium") return "warning";
  return "info";
}

// 重置表单
function resetForm() {
  form.title = "";
  form.url = "";
  form.html = "";
  form.content = "";
  form.metadata = {
    author: "",
    author_bio: "",
    publish_date: "",
    organization: "",
  };
  analysisResult.value = null;
  savedChecklistId.value = null;
}

// 执行检测
async function handleAnalyze() {
  if (!form.content.trim()) {
    ElMessage.warning("请输入待检测内容");
    return;
  }

  analyzing.value = true;
  analysisResult.value = null;
  savedChecklistId.value = null;

  try {
    const params: AnalyzeParams = {
      content: form.content,
      title: form.title || undefined,
      url: form.url || undefined,
      html: form.html.trim() || undefined,
    };
    if (
      form.metadata.author ||
      form.metadata.author_bio ||
      form.metadata.publish_date ||
      form.metadata.organization
    ) {
      params.metadata = { ...form.metadata };
    }

    analysisResult.value = await analyzeEEAT(params);
  } catch (error: any) {
    console.error("E-E-A-T 检测失败:", error);
    ElMessage.error(error?.message || "检测失败，请重试");
  } finally {
    analyzing.value = false;
  }
}

// 保存到清单
async function handleCreateChecklist() {
  if (!form.content.trim()) {
    ElMessage.warning("请输入待检测内容");
    return;
  }

  try {
    const params: AnalyzeParams & { source?: string } = {
      content: form.content,
      title: form.title || undefined,
      url: form.url || undefined,
      source: "manual",
    };
    if (
      form.metadata.author ||
      form.metadata.author_bio ||
      form.metadata.publish_date ||
      form.metadata.organization
    ) {
      params.metadata = { ...form.metadata };
    }

    const result = await createChecklist(params);
    savedChecklistId.value = result.id;
    doneCount.value = result.done_count;
    totalItems.value = result.total_items;
    ElMessage.success("已保存到清单");
  } catch (error: any) {
    console.error("保存清单失败:", error);
    ElMessage.error(error?.message || "保存失败，请重试");
  }
}

// 跳转到清单视图
function goToMyChecklists() {
  activeTab.value = "checklists";
}

// 查看清单详情
function openChecklist(id: number) {
  router.push({ path: "/geo/eeat/checklist", query: { id: String(id) } });
}

// 查看清单
function viewChecklist() {
  if (savedChecklistId.value) {
    openChecklist(savedChecklistId.value);
  }
}

// 搜索防抖
let searchTimer: ReturnType<typeof setTimeout> | null = null;
function handleSearch() {
  if (searchTimer) clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    currentPage.value = 1;
    loadChecklists();
  }, 300);
}

// 加载清单列表
async function loadChecklists() {
  loadingChecklists.value = true;
  try {
    const result = await listChecklists({
      page: currentPage.value,
      page_size: pageSize.value,
      q: searchQuery.value || undefined,
    });
    let items = result.items;
    if (filterSource.value) {
      items = items.filter((i) => i.source === filterSource.value);
    }
    checklists.value = items;
    totalItems.value = result.total;
  } catch (error: any) {
    console.error("加载清单失败:", error);
    ElMessage.error(error?.message || "加载失败");
  } finally {
    loadingChecklists.value = false;
  }
}

// 删除清单
async function handleDelete(id: number) {
  try {
    await ElMessageBox.confirm("确定要删除这条清单吗？", "删除确认", {
      confirmButtonText: "删除",
      cancelButtonText: "取消",
      type: "warning",
    });
    await deleteChecklist(id);
    ElMessage.success("已删除");
    loadChecklists();
  } catch (error: any) {
    if (error !== "cancel") {
      console.error("删除失败:", error);
      ElMessage.error("删除失败");
    }
  }
}

// 格式化时间
function formatTime(time?: string): string {
  if (!time) return "-";
  const date = new Date(time);
  return date.toLocaleDateString("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

// Tab 切换时加载清单
watch(activeTab, (tab) => {
  if (tab === "checklists") {
    loadChecklists();
  }
});
onUnmounted(() => {
  if (searchTimer) clearTimeout(searchTimer);
});

onMounted(() => {
  // 接收来自 GEOOptimize 的预填内容
  const { content, title } = route.query;
  if (content && typeof content === "string") {
    form.content = content;
  }
  if (title && typeof title === "string") {
    form.title = title;
  }
});
</script>

<style scoped lang="scss">
.eeat-checklist-page {
  min-height: 100vh;
  padding: 0;
  box-sizing: border-box;
}

.checklist-container {
  max-width: none;
  margin: 0;
  padding: 0;
}

/* 说明文字 */
.eeat-notice {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 12px;
  margin-bottom: 16px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm);
  font-size: 12px;
  color: var(--el-text-color-secondary);

  .el-icon {
    color: var(--el-color-warning);
  }
}

.main-tabs {
  :deep(.el-tabs__header) {
    margin-bottom: 16px;
  }
}

/* 分析布局：左右分栏 */
.analyze-layout {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  align-items: start;
}

.input-panel,
.result-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
  /* C-G3：结果区高度由内容决定，不再撑出半屏空白 */
  min-height: 0;
}

/*
 * C-G3：右栏必须自己撑满行高。
 *
 * Why 不能只给 `.result-empty { flex: 1 }`：`.analyze-layout` 是 grid 且
 * `align-items: start`，右栏被收缩到**内容高度**，`flex: 1` 撑的是一个
 * 已经被压扁的容器 ⇒ 空态仍只占上半部，下半屏照样是空白（原始缺陷形态未变）。
 * 这里用 `align-self: stretch` 覆盖容器的 start，让右栏跟随行高，
 * 空态块的 `flex: 1` 才真正把引导区居中铺满。
 */
.result-panel {
  align-self: stretch;
}

.input-card,
.result-card,
.checklist-card {
  :deep(.el-card__header) {
    padding: 12px 16px;
    border-bottom: 1px solid var(--el-border-color-lighter);
  }
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}

.metadata-collapse {
  margin-bottom: 12px;

  :deep(.el-collapse-item__header) {
    font-size: 13px;
    color: var(--el-text-color-regular);
  }
}

.action-buttons {
  display: flex;
  gap: 8px;
  margin-top: 16px;
}

/* 结果区 */
.result-loading,
.result-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 300px;
  gap: 12px;
  color: var(--el-text-color-secondary);
}

/* C-G3：空态撑满结果栏（.result-panel 是 grid 拉伸的 flex 列），
   把原先「空态挤在上半部 + 下半屏空白」变成居中的引导区 */
.result-empty {
  flex: 1;
}

.result-empty__steps {
  margin: 0;
  padding-left: 20px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 13px;
  line-height: 1.6;
  color: var(--el-text-color-regular);
  text-align: left;
  max-width: 520px;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}

/* 总分圆圈 */
.overall-score {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 20px;
  padding: 16px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-md);
}

.score-circle {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border: 4px solid;

  &.score-high {
    border-color: var(--el-color-success);
    .score-value {
      color: var(--el-color-success);
    }
  }

  &.score-medium {
    border-color: var(--el-color-warning);
    .score-value {
      color: var(--el-color-warning);
    }
  }

  &.score-low {
    border-color: var(--el-color-danger);
    .score-value {
      color: var(--el-color-danger);
    }
  }
}

.score-value {
  font-size: 24px;
  font-weight: 700;
  line-height: 1;
}

.score-unit {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.score-info {
  .score-label {
    font-size: 14px;
    font-weight: 600;
    margin-bottom: 4px;
  }

  .score-engine {
    font-size: 12px;
    color: var(--el-text-color-secondary);
  }
}

/* 四维度网格 */
.dimensions-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
  margin-bottom: 20px;
}

.dimension-card {
  padding: 12px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm);
  border-left: 3px solid;

  &.dimension-experience {
    border-left-color: #409eff;
  }
  &.dimension-expertise {
    border-left-color: #67c23a;
  }
  &.dimension-authoritativeness {
    border-left-color: #e6a23c;
  }
  &.dimension-trustworthiness {
    border-left-color: #f56c6c;
  }
}

.dim-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.dim-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.dim-score {
  font-size: 22px;
  font-weight: 700;
  margin-bottom: 6px;
}

.dim-evidence {
  margin-top: 6px;
  font-size: 11px;
  color: var(--el-text-color-secondary);

  .evidence-label {
    font-weight: 600;
  }

  .evidence-text {
    display: block;
    margin-top: 2px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

/* 建议区 */
.suggestions-section {
  h4 {
    font-size: 13px;
    font-weight: 600;
    margin-bottom: 10px;
  }
}

.suggestion-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.suggestion-item {
  display: flex;
  gap: 8px;
  padding: 10px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm);

  &.priority-high {
    border-left: 3px solid var(--el-color-danger);
  }

  &.priority-medium {
    border-left: 3px solid var(--el-color-warning);
  }
}

.suggestion-content {
  flex: 1;
}

.suggestion-title {
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 2px;
}

.suggestion-action {
  font-size: 12px;
  color: var(--el-text-color-regular);
}

.suggestion-example {
  font-size: 11px;
  color: var(--el-text-color-secondary);
  margin-top: 4px;
  padding: 4px 6px;
  background: var(--el-bg-color);
  border-radius: 4px;
}

/* 声明 */
.disclaimer {
  margin-top: 16px;
  padding: 10px;
  font-size: 11px;
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color-lighter);
  border-radius: var(--radius-sm);
}

/* JSON-LD 机构/作者信号 */
.jsonld-signals {
  margin-top: 16px;

  h4 {
    font-size: 13px;
    font-weight: 600;
    color: var(--el-text-color-primary);
    margin: 0 0 8px;
  }
}

.signals-body {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.signal-group-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--el-text-color-regular);
  margin-bottom: 4px;
}

.signal-item {
  padding: 8px 10px;
  background: var(--el-fill-color-lighter);
  border-radius: var(--radius-sm);
  margin-bottom: 6px;
}

.signal-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.signal-field {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-top: 2px;
  word-break: break-all;
}

.signals-empty {
  padding: 10px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color-lighter);
  border-radius: var(--radius-sm);
}

.signals-reason {
  color: var(--el-text-color-placeholder);
}

.signals-note {
  margin-top: 8px;
  font-size: 11px;
  color: var(--el-text-color-placeholder);
}

/* 清单进度 */
.checklist-progress {
  margin-bottom: 12px;

  span {
    display: block;
    font-size: 12px;
    color: var(--el-text-color-secondary);
    margin-bottom: 6px;
  }
}

.checklist-actions {
  display: flex;
  gap: 8px;
}

/* 我的清单 Tab */
.filter-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

.checklist-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 12px;
}

.checklist-item {
  cursor: pointer;
  transition: transform 0.15s;

  &:hover {
    transform: translateY(-2px);
  }
}

.checklist-item-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 8px;
}

.checklist-title {
  font-size: 13px;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.checklist-meta {
  font-size: 11px;
  color: var(--el-text-color-secondary);
  margin-bottom: 8px;

  .meta-url,
  .meta-source {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

.score-preview {
  margin-bottom: 8px;
}

.mini-scores {
  display: flex;
  gap: 8px;
  margin-bottom: 4px;
}

.mini-score {
  font-size: 11px;
  font-weight: 600;
  color: var(--el-text-color-secondary);
}

.checklist-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.checklist-time {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: var(--el-text-color-secondary);
}

.loading-state {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 200px;
  color: var(--el-text-color-secondary);
}

.pagination-wrapper {
  display: flex;
  justify-content: center;
  margin-top: 16px;
}

/* 响应式 */
@media (max-width: 1024px) {
  .analyze-layout {
    grid-template-columns: 1fr;
  }

  .dimensions-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .checklist-grid {
    grid-template-columns: 1fr;
  }
}

/* C-G3：空态收敛 —— 引导文案随空态一起给出，避免大片留白 */
.empty-guide {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-width: 460px;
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
