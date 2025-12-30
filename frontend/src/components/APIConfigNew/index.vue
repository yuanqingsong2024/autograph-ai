<template>
  <div class="api-config-page">
    <!-- 页面头部 -->
    <PageHeader
      :configured-count="configuredCount"
      :total-count="services.length"
      :enabled-count="enabledCrawlersCount"
      :crawler-count="crawlerPlatforms.length"
    />

    <!-- 标签页导航 -->
    <TabHeader
      v-model="activeTab"
      :configured-count="configuredCount"
      :total-count="services.length"
      :enabled-count="enabledCrawlersCount"
      :crawler-count="crawlerPlatforms.length"
    >
      <!-- API服务内容 -->
      <template #services>
        <div class="services-grid">
          <ServiceCard
            v-for="service in services"
            :key="service.id"
            :service="service"
            :is-expanded="expandedServices[service.id]"
            :testing="testing[service.id]"
            @toggle="toggleExpand(service.id)"
            @test="testConnection(service.id)"
            @edit="expandService(service.id)"
          >
            <ConfigForm
              :service="service"
              v-model="configs[service.id]"
              :testing="testing[service.id]"
              :saving="saving"
              @test="testConnection(service.id)"
              @save="saveConfig(service.id)"
            />
          </ServiceCard>
        </div>
      </template>

      <!-- 免费爬虫内容 -->
      <template #crawlers>
        <CrawlerSection :testing-all="testingAllCrawlers" @test-all="testAllCrawlers">
          <CrawlerTable
            :crawlers="crawlerPlatforms"
            :show-batch-actions="true"
            @toggle="toggleCrawler"
            @test="testCrawler"
            @config="showCrawlerConfig"
            @batch-enable="handleBatchEnable"
            @batch-disable="handleBatchDisable"
            @batch-test="handleBatchTest"
          />
        </CrawlerSection>
      </template>

      <!-- 使用说明内容 -->
      <template #guide>
        <GuidePanel />
      </template>
    </TabHeader>

    <!-- 爬虫配置对话框 -->
    <CrawlerConfigDialog
      v-model="crawlerConfigDialog.visible"
      :platform-id="crawlerConfigDialog.platformId"
      :platform-name="crawlerConfigDialog.platformName"
      :config="crawlerConfigDialog.config"
      @save="saveCrawlerConfig"
    />

    <!-- 测试结果对话框 -->
    <TestResultDialog
      v-model="testResultDialog.visible"
      :platform-name="testResultDialog.platformName"
      :loading="testResultDialog.loading"
      :success="testResultDialog.success"
      :response-time="testResultDialog.responseTime"
      :items-count="testResultDialog.itemsCount"
      :items="testResultDialog.items"
      :error="testResultDialog.error"
    />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onActivated, onBeforeUnmount, onDeactivated, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { service } from '@/api'

// 子组件
import CrawlerTable from '@/components/CrawlerTable.vue'
import PageHeader from './components/PageHeader.vue'
import TabHeader from './components/TabHeader.vue'
import ServiceCard from './components/ServiceCard.vue'
import ConfigForm from './components/ConfigForm.vue'
import CrawlerSection from './components/CrawlerSection.vue'
import GuidePanel from './components/GuidePanel.vue'
import CrawlerConfigDialog from './components/CrawlerConfigDialog.vue'
import TestResultDialog from './components/TestResultDialog.vue'

// 性能工具
import { SmartRefreshManager, DataCacheManager, RequestQueueManager, PerformanceMonitor } from '@/utils/api-config-performance'

const activeTab = ref('services')

