<template>
  <div class="geo-optimize page-background">
    <div class="page-track page-track--wide">
      <div class="geo-optimize-container">
        <div class="main-content-area">
          <PageHeader
            title="GEO 内容优化"
            subtitle="基于 GEO 分析的智能优化建议，支持本地分析和 AI 辅助优化"
            :stats="headerStats"
            :compact="true"
          />
        </div>

        <!-- 主内容区域 -->
        <div class="main-content">
          <!-- 左侧：输入区域 -->
          <div class="input-section">
            <el-card class="input-card" shadow="never">
              <el-form :model="form" label-position="top">
                <el-form-item label="标题（可选）">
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
                <el-form-item label="内容文本">
                  <el-input
                    v-model="form.content"
                    type="textarea"
                    :rows="10"
                    placeholder="粘贴或输入要优化的内容文本..."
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
                <el-form-item label="目标平台（可选）">
                  <el-select
                    v-model="form.targetPlatform"
                    placeholder="不指定则优化通用适配"
                    clearable
                    style="width: 100%"
                  >
                    <el-option
                      v-for="p in geoStore.platforms"
                      :key="p.id"
                      :label="`${p.name} (${p.provider})`"
                      :value="p.id"
                    />
                  </el-select>
                </el-form-item>
                <el-form-item label="优化模式">
                  <el-radio-group v-model="form.mode" size="default">
                    <el-radio-button value="local">
                      <el-icon><Document /></el-icon>
                      本地分析
                    </el-radio-button>
                    <el-radio-button value="ai">
                      <el-icon><MagicStick /></el-icon>
                      AI 优化
                    </el-radio-button>
                  </el-radio-group>
                  <div class="mode-hint">
                    <span v-if="form.mode === 'local'"
                      >无需 AI API，快速生成优化建议</span
                    >
                    <span v-else
                      >使用 AI 模型生成优化后的内容（需要配置 API）</span
                    >
                  </div>
                </el-form-item>
                <el-form-item>
                  <el-switch
                    v-model="form.enableEnhancement"
                    active-text="启用增强分析"
                    inactive-text="精简模式"
                    inline-prompt
                  />
                  <div class="mode-hint">
                    <span
                      >增强分析包含
                      E-E-A-T、Schema、权威性、时效性、语义关键词、多媒体适配等深度评估</span
                    >
                  </div>
                </el-form-item>
                <el-form-item>
                  <el-button
                    type="primary"
                    :loading="loading"
                    :disabled="!form.content.trim()"
                    @click="handleOptimize"
                  >
                    <el-icon><MagicStick /></el-icon>
                    {{ form.mode === "ai" ? "AI 优化" : "分析优化建议" }}
                  </el-button>
                  <el-button @click="handleReset">重置</el-button>
                </el-form-item>
                <el-form-item>
                  <el-button
                    type="warning"
                    plain
                    :loading="marketingChecking"
                    :disabled="!form.content.trim()"
                    @click="handleMarketingCheck"
                  >
                    <el-icon><DataAnalysis /></el-icon>
                    营销转化质检
                  </el-button>
                  <div class="mode-hint">
                    <span
                      >营销转化分 = 人读了会行动；与 GEO 分（被 AI
                      引用）并列展示，互不混淆</span
                    >
                  </div>
                </el-form-item>
              </el-form>
            </el-card>
          </div>

          <!-- 右侧：结果区域 -->
          <div class="result-section">
            <!-- 骨架屏 -->
            <SkeletonGrid
              v-if="loading && !result"
              :count="3"
              :columns="2"
              :lines="3"
              show-header
            />

            <!-- 空状态 -->
            <el-empty
              v-else-if="!result"
              description="输入内容后点击优化按钮查看结果"
            />

            <!-- 优化结果 -->
            <div v-else class="result-grid">
              <!-- 得分对比卡片 -->
              <GEOScoreComparisonCard :result="result" />

              <!-- AI 优化内容 -->
              <el-card
                v-if="form.mode === 'ai' && aiResult?.optimized_content"
                class="content-card"
                shadow="hover"
              >
                <template #header>
                  <div class="card-header">
                    <span class="card-title">AI 优化后内容</span>
                    <div class="card-actions">
                      <el-tag v-if="aiResult?.model" type="info" size="small">
                        {{ aiResult.model }}
                      </el-tag>
                      <el-tag
                        v-if="aiResult?.tokens_used"
                        type="info"
                        size="small"
                      >
                        {{ aiResult.tokens_used }} tokens
                      </el-tag>
                    </div>
                  </div>
                </template>
                <div class="optimized-content">
                  <pre>{{ aiResult.optimized_content }}</pre>
                </div>
                <div class="content-actions">
                  <el-button type="primary" @click="copyContent">
                    <el-icon><DocumentCopy /></el-icon>
                    复制内容
                  </el-button>
                  <el-button @click="viewFullAnalysis">
                    <el-icon><View /></el-icon>
                    查看完整分析
                  </el-button>
                </div>
              </el-card>

              <!-- 优化建议卡片 -->
              <el-card class="suggestions-card" shadow="hover">
                <template #header>
                  <div class="card-header">
                    <span class="card-title">优化建议</span>
                    <el-tag type="info" size="small">
                      {{ result.suggestions?.length || 0 }} 条建议
                    </el-tag>
                  </div>
                </template>
                <div class="suggestions-list">
                  <el-collapse v-if="result.suggestions?.length" accordion>
                    <el-collapse-item
                      v-for="(s, idx) in result.suggestions"
                      :key="idx"
                      :title="`[${s.priority.toUpperCase()}] ${s.title}`"
                    >
                      <template #title>
                        <div class="suggestion-title">
                          <el-tag :type="priorityType(s.priority)" size="small">
                            {{ s.priority.toUpperCase() }}
                          </el-tag>
                          <span class="suggestion-title-text">{{
                            s.title
                          }}</span>
                        </div>
                      </template>
                      <div class="suggestion-content">
                        <p class="suggestion-desc">{{ s.description }}</p>
                        <el-divider />
                        <p class="suggestion-action">
                          <el-icon><Pointer /></el-icon>
                          <strong>操作建议：</strong>{{ s.action }}
                        </p>
                        <p v-if="s.example" class="suggestion-example">
                          <el-icon><Document /></el-icon>
                          <strong>示例：</strong>
                          <code>{{ s.example }}</code>
                        </p>
                      </div>
                    </el-collapse-item>
                  </el-collapse>
                  <el-empty v-else description="暂无优化建议" />
                </div>
              </el-card>

              <!-- 优化前后对比卡片 -->
              <el-card class="comparison-card" shadow="hover">
                <template #header>
                  <div class="card-header">
                    <span class="card-title">优化前后对比</span>
                  </div>
                </template>
                <div class="comparison-grid">
                  <div
                    v-for="(item, key) in result.before_after"
                    :key="key"
                    class="comparison-item"
                  >
                    <div class="comparison-header">
                      <span class="comparison-label">{{
                        categoryLabel(key)
                      }}</span>
                      <span class="comparison-change">
                        {{ item.before }} → {{ item.after }}
                      </span>
                    </div>
                    <el-progress
                      :percentage="item.after"
                      :color="progressColor(item.after)"
                      :stroke-width="8"
                    />
                    <div class="comparison-action">{{ item.key_action }}</div>
                  </div>
                </div>
              </el-card>

              <!-- 平台特定建议 -->
              <el-card
                v-if="result.platform_specific"
                class="platform-card"
                shadow="hover"
              >
                <template #header>
                  <div class="card-header">
                    <span class="card-title">
                      {{ result.platform_specific.platform_name }} 平台特定建议
                    </span>
                  </div>
                </template>
                <div class="platform-tips">
                  <div
                    v-for="(tip, idx) in result.platform_specific.tips"
                    :key="idx"
                    class="platform-tip"
                  >
                    <el-icon><Check /></el-icon>
                    {{ tip }}
                  </div>
                </div>
                <el-divider />
                <div class="priority-fixes">
                  <div class="fixes-title">优先修复项：</div>
                  <el-tag
                    v-for="(fix, idx) in result.platform_specific
                      .priority_fixes"
                    :key="idx"
                    type="warning"
                    size="small"
                    class="fix-tag"
                  >
                    {{ fix }}
                  </el-tag>
                </div>
              </el-card>

              <!-- ===================== 增强分析区域 ===================== -->

              <!-- E-E-A-T 分析卡片 -->
              <el-card
                v-if="enhancement?.eeat"
                class="eeat-card"
                shadow="hover"
              >
                <template #header>
                  <div class="card-header">
                    <span class="card-title">E-E-A-T 评估</span>
                    <el-tag
                      :style="{
                        background: eeatGradeColor,
                        borderColor: eeatGradeColor,
                      }"
                      size="small"
                    >
                      等级 {{ enhancement.eeat.grade }}
                    </el-tag>
                  </div>
                </template>
                <div class="eeat-content">
                  <!-- 四维度雷达图（用列表代替） -->
                  <div class="eeat-grid">
                    <div
                      v-for="dim in [
                        {
                          key: 'experience',
                          label: '经验性',
                          desc: '真实实践经验',
                        },
                        {
                          key: 'expertise',
                          label: '专业性',
                          desc: '领域专业知识',
                        },
                        {
                          key: 'authoritativeness',
                          label: '权威性',
                          desc: '权威来源支持',
                        },
                        {
                          key: 'trustworthiness',
                          label: '可信度',
                          desc: '内容可信程度',
                        },
                      ]"
                      :key="dim.key"
                      class="eeat-dim"
                    >
                      <div class="eeat-dim-header">
                        <span class="eeat-dim-label">{{ dim.label }}</span>
                        <span
                          class="eeat-dim-score"
                          :style="{
                            color: progressColor(
                              enhancement.eeat[dim.key]?.score ?? 0,
                            ),
                          }"
                        >
                          {{ enhancement.eeat[dim.key]?.score ?? 0 }}
                        </span>
                      </div>
                      <el-progress
                        :percentage="enhancement.eeat[dim.key]?.score ?? 0"
                        :color="
                          progressColor(enhancement.eeat[dim.key]?.score ?? 0)
                        "
                        :stroke-width="6"
                        :show-text="false"
                      />
                      <div class="eeat-dim-desc">{{ dim.desc }}</div>
                    </div>
                  </div>
                  <el-divider />
                  <div class="eeat-summary">
                    <p class="eeat-summary-text">
                      {{ enhancement.eeat.summary }}
                    </p>
                  </div>
                  <div class="eeat-actions">
                    <el-button
                      type="primary"
                      plain
                      size="small"
                      @click="convertToChecklist"
                    >
                      <el-icon><List /></el-icon>
                      转为清单
                    </el-button>
                  </div>
                </div>
              </el-card>

              <!-- Schema 建议卡片 -->
              <el-card
                v-if="enhancement?.schema?.suggestions?.length"
                class="schema-card"
                shadow="hover"
              >
                <template #header>
                  <div class="card-header">
                    <span class="card-title">Schema 结构化数据建议</span>
                    <el-button
                      type="primary"
                      size="small"
                      @click="openSchemaGenerator"
                    >
                      <el-icon><MagicStick /></el-icon>
                      用生成器生成
                    </el-button>
                  </div>
                </template>
                <div class="schema-list">
                  <div
                    v-for="(s, idx) in enhancement.schema.suggestions"
                    :key="idx"
                    class="schema-item"
                  >
                    <el-tag
                      :color="schemaTypeColor(s.schema_type)"
                      size="small"
                      class="schema-type-tag"
                    >
                      {{ s.schema_type }}
                    </el-tag>
                    <div class="schema-action">
                      <span class="schema-action-text">{{ s.action }}</span>
                      <code class="schema-example">{{ s.example }}</code>
                    </div>
                  </div>
                </div>
              </el-card>

              <!-- 权威性 + 时效性 双栏 -->
              <div
                v-if="enhancement?.authority || enhancement?.timeliness"
                class="enhancement-row"
              >
                <!-- 权威性来源 -->
                <el-card
                  v-if="enhancement?.authority"
                  class="authority-card"
                  shadow="hover"
                >
                  <template #header>
                    <div class="card-header">
                      <span class="card-title">权威性评估</span>
                      <el-tag
                        :style="{
                          background: authorityGradeColor,
                          borderColor: authorityGradeColor,
                        }"
                        size="small"
                      >
                        {{ enhancement.authority.grade }}
                      </el-tag>
                    </div>
                  </template>
                  <div class="authority-content">
                    <div class="authority-score">
                      <span
                        class="score-num"
                        :style="{ color: authorityGradeColor }"
                      >
                        {{ enhancement.authority.overall_score }}
                      </span>
                      <span class="score-label">分</span>
                    </div>
                    <div class="authority-sources">
                      <div class="sources-title">检测到的来源：</div>
                      <div
                        v-for="(src, idx) in (
                          enhancement.authority.sources || []
                        ).slice(0, 3)"
                        :key="idx"
                        class="source-item"
                      >
                        <el-tag size="small" type="info">
                          {{ src.source_type }}
                        </el-tag>
                        <span class="source-text"
                          >{{ src.text?.slice(0, 40) }}...</span
                        >
                      </div>
                    </div>
                    <div
                      v-if="enhancement.authority.recommendations?.length"
                      class="authority-recs"
                    >
                      <div class="recs-title">提升建议：</div>
                      <div
                        v-for="(r, idx) in (
                          enhancement.authority.recommendations || []
                        ).slice(0, 2)"
                        :key="idx"
                        class="rec-item"
                      >
                        {{ r.action }}
                      </div>
                    </div>
                  </div>
                </el-card>

                <!-- 时效性检测 -->
                <el-card
                  v-if="enhancement?.timeliness"
                  class="timeliness-card"
                  shadow="hover"
                >
                  <template #header>
                    <div class="card-header">
                      <span class="card-title">时效性检测</span>
                      <el-tag :color="timelinessColor" size="small">
                        {{ timelinessLabel }}
                      </el-tag>
                    </div>
                  </template>
                  <div class="timeliness-content">
                    <div class="timeliness-score">
                      <span
                        class="score-num"
                        :style="{ color: timelinessColor }"
                      >
                        {{ enhancement.timeliness.score }}
                      </span>
                      <span class="score-label">分</span>
                    </div>
                    <div
                      v-for="(d, idx) in (
                        enhancement.timeliness.dated_references || []
                      ).slice(0, 3)"
                      :key="idx"
                      class="dated-item"
                    >
                      <el-tag
                        :type="d.issue_level === 'warning' ? 'warning' : 'info'"
                        size="small"
                      >
                        {{ d.date }}
                      </el-tag>
                      <span class="dated-age">约 {{ d.age_years }} 年前</span>
                    </div>
                    <div
                      v-if="enhancement.timeliness.update_suggestions?.length"
                      class="timeliness-suggestions"
                    >
                      <div
                        v-for="(s, idx) in (
                          enhancement.timeliness.update_suggestions || []
                        ).slice(0, 2)"
                        :key="idx"
                        class="timeliness-suggestion"
                      >
                        <el-icon><InfoFilled /></el-icon>
                        {{ typeof s === "string" ? s : (s as any).suggestion }}
                      </div>
                    </div>
                  </div>
                </el-card>
              </div>

              <!-- 语义关键词 + 多媒体 双栏 -->
              <div
                v-if="enhancement?.semantic_keywords || enhancement?.multimedia"
                class="enhancement-row"
              >
                <!-- 语义关键词 -->
                <el-card
                  v-if="enhancement?.semantic_keywords"
                  class="semantic-card"
                  shadow="hover"
                >
                  <template #header>
                    <div class="card-header">
                      <span class="card-title">语义关键词覆盖</span>
                      <el-tag type="info" size="small">
                        {{
                          (
                            (enhancement.semantic_keywords.semantic_coverage ||
                              0) * 100
                          ).toFixed(0)
                        }}% 覆盖
                      </el-tag>
                    </div>
                  </template>
                  <div class="semantic-content">
                    <el-progress
                      :percentage="
                        (enhancement.semantic_keywords.semantic_coverage || 0) *
                        100
                      "
                      :color="
                        progressColor(
                          (enhancement.semantic_keywords.semantic_coverage ||
                            0) * 100,
                        )
                      "
                      :stroke-width="10"
                    />
                    <div
                      v-if="enhancement.semantic_keywords.semantic_gaps?.length"
                      class="semantic-gaps"
                    >
                      <div class="gaps-title">语义空白：</div>
                      <div class="gaps-tags">
                        <el-tag
                          v-for="(gap, idx) in (
                            enhancement.semantic_keywords.semantic_gaps || []
                          ).slice(0, 6)"
                          :key="idx"
                          size="small"
                          type="warning"
                          class="gap-tag"
                        >
                          {{
                            typeof gap === "string" ? gap : (gap as any).aspect
                          }}
                        </el-tag>
                      </div>
                    </div>
                    <div
                      v-if="
                        enhancement.semantic_keywords.over_optimization_risks
                          ?.length
                      "
                      class="semantic-risks"
                    >
                      <el-tag type="danger" size="small">
                        ⚠️ 检测到过度优化风险
                      </el-tag>
                    </div>
                  </div>
                </el-card>

                <!-- 多媒体适配 -->
                <el-card
                  v-if="enhancement?.multimedia"
                  class="multimedia-card"
                  shadow="hover"
                >
                  <template #header>
                    <div class="card-header">
                      <span class="card-title">多媒体适配</span>
                      <el-tag
                        :color="
                          progressColor(
                            enhancement.multimedia.overall_score || 0,
                          )
                        "
                        size="small"
                      >
                        {{ enhancement.multimedia.overall_score }} 分
                      </el-tag>
                    </div>
                  </template>
                  <div class="multimedia-content">
                    <div class="multimedia-scores">
                      <div class="mm-score-item">
                        <span class="mm-score-label">图片</span>
                        <el-progress
                          :percentage="enhancement.multimedia.image_score || 0"
                          :color="
                            progressColor(
                              enhancement.multimedia.image_score || 0,
                            )
                          "
                          :stroke-width="6"
                          :show-text="false"
                        />
                        <span class="mm-score-val">{{
                          enhancement.multimedia.image_score || 0
                        }}</span>
                      </div>
                      <div class="mm-score-item">
                        <span class="mm-score-label">视频</span>
                        <el-progress
                          :percentage="enhancement.multimedia.video_score || 0"
                          :color="
                            progressColor(
                              enhancement.multimedia.video_score || 0,
                            )
                          "
                          :stroke-width="6"
                          :show-text="false"
                        />
                        <span class="mm-score-val">{{
                          enhancement.multimedia.video_score || 0
                        }}</span>
                      </div>
                    </div>
                  </div>
                </el-card>
              </div>
            </div>
          </div>
        </div>
      </div>
      <!-- 营销转化质检弹窗 -->
      <el-dialog
        v-model="showMarketingDialog"
        title="营销转化质检结果"
        width="680px"
        top="6vh"
      >
        <MarketingScoreCard v-if="marketingResult" :result="marketingResult" />
        <el-empty
          v-else-if="!marketingChecking"
          description="暂无质检结果"
          :image-size="60"
        />
        <template #footer>
          <el-button @click="showMarketingDialog = false">关闭</el-button>
        </template>
      </el-dialog>

      <!-- 完整分析对话框 -->
      <el-dialog
        v-model="showAnalysisDialog"
        title="完整 GEO 分析报告"
        width="900px"
      >
        <div v-if="result?.analysis" class="full-analysis">
          <div class="analysis-section">
            <h4>实体识别分析</h4>
            <el-descriptions :column="2" border>
              <el-descriptions-item label="得分">
                {{ result.analysis.entity_score?.score || 0 }}
              </el-descriptions-item>
              <el-descriptions-item label="实体数量">
                {{ result.analysis.entity_score?.total_entities || 0 }}
              </el-descriptions-item>
            </el-descriptions>
          </div>
          <div class="analysis-section">
            <h4>引用友好度分析</h4>
            <el-descriptions :column="2" border>
              <el-descriptions-item label="得分">
                {{ result.analysis.citation_score?.score || 0 }}
              </el-descriptions-item>
              <el-descriptions-item label="FAQ 数量">
                {{ result.analysis.citation_score?.faq_count || 0 }}
              </el-descriptions-item>
              <el-descriptions-item label="数据引用">
                {{ result.analysis.citation_score?.data_references || 0 }}
              </el-descriptions-item>
              <el-descriptions-item label="来源标注">
                {{ result.analysis.citation_score?.source_annotations || 0 }}
              </el-descriptions-item>
            </el-descriptions>
          </div>
          <div class="analysis-section">
            <h4>结构化程度分析</h4>
            <el-descriptions :column="2" border>
              <el-descriptions-item label="得分">
                {{ result.analysis.structure_score?.score || 0 }}
              </el-descriptions-item>
              <el-descriptions-item label="段落数量">
                {{ result.analysis.structure_score?.paragraphs || 0 }}
              </el-descriptions-item>
              <el-descriptions-item label="H2 标题">
                {{ result.analysis.structure_score?.headings?.h2 || 0 }}
              </el-descriptions-item>
              <el-descriptions-item label="列表">
                {{ result.analysis.structure_score?.lists || 0 }}
              </el-descriptions-item>
            </el-descriptions>
          </div>
          <div class="analysis-section">
            <h4>可读性分析</h4>
            <el-descriptions :column="2" border>
              <el-descriptions-item label="得分">
                {{ result.analysis.readability_score?.score || 0 }}
              </el-descriptions-item>
              <el-descriptions-item label="内容字数">
                {{ result.analysis.readability_score?.word_count || 0 }}
              </el-descriptions-item>
              <el-descriptions-item label="平均句子长度">
                {{
                  result.analysis.readability_score?.avg_sentence_length || 0
                }}
              </el-descriptions-item>
            </el-descriptions>
          </div>
        </div>
        <template #footer>
          <el-button @click="showAnalysisDialog = false">关闭</el-button>
          <el-button type="primary" @click="copyAnalysis">复制报告</el-button>
        </template>
      </el-dialog>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { useWorkflowStore } from "@/stores/workflow";
