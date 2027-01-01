<template>
  <details @toggle="toggle">
    <summary>比较两篇原稿与盲评反馈</summary>
    <p>
      仅显示生成时版本。要收集独立意见，请将未改动的原稿提交并指派给其他成员。
    </p>
    <button :disabled="busy" @click="load">刷新反馈</button>
    <p role="status">{{ status }}</p>
    <template v-if="result">
      <div class="pair">
        <div v-for="(c, i) in result.candidates" :key="i">
          <b
            >第 {{ i + 1 }} 稿 · {{ c.score }} 分
            {{ selected === i + 1 ? "· 已入选" : "" }}</b
          >
          <p>{{ c.title }}</p>
          <pre tabindex="0">{{ c.content }}</pre>
        </div>
      </div>
      <p v-if="result.bias?.count">
        有效盲评 {{ result.bias.count }} 份 · 偏好一致（排除平局）{{
          result.bias.comparable
            ? result.bias.agree + "/" + result.bias.comparable
            : "暂无可比样本"
        }}
        · 机器减人工 {{ result.bias.delta }} 分 · 平均绝对偏差
        {{ result.bias.mae }} 分。人工三项均值 × 20，仅作参考。
      </p>
      <fieldset v-if="result.editable" :disabled="busy">
        <legend>采用整稿或按章组合</legend>
        <label
          >标题与底稿
          <select v-model.number="base" @change="preview = undefined">
            <option :value="1">第一稿</option>
            <option :value="2">第二稿</option>
          </select></label
        >
        <label v-if="result.outline?.length"
          ><input
            v-model="blend"
            type="checkbox"
            @change="preview = undefined"
          />逐章选用</label
        >
        <div v-if="blend" class="pair">
          <label v-for="(heading, i) in result.outline" :key="i"
            >{{ i + 1 }}. {{ heading }}
            <select v-model.number="chapters[i]" @change="preview = undefined">
              <option :value="1">第一稿</option>
              <option :value="2">第二稿</option>
            </select>
          </label>
        </div>
        <button @click="compose(false)">预览并质检</button>
        <template v-if="preview">
          <p>
            {{ preview.title }} · {{ preview.units ?? "未统计" }} 正文字 ·
            {{
              preview.passed
                ? "通过质检"
                : "需调整：" + preview.issues.join("、")
            }}
          </p>
          <pre tabindex="0">{{ preview.content }}</pre>
          <p v-if="!preview.changed">与当前版本一致</p>
          <button v-else-if="preview.passed" @click="compose(true)">
            保存为新草稿，不自动送审
          </button>
        </template>
      </fieldset>
      <p v-if="!result.feedback.length">暂无独立评分。</p>
      <div v-for="(v, index) in result.feedback" :key="index">
        <p>
          {{ v.choice === "tie" ? "两稿相当" : "偏好第 " + v.choice + " 稿" }} ·
          {{ v.note }}
        </p>
        <p v-for="(g, i) in v.grades" :key="i">
          第 {{ i + 1 }} 稿：来源忠实 {{ g.fidelity }} · 清晰度
          {{ g.clarity }} · 信息增量 {{ g.substance }}
        </p>
      </div>
    </template>
  </details>
</template>
<script setup lang="ts">
import { ref } from "vue";
import {
  delivery,
  type AssetPin,
  type PairResult,
  type PairPreview,
} from "@/api/modules/geo_delivery";
const props = defineProps<{
  pin: AssetPin;
  campaign: number;
  selected: number;
}>();
const result = ref<PairResult>(),
  busy = ref(false),
  status = ref("");
const emit = defineEmits<{ saved: [version: number] }>();
const preview = ref<PairPreview>(),
  base = ref(props.selected),
  chapters = ref<number[]>([]),
  blend = ref(false);
async function compose(apply: boolean) {
  if (busy.value) return;
  busy.value = true;
  status.value = "正在核对版本与依据…";
  const choices = blend.value ? [...chapters.value] : [];
  try {
    if (apply) {
      const saved = await delivery.savePair(
        props.campaign,
        props.pin,
        base.value,
        choices,
      );
      result.value = undefined;
      status.value = "已保存草稿 #" + saved.version;
      emit("saved", saved.version);
    } else {
      preview.value = await delivery.previewPair(
        props.campaign,
        props.pin,
        base.value,
        choices,
      );
      status.value = "";
    }
  } catch (e) {
    preview.value = undefined;
    status.value = (e as Error).message || "请刷新后重试";
  } finally {
    busy.value = false;
  }
}
function toggle(e: Event) {
  if ((e.target as HTMLDetailsElement).open) void load();
}
async function load() {
  if (busy.value) return;
  busy.value = true;
  status.value = "读取中…";
  result.value = undefined;
  try {
    preview.value = undefined;
    blend.value = false;
    base.value = props.selected;
    result.value = await delivery.candidates(props.campaign, props.pin);
    chapters.value = (result.value.outline || []).map(() => props.selected);
    status.value = "";
  } catch (e) {
    status.value = (e as Error).message || "无法加载原稿";
  } finally {
    busy.value = false;
  }
}
</script>
<style scoped>
.pair {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 280px), 1fr));
  gap: 12px;
}
.pair > div {
  min-width: 0;
  overflow-wrap: anywhere;
}
pre {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  max-height: 45vh;
  overflow: auto;
  font: inherit;
}
</style>
