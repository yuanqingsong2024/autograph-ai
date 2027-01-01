<template>
  <details class="library" @toggle="opened">
    <summary>团队资料库 · 选题、摘录与封面</summary>
    <p>
      默认仅当前项目可用。仅在获得许可后选择组织共享；资料不会自动成为已审核事实。
    </p>
    <div class="add">
      <select v-model="scope" aria-label="素材可见范围" :disabled="busy">
        <option value="project">仅当前项目</option>
        <option value="team">组织共享（含其他项目）</option>
      </select>
      <select v-model="kind" aria-label="资料类型" @change="body = ''">
        <option value="topic">选题</option>
        <option value="excerpt">摘录</option>
        <option value="image">图片</option>
      </select>
      <input v-model="label" placeholder="资料标题或图片说明" maxlength="100" />
      <label v-if="kind === 'image'"
        >静态 PNG · 最大 1024 像素、128 KiB<input
          type="file"
          accept="image/png"
          @change="select"
      /></label>
      <textarea
        v-else
        v-model="body"
        :maxlength="kind === 'topic' ? 500 : 1500"
        placeholder="填写选题要求或文字摘录"
      />
      <button
        type="button"
        :disabled="busy || !label.trim() || !body.trim()"
        @click="add"
      >
        添加资料
      </button>
    </div>
    <p role="status">{{ message }}</p>
    <input v-model="search" placeholder="查找团队资料" />
    <div class="cards">
      <article v-for="item in visible" :key="item.id">
        <small>{{ item.scope === "project" ? "项目专用" : "组织共享" }}</small>
        <strong>{{ item.label }}</strong>
        <img
          v-if="item.kind === 'image'"
          :src="'data:image/png;base64,' + item.body"
          :alt="item.label"
        />
        <p v-else>{{ item.body }}</p>
        <button
          v-if="item.kind === 'topic'"
          type="button"
          @click="emit('topic', item.body)"
        >
          填入写作要求
        </button>
        <small v-else>在文章编辑器中使用</small>
        <button
          v-if="item.mine"
          type="button"
          :disabled="busy"
          @click="remove(item.id)"
        >
          移除
        </button>
      </article>
    </div>
  </details>
</template>
<script setup lang="ts">
import { computed, ref } from "vue";
import { delivery, type LibraryItem } from "@/api/modules/geo_delivery";
const props = defineProps<{ campaign: number }>();
const emit = defineEmits<{ topic: [body: string] }>();
const scope = ref<LibraryItem["scope"]>("project");
const items = ref<LibraryItem[]>([]),
  kind = ref<LibraryItem["kind"]>("topic");
const search = ref(""),
  label = ref(""),
  body = ref(""),
  busy = ref(false),
  message = ref("");
const visible = computed(() =>
  items.value.filter(
    (row) =>
      row.label.includes(search.value.trim()) ||
      (row.kind !== "image" && row.body.includes(search.value.trim())),
  ),
);
async function load(fn?: () => Promise<unknown>) {
  if (busy.value) return;
  busy.value = true;
  message.value = "";
  try {
    if (fn) await fn();
    items.value = await delivery.library(props.campaign);
    message.value = "可用 " + items.value.length + " 项";
  } catch (e) {
    message.value = (e as Error).message || "操作失败";
  } finally {
    busy.value = false;
  }
}
function opened(e: Event) {
  if ((e.target as HTMLDetailsElement).open) void load();
}
function add() {
  return load(async () => {
    await delivery.share(props.campaign, {
      scope: scope.value,
      label: label.value,
      kind: kind.value,
      body: body.value,
    });
    scope.value = "project";
    label.value = body.value = "";
  });
}
function remove(id: number) {
  if (window.confirm("从资料库移除？已保存版本不受影响。"))
    return load(() => delivery.unshare(props.campaign, id));
}
function select(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  body.value = "";
  if (!file || file.size > 131072) {
    message.value = "请选择 128 KiB 以内的 PNG";
    return;
  }
  const reader = new FileReader();
  reader.onload = () => {
    if (kind.value === "image" && input.files?.[0] === file)
      body.value = String(reader.result).split(",")[1] || "";
  };
  reader.readAsDataURL(file);
}
</script>
<style scoped>
.library {
  margin: 12px 0;
  overflow-wrap: anywhere;
}
summary,
button {
  cursor: pointer;
}
.add,
.cards {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  margin: 8px 0;
}
input,
textarea,
select,
button {
  max-width: 100%;
  font: inherit;
  border: 1px solid var(--el-border-color);
  background: var(--el-bg-color);
  color: inherit;
  padding: 6px;
  border-radius: 6px;
}
button:disabled {
  opacity: 0.5;
}
article {
  background: var(--el-fill-color-light);
  padding: 10px;
  flex: 1 1 200px;
  min-width: 0;
  border-radius: 10px;
}
img {
  display: block;
  max-width: 100%;
  max-height: 130px;
}
</style>
