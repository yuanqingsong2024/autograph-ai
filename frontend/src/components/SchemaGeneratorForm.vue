<template>
  <div class="schema-generator-form">
    <!-- Schema 类型选择 -->
    <div class="type-selection">
      <el-radio-group
        v-model="formData.type"
        size="large"
        @change="onTypeChange"
      >
        <el-radio-button v-for="t in schemaTypes" :key="t.type" :value="t.type">
          {{ t.name }}
        </el-radio-button>
      </el-radio-group>
      <p class="type-desc">
        {{ currentTypeInfo?.description }}
      </p>
    </div>

    <!-- 通用字段 -->
    <el-form :model="formData" label-position="top" class="schema-form">
      <el-form-item v-if="showTitle" label="文章标题">
        <el-input
          v-model="formData.title"
          placeholder="输入文章标题"
          clearable
        />
      </el-form-item>

      <el-form-item v-if="showUrl" label="文章 URL">
        <el-input
          v-model="formData.url"
          placeholder="https://example.com/article"
          clearable
        />
      </el-form-item>

      <el-form-item v-if="showDate" label="发布日期">
        <el-date-picker
          v-model="formData.date_published"
          type="date"
          placeholder="选择发布日期"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
          style="width: 100%"
        />
      </el-form-item>

      <el-form-item v-if="showDate" label="修改日期">
        <el-date-picker
          v-model="formData.date_modified"
          type="date"
          placeholder="选择修改日期（可选）"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
          style="width: 100%"
        />
      </el-form-item>

      <el-form-item v-if="showAuthor" label="作者名">
        <el-input
          v-model="formData.author_name"
          placeholder="输入作者名（可选，不填不生成虚假作者）"
          clearable
        />
      </el-form-item>

      <!-- FAQ 列表（FAQPage） -->
      <div v-if="formData.type === 'FAQPage'" class="faq-section">
        <div class="section-header">
          <span class="section-title">常见问题（Q&A）</span>
          <el-button type="primary" link :icon="Plus" @click="addFaq">
            添加问题
          </el-button>
        </div>
        <div v-if="!formData.faqs?.length" class="empty-faq">
          <el-empty description="还没有添加问题" :image-size="60">
            <template #extra>
              <el-button type="primary" @click="addFaq">
                添加第一个问题
              </el-button>
            </template>
          </el-empty>
        </div>
        <div v-else class="faq-list">
          <el-card
            v-for="(faq, idx) in formData.faqs"
            :key="idx"
            class="faq-item"
            shadow="never"
          >
            <template #header>
              <div class="faq-header">
                <span>问题 {{ idx + 1 }}</span>
                <el-button
                  type="danger"
                  link
                  :icon="Delete"
                  @click="removeFaq(idx)"
                >
                  删除
                </el-button>
              </div>
            </template>
            <el-form-item label="问题">
              <el-input
                v-model="faq.question"
                placeholder="输入问题，例如：跨境电商物流怎么选？"
                clearable
              />
            </el-form-item>
            <el-form-item label="答案">
              <el-input
                v-model="faq.answer"
                type="textarea"
                :rows="3"
                placeholder="输入答案内容"
              />
            </el-form-item>
          </el-card>
        </div>
      </div>

      <!-- HowTo 步骤列表 -->
      <div v-if="formData.type === 'HowTo'" class="howto-section">
        <div class="section-header">
          <span class="section-title">操作步骤</span>
          <el-button type="primary" link :icon="Plus" @click="addStep">
            添加步骤
          </el-button>
        </div>
        <div v-if="!formData.steps?.length" class="empty-steps">
          <el-empty description="还没有添加步骤" :image-size="60">
            <template #extra>
              <el-button type="primary" @click="addStep">
                添加第一个步骤
              </el-button>
            </template>
          </el-empty>
        </div>
        <div v-else class="steps-list">
          <el-card
            v-for="(step, idx) in formData.steps"
            :key="idx"
            class="step-item"
            shadow="never"
          >
            <template #header>
              <div class="step-header">
                <span>步骤 {{ idx + 1 }}</span>
                <el-button
                  type="danger"
                  link
                  :icon="Delete"
                  @click="removeStep(idx)"
                >
                  删除
                </el-button>
              </div>
            </template>
            <el-form-item label="步骤名称">
              <el-input
                v-model="step.name"
                placeholder="输入步骤名称，例如：选择物流公司"
                clearable
              />
            </el-form-item>
            <el-form-item label="步骤说明">
              <el-input
                v-model="step.text"
                type="textarea"
                :rows="2"
                placeholder="详细说明这个步骤的操作方法"
              />
            </el-form-item>
          </el-card>
        </div>
      </div>
    </el-form>

    <!-- 操作按钮 -->
    <div class="form-actions">
      <el-button
        type="primary"
        size="large"
        :loading="generating"
        :disabled="!canGenerate"
        @click="handleGenerate"
      >
        <el-icon><MagicStick /></el-icon>
        生成 Schema
      </el-button>
      <el-button size="large" :disabled="generating" @click="handleReset">
        重置
      </el-button>
    </div>

    <!-- 生成结果 -->
    <div v-if="result" class="result-section">
      <el-divider content-position="left">
        <span class="result-title">生成结果</span>
      </el-divider>

      <!-- 校验状态 -->
      <el-alert
        v-if="result.validation"
        :type="result.validation.valid ? 'success' : 'error'"
        :closable="false"
        show-icon
      >
        <template #title>
          {{
            result.validation.valid
              ? "✓ Schema 校验通过"
              : `✗ ${result.validation.errors.length} 个错误`
          }}
        </template>
        <div
          v-if="result.validation.warnings?.length"
          class="validation-warnings"
        >
          <span
            v-for="(w, i) in result.validation.warnings"
            :key="i"
            class="warning-item"
          >
            {{ w }}
          </span>
        </div>
        <div v-if="result.validation.errors?.length" class="validation-errors">
          <span
            v-for="(e, i) in result.validation.errors"
            :key="i"
            class="error-item"
          >
            {{ e }}
          </span>
        </div>
      </el-alert>

      <!-- JSON 代码块 -->
      <div class="code-block-wrapper">
        <div class="code-header">
          <span>JSON-LD</span>
          <el-button-group>
            <el-button size="small" :icon="CopyDocument" @click="copyJsonLd">
              复制 JSON
            </el-button>
            <el-button size="small" :icon="Document" @click="copyScriptTag">
              复制 script 标签
            </el-button>
            <el-button size="small" :icon="Download" @click="downloadJson">
              下载 .json
            </el-button>
            <!-- C-M3：结果区默认完整展示，可折叠避免长代码占屏 -->
            <el-button size="small" @click="jsonExpanded = !jsonExpanded">
              {{ jsonExpanded ? "收起" : "展开全部" }}
            </el-button>
          </el-button-group>
        </div>
        <pre
          class="code-block"
          :class="{ 'code-block--expanded': jsonExpanded }"
          data-testid="jsonld-result"
        ><code>{{ result.jsonld_string }}</code></pre>
        <!-- C-M3：告诉用户当前看到的是全文还是被折叠，避免「只露开头的小滚动框」的错觉 -->
        <div class="code-footer" data-testid="jsonld-result-footer">
          共 {{ jsonldLineCount }} 行<span v-if="!jsonExpanded"
            >，当前仅显示前部内容，点「展开全部」查看完整 JSON-LD</span
          >
        </div>
      </div>

      <!-- 成功提示 -->
      <el-alert type="info" :closable="false" show-icon>
        <template #title>
          请把代码放入页面 <code>&lt;head&gt;</code> 并重新发布
        </template>
      </el-alert>
    </div>

    <!-- 生成错误 -->
    <el-alert
      v-if="generateError"
      type="error"
      :title="generateError"
      :closable="true"
      show-icon
      class="generate-error"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from "vue";
