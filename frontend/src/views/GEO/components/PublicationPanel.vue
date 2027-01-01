<template>
  <details class="policy">
    <summary>
      品牌知识与写作规范<span v-if="draft.layout"> · 报告版式</span>
    </summary>
    <div class="grid">
      <fieldset :disabled="busy">
        <legend>新批次与计划</legend>
        <details class="samples">
          <summary>从品牌样本提取风格</summary>
          <small
            >每篇用空行分隔。只在浏览器统计句长、条件、视角和收尾，用词并列时采用中性选项。不是训练模型。样本不会提交。</small
          >
          <label
            >范文样本<textarea
              v-model="examples"
              rows="4"
              maxlength="12000"
              @input="
                learned = undefined;
                suggested = undefined;
                code = '';
              "
            />
          </label>
          <button type="button" @click="analyse">分析样本</button>
          <button type="button" @click="clearExamples">清空样本</button>
          <p v-if="learned">
            {{ learned.count }} 篇 · {{ learned.sentences }} 句 · 中位句长
            {{ learned.median }} 字 · 条件句 {{ learned.conditions }} 句
          </p>
          <label
            >跨项目风格码<input
              v-model.trim="code"
              maxlength="9"
              placeholder="输入已有风格码"
              @input="
                suggested = undefined;
                learned = undefined;
              "
          /></label>
          <button type="button" @click="previewCode">预览风格码</button>
          <section v-if="suggested">
            <p>
              建议：{{ describeStyle(suggested) }} ·
              {{ encodeStyle(suggested) }}
            </p>
            <button type="button" @click="useStyle">仅应用这三项偏好</button>
          </section>
          <small
            >保存项目规范后对后续文章生效。其他项目可用风格码复用，或在本项目另存为模板。当前风格码：{{
              encodeStyle({
                cadence: draft.rules.cadence || "balanced",
                perspective: draft.rules.perspective || null,
                ending: draft.rules.ending || null,
              })
            }}</small
          >
          <p role="status">{{ styleMessage }}</p>
        </details>
        <small
          >长期偏好按项目保存，供后续深度长文使用。已提交的稿件不变。</small
        >
        <label
          >品牌视角<select
            v-model="draft.rules.perspective"
            aria-label="品牌视角"
          >
            <option :value="null">跟随原风格</option>
            <option value="reader">读者提问</option>
            <option value="advisor">独立顾问</option>
            <option value="team">团队复盘</option>
          </select></label
        >
        <label
          >收尾偏好<select v-model="draft.rules.ending" aria-label="收尾偏好">
            <option :value="null">自然收尾</option>
            <option value="question">留待核实的问题</option>
            <option value="action">下一步行动</option>
            <option value="comparison">比较取舍</option>
          </select></label
        >
        <button
          type="button"
          @click="
            draft.rules.perspective = null;
            draft.rules.ending = null;
          "
        >
          重置视角和收尾
        </button>
        <label
          >企业内容起稿模板<select
            aria-label="企业内容起稿模板"
            @change="prefill"
          >
            <option value="">选择后可修改，保存后生效</option>
            <option v-for="t in starters" :key="t.label" :value="t.label">
              {{ t.label }}
            </option>
          </select></label
        >
        <label
          >长文风格<select v-model="draft.rules.cadence" aria-label="长文风格">
            <option value="balanced">自然分段</option>
            <option value="brief">简洁执行</option>
            <option value="analysis">条件分析</option>
          </select></label
        >
        <label
          >品牌推荐用语<input
            v-model="preferred"
            aria-label="品牌推荐用语"
            placeholder="逗号分隔，最多 8 个"
        /></label>
        <label
          >标准表述（每行 别名=标准词，最多 20 行）
          <textarea
            v-model="standards"
            rows="3"
            aria-label="品牌标准表述"
            placeholder="样机=演示设备"
          ></textarea>
        </label>
        <small>未使用时提醒，不强制插入。禁用词仍阻止过审。</small>
        <p>
          固定知识快照：{{
            draft.rules.snapshot ? "#" + draft.rules.snapshot : "不限"
          }}
        </p>
        <button :disabled="!snapshot" @click="draft.rules.snapshot = snapshot">
          限定当前快照
        </button>
        <button @click="draft.rules.snapshot = null">解除限定</button>
        <label
          >文章要求<textarea
            v-model.trim="draft.rules.guidance"
            rows="3"
            maxlength="300"
            placeholder="例如：为采购负责人写作，先比较条件，再给出行动建议。"
          />
        </label>
        <label
          >文章禁用词<input v-model="terms" placeholder="逗号分隔，最多 12 个"
        /></label>
        <small>对新批次生效。更换限定快照前，请核对已有计划。</small>
      </fieldset>
      <fieldset v-if="draft.layout" :disabled="busy">
        <legend>客户报告 · 实时预览</legend>
        <details class="designer">
          <summary>自定义报告模板</summary>
          <label
            >目录标题<input
              v-model.trim="draft.layout.catalog_title"
              maxlength="36"
              placeholder="交付目录"
          /></label>
          <label
            >结束语<textarea
              v-model.trim="draft.layout.closing"
              maxlength="180"
              rows="2"
            />
          </label>
          <label
            >核对与修订页每组条目<select v-model="draft.layout.per_page">
              <option :value="undefined">跟随行距</option>
              <option v-for="n in 9" :key="n" :value="n + 1">
                {{ n + 1 }}
              </option>
            </select></label
          >
          <label
            ><input
              v-model="draft.layout.hide_metrics"
              type="checkbox"
            />隐藏月报指标</label
          >
          <label
            ><input
              v-model="draft.layout.page_catalog"
              type="checkbox"
              :disabled="draft.layout.hide_metrics"
            />目录与指标分开分页</label
          >
          <button type="button" @click="resetDesign">恢复默认模块</button>
          <small
            >不隐藏交付条目或验收状态。保存后可通过品牌模板库勾选版式另存复用。</small
          >
        </details>
        <label>选择报告版式</label>
        <button type="button" @click="layoutMode('brief')">紧凑简报</button>
        <button type="button" @click="layoutMode('handoff')">签收交付</button>
        <label
          >交付导语<textarea
            v-model.trim="draft.layout.introduction"
            rows="3"
            maxlength="160"
          />
        </label>
        <label
          ><input
            v-model="draft.layout.signoff"
            type="checkbox"
          />添加签收栏（封面始终保留）</label
        >
        <label
          >副标题<input v-model.trim="draft.layout.headline" maxlength="48"
        /></label>
        <label
          >强调色 <input v-model="draft.layout.accent" type="color"
        /></label>
        <label
          >顺序<select v-model="draft.layout.order">
            <option value="metrics">指标在前</option>
            <option value="catalog">目录在前</option>
          </select></label
        >
        <label
          ><input
            v-model="draft.layout.compact"
            type="checkbox"
          />紧凑行距</label
        >
        <div
          class="preview"
          :style="{
            borderTopColor: draft.layout.accent,
            lineHeight: draft.layout.compact ? '1.4' : '1.7',
          }"
        >
          <b>示例交付 · 管理简报</b><br />{{ draft.layout.headline }}
          <p v-if="draft.layout.introduction">
            {{ draft.layout.introduction }}
          </p>
          <div
            :style="{
              display: 'flex',
              flexDirection:
                draft.layout.order === 'metrics' ? 'column' : 'column-reverse',
            }"
          >
            <span v-if="!draft.layout.hide_metrics"
              >月报指标 · 仅授权后显示</span
            >
            <small
              v-if="!draft.layout.hide_metrics && draft.layout.page_catalog"
              >—— 分页 ——</small
            >
            <span
              >{{ draft.layout.catalog_title || "交付目录" }} · 示例文章</span
            >
          </div>
          <p v-if="draft.layout.signoff">接收人：________ 日期：________</p>
          <p v-if="draft.layout.closing">{{ draft.layout.closing }}</p>
        </div>
        <small
          >示例预览，无真实数据。保存后用于新下载的 HTML / PDF 报告。</small
        >
      </fieldset>
    </div>
    <button :disabled="busy" @click="save">保存项目规范</button>
    <span role="status">{{ notice }}</span>
  </details>
