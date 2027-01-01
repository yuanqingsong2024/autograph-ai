<template>
  <details class="asset-desk" @toggle="toggle">
    <summary>资产检索与交付包</summary>
    <p>检索当前版本标题与正文。平台预检为内部规则，不会直接发布。</p>
    <form @submit.prevent="search()">
      <input
        v-model.trim="query"
        aria-label="资产关键词"
        maxlength="80"
        placeholder="标题或正文"
        :disabled="busy"
      />
      <select v-model="category" aria-label="按分类检索" :disabled="busy">
        <option value="">全部分类</option>
        <option v-for="c in categories" :key="c">{{ c }}</option>
      </select>
      <select v-model="kind" aria-label="资产类型" :disabled="busy">
        <option value="all">全部类型</option>
        <option value="article">文章</option>
        <option value="faq">问答</option>
        <option value="video_script">视频脚本</option>
        <option value="product_comparison">产品对比</option>
      </select>
      <button :disabled="busy">查找资产</button>
    </form>
    <div class="tools">
      <button
        :disabled="busy"
        @click="
          manage = !manage;
          clear();
        "
      >
        {{ manage ? "退出批量管理" : "批量管理资产" }}
      </button>
      <template v-if="manage">
        <button
          :disabled="busy || !rows.length"
          @click="
            picks = rows.slice(0, 10);
            report = [];
          "
        >
          选本页前 10 项
        </button>
        <span>已选 {{ picks.length }} / 10</span>
        <input
          v-model.trim="many"
          aria-label="统一分类"
          placeholder="统一分类，留空移除"
          maxlength="28"
          :disabled="busy"
        />
        <button :disabled="busy || !picks.length" @click="classifyMany">
          应用分类
        </button>
      </template>
      <button :disabled="busy || !picks.length" @click="inspect">
        生成交付前报告
      </button>
      <template v-if="sharing && !manage">
        <select v-model="format" aria-label="交付包模板" :disabled="busy">
          <option value="standard">标准版 · Markdown / Word</option>
          <option value="office">办公版 · Word / PDF</option>
          <option value="editorial">编辑版 · Markdown</option>
        </select>
        <button :disabled="busy || !picks.length" @click="download">
          下载客户包（{{ picks.length }}/10）
        </button>
      </template>
      <button :disabled="busy || !picks.length" @click="clear">清空选择</button>
    </div>
    <p role="status">{{ busy ? "处理中…" : message }}</p>
    <div v-if="report.length" class="report">
      <strong
        >内部质检 · {{ report.length }} 项，{{
          report.filter((r) => r.blockers.length).length
        }}
        项不可交付</strong
      >
      <p>按所选版本检查，非平台审核结果。下载交付包前仍会重验。</p>
      <button :disabled="busy" @click="exportReport">保存质检报告</button>
      <div v-for="line in report" :key="line.job">
        <b
          >{{ line.title }} ·
          {{ line.blockers.join("；") || "已批准，可导出主稿" }}</b
        >
        <p>
          来源绑定 {{ line.citations }} 条 · 待查 {{ line.attention }} 条 ·
          基础质检{{ line.quality ? "通过" : "未通过" }}
        </p>
        <p v-if="line.brand">
          白标 · {{ line.brand.publisher || "出品方待配置" }} ·
          {{ line.brand.accent }} ·
          <span v-if="line.brand.style?.score != null"
            >风格一致性 {{ line.brand.style.score }} 分 ·
          </span>
          {{ line.brand.warnings.join("；") || "品牌规范检查通过" }}
        </p>
        <p v-for="c in line.platforms" :key="c.channel">
          {{ c.label }}{{ c.specific ? "" : "（代检）" }}：{{
            c.issues.join("；") || "通过"
          }}
        </p>
      </div>
    </div>
    <section v-for="r in rows" :key="r.id">
      <label v-if="manage || (sharing && r.state === 'approved')">
        <input
          type="checkbox"
          :checked="picked(r)"
          :disabled="busy || (!picked(r) && picks.length >= 10)"
          @change="select(r)"
        />{{ manage ? "选择资产" : "纳入交付包" }}
      </label>
      <b>{{ r.title }}</b>
      <div class="tools">
        <button :disabled="busy" @click="emit('open', r.batch)">
          打开批次 #{{ r.batch }}
        </button>
        <button :disabled="busy" @click="review(r)">平台预检</button>
        <input
          v-model.trim="r.category"
          maxlength="28"
          aria-label="资产分类"
          placeholder="分类（留空取消）"
          :disabled="busy"
        />
        <button :disabled="busy" @click="save(r)">保存分类</button>
      </div>
      <ul v-if="active === r.id">
        <li v-for="c in checks" :key="c.channel">
          {{ c.label }} · {{ c.specific ? "平台稿" : "主稿代检" }}
          {{ c.size }}/{{ c.limit }}：{{ c.issues.join("；") || "规则通过" }}
        </li>
      </ul>
    </section>
    <button v-if="next" :disabled="busy" @click="search(next)">
      下一页资产
    </button>
  </details>
