<template>
  <div 
    class="result-item-card" 
    :class="{ 'is-selected': selected }"
    @click="handleCardClick"
  >
    <!-- 选择框 -->
    <div class="card-checkbox" @click.stop>
      <el-checkbox 
        :model-value="selected" 
        @change="handleSelect"
      />
    </div>

    <!-- 内容区域 -->
    <div class="card-content">
      <!-- 头部：标题和平台标签 -->
      <div class="card-header">
        <el-tag 
          :type="getPlatformTagType(item.source)" 
          size="small" 
          class="platform-tag"
        >
          {{ getPlatformLabel(item.source) }}
        </el-tag>
        <h4 class="card-title" :title="item.title">
          {{ item.title || '无标题' }}
        </h4>
      </div>

      <!-- 关键词匹配标签 - 需求 1.3 -->
      <div v-if="showKeywordBadge" class="card-keyword-badges">
        <KeywordMatchBadge
          :keywords="searchKeywords"
          :matched-keywords="matchedKeywords"
          :is-fallback="isFallback"
          :fallback-reason="fallbackReason"
          :relevance-score="relevanceScore"
          :show-relevance-score="showRelevanceScore"
        />
      </div>

      <!-- 内容预览 -->
      <div class="card-body">
        <p class="content-preview" :title="item.content">
          {{ getContentPreview(item.content) }}
        </p>
      </div>

      <!-- 图片缩略图 - Requirements: 5.6 -->
      <div v-if="showImages && hasImages" class="card-images">
        <div 
          v-for="(image, index) in displayImages" 
          :key="index"
          class="image-thumbnail"
        >
          <el-image
            :src="image.url"
            fit="cover"
            lazy
            class="thumbnail-img"
          >
            <template #error>
              <div class="image-error">
                <el-icon><PictureFilled /></el-icon>
              </div>
            </template>
          </el-image>
        </div>
        <div v-if="moreImagesCount > 0" class="more-images">
          +{{ moreImagesCount }}
        </div>
      </div>

      <!-- 底部：元信息 -->
      <div class="card-footer">
        <div class="meta-info">
          <span v-if="item.author" class="meta-item">
            <el-icon><User /></el-icon>
            {{ item.author }}
          </span>
          <span v-if="item.created_at" class="meta-item">
            <el-icon><Clock /></el-icon>
            {{ formatTime(item.created_at) }}
          </span>
          <span v-if="imageCount > 0" class="meta-item image-count">
            <el-icon><Picture /></el-icon>
            {{ imageCount }} 张图片
          </span>
        </div>
        <el-button 
          type="primary" 
          text 
          size="small"
          @click.stop="handlePreview"
        >
          <el-icon><View /></el-icon>
          查看
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
/**
 * ResultItemCard - 采集结果项卡片组件
 * 
 * 显示单个采集结果的卡片，支持选择和预览
 * 
 * Requirements: 1.3, 5.2, 5.6
 */
import { computed } from 'vue'
import {
  PictureFilled,
  User,
  Clock,
  Picture,
  View
} from '@element-plus/icons-vue'
import KeywordMatchBadge from './KeywordMatchBadge.vue'

