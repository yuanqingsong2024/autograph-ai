<template>
  <el-card shadow="never">
    <template #header>
      <div class="card-header">
        <span>品牌配置</span>
      </div>
    </template>
    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-width="120px"
    >
      <el-form-item label="品牌名称" prop="brandName">
        <el-input v-model="form.brandName" placeholder="请输入品牌名称" />
      </el-form-item>
      <el-form-item label="品牌网址" prop="brandUrl">
        <el-input v-model="form.brandUrl" placeholder="请输入品牌网址（如 https://www.yourbrand.com）" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </el-form-item>
    </el-form>
  </el-card>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'

/**
 * 品牌配置（D-S4）
 * 修复前：save() 无任何校验，品牌名/网址为空也弹「品牌配置已保存」——保存假成功。
 * 修复后：品牌名称、品牌网址为必填，为空或网址格式非法时校验不通过、不保存、给明确错误。
 * 当前无后端品牌配置端点，持久化到本地（重开回读校验）；字段与上方文案一致。
 */
const formRef = ref(null)
const saving = ref(false)
const form = reactive({ brandName: '', brandUrl: '' })
const STORAGE_KEY = 'settings_brand_config'

const rules = {
  brandName: [
    { required: true, message: '品牌名称不能为空', trigger: 'blur' },
  ],
  brandUrl: [
    { required: true, message: '品牌网址不能为空', trigger: 'blur' },
    {
      validator: (_rule, value, callback) => {
        if (!value) return callback()
        try {
          const u = new URL(value)
          if (!/^https?:$/.test(u.protocol)) {
            return callback(new Error('网址需以 http:// 或 https:// 开头'))
          }
          callback()
        } catch {
          callback(new Error('请输入合法的网址（如 https://www.yourbrand.com）'))
        }
      },
      trigger: 'blur',
    },
  ],
}

// 回读：重开页面时恢复已保存值（重读校验）
onMounted(() => {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (saved) {
      const data = JSON.parse(saved)
      form.brandName = data.brandName || ''
      form.brandUrl = data.brandUrl || ''
    }
  } catch {
    // 本地数据损坏时忽略，保持空表单
  }
})

async function save() {
  if (!formRef.value) return
  try {
    await formRef.value.validate()
  } catch {
    ElMessage.error('请先修正表单中的校验错误')
    return
  }
  saving.value = true
  try {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ brandName: form.brandName, brandUrl: form.brandUrl }),
    )
    ElMessage.success('品牌配置已保存')
  } catch {
    ElMessage.error('保存失败，请重试')
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.card-header {
  font-weight: 600;
}
</style>
