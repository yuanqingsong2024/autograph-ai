<template>
  <el-button link type="primary" @click="open">核查品牌知识</el-button>
  <el-drawer
    v-model="visible"
    append-to-body
    title="品牌知识 · 已选快照"
    size="min(520px,100vw)"
  >
    <form @submit.prevent="load">
      <el-input
        v-model="q"
        aria-label="搜索快照"
        placeholder="事实、类型或来源"
        maxlength="100"
      />
      <el-button native-type="submit" :disabled="busy">搜索</el-button>
    </form>
    <p v-if="error" role="alert">{{ error }}</p>
    <template v-if="records">
      <p>匹配 {{ records.total }} 条，最多显示 100 条。检索不会修改快照。</p>
      <article v-for="r in records.items" :key="r.id">
        <strong
          >#{{ r.id }} ·
          {{ r.kind === "prohibited_claim" ? "禁用表述" : r.kind }}</strong
        >
        <p>{{ r.text }}</p>
        <small>来源：{{ r.sources.join("、") || "待补充" }}</small>
        <p v-if="r.expires">
          {{ r.soon ? "即将到期：" : "有效至："
          }}{{ new Date(r.expires).toLocaleDateString() }}
        </p>
        <p v-if="r.duplicate">与修订 #{{ r.duplicate }} 内容重复</p>
      </article>
    </template>
  </el-drawer>
</template>
<script setup lang="ts">
import { ref } from "vue";
import { delivery, type Knowledge } from "@/api/modules/geo_delivery";
const props = defineProps<{ campaign: number; snapshot: number }>();
const visible = ref(false),
  q = ref(""),
  busy = ref(false),
  error = ref("");
const records = ref<Knowledge>();
function open() {
  visible.value = true;
  void load();
}
async function load() {
  if (busy.value) return;
  busy.value = true;
  error.value = "";
  records.value = undefined;
  try {
    records.value = await delivery.knowledge(
      props.campaign,
      props.snapshot,
      q.value.trim(),
    );
  } catch (e) {
    error.value = (e as Error).message || "请检查快照有效期";
  } finally {
    busy.value = false;
  }
}
</script>
<style scoped>
form {
  display: flex;
  gap: 8px;
}
article {
  border-top: 1px solid var(--el-border-color);
  padding: 16px 0;
  overflow-wrap: anywhere;
}
</style>
