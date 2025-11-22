<template>
  <div class="test-panel">
    <div class="test-header">
      <h4>API连接测试</h4>
      <p class="test-description">测试API配置是否正确</p>
    </div>

    <div class="test-actions">
      <el-button
        type="primary"
        :loading="testing"
        :disabled="!configured"
        @click="handleTest"
      >
        <el-icon v-if="!testing"><Connection /></el-icon>
        {{ testing ? '测试中...' : '测试连接' }}
      </el-button>

      <el-button
        v-if="showTestAll"
        type="default"
        :loading="testingAll"
        @click="handleTestAll"
      >
        <el-icon v-if="!testingAll"><Connection /></el-icon>
        {{ testingAll ? '测试中...' : '测试所有服务' }}
      </el-button>
    </div>

    <div v-if="testResult" class="test-result" :class="testResult.type">
      <el-icon v-if="testResult.type === 'success'"><CircleCheck /></el-icon>
      <el-icon v-else><CircleClose /></el-icon>
      <span>{{ testResult.message }}</span>
    </div>
  </div>
</template>

<script setup>
/**
 * TestPanel - API测试面板组件
 * 
 * @component
 * @example
 * <TestPanel
 *   :service-id="serviceId"
 *   :configured="isConfigured"
 *   :testing="isTesting"
 *   @test="handleTest"
 * />
 */
import { ref, computed } from 'vue'
import { Connection, CircleCheck, CircleClose } from '@element-plus/icons-vue'

/**
 * Props定义
 */
const props = defineProps({
  /** 服务ID */
  serviceId: {
    type: String,
    required: true
  },
  /** 是否已配置 */
  configured: {
    type: Boolean,
    default: false
  },
  /** 是否正在测试 */
  testing: {
    type: Boolean,
    default: false
  },
  /** 是否显示测试所有按钮 */
  showTestAll: {
    type: Boolean,
    default: false
  },
  /** 是否正在测试所有服务 */
  testingAll: {
    type: Boolean,
    default: false
  }
})

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 测试单个服务 */
  test: (serviceId) => true,
  /** 测试所有服务 */
  testAll: () => true
})

// 测试结果
const testResult = ref(null)

// 处理测试
const handleTest = () => {
  if (!props.configured) {
    return
  }
  testResult.value = null
  emit('test', props.serviceId)
}

// 处理测试所有
const handleTestAll = () => {
  testResult.value = null
  emit('testAll')
}

// 设置测试结果（供父组件调用）
const setTestResult = (result) => {
  testResult.value = result
}

// 暴露方法给父组件
defineExpose({
  setTestResult
})
</script>

<style scoped>
.test-panel {
  padding: 16px;
  background: var(--el-bg-color-page);
  border-radius: 8px;
  margin-top: 16px;
}

.test-header {
  margin-bottom: 16px;
}

.test-header h4 {
  margin: 0 0 4px 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.test-description {
  margin: 0;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.test-actions {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

.test-result {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px;
  border-radius: 6px;
  font-size: 14px;
}

.test-result.success {
  background: var(--el-color-success-light-9);
  color: var(--el-color-success);
}

.test-result.error {
  background: var(--el-color-error-light-9);
  color: var(--el-color-error);
}

.test-result .el-icon {
  font-size: 18px;
}
</style>