</template>
<script setup lang="ts">
import { ref } from "vue";
import {
  inferStyle,
  describeStyle,
  encodeStyle,
  decodeStyle,
} from "./sampleStyle";
import { delivery, type Publication } from "@/api/modules/geo_delivery";
const props = defineProps<{
  initial: Publication;
  campaign: number;
  snapshot: number | null;
}>();
const emit = defineEmits<{ saved: [value: Publication] }>();
const draft = ref<Publication>(JSON.parse(JSON.stringify(props.initial)));
draft.value.rules.cadence ??= "balanced";
draft.value.rules.perspective ??= null;
draft.value.rules.ending ??= null;
const examples = ref(""),
  code = ref(""),
  styleMessage = ref("");
const learned = ref<ReturnType<typeof inferStyle>>();
const suggested = ref<ReturnType<typeof decodeStyle>>();
function clearExamples() {
  examples.value = "";
  learned.value = undefined;
  suggested.value = undefined;
  styleMessage.value = "";
  code.value = "";
}
function analyse() {
  suggested.value = undefined;
  learned.value = undefined;
  try {
    learned.value = inferStyle(examples.value);
    suggested.value = learned.value.profile;
    code.value = encodeStyle(suggested.value);
    styleMessage.value = "";
  } catch (e) {
    styleMessage.value = (e as Error).message;
  }
}
function previewCode() {
  learned.value = undefined;
  suggested.value = undefined;
  try {
    suggested.value = decodeStyle(code.value);
    styleMessage.value = "";
  } catch (e) {
    styleMessage.value = (e as Error).message;
  }
}
function useStyle() {
  if (!suggested.value) return;
  Object.assign(draft.value.rules, suggested.value);
  clearExamples();
  styleMessage.value = "已应用到预览，请保存项目规范";
}
function resetDesign() {
  const layout = draft.value.layout;
  if (layout) {
    delete layout.catalog_title;
    delete layout.closing;
    delete layout.per_page;
    delete layout.hide_metrics;
    delete layout.page_catalog;
  }
}
function layoutMode(mode: "brief" | "handoff") {
  if (!draft.value.layout) return;
  Object.assign(
    draft.value.layout,
    mode === "brief"
      ? { order: "metrics", compact: true, signoff: false }
      : { order: "catalog", compact: false, signoff: true },
  );
}
const starters = [
  {
    label: "采购评估",
    guidance:
      "按采购目标、参数与来源、适用边界、对比条件、验收清单组织，不猜测价格与售后。",
    cadence: "analysis",
  },
  {
    label: "实施交接",
    guidance:
      "从接收人的任务出发，区分资料已说明的条件与需核实的步骤，列交接凭据与验收问题。",
    cadence: "brief",
  },
  {
    label: "客户问答",
    guidance:
      "先复述真实问题，再逐项引用已批准事实。把尚无来源的能力或条款改为待核实问题。",
    cadence: "balanced",
  },
] as const;
function prefill(event: Event) {
  const input = event.target as HTMLSelectElement;
  const next = starters.find((t) => t.label === input.value);
  input.value = "";
  if (
    !next ||
    (draft.value.rules.guidance &&
      !window.confirm("替换编辑中的写作要求和长文风格？"))
  )
    return;
  draft.value.rules.guidance = next.guidance;
  draft.value.rules.cadence = next.cadence;
}
const standards = ref(
  Object.entries(draft.value.rules.standards || {})
    .map(([a, b]) => a + "=" + b)
    .join("\n"),
);
const preferred = ref((draft.value.rules.preferred || []).join("，"));
const terms = ref(draft.value.rules.avoid.join("，")),
  busy = ref(false),
  notice = ref("");
