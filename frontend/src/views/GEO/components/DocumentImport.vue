<template>
  <details>
    <summary>批量导入知识文档</summary>
    <p>
      最多 5 份、每份 4 MiB、总计 100 条。Word 按段，文字 PDF 按行，Excel
      按可见表的行导入。仅建草稿，须审核后再创建快照。
    </p>
    <input
      ref="input"
      :disabled="busy"
      type="file"
      accept=".docx,.pdf,.xlsx"
      multiple
      aria-label="选择知识文档"
      @change="choose"
    />
    <button :disabled="!files.length || busy" @click="preview">
      预览清洗结果
    </button>
    <button :disabled="!files.length || busy" @click="submit">
      导入为草稿
    </button>
    <div v-if="report">
      <p>
        预计新增 {{ report.new }} 条 · 已有 {{ report.existing }} · 批内重复
        {{ report.duplicates }} · 空白 {{ report.blanks }} · 清洗
        {{ report.cleaned }}
      </p>
      <p
        v-for="(ex, i) in report.examples"
        :key="i"
        style="overflow-wrap: anywhere"
      >
        {{ ex.file }}：{{ ex.text }}
      </p>
    </div>
    <p role="status">{{ status }}</p>
  </details>
</template>
<script setup lang="ts">
import { ref } from "vue";
import { delivery } from "@/api/modules/geo_delivery";
const props = defineProps<{ campaign: number; kb: number }>();
const emit = defineEmits<{ done: [kb: number] }>();
const input = ref<HTMLInputElement>(),
  busy = ref(false),
  status = ref(""),
  files = ref<File[]>([]);
const report = ref<Awaited<ReturnType<typeof delivery.previewDocuments>>>();
async function preview() {
  if (!files.value.length || busy.value) return;
  busy.value = true;
  report.value = undefined;
  status.value = "";
  try {
    report.value = await delivery.previewDocuments(
      props.campaign,
      props.kb,
      files.value,
    );
  } catch (e) {
    status.value = (e as Error).message || "预览失败";
  } finally {
    busy.value = false;
  }
}
function choose() {
  report.value = undefined;
  files.value = Array.from(input.value?.files || []);
  status.value = "";
  if (files.value.length > 5 || files.value.some((f) => f.size > 4194304)) {
    status.value = "文件数量或大小超过限制";
    files.value = [];
  }
}
async function submit() {
  if (!files.value.length || busy.value) return;
  busy.value = true;
  try {
    const result = await delivery.documents(
      props.campaign,
      props.kb,
      files.value,
    );
    status.value =
      "新建 " +
      result.drafts.length +
      " 条草稿，跳过 " +
      result.skipped +
      " 条已有内容";
    files.value = [];
    if (input.value) input.value.value = "";
    report.value = undefined;
    emit("done", props.kb);
  } catch (e) {
    status.value = (e as Error).message || "导入失败";
  } finally {
    busy.value = false;
  }
}
</script>
<style scoped>
details {
  margin: 12px 0;
}
summary {
  cursor: pointer;
}
button,
input {
  max-width: 100%;
  padding: 8px;
}
</style>