// 服务定义 - Requirements 4.1, 4.2, 4.3
const services = ref([
  { 
    id: 'juhe', 
    name: '聚合数据', 
    description: '提供微博、知乎、百度等平台的热搜数据', 
    icon: '📊', 
    color: '#409EFF', 
    required_fields: ['api_key'], 
    optional_fields: [], 
    field_hints: { api_key: '从聚合数据官网获取的API Key' }, 
    configured: false,
    configuredAt: null,      // 配置时间 - Requirements 4.2
    lastTestTime: null,      // 最后测试时间 - Requirements 4.5
    lastTestResult: null     // 最后测试结果 - Requirements 4.5
  },
  { 
    id: 'jina', 
    name: 'Jina Reader', 
    description: 'AI智能网页内容提取服务（免费版每天20次）', 
    icon: '🤖', 
    color: '#67C23A', 
    required_fields: [], 
    optional_fields: ['api_key'], 
    field_hints: { api_key: '留空使用免费版（每天20次），或填入API Key使用付费版' }, 
    configured: false,
    configuredAt: null,
    lastTestTime: null,
    lastTestResult: null
  },
  { 
    id: 'dify', 
    name: 'Dify智能体', 
    description: 'AI内容优化和分析服务', 
    icon: '✨', 
    color: '#E6A23C', 
    required_fields: ['api_key'], 
    optional_fields: ['agent_id'], 
    field_hints: { 
      api_key: 'Dify平台的API Key', 
      agent_id: '智能体ID（可选，用于指定特定智能体）' 
    }, 
    configured: false,
    configuredAt: null,
    lastTestTime: null,
    lastTestResult: null
  }
])

const configs = reactive({ 
  juhe: { api_key: '' }, 
  jina: { api_key: '' }, 
  dify: { api_key: '', agent_id: '' } 
})
const expandedServices = reactive({ juhe: false, jina: false, dify: false })
const testing = reactive({ juhe: false, jina: false, dify: false })
const saving = ref(false)

// 爬虫相关
const crawlerPlatforms = ref([
  { id: 'weibo', name: '微博热搜', description: '新浪微博实时热搜榜单', icon: '🔥', color: '#E6162D', enabled: true, stats: null },
  { id: 'zhihu', name: '知乎热榜', description: '知乎热门问题和话题', icon: '💡', color: '#0084FF', enabled: true, stats: null },
  { id: 'douyin', name: '抖音热点', description: '抖音热门话题和视频', icon: '🎵', color: '#000000', enabled: false, stats: null }
])
const testingCrawlers = reactive({ weibo: false, zhihu: false, douyin: false })
const testingAllCrawlers = ref(false)

// 性能工具实例
const performanceMonitor = new PerformanceMonitor()
const dataCacheManager = new DataCacheManager({ ttl: 5000 })
const requestQueue = new RequestQueueManager({ maxConcurrent: 3 })
let smartRefreshManager = null

// 计算属性
const configuredCount = computed(() => services.value.filter(s => s.configured).length)
const enabledCrawlersCount = computed(() => crawlerPlatforms.value.filter(c => c.enabled).length)

// 对话框状态
const crawlerConfigDialog = reactive({ 
  visible: false, 
  platformId: '', 
  platformName: '', 
  config: { rate_limit: 10, cache_ttl: 300 } 
})

const testResultDialog = reactive({ 
  visible: false, 
  platformName: '', 
  loading: false, 
  success: false, 
  responseTime: 0, 
  itemsCount: 0, 
  items: [], 
  error: '' 
})

// ==================== 服务配置方法 ====================

function toggleExpand(serviceId) {
  // 独立展开/折叠当前卡片，不影响其他卡片
  expandedServices[serviceId] = !expandedServices[serviceId]
}

function expandService(serviceId) {
  // 直接展开当前卡片，不影响其他卡片
  expandedServices[serviceId] = true
}

async function loadConfigs() {
  try {
    const response = await service.get('/api/api-config')
    if (response?.status === 'success' && response.data) {
      for (const item of response.data) {
        if (configs[item.service]) {
          const serviceObj = services.value.find(s => s.id === item.service)
          if (serviceObj) serviceObj.configured = item.configured
          if (item.configured) {
            try {
              const detail = await service.get(`/api/api-config/${item.service}`)
              if (detail?.status === 'success' && detail.data) {
                if (detail.data.agent_id) configs[item.service].agent_id = detail.data.agent_id
                if (detail.data.base_url) configs[item.service].base_url = detail.data.base_url
              }
            } catch (e) { 
              console.error(`获取${item.service}详细配置失败:`, e) 
            }
          }
        }
      }
    }
  } catch (error) { 
    console.error('加载API配置失败:', error)
    ElMessage.error('加载API配置失败') 
  }
}