import { ElMessage } from "element-plus";
import { useGeoStore } from "@/stores/geo";
import { geo, type GEOOptimizationResult } from "@/api/modules/geo";
import { marketing, type ConversionResult } from "@/api/modules/marketing";
import { useRouter, useRoute } from "vue-router";
import { tryTakeHandoff, putHandoff } from "@/utils/handoff";
import SkeletonGrid from "@/components/SkeletonGrid.vue";
import GEOScoreComparisonCard from "./components/GEOScoreComparisonCard.vue";
import MarketingScoreCard from "./components/MarketingScoreCard.vue";
import PageHeader from "@/components/PageHeader.vue";

const geoStore = useGeoStore();
const workflowStore = useWorkflowStore();
const router = useRouter();

// 页面头部统计
const headerStats = computed(() => [
  { value: geoStore.platforms.length, label: "支持平台", type: "primary" },
  {
    value: result.value?.optimized_score || "-",
    label: "预计优化后得分",
    type: "success",
  },
]);

// 表单数据
const form = ref({
  title: "",
  content: "",
  keywords: "",
  suggestions: "",
  targetPlatform: "",
  mode: "local" as "local" | "ai",
  enableEnhancement: true,
});

// 挂载时消费一次性主题草稿或 handoff，不触发优化请求
onMounted(() => {
  const route = useRoute();

  // B5 修复：?tab=schema 时重定向到独立 Schema 生成器页
  if (route.query.tab === "schema") {
    // 去掉 tab 参数后重定向
    const restQuery = { ...route.query };
    delete restQuery.tab;
    router.replace({ path: "/geo/schema", query: restQuery });
    return;
  }

  // F3: 优先消费 handoff 参数（从发布前清单跳转）
  const handoffKey = route.query.handoff as string | undefined;
  if (handoffKey) {
    const payload = tryTakeHandoff(handoffKey);
    if (payload) {
      form.value.title = payload.title || form.value.title;
      form.value.content = payload.content || form.value.content;
      // 不自动触发分析
      return;
    }
  }

  // 其次消费 workflowStore 的 seed（从 GEO Brief 转来）
  const seed = workflowStore.consumeTopicDraftSeed();
  if (seed) {
    form.value.title = seed.suggestedTitle || "";
    form.value.content = seed.generatedContent || seed.summary || "";
    form.value.keywords = (seed.keywords || []).join(", ");
    form.value.suggestions = (seed.geoSuggestions || []).join("\n");
    const platform = seed.sourceTopic?.platform;
    if (typeof platform === "string") {
      form.value.targetPlatform = platform;
    }
  }
});