</template>
<script setup lang="ts">
import { ref } from "vue";
import {
  delivery,
  type DeskAsset,
  type AssetPin,
  type PlatformCheck,
  type InternalReport,
  type PackFormat,
} from "@/api/modules/geo_delivery";
const props = defineProps<{ campaign: number; sharing: boolean }>();
const emit = defineEmits<{ open: [batch: number] }>();
const busy = ref(false),
  message = ref(""),
  query = ref(""),
  category = ref(""),
  kind = ref("all");
const rows = ref<DeskAsset[]>([]),
  categories = ref<string[]>([]),
  next = ref<number | null>(null);
const checks = ref<PlatformCheck[]>([]),
  active = ref<number>(),
  picks = ref<DeskAsset[]>([]);
const manage = ref(false),
  many = ref(""),
  format = ref<PackFormat>("standard"),
  report = ref<InternalReport[]>([]);
function clear() {
  picks.value = [];
  report.value = [];
}
function inspect() {
  return run(async () => {
    report.value = [];
    report.value = await delivery.inspect(props.campaign, picks.value.map(pin));
  });
}
function exportReport() {
  const blob = new Blob([JSON.stringify(report.value, null, 2)], {
    type: "application/json",
  });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "内部质检-" + props.campaign + ".json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
function classifyMany() {
  if (
    !picks.value.length ||
    !window.confirm(
      "将" +
        picks.value.length +
        " 项资产的分类更改为：" +
        (many.value || "未分类") +
        "？",
    )
  )
    return;
  return run(async () => {
    const count = await delivery.categories(
      props.campaign,
      picks.value.map(pin),
      many.value,
    );
    clear();
    category.value = "";
    await load();
    message.value = "已更新 " + count + " 项分类";
  });
}
const pin = ({ batch, job, version }: DeskAsset): AssetPin => ({
  batch,
  job,
  version,
});
const picked = (r: DeskAsset) =>
  picks.value.some((p) => p.job === r.job && p.version === r.version);
function select(r: DeskAsset) {
  report.value = [];
  const was = picked(r);
  picks.value = picks.value.filter((p) => p.job !== r.job);
  if (!was && picks.value.length < 10) picks.value.push({ ...r });
}
async function run(action: () => Promise<void>) {
  if (busy.value) return;
  busy.value = true;
  message.value = "";
  try {
    await action();
  } catch (e) {
    message.value = (e as Error).message || "操作失败，请刷新后重试";
  } finally {
    busy.value = false;
  }
}
function toggle(event: Event) {
  if ((event.target as HTMLDetailsElement).open) void search();
}
async function load(before?: number) {
  active.value = undefined;
  rows.value = [];
  next.value = null;
  const page = await delivery.assets(props.campaign, {
    q: query.value,
    category: category.value,
    kind: kind.value,
    before,
  });
  rows.value = page.items;
  categories.value = page.categories;
  next.value = page.next;
  if (!page.items.length) message.value = "没有匹配资产";
}
function search(before?: number) {
  return run(() => load(before));
}
function review(r: DeskAsset) {
  return run(async () => {
    active.value = undefined;
    checks.value = await delivery.precheck(props.campaign, pin(r));
    active.value = r.id;
  });
}
function save(r: DeskAsset) {
  return run(async () => {
    await delivery.classify(props.campaign, pin(r), r.category);
    category.value = "";
    await load();
    message.value = "分类已更新";
  });
}
function download() {
  if (
    !picks.value.length ||
    !window.confirm(
      "仅打包以下当前批准稿及通过预检的专用平台稿：\n" +
        picks.value.map((r) => r.title).join("\n"),
    )
  )
    return;
  return run(async () => {
    const items = picks.value.map(pin);
    const blob =
      format.value === "standard"
        ? await delivery.packageAssets(props.campaign, items)
        : await delivery.packageAssets(props.campaign, items, format.value);
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "交付包-" + props.campaign + ".zip";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    message.value = "已生成交付包";
  });
}
</script>
<style scoped>
.asset-desk {
  margin: 12px 0;
  overflow-wrap: anywhere;
  min-width: 0;
}
summary {
  cursor: pointer;
  font-weight: 600;
  color: var(--el-color-primary);
}
section {
  padding: 12px 0;
  border-top: 1px solid var(--el-border-color);
}
form,
.tools {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 10px;
}
input,
select,
button {
  max-width: 100%;
  min-width: 0;
  padding: 7px;
  box-sizing: border-box;
}
b {
  display: block;
  margin: 6px 0;
}
.report {
  margin-block: 12px;
  padding: 10px;
  background: var(--el-fill-color-light);
}
@media (max-width: 540px) {
  button,
  input:not([type="checkbox"]),
  select {
    min-height: 44px;
  }
  form > *,
  .tools > * {
    flex: 1 1 130px;
  }
  .tools select {
    flex-basis: 100%;
  }
}
</style>
