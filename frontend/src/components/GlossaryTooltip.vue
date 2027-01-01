<template>
  <el-popover placement="top" :width="260" trigger="click" :title="title">
    <template #reference>
      <button class="term" type="button" :aria-label="'解释' + title"><slot>{{ title }} ⓘ</slot></button>
    </template>
    <div>{{ description }}</div>
    <router-link v-if="link" :to="link">了解更多</router-link>
  </el-popover>
</template>
<script setup lang="ts">
defineProps<{ title: string; description: string; link?: string }>();
</script>
<style scoped>
.term { cursor: help; font: inherit; color: var(--el-color-primary); background: none; padding: 2px; border: 0; border-bottom: 1px dotted; }
</style>