// 状态
const loading = ref(false);
const result = ref<GEOOptimizationResult | null>(null);
const aiResult = ref<any>(null);
const showAnalysisDialog = ref(false);

// 营销转化质检状态
const showMarketingDialog = ref(false);
const marketingChecking = ref(false);
const marketingResult = ref<ConversionResult | null>(null);

// 营销转化质检处理（use_llm=false，纯规则引擎）
const handleMarketingCheck = async () => {
  if (!form.value.content.trim()) {
    ElMessage.warning("请输入内容");
    return;
  }
  showMarketingDialog.value = true;
  marketingChecking.value = true;
  marketingResult.value = null;
  try {
    const res = await marketing.qualityCheck({
      content: form.value.content,
      title: form.value.title || undefined,
      use_llm: false,
    });
    if (res?.success) {
      marketingResult.value = res.data as ConversionResult;
    } else {
      ElMessage.error(res?.message || "质检失败");
    }
  } catch (error: any) {
    console.error("营销质检失败:", error);
    ElMessage.error(
      error.response?.data?.detail || error.message || "质检失败，请重试",
    );
  } finally {
    marketingChecking.value = false;
  }
};

// 优化处理
const handleOptimize = async () => {
  if (!form.value.content.trim()) {
    ElMessage.warning("请输入内容");
    return;
  }

  loading.value = true;
  result.value = null;
  aiResult.value = null;

  try {
    const api = form.value.mode === "ai" ? geo.optimizeAI : geo.optimizeLocal;
    const response = await api({
      content: form.value.content,
      title: form.value.title,
      target_platform: form.value.targetPlatform || undefined,
      enable_enhancement: form.value.enableEnhancement,
    });

    if (response.success) {
      result.value = response.data as GEOOptimizationResult;

      if (form.value.mode === "ai") {
        aiResult.value = response.data as any;
      }

      ElMessage.success("优化分析完成");
    } else {
      ElMessage.error(response.message || "优化失败");
    }
  } catch (error: any) {
    console.error("优化失败:", error);
    ElMessage.error(
      error.response?.data?.detail || error.message || "优化失败，请重试",
    );
  } finally {
    loading.value = false;
  }
};

