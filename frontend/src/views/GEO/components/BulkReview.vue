<template>
  <details class="bulk">
    <summary>批量处理 · 已选 {{ selected.length }} 篇</summary>
    <fieldset :disabled="busy || working">
      <div>
        <select v-model="action" aria-label="批量操作">
          <option value="submit">批量送审</option>
          <option value="repair">批量质量修复</option>
          <option value="save">统一修改</option>
          <option value="approve">批量批准</option>
          <option value="reject">批量退回</option>
          <option value="archive">打包批准稿</option>
        </select>
        <button type="button" :disabled="!eligible.length" @click="toggle">
          {{
            eligible.length && eligible.length === selected.length
              ? "取消全选"
              : "全选可用稿件"
          }}
        </button>
      </div>
      <p v-if="!eligible.length">
        本批次暂无可操作稿件。已指派稿件由审核人单独处理。
      </p>
      <label v-for="item in eligible" :key="item.id"
        ><input v-model="selected" type="checkbox" :value="item.id" /> #{{
          item.id
        }}
        · {{ item.title }}（版本 {{ item.version_id }}）</label
      >
      <p v-if="action === 'repair'">
        仅处理文章草稿：使用生成时的标准称谓，清理多余过渡词和相邻重复句。跳过引用行、章名和未变化的稿件。不调用模型，不自动送审。
      </p>
      <template v-if="action === 'save'">
        <input
          v-model="prefix"
          maxlength="80"
          placeholder="标题前缀"
          aria-label="标题前缀"
        />
        <p>
          正文替换只适用于文章，留空替换值即删除。不可修改依据和已绑定引文。
        </p>
        <input
          v-model="find"
          maxlength="120"
          placeholder="查找正文"
          aria-label="查找正文"
        />
        <input
          v-model="replacement"
          maxlength="240"
          placeholder="替换为"
          aria-label="替换为"
        />
      </template>
      <textarea
        v-if="reviewing"
        v-model="reason"
        maxlength="500"
        placeholder="审核意见（必填）"
        aria-label="整组审核意见"
      />
      <div v-if="action === 'archive'">
        <label v-for="fmt in ['md', 'pdf', 'docx']" :key="fmt"
          ><input v-model="formats" type="checkbox" :value="fmt" />{{
            fmt.toUpperCase()
          }}</label
        >
        <button
          type="button"
          :disabled="!pins.length || !formats.length"
          @click="execute(false)"
        >
          下载 ZIP
        </button>
      </div>
      <template v-else>
        <button
          v-if="!preview.length"
          type="button"
          :disabled="
            !pins.length ||
            (reviewing && !reason.trim()) ||
            (action === 'save' && !find && !prefix.trim())
          "
          @click="execute(false)"
        >
          预览所选
        </button>
        <template v-else>
          <p>请逐篇核对，确认后统一执行。任一失败将全部撤销。</p>
          <details v-for="row in preview" :key="row.job">
            <summary>
              #{{ row.job }}
              {{ row.before !== row.title ? row.before + " → " : ""
              }}{{ row.title }} · 替换 {{ row.replacements }} 处 · 原稿提示
              {{ row.warnings.length }} 条
            </summary>
            <p v-if="row.quality">
              质检分 {{ row.quality.before ?? "未评分" }} →
              {{ row.quality.after ?? "未评分" }}
              <strong v-if="row.quality.delta != null"
                >（{{ row.quality.delta > 0 ? "+" : ""
                }}{{ row.quality.delta }}）</strong
              >
              ·
              {{
                row.quality.passed ? "修复后通过质检" : "未通过，请先手动核对"
              }}。保存仍为草稿。
            </p>
            <p v-for="warning in row.warnings" :key="warning">{{ warning }}</p>
            <template v-if="action === 'repair'">
              <p v-if="!row.replacements">未发现可修复内容，跳过</p>
              <p v-else>前十处修复片段（每段最多 160 字）：</p>
              <div v-for="(edit, n) in row.edits" :key="n">
                <del>{{ edit.before }}</del> →
                <ins>{{ edit.after || "删除重复句" }}</ins>
              </div>
            </template>
            <pre>{{ row.content }}</pre>
          </details>
          <button type="button" @click="execute(true)">
            确认执行
            {{
              action === "repair"
                ? preview.filter((row) => row.replacements).length
                : preview.length
            }}
            篇
          </button>
          <button type="button" @click="preview = []">取消预览</button>
        </template>
      </template>
    </fieldset>
    <p v-if="problem" role="alert">{{ problem }}</p>
  </details>