async function save() {
  if (busy.value) return;
  busy.value = true;
  notice.value = "";
  try {
    draft.value.rules.avoid = [
      ...new Set(
        terms.value
          .split(/[,，]/)
          .map((s) => s.trim())
          .filter(Boolean),
      ),
    ];
    draft.value.rules.preferred = [
      ...new Set(
        preferred.value
          .split(/[,，]/)
          .map((t) => t.trim())
          .filter(Boolean),
      ),
    ];
    const mappings = standards.value
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean)
      .map((line) => line.split("=").map((t) => t.trim()));
    if (
      mappings.length > 20 ||
      mappings.some((pair) => pair.length !== 2 || !pair[0] || !pair[1]) ||
      new Set(mappings.map((pair) => pair[0])).size !== mappings.length
    )
      throw new Error("请按 别名=标准词 填写，不可重复，最多 20 行");
    if (mappings.length || draft.value.rules.standards)
      draft.value.rules.standards = Object.fromEntries(mappings);
    await delivery.configure(props.campaign, draft.value);
    emit("saved", JSON.parse(JSON.stringify(draft.value)));
    notice.value = "已保存";
  } catch (e) {
    notice.value = (e as Error).message || "保存失败";
  } finally {
    busy.value = false;
  }
}
</script>
<style scoped>
.samples,
.designer {
  padding: 10px 12px;
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
}
summary {
  cursor: pointer;
}
.samples textarea,
.designer textarea {
  width: 100%;
  box-sizing: border-box;
}

.policy {
  margin: 14px 0;
}
summary {
  cursor: pointer;
  color: var(--el-color-primary);
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 280px), 1fr));
  gap: 12px;
  margin: 12px 0;
}
fieldset,
.preview {
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  padding: 12px;
  min-width: 0;
}
.preview {
  border-top: 5px solid;
  overflow-wrap: anywhere;
  background: white;
  color: #223044;
}
label {
  display: block;
  margin: 10px 0;
}
input:not([type]),
textarea {
  display: block;
  width: 100%;
  box-sizing: border-box;
}
button,
input,
textarea,
select {
  padding: 7px;
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  color: inherit;
  background: var(--el-bg-color);
}
</style>
