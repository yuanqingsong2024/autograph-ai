/**
 * 排名追踪 Store
 * 
 * 使用 Pinia 管理排名追踪状态
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { rankTracking } from '@/api'
import type {
  RankTrackingConfig,
  ConfigDetail,
  RankPosition,
  RankTrend,
  PositionMatrix,
  CreateConfigRequest,
  UpdateConfigRequest
} from '@/api/modules/rankTracking'

export const useRankTrackingStore = defineStore('rankTracking', () => {
  // State
  const configs = ref<RankTrackingConfig[]>([])
  const currentConfig = ref<ConfigDetail | null>(null)
  const currentResults = ref<{
    positions: RankPosition[]
    summary: any
  } | null>(null)
  const trendData = ref<RankTrend[]>([])
  const positionMatrix = ref<PositionMatrix[]>([])
  
  const loading = ref(false)
  const checking = ref(false)
  const error = ref<string | null>(null)
  
  // Pagination
  const pagination = ref({
    page: 1,
    pageSize: 20,
    total: 0
  })

  // Computed
  const activeConfigs = computed(() => 
    configs.value.filter(c => c.is_active)
  )
  
  const totalKeywords = computed(() => 
    configs.value.reduce((sum, c) => sum + (c.keyword_count || 0), 0)
  )
  
  const top10Keywords = computed(() => {
    let count = 0
    configs.value.forEach(c => {
      if (c.summary) {
        count += (c.summary.top3 || 0) + (c.summary.top4to10 || 0)
      }
    })
    return count
  })

  // Actions
  async function fetchConfigs(params?: { is_active?: boolean }) {
    loading.value = true
    error.value = null
    
    try {
      const res = await rankTracking.getRankTrackingConfigs(params?.is_active) as any
      if (res.success && res.data) {
        configs.value = res.data.configs || []
        pagination.value.total = res.data.count || configs.value.length
      }
    } catch (err: any) {
      error.value = err.message || '加载配置失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function fetchConfigDetail(configId: number) {
    loading.value = true
    error.value = null
    
    try {
      const res = await rankTracking.getConfigDetail(configId) as any
      if (res.success && res.data) {
        currentConfig.value = res.data
      }
    } catch (err: any) {
      error.value = err.message || '加载配置详情失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function createConfig(data: CreateConfigRequest) {
    loading.value = true
    error.value = null
    
    try {
      const res = await rankTracking.createConfig(data) as any
      if (res.success) {
        await fetchConfigs()
        return res.data
      }
      throw new Error(res.message || '创建失败')
    } catch (err: any) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function updateConfig(configId: number, data: UpdateConfigRequest) {
    loading.value = true
    error.value = null
    
    try {
      const res = await rankTracking.updateConfig(configId, data) as any
      if (res.success) {
        await fetchConfigs()
        if (currentConfig.value?.id === configId) {
          await fetchConfigDetail(configId)
        }
        return true
      }
      throw new Error(res.message || '更新失败')
    } catch (err: any) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function deleteConfig(configId: number) {
    loading.value = true
    error.value = null
    
    try {
      const res = await rankTracking.deleteConfig(configId) as any
      if (res.success) {
        configs.value = configs.value.filter(c => c.id !== configId)
        if (currentConfig.value?.id === configId) {
          currentConfig.value = null
        }
        return true
      }
      throw new Error(res.message || '删除失败')
    } catch (err: any) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function addKeywords(configId: number, keywords: string[], tags?: string[]) {
    try {
      const res = await rankTracking.addKeywords(configId, keywords, tags) as any
      if (res.success) {
        await fetchConfigDetail(configId)
        return res.data
      }
      throw new Error(res.message || '添加关键词失败')
    } catch (err: any) {
      error.value = err.message
      throw err
    }
  }

  async function removeKeywords(configId: number, keywordIds: number[]) {
    try {
      const res = await rankTracking.removeKeywords(configId, keywordIds) as any
      if (res.success) {
        await fetchConfigDetail(configId)
        return true
      }
      throw new Error(res.message || '移除关键词失败')
    } catch (err: any) {
      error.value = err.message
      throw err
    }
  }

  async function triggerCheck(configId: number, keywordIds?: number[]) {
    checking.value = true
    error.value = null
    
    try {
      const res = await rankTracking.triggerRankCheck(configId, keywordIds) as any
      if (res.success) {
        // 刷新结果
        await fetchLatestResults(configId)
        return res.data
      }
      throw new Error(res.message || '触发检查失败')
    } catch (err: any) {
      error.value = err.message
      throw err
    } finally {
      checking.value = false
    }
  }

  async function fetchLatestResults(configId: number, device: 'desktop' | 'mobile' = 'desktop') {
    try {
      const res = await rankTracking.getLatestResults(configId, device) as any
      if (res.success && res.data) {
        currentResults.value = {
          positions: res.data.positions || [],
          summary: res.data.summary
        }
      }
    } catch (err: any) {
      error.value = err.message
      throw err
    }
  }

  async function fetchTrendData(
    configId: number,
    device: 'desktop' | 'mobile' = 'desktop',
    sinceDays: number = 30
  ) {
    try {
      const res = await rankTracking.getTrendData(configId, device, sinceDays) as any
      if (res.success && res.data) {
        trendData.value = res.data.trend || []
      }
    } catch (err: any) {
      error.value = err.message
      throw err
    }
  }

  async function fetchPositionMatrix(
    configId: number,
    device: 'desktop' | 'mobile' = 'desktop',
    runLimit: number = 5
  ) {
    try {
      const res = await rankTracking.getPositionMatrix(configId, device, runLimit) as any
      if (res.success && res.data) {
        positionMatrix.value = res.data.matrix || []
      }
    } catch (err: any) {
      error.value = err.message
      throw err
    }
  }

  async function estimateCost(configId: number) {
    try {
      const res = await rankTracking.estimateCheckCost(configId) as any
      if (res.success) {
        return res.data
      }
      throw new Error(res.message || '成本预估失败')
    } catch (err: any) {
      error.value = err.message
      throw err
    }
  }

  function clearError() {
    error.value = null
  }

  function clearCurrent() {
    currentConfig.value = null
    currentResults.value = null
    trendData.value = []
    positionMatrix.value = []
  }

  return {
    // State
    configs,
    currentConfig,
    currentResults,
    trendData,
    positionMatrix,
    loading,
    checking,
    error,
    pagination,
    
    // Computed
    activeConfigs,
    totalKeywords,
    top10Keywords,
    
    // Actions
    fetchConfigs,
    fetchConfigDetail,
    createConfig,
    updateConfig,
    deleteConfig,
    addKeywords,
    removeKeywords,
    triggerCheck,
    fetchLatestResults,
    fetchTrendData,
    fetchPositionMatrix,
    estimateCost,
    clearError,
    clearCurrent
  }
})
