<!--
  @deprecated 此文件已弃用
  原路径: frontend/src/views/CreationCenter/components/PipelineIndicator.vue
  弃用原因: 与 PageHeader 统计重复
  迁移日期: 2025-12-10
-->

<template>
  <div class="pipeline-indicator">
    <div class="pipeline-stages">
      <div
        v-for="(stage, index) in stages"
        :key="stage.key"
        :class="['pipeline-stage', { clickable }]"
        @click="handleStageClick(stage)"
        @mouseenter="handleStageHover(stage, $event)"
        @mouseleave="handleStageLeave"
      >
        <div class="stage-icon" :style="{ backgroundColor: stage.color }">
          <el-icon>
            <component :is="stage.icon" />
          </el-icon>
          <el-badge
            v-if="stage.hasError"
            is-dot
            class="error-badge"
          />
        </div>
        <div class="stage-info">
          <span class="stage-count">{{ stage.count }}</span>
          <span class="stage-label">{{ stage.label }}</span>
        </div>
        <div v-if="index < stages.length - 1" class="stage-arrow">
          <el-icon><ArrowRight /></el-icon>
        </div>
      </div>
    </div>

    <!-- 悬停下拉 -->
    <Teleport to="body">
      <Transition name="dropdown">
        <div
          v-if="hoveredStage && recentItems.length > 0"
          class="pipeline-dropdown"
          :style="dropdownStyle"
        >
          <div class="dropdown-header">
            最近{{ hoveredStage.label }}
          </div>
          <div class="dropdown-list">
            <div
              v-for="item in recentItems"
              :key="item.id"
              class="dropdown-item"
            >
              <span class="item-title">{{ item.title }}</span>
              <span class="item-time">{{ item.time }}</span>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<script setup>
/**
 * PipelineIndicator - 内容管道指示器组件
 * 
 * @deprecated 此组件已弃用，与 PageHeader 统计重复
 * 
 * 显示各阶段数量，支持点击导航和悬停预览
 * 
 * @component
 */
import { ref } from 'vue'
import { ArrowRight } from '@element-plus/icons-vue'

const props = defineProps({
  stages: {
    type: Array,
    required: true
  },
  clickable: {
    type: Boolean,
    default: true
  }
})

const emit = defineEmits(['stage-click'])

const hoveredStage = ref(null)
const dropdownStyle = ref({})
const recentItems = ref([])

/**
 * 处理阶段点击
 */
const handleStageClick = (stage) => {
  if (props.clickable) {
    emit('stage-click', stage)
  }
}

/**
 * 处理阶段悬停
 */
const handleStageHover = (stage, event) => {
  hoveredStage.value = stage
  
  // 计算下拉位置
  const rect = event.currentTarget.getBoundingClientRect()
  dropdownStyle.value = {
    top: `${rect.bottom + 8}px`,
    left: `${rect.left}px`
  }
  
  // 模拟获取最近项目（实际应从store获取）
  recentItems.value = [
    { id: 1, title: '示例内容 1', time: '2分钟前' },
    { id: 2, title: '示例内容 2', time: '5分钟前' },
    { id: 3, title: '示例内容 3', time: '10分钟前' }
  ]
}

/**
 * 处理离开悬停
 */
const handleStageLeave = () => {
  hoveredStage.value = null
  recentItems.value = []
}
</script>

<style lang="scss" scoped>
.pipeline-indicator {
  background: var(--el-bg-color);
  border-radius: 8px;
  padding: 16px;

  .dark & {
    background: rgba(31, 41, 55, 0.6);
  }
}

.pipeline-stages {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.pipeline-stage {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  border-radius: 8px;
  transition: all 0.2s ease;

  &.clickable {
    cursor: pointer;

    &:hover {
      background: var(--el-fill-color-light);
    }
  }
}

.stage-icon {
  position: relative;
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;

  .el-icon {
    font-size: 20px;
  }
}

.error-badge {
  position: absolute;
  top: -2px;
  right: -2px;
}

.stage-info {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
}

.stage-count {
  font-size: 20px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.stage-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.stage-arrow {
  color: var(--el-text-color-placeholder);
  margin: 0 8px;
}

/* 下拉样式 */
.pipeline-dropdown {
  position: fixed;
  z-index: 2000;
  min-width: 200px;
  background: var(--el-bg-color);
  border-radius: 8px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
  overflow: hidden;

  .dark & {
    background: #1f2937;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.4);
  }
}

.dropdown-header {
  padding: 12px 16px;
  font-size: 12px;
  font-weight: 500;
  color: var(--el-text-color-secondary);
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.dropdown-list {
  max-height: 200px;
  overflow-y: auto;
}

.dropdown-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 16px;
  cursor: pointer;
  transition: background 0.2s;

  &:hover {
    background: var(--el-fill-color-light);
  }
}

.item-title {
  font-size: 13px;
  color: var(--el-text-color-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 140px;
}

.item-time {
  font-size: 11px;
  color: var(--el-text-color-secondary);
}

/* 下拉动画 */
.dropdown-enter-active,
.dropdown-leave-active {
  transition: all 0.2s ease;
}

.dropdown-enter-from,
.dropdown-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}

/* 响应式布局 */
@media (max-width: 1200px) {
  .pipeline-indicator {
    padding: 12px;
  }

  .pipeline-stage {
    padding: 10px 12px;
    gap: 10px;
  }

  .stage-icon {
    width: 36px;
    height: 36px;

    .el-icon {
      font-size: 18px;
    }
  }

  .stage-count {
    font-size: 18px;
  }

  .stage-label {
    font-size: 11px;
  }

  .stage-arrow {
    margin: 0 4px;
  }
}

@media (max-width: 992px) {
  .pipeline-stages {
    gap: 4px;
  }

  .pipeline-stage {
    padding: 8px 10px;
    gap: 8px;
  }

  .stage-icon {
    width: 32px;
    height: 32px;

    .el-icon {
      font-size: 16px;
    }
  }

  .stage-count {
    font-size: 16px;
  }
}

@media (max-width: 768px) {
  .pipeline-indicator {
    padding: 10px;
  }

  .pipeline-stages {
    flex-wrap: wrap;
    justify-content: space-around;
  }

  .pipeline-stage {
    flex: 0 0 auto;
    min-width: 100px;
  }

  .stage-arrow {
    display: none;
  }
}

@media (max-width: 480px) {
  .pipeline-stage {
    flex-direction: column;
    text-align: center;
    min-width: 80px;
    padding: 8px;
  }

  .stage-info {
    align-items: center;
  }
}
</style>