import { ElMessage } from "element-plus";
import {
  Plus,
  Delete,
  CopyDocument,
  Document,
  Download,
  MagicStick,
} from "@element-plus/icons-vue";
import {
  geoSchema,
  type SchemaResult,
  type FAQItem,
  type HowToStep,
  type SchemaPrefill,
} from "@/api/modules/geoSchema";

// Props
interface Props {
  prefill?: SchemaPrefill;
  generating?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  prefill: () => ({}),
  generating: false,
});

// Emits
const emit = defineEmits<{
  generate: [payload: any];
  "update:generating": [value: boolean];
}>();

// Schema 类型列表
const schemaTypes = ref<
  {
    type: string;
    name: string;
    description: string;
    required_fields: string[];
  }[]
>([]);

// 表单数据
const formData = ref({
  type: "FAQPage" as "FAQPage" | "Article" | "HowTo" | "BlogPosting",
  title: "",
  url: "",
  date_published: "",
  date_modified: "",
  author_name: "",
  faqs: [] as FAQItem[],
  steps: [] as HowToStep[],
});

// 结果
const result = ref<SchemaResult | null>(null);
// C-M3：JSON-LD 结果区默认完整展示（可折叠）
const jsonExpanded = ref(true);

/** C-M3：结果行数，用于告诉用户是否看到了完整 JSON-LD */
const jsonldLineCount = computed(
  () => (result.value?.jsonld_string || "").split("\n").length,
);
const generateError = ref("");