</template>
<script setup lang="ts">
import { computed, ref, watch } from "vue";
import {
  delivery,
  type Batch,
  type BulkInput,
  type BulkPreview,
  type FileFormat,
} from "@/api/modules/geo_delivery";
const props = defineProps<{ campaign: number; batch: Batch; busy: boolean }>();
const emit = defineEmits<{ updated: [batch: Batch] }>();
const action = ref<BulkInput["action"] | "archive">("submit");
const selected = ref<number[]>([]);
const working = ref(false);
const problem = ref("");
const reason = ref(""),
  prefix = ref(""),
  find = ref(""),
  replacement = ref("");
const formats = ref<FileFormat[]>(["md"]);
const preview = ref<BulkPreview[]>([]);
const reviewing = computed(
  () => action.value === "approve" || action.value === "reject",
);
const eligible = computed(() =>
  props.batch.items.filter((item) => {
    if (!item.version_id || item.status !== "succeeded") return false;
    if (action.value === "repair")
      return item.type === "article" && item.approval === "draft";
    if (action.value === "archive") return item.approval === "approved";
    if (reviewing.value)
      return item.approval === "pending_review" && !item.reviewer_id;
    return (
      item.approval === "draft" &&
      (action.value === "save" || item.quality_passed)
    );
  }),
);
const pins = computed(() =>
  eligible.value
    .filter((i) => selected.value.includes(i.id))
    .map((i) => ({ job: i.id, version: i.version_id! })),
);
function toggle() {
  selected.value =
    eligible.value.length === selected.value.length
      ? []
      : eligible.value.map((i) => i.id);
}
const identity = computed(() =>
  JSON.stringify([
    props.campaign,
    props.batch.id,
    action.value,
    eligible.value.map((i) => [i.id, i.version_id]),
  ]),
);
watch(identity, () => {
  selected.value = [];
  reason.value = "";
});
const signature = computed(() =>
  JSON.stringify([
    identity.value,
    pins.value,
    prefix.value,
    find.value,
    replacement.value,
    reason.value,
  ]),
);
watch(signature, () => {
  preview.value = [];
  problem.value = "";
});
async function execute(apply: boolean) {
  const key = signature.value;
  working.value = true;
  problem.value = "";
  const { campaign, batch } = props;
  try {
    if (action.value === "archive") {
      const blob = await delivery.archive(
        campaign,
        batch.id,
        pins.value,
        formats.value,
      );
      if (key !== signature.value) return;
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "batch-" + batch.id + ".zip";
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      return;
    }
    const editing = action.value === "save";
    const result = await delivery.bulk(campaign, batch.id, {
      items: pins.value,
      action: action.value,
      apply,
      reason: reviewing.value ? reason.value.trim() : "",
      prefix: editing ? prefix.value : "",
      find: editing ? find.value : "",
      replacement: editing ? replacement.value : "",
    });
    if (key !== signature.value) return;
    if (result.batch) {
      selected.value = [];
      prefix.value = "";
      find.value = "";
      replacement.value = "";
      reason.value = "";
      emit("updated", result.batch);
    } else preview.value = result.preview || [];
  } catch (e) {
    preview.value = [];
    problem.value = (e as Error).message || "请刷新批次后重试";
  } finally {
    working.value = false;
  }
}
</script>
<style scoped>
.bulk {
  margin: 12px 0;
  overflow-wrap: anywhere;
}
fieldset {
  display: grid;
  gap: 10px;
  min-width: 0;
  padding: 12px;
  border: 1px solid var(--el-border-color-light);
}
pre {
  white-space: pre-wrap;
  max-height: 20rem;
  overflow: auto;
}
</style>