const props = defineProps({
  /**
   * 结果项数据
   */
  item: {
    type: Object,
    required: true
  },
  /**
   * 是否选中
   */
  selected: {
    type: Boolean,
    default: false
  },
  /**
   * 是否显示图片缩略图
   */
  showImages: {
    type: Boolean,
    default: true
  },
  /**
   * 搜索使用的关键词 - 需求 1.3
   */
  searchKeywords: {
    type: Array,
    default: () => []
  },
  /**
   * 是否为降级结果（热门话题） - 需求 1.3
   */
  isFallback: {
    type: Boolean,
    default: false
  },
  /**
   * 降级原因 - 需求 1.3
   */
  fallbackReason: {
    type: String,
    default: ''
  },
  /**
   * 是否显示相关度评分 - 需求 1.3
   */
  showRelevanceScore: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['select', 'preview'])

// 最大显示图片数量
const MAX_DISPLAY_IMAGES = 4

/**
 * 需求 1.3: 是否显示关键词匹配标签
 * 当有搜索关键词或为降级结果时显示
 */
const showKeywordBadge = computed(() => {
  return (props.searchKeywords && props.searchKeywords.length > 0) || props.isFallback
})

/**
 * 需求 1.3: 计算匹配的关键词
 * 检查标题和内容中是否包含搜索关键词
 */
const matchedKeywords = computed(() => {
  if (!props.searchKeywords || props.searchKeywords.length === 0) {
    return []
  }
  
  const title = (props.item.title || '').toLowerCase()
  const content = (props.item.content || '').toLowerCase()
  const text = title + ' ' + content
  
  return props.searchKeywords.filter(keyword => {
    if (!keyword) return false
    return text.includes(keyword.toLowerCase())
  })
})

/**
 * 需求 1.3: 计算相关度评分
 * 基于匹配关键词数量和位置计算
 */
const relevanceScore = computed(() => {
  if (!props.searchKeywords || props.searchKeywords.length === 0) {
    return 0
  }
  
  // 如果是降级结果，相关度为0
  if (props.isFallback) {
    return 0
  }
  
  const matchCount = matchedKeywords.value.length
  const totalKeywords = props.searchKeywords.length
  
  // 基础分数：匹配关键词比例
  let score = matchCount / totalKeywords
  
  // 标题匹配加分
  const title = (props.item.title || '').toLowerCase()
  const titleMatches = props.searchKeywords.filter(k => k && title.includes(k.toLowerCase())).length
  if (titleMatches > 0) {
    score += 0.2 * (titleMatches / totalKeywords)
  }
  
  // 从元数据中获取相关度评分（如果有）
  if (props.item.metadata?.relevance_score !== undefined) {
    score = props.item.metadata.relevance_score
  }
  
  return Math.min(1, score)
})

/**
 * 检查是否有图片
 */
const hasImages = computed(() => {
  const hasFeatured = props.item.featured_image && props.item.featured_image.url
  const hasOtherImages = props.item.images && props.item.images.length > 0
  return hasFeatured || hasOtherImages
})

/**
 * 获取图片总数
 */
const imageCount = computed(() => {
  let count = 0
  if (props.item.featured_image && props.item.featured_image.url) {
    count++
  }
  if (props.item.images && props.item.images.length > 0) {
    count += props.item.images.length
  }
  return count
})

/**
 * 获取要显示的图片列表（最多4张）
 */
const displayImages = computed(() => {
  const images = []
  
  // 添加特色图片
  if (props.item.featured_image && props.item.featured_image.url) {
    images.push(props.item.featured_image)
  }
  
  // 添加其他图片
  if (props.item.images && props.item.images.length > 0) {
    images.push(...props.item.images)
  }
  
  return images.slice(0, MAX_DISPLAY_IMAGES)
})

/**
 * 获取更多图片数量
 */
const moreImagesCount = computed(() => {
  return Math.max(0, imageCount.value - MAX_DISPLAY_IMAGES)
})

/**
 * 获取平台标签类型
 * @param {string} source - 平台标识
 * @returns {string}
 */
const getPlatformTagType = (source) => {
  const typeMap = {
    weibo: 'danger',
    zhihu: 'primary',
    baidu: '',
    toutiao: 'warning',
    douyin: 'info',
    xiaohongshu: 'danger',
    bilibili: 'primary',
    kuaishou: 'warning'
  }
  return typeMap[source] || 'info'
}

/**
 * 获取平台标签文本
 * @param {string} source - 平台标识
 * @returns {string}
 */
const getPlatformLabel = (source) => {
  const labelMap = {
    weibo: '微博',
    zhihu: '知乎',
    baidu: '百度',
    toutiao: '今日头条',
    douyin: '抖音',
    xiaohongshu: '小红书',
    bilibili: 'B站',
    kuaishou: '快手'
  }
  return labelMap[source] || source || '未知平台'
}

/**
 * 获取内容预览（截断到100字符）
 * @param {string} content - 原始内容
 * @returns {string}
 */
const getContentPreview = (content) => {
  if (!content) return '暂无内容预览'
  const maxLength = 100
  if (content.length <= maxLength) return content
  return content.substring(0, maxLength) + '...'
}

/**
 * 格式化时间
 * @param {string} dateStr - 日期字符串
 * @returns {string}
 */
const formatTime = (dateStr) => {
  if (!dateStr) return ''
  try {
    const date = new Date(dateStr)
    const now = new Date()
    const diff = now - date
    
    // 小于1分钟
    if (diff < 60000) return '刚刚'
    // 小于1小时
    if (diff < 3600000) return `${Math.floor(diff / 60000)}分钟前`
    // 小于24小时
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}小时前`
    // 小于7天
    if (diff < 604800000) return `${Math.floor(diff / 86400000)}天前`
    
    // 超过7天显示日期
    return date.toLocaleDateString('zh-CN', {
      month: '2-digit',
      day: '2-digit'
    })
  } catch {
    return dateStr
  }
}

/**
 * 处理卡片点击（切换选中状态）
 */
const handleCardClick = () => {
  emit('select', props.item.id)
}

/**
 * 处理复选框选择
 */
const handleSelect = () => {
  emit('select', props.item.id)
}

/**
 * 处理预览点击
 */
const handlePreview = () => {
  emit('preview', props.item)
}
</script>

<style scoped>
.result-item-card {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 16px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-light);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.result-item-card:hover {
  border-color: var(--el-color-primary-light-5);
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

.result-item-card.is-selected {
  border-color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}

/* 选择框 */
.card-checkbox {
  flex-shrink: 0;
  padding-top: 2px;
}

/* 内容区域 */
.card-content {
  flex: 1;
  min-width: 0;
}

/* 头部 */
.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.platform-tag {
  flex-shrink: 0;
}

.card-title {
  flex: 1;
  margin: 0;
  font-size: 15px;
  font-weight: 500;
  color: var(--el-text-color-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* 关键词匹配标签区域 - 需求 1.3 */
.card-keyword-badges {
  margin-bottom: 8px;
}

/* 内容预览 */
.card-body {
  margin-bottom: 12px;
}

.content-preview {
  margin: 0;
  font-size: 13px;
  line-height: 1.6;
  color: var(--el-text-color-regular);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* 图片缩略图 */
.card-images {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.image-thumbnail {
  width: 60px;
  height: 60px;
  border-radius: 6px;
  overflow: hidden;
  flex-shrink: 0;
}

.thumbnail-img {
  width: 100%;
  height: 100%;
}

.image-error {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  background: var(--el-fill-color-light);
  color: var(--el-text-color-placeholder);
}

.more-images {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 60px;
  height: 60px;
  border-radius: 6px;
  background: var(--el-fill-color-light);
  color: var(--el-text-color-secondary);
  font-size: 14px;
  font-weight: 500;
}

/* 底部 */
.card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.meta-info {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.meta-item .el-icon {
  font-size: 14px;
}

.meta-item.image-count {
  color: var(--el-color-primary);
}

/* 暗色主题适配 */
:deep(.dark) .result-item-card,
.dark .result-item-card {
  background: var(--el-fill-color-darker);
  border-color: var(--el-border-color-darker);
}

:deep(.dark) .result-item-card.is-selected,
.dark .result-item-card.is-selected {
  background: var(--el-color-primary-dark-2);
}

:deep(.dark) .more-images,
.dark .more-images {
  background: var(--el-fill-color-dark);
}

/* 响应式布局 */
@media (max-width: 768px) {
  .result-item-card {
    padding: 12px;
  }
  
  .card-images {
    flex-wrap: wrap;
  }
  
  .image-thumbnail,
  .more-images {
    width: 50px;
    height: 50px;
  }
  
  .card-footer {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }
}
</style>
