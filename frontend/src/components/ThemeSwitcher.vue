<template>
  <el-select v-model="theme" aria-label="主题模式" size="large">
    <el-option label="浅色主题" value="light" />
    <el-option label="深色主题" value="dark" />
    <el-option label="跟随系统" value="auto" />
  </el-select>
</template>
<script setup lang="ts">
const theme = defineModel<string>({ required: true });
</script>
