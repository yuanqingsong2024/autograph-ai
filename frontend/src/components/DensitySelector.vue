<template>
  <el-radio-group v-model="density" aria-label="界面密度">
    <el-radio-button value="compact">紧凑</el-radio-button>
    <el-radio-button value="default">默认</el-radio-button>
    <el-radio-button value="comfortable">宽松</el-radio-button>
  </el-radio-group>
</template>
<script setup lang="ts">
const density = defineModel<string>({ required: true });
</script>