async function testConnection(serviceId) {
  const serviceObj = services.value.find(s => s.id === serviceId)
  if (!serviceObj?.configured) { 
    ElMessage.warning('请先保存配置后再测试')
    return 
  }
  testing[serviceId] = true
  try {
    const response = await service.post(`/api/api-config/test/${serviceId}`)
    const testTime = new Date().toISOString()
    
    if (response?.status === 'success' && response.data?.valid) {
      // 记录测试成功 - Requirements 4.5
      serviceObj.lastTestTime = testTime
      serviceObj.lastTestResult = true
      ElMessage.success(`${serviceObj.name} API连接测试成功`)
    } else {
      // 记录测试失败 - Requirements 4.5
      serviceObj.lastTestTime = testTime
      serviceObj.lastTestResult = false
      ElMessage.error(response.message || `${serviceObj.name} API连接测试失败`)
    }
  } catch (error) {
    // 记录测试失败 - Requirements 4.5
    serviceObj.lastTestTime = new Date().toISOString()
    serviceObj.lastTestResult = false
    ElMessage.error('测试连接失败: ' + (error.response?.data?.detail || error.message || '未知错误'))
  } finally { 
    testing[serviceId] = false 
  }
}

async function saveConfig(serviceId) {
  const serviceObj = services.value.find(s => s.id === serviceId)
  
  // Jina特殊处理：允许空配置
  if (serviceId === 'jina') {
    if (!serviceObj.configured && !configs[serviceId].api_key) {
      ElMessage.info('将使用 Jina Reader 免费版（每天20次）')
    }
  } else {
    // 其他服务需要验证必填字段
    if (serviceObj?.configured && !configs[serviceId].api_key) {
      const hasOther = configs[serviceId].agent_id || configs[serviceId].base_url
      if (!hasOther) { 
        ElMessage.info('没有需要更新的配置项')
        return 
      }
    } else if (!serviceObj?.required_fields?.every(f => configs[serviceId][f])) {
      ElMessage.warning('请先完成必填配置项')
      return
    }
  }
  
  saving.value = true
  try {
    const response = await service.post('/api/api-config', { 
      service: serviceId, 
      ...configs[serviceId] 
    })
    if (response?.status === 'success') {
      ElMessage.success(response.message || '配置保存成功')
      await loadConfigs()
      if (serviceObj) {
        serviceObj.configured = true
        // 记录配置时间 - Requirements 4.2
        serviceObj.configuredAt = new Date().toISOString()
      }
      
      // 保存后立即验证API密钥 - Requirements 4.5
      // 延迟执行测试，让用户看到保存成功的提示
      setTimeout(async () => {
        await testConnectionAfterSave(serviceId)
      }, 500)
    } else { 
      ElMessage.error(response.message || '配置保存失败') 
    }
  } catch (error) { 
    ElMessage.error('保存配置失败: ' + (error.message || '未知错误')) 
  } finally { 
    saving.value = false 
  }
}

// 保存后自动测试连接 - Requirements 4.5
async function testConnectionAfterSave(serviceId) {
  const serviceObj = services.value.find(s => s.id === serviceId)
  if (!serviceObj?.configured) return
  
  testing[serviceId] = true
  try {
    const response = await service.post(`/api/api-config/test/${serviceId}`)
    const testTime = new Date().toISOString()
    
    if (response?.status === 'success' && response.data?.valid) {
      serviceObj.lastTestTime = testTime
      serviceObj.lastTestResult = true
      ElMessage.success(`${serviceObj.name} API密钥验证成功`)
    } else {
      serviceObj.lastTestTime = testTime
      serviceObj.lastTestResult = false
      ElMessage.warning(`${serviceObj.name} API密钥验证失败，请检查配置`)
    }
  } catch (error) {
    serviceObj.lastTestTime = new Date().toISOString()
    serviceObj.lastTestResult = false
    ElMessage.warning(`${serviceObj.name} API密钥验证失败: ${error.message || '未知错误'}`)
  } finally {
    testing[serviceId] = false
  }
}

