<template>
  <el-card shadow="never">
    <template #header>
      <div class="card-header">
        <span>品牌配置</span>
      </div>
    </template>
    <el-form label-width="120px">
      <el-form-item label="品牌名称">
        <el-input v-model="brandName" placeholder="输入品牌名称" />
      </el-form-item>
      <el-form-item label="品牌网址">
        <el-input v-model="brandUrl" placeholder="https://example.com" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" @click="save">保存</el-button>
      </el-form-item>
    </el-form>
  </el-card>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'

const brandName = ref('')
const brandUrl = ref('')

function save() {
  ElMessage.success('品牌配置已保存')
}
</script>

<style scoped>
.card-header {
  font-weight: 600;
}
</style>