// 重置
const handleReset = () => {
  form.value = {
    title: "",
    content: "",
    keywords: "",
    suggestions: "",
    targetPlatform: "",
    mode: "local",
    enableEnhancement: true,
  };
  result.value = null;
  aiResult.value = null;
};

// 复制内容
const copyContent = async () => {
  if (aiResult.value?.optimized_content) {
    await navigator.clipboard.writeText(aiResult.value.optimized_content);
    ElMessage.success("内容已复制到剪贴板");
  }
};

// 查看完整分析
const viewFullAnalysis = () => {
  showAnalysisDialog.value = true;
};

// 复制分析报告
const copyAnalysis = async () => {
  if (result.value?.analysis) {
    const text = JSON.stringify(result.value.analysis, null, 2);
    await navigator.clipboard.writeText(text);
    ElMessage.success("分析报告已复制到剪贴板");
  }
};

// 转为清单：跳转到 E-E-A-T 清单页面并预填内容
const convertToChecklist = () => {
  const params = new URLSearchParams();
  if (form.value.content) {
    params.set("content", form.value.content);
  }
  if (form.value.title) {
    params.set("title", form.value.title);
  }
  router.push({ path: "/geo/eeat", query: Object.fromEntries(params) });
};

// 打开 Schema 生成器：从 GEOOptimize 优化结果跳转，预填当前分析的内容
const openSchemaGenerator = () => {
  const query: Record<string, string> = { source: "optimize" };
  if (form.value.title) {
    query.title = form.value.title;
  }
  if (form.value.content) {
    // 通过 handoff 传递正文（正文太长不适合放 URL query）
    const key = putHandoff({
      content: form.value.content,
      title: form.value.title,
      source: "geo_optimize",
    });
    query.handoff = key;
  }
  router.push({ path: "/geo/schema", query });
};