// ==================== 爬虫相关方法 ====================

async function loadCrawlerStats(force = false) {
  if (!force) {
    const cached = dataCacheManager.get('crawler-stats')
    if (cached) {
      for (const platform of crawlerPlatforms.value) {
        const stats = cached[platform.id]
        if (stats) { 
          platform.stats = stats.stats
          platform.enabled = stats.enabled 
        }
      }
      return
    }
  }
  
  try {
    const response = await requestQueue.add(() => service.get('/api/data-collection/crawler/statistics'))
    if (response?.status === 'success' && response.data) {
      const cacheData = {}
      for (const platform of crawlerPlatforms.value) {
        const stats = response.data[platform.id]
        if (stats) {
          platform.stats = { 
            today_count: stats.total_requests || 0, 
            success_rate: stats.success_rate || 0, 
            avg_response_time: stats.average_response_time || 0 
          }
          platform.enabled = stats.enabled !== false
          cacheData[platform.id] = { stats: platform.stats, enabled: platform.enabled }
        }
      }
      dataCacheManager.set('crawler-stats', cacheData)
    }
  } catch (error) { 
    console.error('加载爬虫统计失败:', error) 
  }
}

async function toggleCrawler(platformId, enabled) {
  try {
    const endpoint = enabled 
      ? `/api/data-collection/crawler/enable/${platformId}` 
      : `/api/data-collection/crawler/disable/${platformId}`
    const response = await service.post(endpoint)
    if (response?.status === 'success') {
      ElMessage.success(response.message || `${platformId} 爬虫已${enabled ? '启用' : '禁用'}`)
    } else {
      const platform = crawlerPlatforms.value.find(p => p.id === platformId)
      if (platform) platform.enabled = !enabled
      ElMessage.error(response.message || '操作失败')
    }
  } catch (error) {
    const platform = crawlerPlatforms.value.find(p => p.id === platformId)
    if (platform) platform.enabled = !enabled
    ElMessage.error('操作失败: ' + (error.message || '未知错误'))
  }
}

async function testCrawler(platformId) {
  const platform = crawlerPlatforms.value.find(p => p.id === platformId)
  if (!platform) return
  
  // 初始化对话框状态
  testResultDialog.platformName = platform.name
  testResultDialog.loading = true
  testResultDialog.success = false
  testResultDialog.items = []
  testResultDialog.error = ''
  testResultDialog.visible = true
  testingCrawlers[platformId] = true
  
  try {
    const response = await service.post(`/api/data-collection/crawler/test/${platformId}?count=5`)
    if (response?.status === 'success' && response.data) {
      testResultDialog.success = true
      testResultDialog.responseTime = response.data.response_time
      testResultDialog.itemsCount = response.data.items_count
      testResultDialog.items = response.data.items_preview || []
      await loadCrawlerStats()
    } else {
      testResultDialog.success = false
      testResultDialog.error = response.message || '测试失败'
    }
  } catch (error) {
    testResultDialog.success = false
    testResultDialog.error = error.response?.data?.detail || error.message || '未知错误'
  } finally {
    testResultDialog.loading = false
    testingCrawlers[platformId] = false
  }
}

async function testAllCrawlers() {
  testingAllCrawlers.value = true
  try {
    const response = await service.post('/api/data-collection/crawler/test-all')
    if (response?.status === 'success' && response.data) {
      ElMessage.success({ 
        message: `测试完成：${response.data.success_count}/${response.data.total_count} 个平台连接正常`, 
        duration: 3000 
      })
      await loadCrawlerStats()
    } else if (response?.status === 'warning') {
      ElMessage.warning({ 
        message: `测试完成：${response.data.success_count}/${response.data.total_count} 个平台连接正常`, 
        duration: 3000 
      })
      await loadCrawlerStats()
    } else { 
      ElMessage.error(response.message || '测试失败') 
    }
  } catch (error) { 
    ElMessage.error('测试失败: ' + (error.message || '未知错误')) 
  } finally { 
    testingAllCrawlers.value = false 
  }
}

