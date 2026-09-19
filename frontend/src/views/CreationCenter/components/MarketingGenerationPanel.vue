<template>
  <div class="marketing-panel">
    <!-- 生成类型切换 -->
    <el-tabs v-model="activeType" class="marketing-tabs">
      <el-tab-pane label="标题矩阵" name="headlines">
        <div class="form-area">
          <el-form :model="headlineForm" label-width="110px" class="mk-form">
            <el-form-item label="主题" required>
              <el-input v-model="headlineForm.topic" placeholder="如：用 AI 生成营销文案" clearable />
            </el-form-item>
            <el-form-item label="受众">
              <el-input v-model="headlineForm.audience" placeholder="如：独立博主、内容营销团队" clearable />
            </el-form-item>
            <el-form-item label="标题公式">
              <el-checkbox-group v-model="headlineForm.formula_ids">
                <el-checkbox v-for="f in headlineFormulas" :key="f.id" :value="f.id">
                  {{ f.name }}
                </el-checkbox>
              </el-checkbox-group>
            </el-form-item>
            <el-form-item label="每公式变体数">
              <el-input-number v-model="headlineForm.n_per_formula" :min="1" :max="5" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="headlineLoading" @click="generateHeadlines">
                <el-icon><MagicStick /></el-icon>
                生成标题矩阵
              </el-button>
            </el-form-item>
          </el-form>
        </div>

        <el-alert
          v-if="headlineResult?.fallback"
          title="模型不可用，返回占位模板"
          type="warning"
          show-icon
          :closable="false"
          class="fallback-alert"
        />
        <el-table v-if="headlineItems.length" :data="headlineItems" border class="result-table">
          <el-table-column label="公式" prop="formula" width="200">
            <template #default="{ row }">{{ formulaName(row.formula_id) }}</template>
          </el-table-column>
          <el-table-column label="标题" prop="headline" min-width="260" />
          <el-table-column label="为什么" width="60" align="center">
            <template #default="{ row }">
              <el-tooltip placement="left" effect="dark">
                <template #content>
                  <div style="max-width: 320px">{{ row.rationale }}</div>
                </template>
                <el-icon class="why-icon"><QuestionFilled /></el-icon>
              </el-tooltip>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="Hook 矩阵" name="hooks">
        <div class="form-area">
          <el-form :model="hookForm" label-width="110px" class="mk-form">
            <el-form-item label="主题" required>
              <el-input v-model="hookForm.topic" placeholder="如：用 AI 生成营销文案" clearable />
            </el-form-item>
            <el-form-item label="细分人群">
              <el-input v-model="hookForm.segment" placeholder="如：独立博主" clearable />
            </el-form-item>
            <el-form-item label="动机">
              <el-input v-model="hookForm.motivation" placeholder="如：节省时间、提升转化" clearable />
            </el-form-item>
            <el-form-item label="体裁">
              <el-input v-model="hookForm.format" placeholder="如：公众号文章、小红书笔记" clearable />
            </el-form-item>
            <el-form-item label="条数">
              <el-input-number v-model="hookForm.n" :min="1" :max="20" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="hookLoading" @click="generateHooks">
                <el-icon><MagicStick /></el-icon>
                生成 Hook 矩阵
              </el-button>
            </el-form-item>
          </el-form>
        </div>

        <el-alert
          v-if="hookResult?.fallback"
          title="模型不可用，返回占位模板"
          type="warning"
          show-icon
          :closable="false"
          class="fallback-alert"
        />
        <el-table v-if="hookItems.length" :data="hookItems" border class="result-table">
          <el-table-column label="招式" prop="move" width="140" />
          <el-table-column label="标题" prop="headline" min-width="220" />
          <el-table-column label="首句" prop="opening_line" min-width="220" />
          <el-table-column label="金句" prop="golden_sentence" min-width="220" />
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="营销文章" name="article">
        <div class="form-area">
          <el-form :model="articleForm" label-width="110px" class="mk-form">
            <el-form-item label="主题" required>
              <el-input v-model="articleForm.topic" placeholder="如：用 AI 生成营销文案" clearable />
            </el-form-item>
            <el-form-item label="标题线索">
              <el-input v-model="articleForm.title_hint" placeholder="希望文章标题包含的方向（可选）" clearable />
            </el-form-item>
            <el-form-item label="心理学标签">
              <el-checkbox-group v-model="articleForm.psychology_tags">
                <el-checkbox v-for="t in psychologyTags" :key="t.id" :value="t.id">
                  {{ t.name }}
                </el-checkbox>
              </el-checkbox-group>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="articleLoading" @click="generateArticle">
                <el-icon><MagicStick /></el-icon>
                生成营销文章
              </el-button>
            </el-form-item>
          </el-form>
        </div>

        <el-alert
          v-if="articleResult?.fallback"
          title="模型不可用，返回占位模板"
          type="warning"
          show-icon
          :closable="false"
          class="fallback-alert"
        />
        <div v-if="articleResult?.title" class="article-result">
          <div class="article-title">{{ articleResult.title }}</div>
          <div class="article-actions">
            <el-button size="small" @click="copyArticle">
              <el-icon><CopyDocument /></el-icon>
              复制正文
            </el-button>
          </div>
          <div class="article-content" v-html="articleResult.content"></div>
        </div>

        <!-- 结构注解 -->
        <el-card v-if="articleRationale.length" shadow="never" class="rationale-card">
          <template #header>
            <div class="card-header">
              <span>结构注解</span>
            </div>
          </template>
          <div v-for="(r, i) in articleRationale" :key="i" class="rationale-item">
            <span class="rationale-anchor">{{ r.anchor }}</span>
            <span class="rationale-why">{{ r.why }}</span>
            <span class="rationale-principle">{{ r.principle }}</span>
          </div>
        </el-card>

        <!-- 转化评分卡片 -->
        <MarketingScoreCard
          v-if="articleResult?.conversion"
          class="conversion-card"
          :result="articleResult.conversion"
        />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from "vue";