// 计算属性
const currentTypeInfo = computed(() =>
  schemaTypes.value.find((t) => t.type === formData.value.type),
);

const showTitle = computed(() =>
  ["Article", "HowTo", "BlogPosting"].includes(formData.value.type),
);

const showUrl = computed(() =>
  ["Article", "BlogPosting"].includes(formData.value.type),
);

const showDate = computed(() =>
  ["Article", "BlogPosting"].includes(formData.value.type),
);

const showAuthor = computed(() =>
  ["Article", "HowTo", "BlogPosting"].includes(formData.value.type),
);

const canGenerate = computed(() => {
  // FAQPage 需要至少一条完整的 FAQ
  if (formData.value.type === "FAQPage") {
    return (
      formData.value.faqs?.some((f) => f.question.trim() && f.answer.trim()) ??
      false
    );
  }
  // HowTo 需要标题 + 至少一个步骤
  if (formData.value.type === "HowTo") {
    return (
      formData.value.title.trim() &&
      formData.value.steps?.some((s) => s.name.trim() && s.text.trim())
    );
  }
  // Article / BlogPosting 需要标题
  if (
    formData.value.type === "Article" ||
    formData.value.type === "BlogPosting"
  ) {
    return !!formData.value.title.trim();
  }
  return false;
});

// 方法
function onTypeChange() {
  // 切换类型时保留 FAQ 和步骤
}

function addFaq() {
  if (!formData.value.faqs) {
    formData.value.faqs = [];
  }
  formData.value.faqs.push({ question: "", answer: "" });
}

function removeFaq(idx: number) {
  formData.value.faqs?.splice(idx, 1);
}

function addStep() {
  if (!formData.value.steps) {
    formData.value.steps = [];
  }
  formData.value.steps.push({ name: "", text: "" });
}

function removeStep(idx: number) {
  formData.value.steps?.splice(idx, 1);
}

async function handleGenerate() {
  if (!canGenerate.value) return;

  emit("update:generating", true);
  generateError.value = "";
  result.value = null;

  try {
    const payload: any = {
      type: formData.value.type,
    };

    if (formData.value.title) {
      payload.title = formData.value.title;
    }
    if (formData.value.url) {
      payload.url = formData.value.url;
    }
    if (formData.value.date_published) {
      payload.date_published = formData.value.date_published;
    }
    if (formData.value.date_modified) {
      payload.date_modified = formData.value.date_modified;
    }
    if (formData.value.author_name) {
      payload.author_name = formData.value.author_name;
    }

    if (formData.value.type === "FAQPage" && formData.value.faqs?.length) {
      payload.faqs = formData.value.faqs
        .filter((f) => f.question.trim() && f.answer.trim())
        .map((f) => ({
          question: f.question.trim(),
          answer: f.answer.trim(),
        }));
    }

    if (formData.value.type === "HowTo" && formData.value.steps?.length) {
      payload.steps = formData.value.steps
        .filter((s) => s.name.trim() && s.text.trim())
        .map((s) => ({
          name: s.name.trim(),
          text: s.text.trim(),
        }));
    }

    emit("generate", payload);
  } catch (error: any) {
    generateError.value = error.message || "生成失败";
  }
}

function handleReset() {
  formData.value = {
    type: "FAQPage",
    title: "",
    url: "",
    date_published: "",
    date_modified: "",
    author_name: "",
    faqs: [],
    steps: [],
  };
  result.value = null;
  generateError.value = "";
}

// 暴露方法给父组件
defineExpose({
  setResult: (r: SchemaResult | null) => {
    result.value = r;
  },
  setError: (e: string) => {
    generateError.value = e;
  },
  getFormData: () => formData.value,
});

// 复制 JSON
async function copyJsonLd() {
  if (!result.value?.jsonld_string) return;
  try {
    await navigator.clipboard.writeText(result.value.jsonld_string);
    ElMessage.success("JSON 已复制到剪贴板");
  } catch {
    ElMessage.error("复制失败，请手动选择复制");
  }
}