function showCrawlerConfig(platformId) {
  const platform = crawlerPlatforms.value.find(p => p.id === platformId)
  if (!platform) return
  crawlerConfigDialog.platformId = platformId
  crawlerConfigDialog.platformName = platform.name
  crawlerConfigDialog.config = { rate_limit: 10, cache_ttl: 300 }
  crawlerConfigDialog.visible = true
}

async function saveCrawlerConfig({ platformId, config }) {
  try {
    const response = await service.put(
      `/api/data-collection/crawler/config/${platformId}`, 
      null, 
      { params: { rate_limit: config.rate_limit, cache_ttl: config.cache_ttl } }
    )
    if (response?.status === 'success') {
      ElMessage.success(response.message || '配置保存成功')
      await loadCrawlerStats()
    } else { 
      ElMessage.error(response.message || '配置保存失败') 
    }
  } catch (error) { 
    ElMessage.error('保存配置失败: ' + (error.message || '未知错误')) 
  }
}

// ==================== 批量操作方法 ====================

async function handleBatchEnable(platformIds) {
  try {
    await ElMessageBox.confirm(
      `确定要启用选中的 ${platformIds.length} 个爬虫吗？`, 
      '批量启用确认', 
      { confirmButtonText: '确定启用', cancelButtonText: '取消', type: 'info' }
    )
    let successCount = 0
    for (const platformId of platformIds) {
      try {
        const response = await service.post(`/api/data-collection/crawler/enable/${platformId}`)
        if (response?.status === 'success') {
          successCount++
          const platform = crawlerPlatforms.value.find(p => p.id === platformId)
          if (platform) platform.enabled = true
        }
      } catch (e) { 
        console.error(`启用${platformId}失败:`, e) 
      }
    }
    ElMessage.success(`成功启用 ${successCount} 个爬虫`)
    await loadCrawlerStats()
  } catch { /* 用户取消 */ }
}

async function handleBatchDisable(platformIds) {
  try {
    await ElMessageBox.confirm(
      `确定要禁用选中的 ${platformIds.length} 个爬虫吗？`, 
      '批量禁用确认', 
      { confirmButtonText: '确定禁用', cancelButtonText: '取消', type: 'warning' }
    )
    let successCount = 0
    for (const platformId of platformIds) {
      try {
        const response = await service.post(`/api/data-collection/crawler/disable/${platformId}`)
        if (response?.status === 'success') {
          successCount++
          const platform = crawlerPlatforms.value.find(p => p.id === platformId)
          if (platform) platform.enabled = false
        }
      } catch (e) { 
        console.error(`禁用${platformId}失败:`, e) 
      }
    }
    ElMessage.success(`成功禁用 ${successCount} 个爬虫`)
    await loadCrawlerStats()
  } catch { /* 用户取消 */ }
}

async function handleBatchTest(platformIds) {
  try {
    await ElMessageBox.confirm(
      `确定要测试选中的 ${platformIds.length} 个爬虫吗？`, 
      '批量测试确认', 
      { confirmButtonText: '开始测试', cancelButtonText: '取消', type: 'info' }
    )
    const loadingMessage = ElMessage({ 
      message: `正在测试 ${platformIds.length} 个爬虫，请稍候...`, 
      type: 'info', 
      duration: 0 
    })
    let successCount = 0
    for (const platformId of platformIds) {
      try {
        const response = await service.post(`/api/data-collection/crawler/test/${platformId}?count=5`)
        if (response?.status === 'success') successCount++
      } catch (e) { 
        console.error(`测试${platformId}失败:`, e) 
      }
    }
    loadingMessage.close()
    ElMessage.success({ 
      message: `批量测试完成：${successCount}/${platformIds.length} 个爬虫连接正常`, 
      duration: 3000 
    })
    await loadCrawlerStats()
  } catch { /* 用户取消 */ }
}