import { ElMessage } from "element-plus";
import { MagicStick, CopyDocument, QuestionFilled } from "@element-plus/icons-vue";
import { marketing } from "@/api/modules/marketing";
import type {
  HeadlineItem,
  HookItem,
  MarketingArticleResult,
  MarketingRationale,
  ConversionResult,
} from "@/api/modules/marketing";
import MarketingScoreCard from "@/views/GEO/components/MarketingScoreCard.vue";

// ==================== 固定选项（后端模板资产，无 /config 端点，硬编码） ====================

/** 12 个标题公式 */
const headlineFormulas = [
  { id: "outcome_no_pain", name: "达成结果而不必痛苦" },
  { id: "outcome_by", name: "通过方式达成结果" },
  { id: "turn_into", name: "把输入变成输出" },
  { id: "outcome_timeframe", name: "在时限内达成结果" },
  { id: "never_again", name: "再也不用糟糕事" },
  { id: "question_pain", name: "直击痛点的提问" },
  { id: "stop_start", name: "停止痛苦开始愉悦" },
  { id: "audience_feature", name: "为受众打造的品类" },
  { id: "no_expertise", name: "无需技能也能达成结果" },
  { id: "differentiator", name: "差异化定位" },
  { id: "proof_number", name: "数字证明" },
  { id: "what_if", name: "如果愿望成真" },
];

/** 8 个心理学标签 */
const psychologyTags = [
  { id: "social_proof", name: "社会认同" },
  { id: "loss_aversion", name: "损失厌恶" },
  { id: "anchoring", name: "锚定" },
  { id: "scarcity", name: "稀缺" },
  { id: "specificity", name: "具体性" },
  { id: "story", name: "故事弧" },
  { id: "authority", name: "权威背书" },
  { id: "reciprocity", name: "互惠" },
];

// ==================== 状态 ====================

const activeType = ref<"headlines" | "hooks" | "article">("headlines");

const headlineForm = ref({
  topic: "",
  audience: "",
  formula_ids: headlineFormulas.map((f) => f.id),
  n_per_formula: 2,
});
const hookForm = ref({ topic: "", segment: "", motivation: "", format: "", n: 8 });
const articleForm = ref({ topic: "", title_hint: "", psychology_tags: [] as string[] });

const headlineLoading = ref(false);
const hookLoading = ref(false);
const articleLoading = ref(false);

const headlineItems = ref<HeadlineItem[]>([]);
const hookItems = ref<HookItem[]>([]);
const articleResult = ref<MarketingArticleResult | null>(null);

const headlineFallback = ref(false);
const hookFallback = ref(false);

const headlineResult = computed(() =>
  headlineItems.value.length ? { fallback: headlineFallback.value } : null,
);

const hookResult = computed(() =>
  hookItems.value.length ? { fallback: hookFallback.value } : null,
);

const articleRationale = computed<MarketingRationale[]>(
  () => articleResult.value?.rationale || [],
);

// ==================== 生成动作 ====================

