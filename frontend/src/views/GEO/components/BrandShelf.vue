<template>
  <details class="shelf" @toggle="open">
    <summary>品牌模板与范文</summary>
    <p>
      模板记录已保存的品牌口吻和写作偏好，不覆盖知识快照或禁用词。范文只复用句长和段落节奏。
    </p>
    <form @submit.prevent="save">
      <input
        v-model="label"
        aria-label="品牌模板名"
        maxlength="48"
        placeholder="如：采购评估稿"
      />
      <label v-if="layoutEnabled"
        ><input
          v-model="includeLayout"
          type="checkbox"
          :disabled="locked"
        />同时保存已生效的交付简报版式</label
      >
      <button :disabled="locked || !label.trim()">保存为模板</button>
    </form>
    <div v-if="choices.length">
      <select v-model="job" aria-label="收藏范文">
        <option :value="0">选择本批批准文章</option>
        <option v-for="item in choices" :key="item.id" :value="item.id">
          {{ item.title }} · 版本 {{ item.version_id }}
        </option>
      </select>
      <button type="button" :disabled="locked || !job" @click="bookmark">
        收藏为范文
      </button>
    </div>
    <section v-if="list.filter((item) => item.kind === 'example').length >= 2">
      <p>
        勾选 2–10 篇范文，用句长中位数和多数偏好组合风格。只影响之后新建的批次。
      </p>
      <button
        type="button"
        :disabled="locked || samples.length < 2"
        @click="blend(false)"
      >
        预览组合风格
      </button>
      <button
        v-if="preview"
        type="button"
        :disabled="locked"
        @click="blend(true)"
      >
        应用组合风格
      </button>
      <p v-if="preview">{{ preview }}</p>
    </section>
    <p role="status">{{ notice }}</p>
    <article v-for="item in list" :key="item.id">
      <label v-if="item.kind === 'example'"
        ><input
          v-model="samples"
          type="checkbox"
          :value="item.id"
          :disabled="
            locked || (samples.length >= 10 && !samples.includes(item.id))
          "
        />选入组合</label
      >
      <strong
        >{{ item.kind === "template" ? "模板" : "范文" }} ·
        {{ item.label }}</strong
      >
      <p v-if="item.layout">
        含交付版式：{{ item.layout.headline || "默认标题" }} ·
        {{ item.layout.compact ? "紧凑" : "宽松" }}
      </p>
      <p v-if="item.voice">
        {{
          [
            item.voice.industry,
            item.voice.tone,
            item.voice.audience,
            ...item.voice.terms,
            item.rules?.guidance,
            ...(item.rules?.preferred || []),
          ]
            .filter(Boolean)
            .join(" · ")
        }}
      </p>
      <p v-else>
        批次 #{{ item.source?.batch }} · 版本 {{ item.source?.version }} ·
        平均句长 {{ item.rhythm?.sentence_chars }} 字
      </p>
      <button type="button" :disabled="locked" @click="change(item, true)">
        应用到后续文章
      </button>
      <button type="button" :disabled="locked" @click="change(item, false)">
        移除
      </button>
    </article>
  </details>
</template>
<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { delivery, type Batch, type Preset } from "@/api/modules/geo_delivery";
const includeLayout = ref(false);
const props = defineProps<{
  layoutEnabled?: boolean;
  campaign: number;
  batch?: Batch;
  busy: boolean;
}>();
const emit = defineEmits<{ applied: [] }>();
const working = ref(false),
  label = ref(""),
  notice = ref(""),
  job = ref(0);
const locked = computed(() => working.value || props.busy);
const list = ref<Preset[]>([]);
const choices = computed(
  () =>
    props.batch?.items.filter(
      (i) =>
        i.version_id &&
        i.approval === "approved" &&
        i.type === "article" &&
        i.quality_passed,
    ) || [],
);
watch(choices, () => {
  job.value = 0;
});
async function run(action: () => Promise<void>) {
  if (working.value) return;
  working.value = true;
  notice.value = "";
  try {
    await action();
  } catch (e) {
    notice.value = (e as Error).message || "操作失败，请重试";
  } finally {
    working.value = false;
  }
}
const samples = ref<string[]>([]),
  preview = ref("");
watch(samples, () => {
  preview.value = "";
});
function blend(apply: boolean) {
  if (
    apply &&
    !window.confirm("应用组合风格并重新加载偏好？未保存的偏好会丢失。")
  )
    return;
  void run(async () => {
    const style = await delivery.blend(props.campaign, samples.value, apply);
    preview.value =
      "每句约 " +
      style.sentence_chars +
      " 字 · " +
      (style.compact ? "短段" : "常规分段") +
      " · " +
      (style.questions ? "偏好设问" : "偏好陈述");
    if (apply) {
      notice.value = "已应用组合风格";
      emit("applied");
    }
  });
}
function open(event: Event) {
  samples.value = [];

  if ((event.target as HTMLDetailsElement).open)
    void run(async () => {
      list.value = await delivery.presets(props.campaign);
      notice.value = list.value.length ? "" : "尚无模板或范文";
    });
}
function save() {
  void run(async () => {
    list.value.unshift(
      await (props.layoutEnabled && includeLayout.value
        ? delivery.capture(props.campaign, label.value.trim(), true)
        : delivery.capture(props.campaign, label.value.trim())),
    );
    label.value = "";
    notice.value = "已保存模板";
  });
}
function bookmark() {
  void run(async () => {
    const item = choices.value.find((i) => i.id === job.value);
    if (!item?.version_id || !props.batch) return;
    list.value.unshift(
      await delivery.bookmark(props.campaign, props.batch.id, {
        job: item.id,
        version: item.version_id,
      }),
    );
    job.value = 0;
    notice.value = "已收藏范文";
  });
}
function change(item: Preset, apply: boolean) {
  if (
    !window.confirm(
      (apply
        ? "替换相应偏好并重新加载设置，未保存的设置会丢失。确认应用"
        : "确认移除") +
        "「" +
        item.label +
        "」？",
    )
  )
    return;
  void run(async () => {
    if (apply) {
      await delivery.applyPreset(props.campaign, item.id);
      notice.value = "已应用，不改变已有批次";
      emit("applied");
    } else {
      await delivery.removePreset(props.campaign, item.id);
      samples.value = samples.value.filter((key) => key !== item.id);
      list.value = list.value.filter((i) => i.id !== item.id);
      notice.value = "已移除，当前偏好不变";
    }
  });
}
</script>
