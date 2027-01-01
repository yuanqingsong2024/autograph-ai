<template>
  <el-button @click="open">我的待审</el-button>
  <el-drawer
    v-model="visible"
    title="我的待审 · 最早 20 项"
    size="min(620px,100vw)"
    append-to-body
  >
    <p v-if="error" role="alert">{{ error }}</p>
    <el-button :disabled="busy" @click="open">刷新待审</el-button>
    <p v-if="!busy && !error && !rows.length">暂无指派给你的稿件</p>
    <article
      v-for="{ project, item, comments } in rows"
      :key="item.version_id!"
    >
      <template v-if="item.blind && item.version_id">
        <h3>{{ project }} · 双稿盲评</h3>
        <p>{{ item.question }}</p>
        <BlindPair :version="item.version_id" @done="open" />
      </template>
      <template v-else>
        <h3>{{ project }} · {{ item.title }}</h3>
        <p>{{ item.question }}</p>
        <pre>{{ item.draft }}</pre>
        <p v-for="(s, i) in item.sources" :key="i">
          来源 #{{ s.source_ids.join("、#") }}：{{ s.text }}
        </p>
        <pre>{{ JSON.stringify(item.structure, null, 2) }}</pre>
        <p v-for="(c, i) in comments" :key="i">
          {{ c.author }}：{{ c.message }}
        </p>
        <el-input
          v-model="messages[item.version_id!]"
          aria-label="审稿回复"
          maxlength="500"
          placeholder="填写评论或审核意见"
        />
        <div class="actions">
          <el-button
            v-for="(name, action) in actions"
            :key="action"
            :disabled="busy || !messages[item.version_id!]?.trim()"
            @click="reply(item.version_id!, action)"
            >{{ name }}</el-button
          >
        </div>
      </template>
    </article>
  </el-drawer>
</template>
<script setup lang="ts">
import BlindPair from "@/views/GEO/components/BlindPair.vue";
import { ref } from "vue";
import { delivery } from "@/api/modules/geo_delivery";
const visible = ref(false),
  busy = ref(false),
  error = ref("");
const rows = ref<Awaited<ReturnType<typeof delivery.inbox>>>([]);
const messages = ref<Record<number, string>>({});
const actions = { comment: "评论", reject: "退回修改", approve: "确认批准" };
async function open() {
  visible.value = true;
  await load();
}
async function reply(id: number, action: string) {
  await load(() =>
    delivery.reply(id, action, messages.value[id]).then(() => {
      messages.value[id] = "";
    }),
  );
}
async function load(send?: () => Promise<void>) {
  if (busy.value) return;
  busy.value = true;
  error.value = "";
  try {
    if (send) await send();
    rows.value = await delivery.inbox();
  } catch (e) {
    rows.value = [];
    error.value = (e as Error).message || "请刷新待审列表";
  } finally {
    busy.value = false;
  }
}
</script>
<style scoped>
article {
  margin: 16px 0;
  padding: 12px;
  background: var(--el-fill-color-light);
  border-radius: 10px;
  overflow-wrap: anywhere;
}
.actions {
  margin-top: 12px;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
pre {
  white-space: pre-wrap;
  font: inherit;
}
</style>
