<template>
  <section v-if="value" class="extras">
    <img
      v-if="value.cover"
      :src="'data:image/png;base64,' + value.cover.png"
      :alt="value.cover.alt"
    />
    <p v-if="value.summary"><strong>摘要</strong> · {{ value.summary }}</p>
    <p v-if="value.keywords?.length">
      关键词：{{ value.keywords.join(" · ") }}
    </p>
    <details v-for="(copy, k) in value.channels" :key="k">
      <summary>{{ names[k] }} · 配套文案</summary>
      <p>{{ copy }}</p>
    </details>
  </section>
</template>
<script setup lang="ts">
import type { Edition } from "@/api/modules/geo_delivery";
defineProps<{ value?: Edition }>();
const names = { wechat: "公众号", qa: "问答", social: "社交短帖" };
</script>
<style scoped>
img {
  display: block;
  max-width: 100%;
  max-height: 240px;
  object-fit: contain;
  margin: 8px 0;
}
p {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
details {
  padding: 10px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
  margin: 6px 0;
}
summary {
  cursor: pointer;
}
</style>