const generateHeadlines = async () => {
  if (!headlineForm.value.topic.trim()) {
    ElMessage.warning("请输入主题");
    return;
  }
  headlineLoading.value = true;
  try {
    const res = await marketing.generateHeadlines({
      topic: headlineForm.value.topic,
      audience: headlineForm.value.audience || undefined,
      formula_ids: headlineForm.value.formula_ids,
      n_per_formula: headlineForm.value.n_per_formula,
    });
    const data = res.data;
    headlineItems.value = data?.items || [];
    headlineFallback.value = data?.fallback ?? false;
    if (data?.fallback) {
      ElMessage.warning("模型不可用，已返回占位模板");
    } else if (!headlineItems.value.length) {
      ElMessage.info("未生成到标题，请调整主题后重试");
    }
  } catch (e) {
    ElMessage.error("标题生成失败");
  } finally {
    headlineLoading.value = false;
  }
};

const generateHooks = async () => {
  if (!hookForm.value.topic.trim()) {
    ElMessage.warning("请输入主题");
    return;
  }
  hookLoading.value = true;
  try {
    const res = await marketing.generateHooks({
      topic: hookForm.value.topic,
      segment: hookForm.value.segment || undefined,
      motivation: hookForm.value.motivation || undefined,
      format: hookForm.value.format || undefined,
      n: hookForm.value.n,
    });
    const data = res.data;
    hookItems.value = data?.items || [];
    hookFallback.value = data?.fallback ?? false;
    if (data?.fallback) {
      ElMessage.warning("模型不可用，已返回占位模板");
    } else if (!hookItems.value.length) {
      ElMessage.info("未生成到 Hook，请调整主题后重试");
    }
  } catch (e) {
    ElMessage.error("Hook 生成失败");
  } finally {
    hookLoading.value = false;
  }
};

const generateArticle = async () => {
  if (!articleForm.value.topic.trim()) {
    ElMessage.warning("请输入主题");
    return;
  }
  articleLoading.value = true;
  try {
    const res = await marketing.generateArticle({
      topic: articleForm.value.topic,
      title_hint: articleForm.value.title_hint || undefined,
      psychology_tags: articleForm.value.psychology_tags.length
        ? articleForm.value.psychology_tags
        : undefined,
    });
    const data = res.data;
    articleResult.value = data ?? null;
    if (data?.fallback) {
      ElMessage.warning("模型不可用，已返回占位模板");
    }
  } catch (e) {
    ElMessage.error("文章生成失败");
  } finally {
    articleLoading.value = false;
  }
};

const formulaName = (id: string) => {
  const f = headlineFormulas.find((x) => x.id === id);
  return f ? f.name : id;
};

const copyArticle = async () => {
  if (articleResult.value?.content) {
    const text = articleResult.value.content.replace(/<[^>]*>/g, "");
    await navigator.clipboard.writeText(text);
    ElMessage.success("正文已复制到剪贴板");
  }
};
</script>

<style lang="scss" scoped>
.marketing-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 4px;
}

.marketing-tabs {
  :deep(.el-tabs__header) {
    margin-bottom: 16px;
  }
}

.form-area {
  background: var(--el-fill-color-lighter, #f5f7fa);
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 16px;
}

.mk-form {
  max-width: 720px;
}

.fallback-alert {
  margin-bottom: 16px;
}

.result-table {
  margin-top: 4px;
}

.why-icon {
  cursor: pointer;
  color: var(--el-color-primary);
  font-size: 16px;
}

.article-result {
  .article-title {
    font-size: 18px;
    font-weight: 700;
    margin-bottom: 12px;
    color: var(--el-text-color-primary);
  }

  .article-actions {
    margin-bottom: 12px;
  }

  .article-content {
    line-height: 1.8;
    color: var(--el-text-color-primary);

    h1, h2, h3 {
      margin: 16px 0 8px;
    }
    p {
      margin: 8px 0;
    }
    ul, ol {
      margin: 8px 0;
      padding-left: 20px;
    }
    li {
      margin: 4px 0;
    }
  }
}

.card-header {
  font-weight: 600;
}

.rationale-card {
  margin-top: 16px;
}

.rationale-item {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  padding: 8px 0;
  border-bottom: 1px solid var(--el-border-color-extra-light);

  &:last-child {
    border-bottom: none;
  }
}

.rationale-anchor {
  font-weight: 600;
  min-width: 80px;
  color: var(--el-color-primary);
}

.rationale-why {
  flex: 1;
  color: var(--el-text-color-regular);
}

.rationale-principle {
  max-width: 240px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.conversion-card {
  margin-top: 16px;
}
</style>