// 优先级类型
const priorityType = (priority: string) => {
  switch (priority) {
    case "high":
      return "danger";
    case "medium":
      return "warning";
    default:
      return "info";
  }
};

// 分类标签
const categoryLabel = (key: string) => {
  const labels: Record<string, string> = {
    entity: "实体识别",
    citation: "引用友好度",
    structure: "结构化程度",
    readability: "可读性",
  };
  return labels[key] || key;
};

// 进度条颜色
const progressColor = (percentage: number) => {
  if (percentage >= 80) return "#10b981";
  if (percentage >= 60) return "#f59e0b";
  return "#ef4444";
};

// 增强分析数据
const enhancement = computed(() => {
  return (result.value as GEOOptimizationResult)?.enhancement || null;
});

// E-E-A-T 等级颜色
const eeatGradeColor = computed(() => {
  const grade = enhancement.value?.eeat?.grade;
  const colors: Record<string, string> = {
    A: "#10b981",
    B: "#85ce61",
    C: "#f59e0b",
    D: "#ef4444",
    F: "#909399",
  };
  return colors[grade ?? "F"] ?? "#909399";
});

// 时效性状态颜色
const timelinessColor = computed(() => {
  const status = enhancement.value?.timeliness?.status;
  const colors: Record<string, string> = {
    fresh: "#10b981",
    aging: "#f59e0b",
    stale: "#f59e0b",
    outdated: "#ef4444",
    // unknown：内容无任何日期信号，无法判定时效（C-M2），用中性灰而非误判色
    unknown: "#909399",
  };
  return colors[status ?? "unknown"] ?? "#909399";
});

