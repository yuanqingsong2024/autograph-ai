<template>
  <div 
    class="page-header"
    :class="headerClasses"
    role="banner"
  >
    <!-- 背景装饰层 - Requirements 2.3: gradient and pattern decoration -->
    <div class="header-background" aria-hidden="true">
      <div class="header-gradient"></div>
      <div class="header-pattern"></div>
    </div>
    
    <!-- 内容层 -->
    <div :class="contentClasses">
      <div :class="textClasses">
        <h1 
          :class="titleClasses"
          :id="titleId"
        >
          <el-icon 
            v-if="icon" 
            :class="iconClasses"
            aria-hidden="true"
          >
            <component :is="icon" />
          </el-icon>
          {{ title }}
        </h1>
        <p 
          v-if="subtitle" 
          :class="subtitleClasses"
          :id="subtitleId"
        >
          {{ subtitle }}
        </p>
      </div>
      
      <!-- 统计卡片区域 - Requirements 2.2: consistent stat card sizing -->
      <div 
        v-if="shouldShowStats" 
        :class="statsClasses"
        role="region"
        :aria-labelledby="titleId"
        aria-label="页面统计信息"
      >
        <StatCard
          v-for="(stat, index) in cachedStats"
          :key="`${stat.label}-${index}`"
          :value="stat.value"
          :label="stat.label"
          :icon="stat.icon"
          :type="stat.type || 'primary'"
          :animation-delay="index * 100"
          :reduce-motion="shouldReduceMotion"
          :stat-id="`stat-${componentId}-${index}`"
          :clickable="stat.clickable || false"
          :loading="stat.loading || false"
          :on-click="stat.onClick"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import StatCard from './StatCard.vue'
import { useReducedMotion } from '@/composables/useReducedMotion'

const props = defineProps({
  title: {
    type: String,
    default: '页面标题'
  },
  subtitle: {
    type: String,
    default: ''
  },
  icon: {
    type: [String, Object, null],
    default: null
  },
  stats: {
    type: Array,
    default: () => []
  },
  compact: {
    type: Boolean,
    default: true
  }
})

// 使用减少动画偏好设置
const { prefersReducedMotion } = useReducedMotion()
const shouldReduceMotion = computed(() => prefersReducedMotion.value)

// 高对比度模式检测
const isHighContrast = ref(false)

// 生成唯一ID用于ARIA标签 - 使用缓存避免每次重新计算
const componentId = Math.random().toString(36).substr(2, 9)
const titleId = computed(() => `page-header-title-${componentId}`)
const subtitleId = computed(() => `page-header-subtitle-${componentId}`)

// Computed classes for compact variant support - Requirements 2.1
const headerClasses = computed(() => ({
  'page-header-compact': props.compact,
  'reduce-motion': shouldReduceMotion.value,
  'high-contrast': isHighContrast.value
}))

const contentClasses = computed(() => [
  'header-content',
  { 'header-content-compact': props.compact }
])

const textClasses = computed(() => [
  'header-text',
  { 'header-text-compact': props.compact }
])

const titleClasses = computed(() => [
  'header-title',
  { 'header-title-compact': props.compact }
])

const iconClasses = computed(() => [
  'title-icon',
  { 'title-icon-compact': props.compact }
])

const subtitleClasses = computed(() => [
  'header-subtitle',
  { 'header-subtitle-compact': props.compact }
])

const statsClasses = computed(() => [
  'header-stats',
  { 'header-stats-compact': props.compact }
])

// 使用computed缓存统计数据计算，避免不必要的重新渲染
const cachedStats = computed(() => {
  // 过滤并验证统计数据
  return props.stats.filter(stat => 
    stat && 
    stat.value !== undefined && 
    stat.label && 
    stat.icon
  )
})

// 使用computed缓存是否显示统计区域
const shouldShowStats = computed(() => cachedStats.value.length > 0)

// 防抖函数 - 用于处理频繁更新
const debounce = (fn, delay) => {
  let timeoutId = null
  return (...args) => {
    if (timeoutId) clearTimeout(timeoutId)
    timeoutId = setTimeout(() => fn(...args), delay)
  }
}

// 节流函数 - 用于处理高频事件
const throttle = (fn, limit) => {
  let inThrottle = false
  return (...args) => {
    if (!inThrottle) {
      fn(...args)
      inThrottle = true
      setTimeout(() => inThrottle = false, limit)
    }
  }
}

// 检测高对比度模式 - 使用节流避免频繁检测
const detectHighContrast = throttle(() => {
  // 检测Windows高对比度模式
  if (window.matchMedia) {
    const highContrastQuery = window.matchMedia('(prefers-contrast: high)')
    isHighContrast.value = highContrastQuery.matches
    
    // 监听高对比度模式变化 - 使用防抖避免频繁更新
    const handleChange = debounce((e) => {
      isHighContrast.value = e.matches
    }, 150)
    
    highContrastQuery.addEventListener('change', handleChange)
  }
}, 100)

// 使用watch监听stats变化，但使用防抖避免频繁重渲染
watch(() => props.stats, debounce(() => {
  // 统计数据变化时的处理逻辑
  // computed会自动处理缓存，这里只是触发更新
}, 200), { deep: true })

onMounted(() => {
  detectHighContrast()
})
</script>

<style scoped>
/* 组件样式将由统一的CSS文件提供 */
</style>