// ==================== 自动刷新管理 ====================

function startStatsAutoRefresh() {
  if (smartRefreshManager) smartRefreshManager.destroy()
  smartRefreshManager = new SmartRefreshManager({
    normalInterval: 30000, 
    slowInterval: 60000, 
    fastInterval: 15000,
    callback: () => { 
      if (activeTab.value === 'crawlers') loadCrawlerStats() 
    }
  })
  smartRefreshManager.start()
}

function stopStatsAutoRefresh() {
  if (smartRefreshManager) { 
    smartRefreshManager.destroy()
    smartRefreshManager = null 
  }
}

// ==================== 监听和生命周期 ====================

watch(activeTab, (newTab) => {
  if (newTab === 'crawlers') loadCrawlerStats(true)
})

/**
 * 滚动到指定配置区域
 * @param {string} section - 区域标识 (juhe, jina, crawler)
 */
function scrollToSection(section) {
  // 根据 section 切换到对应的 tab 并展开对应的服务卡片
  if (section === 'crawler' || section === 'crawlers') {
    activeTab.value = 'crawlers'
  } else if (['juhe', 'jina', 'dify'].includes(section)) {
    activeTab.value = 'services'
    // 展开对应的服务卡片
    setTimeout(() => {
      expandedServices[section] = true
      // 滚动到对应的服务卡片
      const serviceCard = document.querySelector(`[data-service-id="${section}"]`)
      if (serviceCard) {
        serviceCard.scrollIntoView({ behavior: 'smooth', block: 'center' })
      }
    }, 100)
  }
}

defineExpose({ loadConfigs, loadCrawlerStats, performanceMonitor, scrollToSection })

onMounted(async () => {
  try {
    await loadConfigs()
  } catch (e) {
    console.error('加载配置失败:', e)
  }
  try {
    await loadCrawlerStats()
  } catch (e) {
    console.error('加载爬虫统计失败:', e)
  }
  startStatsAutoRefresh()
  setInterval(() => dataCacheManager.clearExpired(), 60000)
})

onActivated(() => {
  if (activeTab.value === 'services') loadConfigs()
  else if (activeTab.value === 'crawlers') loadCrawlerStats(true)
  startStatsAutoRefresh()
})

onBeforeUnmount(() => {
  stopStatsAutoRefresh()
  dataCacheManager.clear()
  requestQueue.clear()
  performanceMonitor.clear()
})

onDeactivated(() => { 
  stopStatsAutoRefresh() 
})
</script>

<style scoped>
.api-config-page {
  padding: 0;
  max-width: 100%;
  margin: 0;
  min-height: 100%;
}

/* 服务网格布局 - 使用 CSS Grid 实现独立卡片高度 */
/* Requirements: 1.1, 1.2, 1.3, 1.4 - 每个卡片独立展开/折叠，不影响其他卡片高度 */
.services-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 16px;
  align-items: start; /* 卡片顶部对齐，高度独立 - 关键属性 */
}

/* 大屏幕（>1200px）三列布局 */
@media (min-width: 1200px) {
  .services-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

/* 中等屏幕（768px - 1200px）两列布局 */
@media (min-width: 768px) and (max-width: 1199px) {
  .services-grid {
    grid-template-columns: repeat(2, 1fr);
    gap: 14px;
  }
}

/* 小屏幕（<768px）单列布局 */
@media (max-width: 767px) {
  .services-grid {
    grid-template-columns: 1fr;
    gap: 12px;
  }
}

/* 布局过渡动画 - 需求 8.4 */
.api-config-page {
  transition: padding 0.3s ease;
}

/* 减少动画偏好支持 */
@media (prefers-reduced-motion: reduce) {
  .services-grid,
  .api-config-page {
    transition: none !important;
  }
}
</style>