// 时效性状态中文（C-M2：技术字段名走文案映射，unknown/aging 补中文）
const timelinessLabel = computed(() => {
  const status = enhancement.value?.timeliness?.status;
  const labels: Record<string, string> = {
    fresh: "内容新鲜",
    aging: "部分内容开始过时",
    stale: "部分内容可能过时",
    outdated: "内容已过期",
    unknown: "无日期信号，无法判定",
  };
  return labels[status ?? "unknown"] ?? status;
});

// 权威性等级颜色
const authorityGradeColor = computed(() => {
  const grade = enhancement.value?.authority?.grade;
  const colors: Record<string, string> = {
    A: "#10b981",
    B: "#85ce61",
    C: "#f59e0b",
    D: "#ef4444",
    F: "#909399",
  };
  return colors[grade ?? "F"] ?? "#909399";
});

// Schema 建议标签颜色
const schemaTypeColor = (schemaType: string) => {
  const colors: Record<string, string> = {
    FAQPage: "#667eea",
    HowTo: "#11998e",
    Article: "#38ef7d",
    NewsArticle: "#f5576c",
    default: "#909399",
  };
  return colors[schemaType] ?? colors.default;
};
</script>

<style scoped>
.geo-optimize {
  min-height: 100vh;
  background: var(--bg-color);
}

