<template>
  <el-drawer
    v-model="visible"
    :title="title"
    :size="size"
    :direction="direction"
    :before-close="handleClose"
    destroy-on-close
  >
    <template #header>
      <div class="drawer-header">
        <span class="drawer-title">{{ title }}</span>
        <el-tag type="info" size="small">Schema 生成器</el-tag>
      </div>
    </template>

    <div class="drawer-body">
      <SchemaGeneratorForm
        ref="formRef"
        :prefill="prefill"
        :generating="generating"
        @generate="handleGenerate"
        @update:generating="$emit('update:generating', $event)"
      />
    </div>
  </el-drawer>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import SchemaGeneratorForm from './SchemaGeneratorForm.vue'
import type { SchemaPrefill, SchemaResult } from '@/api/modules/geoSchema'

// Props
interface Props {
    modelValue: boolean
    prefill?: SchemaPrefill
    title?: string
    size?: string
    direction?: 'ltr' | 'rtl' | 'ttb' | 'btt'
}

const props = withDefaults(defineProps<Props>(), {
    prefill: () => ({}),
    title: '生成 Schema 结构化数据',
    size: '600px',
    direction: 'rtl',
})

// Emits
const emit = defineEmits<{
    'update:modelValue': [value: boolean]
    'update:generating': [value: boolean]
    generate: [payload: any]
    success: [result: SchemaResult]
}>()

// 状态
const visible = ref(props.modelValue)
const generating = ref(false)
const formRef = ref<InstanceType<typeof SchemaGeneratorForm> | null>(null)

// 监听 modelValue
watch(() => props.modelValue, (val) => {
    visible.value = val
})

watch(visible, (val) => {
    emit('update:modelValue', val)
})

// 处理生成
async function handleGenerate(payload: any) {
    emit('generate', payload)
}

// 设置结果
function setResult(result: SchemaResult | null) {
    formRef.value?.setResult(result)
}

// 设置错误
function setError(error: string) {
    formRef.value?.setError(error)
}

// 关闭前处理
function handleClose(done: () => void) {
    done()
}

defineExpose({ setResult, setError })
</script>

<style scoped lang="scss">
.drawer-header {
    display: flex;
    align-items: center;
    gap: 12px;
}

.drawer-title {
    font-weight: 600;
    font-size: 16px;
}

.drawer-body {
    height: 100%;
    overflow-y: auto;
}
</style>