// 复制 script 标签
async function copyScriptTag() {
  if (!result.value?.html_script_tag) return;
  try {
    await navigator.clipboard.writeText(result.value.html_script_tag);
    ElMessage.success("<script> 标签已复制到剪贴板");
  } catch {
    ElMessage.error("复制失败，请手动选择复制");
  }
}

// 下载 JSON 文件
function downloadJson() {
  if (!result.value?.jsonld_string) return;
  const blob = new Blob([result.value.jsonld_string], {
    type: "application/json",
  });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `schema-${formData.value.type.toLowerCase()}-${Date.now()}.json`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
  ElMessage.success("JSON 文件已下载");
}

// 加载 Schema 类型
async function loadTypes() {
  try {
    const res = await geoSchema.getTypes();
    if (res.success && res.data?.types) {
      schemaTypes.value = res.data.types;
    }
  } catch (error) {
    console.error("加载 Schema 类型失败:", error);
  }
}

// 应用预填数据
function applyPrefill(prefill: SchemaPrefill) {
  if (prefill.type) {
    formData.value.type = prefill.type;
  }
  if (prefill.title) {
    formData.value.title = prefill.title;
  }
  if (prefill.url) {
    formData.value.url = prefill.url;
  }
  if (prefill.date_published) {
    formData.value.date_published = prefill.date_published;
  }
  if (prefill.date_modified) {
    formData.value.date_modified = prefill.date_modified;
  }
  if (prefill.author_name) {
    formData.value.author_name = prefill.author_name;
  }
  if (prefill.faqs?.length) {
    formData.value.faqs = prefill.faqs;
  }
  if (prefill.steps?.length) {
    formData.value.steps = prefill.steps;
  }
}

// 监听 prefill 变化
watch(
  () => props.prefill,
  (newPrefill) => {
    if (newPrefill && Object.keys(newPrefill).length > 0) {
      applyPrefill(newPrefill);
    }
  },
  { immediate: true },
);

// 初始化
onMounted(() => {
  loadTypes();
});
</script>

<style scoped lang="scss">
.schema-generator-form {
  padding: 20px;
}

.type-selection {
  margin-bottom: 24px;

  .el-radio-group {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .type-desc {
    margin-top: 12px;
    color: var(--el-text-color-secondary);
    font-size: 14px;
  }
}

.schema-form {
  margin-bottom: 20px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;

  .section-title {
    font-weight: 600;
    font-size: 15px;
  }
}

.faq-section,
.howto-section {
  margin-top: 16px;
  padding: 16px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
}

.empty-faq,
.empty-steps {
  padding: 20px 0;
}

.faq-list,
.steps-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.faq-item,
.step-item {
  :deep(.el-card__header) {
    padding: 8px 12px;
    background: var(--el-fill-color);
  }
}

.faq-header,
.step-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 500;
}

.form-actions {
  display: flex;
  gap: 12px;
  margin-top: 24px;
  padding-top: 20px;
  border-top: 1px solid var(--el-border-color-lighter);
}

.result-section {
  margin-top: 24px;
}

.result-title {
  font-weight: 600;
  font-size: 16px;
}

.validation-warnings,
.validation-errors {
  margin-top: 8px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.warning-item,
.error-item {
  font-size: 13px;
}

.code-block-wrapper {
  margin: 16px 0;
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  overflow: hidden;
}

.code-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  background: var(--el-fill-color);
  border-bottom: 1px solid var(--el-border-color);
  font-weight: 500;
  font-size: 13px;
}

.code-block {
  margin: 0;
  padding: 12px 16px;
  background: var(--el-bg-color);
  overflow-x: auto;
  /* C-M3：从 400px 抬到 70vh —— 400px 下常见 FAQPage JSON-LD 只露出开头，
     用户以为「结果只有一小段」。默认仍是展开态（无上限），此值只在用户手动收起后生效。 */
  max-height: 70vh;
  font-family: "Monaco", "Menlo", "Ubuntu Mono", monospace;
  font-size: 13px;
  line-height: 1.5;

  code {
    color: var(--el-text-color-primary);
  }
}

/* C-M3：结果区行数说明，让「看到的是全文还是前部」一目了然 */
.code-footer {
  padding: 6px 12px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color-lighter);
  border-top: 1px solid var(--el-border-color);
}

/* C-M3：展开态取消高度上限，完整展示 JSON-LD */
.code-block--expanded {
  max-height: none;
  overflow-y: visible;
}

.generate-error {
  margin-top: 16px;
}

:deep(.el-form-item__label) {
  font-weight: 500;
}
</style>
