/**
 * useHotTopics - 热门话题逻辑 composable
 * 
 * 管理热门话题的获取、缓存和刷新
 * 从后端 RSSHub 服务获取真实热门话题数据
 * 
 * Requirements: 1.1, 1.2, 1.3, 2.1, 2.2, 3.1, 3.2, 4.1, 4.2, 4.3
 */

import { ref, computed } from 'vue'
import api from '@/api'

// 缓存配置
const CACHE_KEY = 'hot-topics-cache'
const CACHE_DURATION = 5 * 60 * 1000 // 5分钟缓存

/**
 * 热门话题管理
 * @returns {Object} 热门话题状态和方法
 */
export function useHotTopics() {
  // 状态
  const topics = ref([])
  const loading = ref(false)
  const error = ref(null)
  const lastFetchTime = ref(null)
  const dataSource = ref(null) // 'rsshub' | 'cache' | 'mock'
  
  // 计算属性
  const hasTopics = computed(() => topics.value.length > 0)
  const isCacheValid = computed(() => {
    if (!lastFetchTime.value) return false
    return Date.now() - lastFetchTime.value < CACHE_DURATION
  })
  
  /**
   * 从缓存加载数据
   */
  const loadFromCache = () => {
    try {
      const cached = localStorage.getItem(CACHE_KEY)
      if (cached) {
        const { data, timestamp } = JSON.parse(cached)
        if (Date.now() - timestamp < CACHE_DURATION) {
          topics.value = data
          lastFetchTime.value = timestamp
          dataSource.value = 'cache'
          return true
        }
      }
    } catch (e) {
      console.warn('Failed to load hot topics from cache:', e)
    }
    return false
  }
  
  /**
   * 保存到缓存
   */
  const saveToCache = (data) => {
    try {
      const cacheData = {
        data,
        timestamp: Date.now()
      }
      localStorage.setItem(CACHE_KEY, JSON.stringify(cacheData))
    } catch (e) {
      console.warn('Failed to save hot topics to cache:', e)
    }
  }
  
  /**
   * 获取热门话题
   * @param {boolean} forceRefresh - 是否强制刷新
   * @param {string} platform - 平台过滤
   * @param {number} limit - 数量限制
   */
  const fetchTopics = async (forceRefresh = false, platform = null, limit = 20) => {
    // 如果缓存有效且不强制刷新，使用缓存
    if (!forceRefresh && isCacheValid.value) {
      return
    }
    
    // 尝试从本地缓存加载
    if (!forceRefresh && loadFromCache()) {
      return
    }
    
    loading.value = true
    error.value = null
    
    try {
      // 调用后端 API
      const response = await api.trending.getTopics({
        platform,
        limit,
        forceRefresh
      })
      
      if (response?.status === 'success' && response?.data?.topics) {
        topics.value = response.data.topics
        lastFetchTime.value = Date.now()
        dataSource.value = response.data.source || 'rsshub'
        
        // 保存到本地缓存
        saveToCache(topics.value)
        
        // 如果有警告信息，记录但不阻断
        if (response.data.warning) {
          console.warn('Hot topics warning:', response.data.warning)
        }
      } else {
        throw new Error(response?.message || '获取热门话题失败')
      }
    } catch (err) {
      console.error('Failed to fetch hot topics:', err)
      error.value = err.message || '获取热门话题失败'
      
      // 尝试使用本地缓存数据
      if (loadFromCache()) {
        error.value = null // 清除错误，因为有缓存数据可用
        console.info('Using cached hot topics due to API error')
      } else {
        // 无缓存时使用模拟数据作为最后降级
        topics.value = generateMockTopics()
        dataSource.value = 'mock'
        lastFetchTime.value = Date.now()
      }
    } finally {
      loading.value = false
    }
  }
  
  /**
   * 刷新热门话题
   */
  const refreshTopics = async () => {
    await fetchTopics(true)
  }
  
  /**
   * 按平台过滤话题
   * @param {string} platform - 平台标识
   */
  const filterByPlatform = (platform) => {
    if (!platform || platform === 'all') return topics.value
    return topics.value.filter(topic => topic.platform === platform)
  }
  
  /**
   * 获取热门话题（前N个）
   * @param {number} count - 数量
   */
  const getTopTopics = (count = 5) => {
    return topics.value.slice(0, count)
  }
  
  /**
   * 清除缓存
   */
  const clearCache = () => {
    try {
      localStorage.removeItem(CACHE_KEY)
      lastFetchTime.value = null
    } catch (e) {
      console.warn('Failed to clear hot topics cache:', e)
    }
  }
  
  /**
   * 生成模拟数据（降级使用）
   */
  const generateMockTopics = () => {
    const platforms = ['weibo', 'zhihu', 'baidu', '36kr', 'ithome']
    const trends = ['up', 'down', 'stable']
    const mockTitles = [
      '年度热门话题盘点',
      'AI技术最新突破',
      '科技新品发布会',
      '热门影视剧推荐',
      '健康生活方式',
      '职场技能提升',
      '旅游攻略分享',
      '美食探店推荐',
      '时尚穿搭指南',
      '数码产品评测'
    ]
    
    return mockTitles.map((title, index) => ({
      id: `mock-topic-${index + 1}`,
      title,
      platform: platforms[index % platforms.length],
      heatIndex: Math.floor(Math.random() * 10000) + 1000,
      trend: trends[Math.floor(Math.random() * trends.length)],
      url: `https://example.com/topic/${index + 1}`,
      rank: index + 1
    })).sort((a, b) => b.heatIndex - a.heatIndex)
  }
  
  return {
    // 状态
    topics,
    loading,
    error,
    hasTopics,
    isCacheValid,
    dataSource,
    
    // 方法
    fetchTopics,
    refreshTopics,
    filterByPlatform,
    getTopTopics,
    loadFromCache,
    clearCache
  }
}

export default useHotTopics