.geo-optimize-container {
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

.input-section {
  position: sticky;
  top: 20px;
  height: fit-content;
}

.input-card {
  border-radius: var(--radius-md, 12px);
}

.mode-hint {
  font-size: 12px;
  color: var(--text-color-secondary);
  margin-top: 8px;
}

/* 结果区域 */
.result-section {
  min-height: 400px;
}

.result-grid {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 得分对比卡片 */
.score-card :deep(.el-card__header) {
  padding: 16px 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.score-comparison {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 40px;
  padding: 20px 0;
}

.score-before,
.score-after {
  text-align: center;
}

.score-label {
  font-size: 12px;
  color: var(--text-color-secondary);
  margin-bottom: 8px;
}

.score-value {
  font-size: 48px;
  font-weight: 700;
  line-height: 1.2;
}

.score-value.improvement {
  color: #10b981;
  position: relative;
}

.improvement-badge {
  position: absolute;
  top: -8px;
  right: -24px;
  font-size: 14px;
  font-weight: 500;
}

.score-grade {
  display: inline-block;
  padding: 4px 12px;
  border-radius: var(--radius-md, 12px);
  font-size: 14px;
  font-weight: 600;
  margin-top: 8px;
}

.grade-a {
  background: #10b981;
  color: white;
}

.grade-b {
  background: #85ce61;
  color: white;
}

.grade-c {
  background: #f59e0b;
  color: white;
}

.grade-d {
  background: #ef4444;
  color: white;
}

.grade-f {
  background: #909399;
  color: white;
}

.score-arrow {
  font-size: 24px;
  color: var(--text-color-secondary);
}

/* AI 优化内容卡片 */
.content-card :deep(.el-card__header) {
  background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
  color: white;
}

.optimized-content {
  background: var(--bg-color);
  border-radius: var(--radius-sm, 8px);
  padding: 16px;
  max-height: 400px;
  overflow-y: auto;
}

.optimized-content pre {
  white-space: pre-wrap;
  word-wrap: break-word;
  font-family: inherit;
  font-size: 14px;
  line-height: 1.6;
  margin: 0;
}

.content-actions {
  display: flex;
  gap: 12px;
  margin-top: 16px;
}

/* 优化建议卡片 */
.suggestions-card :deep(.el-card__header) {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
}

.suggestions-list {
  max-height: 500px;
  overflow-y: auto;
}

.suggestion-title {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
}

.suggestion-title-text {
  font-weight: 500;
}

.suggestion-content {
  padding: 12px 0;
}

.suggestion-desc {
  color: var(--text-color);
  line-height: 1.6;
  margin: 0;
}

.suggestion-action {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin: 12px 0 0;
  color: var(--text-color);
}

.suggestion-example {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin: 8px 0 0;
  color: var(--text-color-secondary);
}

.suggestion-example code {
  background: var(--bg-color);
  padding: 4px 8px;
  border-radius: var(--radius-xs, 4px);
  font-size: 12px;
}

/* 对比卡片 */
.comparison-card :deep(.el-card__header) {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: white;
}

.comparison-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
}

.comparison-item {
  padding: 12px;
  background: var(--bg-color);
  border-radius: var(--radius-sm, 8px);
}

.comparison-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.comparison-label {
  font-weight: 500;
}

.comparison-change {
  font-size: 12px;
  color: var(--text-color-secondary);
}

.comparison-action {
  font-size: 12px;
  color: var(--text-color-secondary);
  margin-top: 8px;
}

/* 平台特定建议卡片 */
.platform-card :deep(.el-card__header) {
  background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
  color: white;
}

.platform-tips {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.platform-tip {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--text-color);
}

.platform-tip .el-icon {
  color: #10b981;
}

.priority-fixes {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.fixes-title {
  font-weight: 500;
}

.fix-tag {
  margin: 0;
}

/* 完整分析对话框 */
.full-analysis {
  max-height: 600px;
  overflow-y: auto;
}

.analysis-section {
  margin-bottom: 24px;
}

.analysis-section h4 {
  margin: 0 0 12px;
  color: var(--text-color);
}

/* 响应式 */
@media (max-width: 1024px) {
  .main-content {
    grid-template-columns: 1fr;
  }

  .input-section {
    position: static;
  }

  .comparison-grid {
    grid-template-columns: 1fr;
  }

  .enhancement-row {
    grid-template-columns: 1fr !important;
  }
}

/* ===================== 增强分析卡片样式 ===================== */

/* E-E-A-T 卡片 */
.eeat-card :deep(.el-card__header) {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
}

.eeat-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
  margin-bottom: 12px;
}

.eeat-dim {
  background: var(--bg-color);
  border-radius: var(--radius-sm, 8px);
  padding: 12px;
}

.eeat-dim-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 6px;
}

.eeat-dim-label {
  font-weight: 600;
  font-size: 13px;
}

.eeat-dim-score {
  font-weight: 700;
  font-size: 14px;
}

.eeat-dim-desc {
  font-size: 11px;
  color: var(--text-color-secondary);
  margin-top: 4px;
}

.eeat-summary-text {
  color: var(--text-color);
  line-height: 1.6;
  margin: 0;
  font-size: 13px;
}

.eeat-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 12px;
}

/* Schema 建议卡片 */
.schema-card :deep(.el-card__header) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.schema-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.schema-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 10px;
  background: var(--bg-color);
  border-radius: var(--radius-sm, 8px);
}

.schema-type-tag {
  width: fit-content;
  color: white;
  border: none;
}

.schema-action {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.schema-action-text {
  font-size: 13px;
  color: var(--text-color);
}

.schema-example {
  font-size: 11px;
  color: var(--text-color-secondary);
  background: transparent;
  padding: 0;
}

/* 增强双栏布局 */
.enhancement-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

/* 权威性卡片 */
.authority-card :deep(.el-card__header) {
  background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
  color: #333;
}

.authority-content {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.authority-score {
  display: flex;
  align-items: baseline;
  gap: 4px;
}

.score-num {
  font-size: 36px;
  font-weight: 700;
}

.score-label {
  font-size: 14px;
  color: var(--text-color-secondary);
}

.authority-sources,
.authority-recs {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.sources-title,
.recs-title {
  font-size: 12px;
  color: var(--text-color-secondary);
  font-weight: 500;
}

.source-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
}

.source-text {
  color: var(--text-color-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.rec-item {
  font-size: 12px;
  color: var(--text-color);
  line-height: 1.5;
}

/* 时效性卡片 */
.timeliness-card :deep(.el-card__header) {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: #333;
}

.timeliness-content {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.timeliness-score {
  display: flex;
  align-items: baseline;
  gap: 4px;
}

.dated-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}

.dated-age {
  color: var(--text-color-secondary);
  font-size: 11px;
}

.timeliness-suggestions {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.timeliness-suggestion {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-color);
}

.timeliness-suggestion .el-icon {
  color: #f59e0b;
}

/* 语义关键词卡片 */
.semantic-card :deep(.el-card__header) {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
  color: #333;
}

.semantic-content {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.semantic-gaps {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.gaps-title {
  font-size: 12px;
  color: var(--text-color-secondary);
}

.gaps-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.gap-tag {
  margin: 0;
}

/* 多媒体卡片 */
.multimedia-card :deep(.el-card__header) {
  background: linear-gradient(135deg, #fa709a 0%, #30cfd0 100%);
  color: white;
}

.multimedia-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.multimedia-scores {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.mm-score-item {
  display: flex;
  align-items: center;
  gap: 10px;
}

.mm-score-item .el-progress {
  flex: 1;
}

.mm-score-label {
  font-size: 13px;
  font-weight: 500;
  width: 32px;
  color: var(--text-color);
}

.mm-score-val {
  font-size: 13px;
  font-weight: 600;
  width: 28px;
  text-align: right;
  color: var(--text-color);
}
</style>
