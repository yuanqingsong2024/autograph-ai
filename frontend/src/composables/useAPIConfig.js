/**
 * useAPIConfig - API配置逻辑组合式函数
 * 
 * @returns {Object} API配置相关的状态和方法
 * @returns {Ref<Array>} services - 服务列表
 * @returns {Reactive<Object>} configs - 配置数据
 * @returns {Reactive<Object>} testing - 测试状态
 * @returns {Reactive<Object>} expandedServices - 展开状态
 * @returns {Ref<boolean>} saving - 保存状态
 * @returns {Ref<number>} configuredServicesCount - 已配置服务数量
 * @returns {Function} loadConfigs - 加载配置
 * @returns {Function} saveConfig - 保存单个配置
 * @returns {Function} saveAllConfigs - 保存所有配置
 * @returns {Function} testConnection - 测试连接
 * @returns {Function} toggleServiceExpand - 切换服务展开状态
 * @returns {Function} isServiceConfigured - 判断服务是否已配置
 * 
 * @example
 * const {
 *   services,
 *   configs,
 *   loadConfigs,
 *   saveConfig,
 *   testConnection
 * } = useAPIConfig()
 */
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import service from '@/utils/request'

export function useAPIConfig() {
  // 服务列表
  const services = ref([
    {
      id: 'juhe',
      name: '聚合数据',
      description: '提供新闻、天气等多种数据API',
      icon: '📊',
      color: '#409EFF',
      configured: false,
      required_fields: ['api_key']
    },
    {
      id: 'jina',
      name: 'Jina Reader',
      description: '网页内容提取和解析服务',
      icon: '📖',
      color: '#67C23A',
      configured: false,
      required_fields: [] // Jina可以使用免费版，不强制要求API密钥
    },
    {
      id: 'dify',
      name: 'Dify智能体',
      description: 'AI智能体对话和内容生成',
      icon: '🤖',
      color: '#E6A23C',
      configured: false,
      required_fields: ['api_key']
    }
  ])

  // 配置数据
  const configs = reactive({
    juhe: {
      api_key: '',
      api_secret: ''
    },
    jina: {
      api_key: '',
      base_url: ''
    },
    dify: {
      api_key: '',
      agent_id: '',
      base_url: ''
    }
  })

  // 测试状态
  const testing = reactive({
    juhe: false,
    jina: false,
    dify: false
  })

  // 展开状态
  const expandedServices = reactive({
    juhe: false,
    jina: false,
    dify: false
  })

  // 保存状态
  const saving = ref(false)

  // 计算已配置的服务数量
  const configuredServicesCount = computed(() => {
    return services.value.filter(s => s.configured).length
  })

  /**
   * 判断服务是否已配置
   */
  const isServiceConfigured = (serviceId) => {
    const service = services.value.find(s => s.id === serviceId)
    if (!service) return false

    // 检查必填字段
    for (const field of service.required_fields) {
      if (!configs[serviceId][field]) {
        return false
      }
    }

    return true
  }

  /**
   * 更新服务状态
   */
  const updateServiceStatus = (serviceId) => {
    const service = services.value.find(s => s.id === serviceId)
    if (service) {
      service.configured = isServiceConfigured(serviceId)
    }
  }

  /**
   * 加载配置
   */
  const loadConfigs = async () => {
    try {
      const response = await service.get('/api/api-config')

      if (response && response.status === 'success' && response.data) {
        // 更新配置数据
        for (const item of response.data) {
          if (configs[item.service]) {
            // 如果已配置，获取详细信息
            if (item.configured) {
              try {
                const detailResponse = await service.get(`/api/api-config/${item.service}`)
                if (detailResponse && detailResponse.status === 'success' && detailResponse.data) {
                  const detail = detailResponse.data

                  // 设置非敏感字段
                  if (detail.agent_id) {
                    configs[item.service].agent_id = detail.agent_id
                  }
                  if (detail.base_url) {
                    configs[item.service].base_url = detail.base_url
                  }
                }
              } catch (error) {
                console.error(`获取${item.service}详细配置失败:`, error)
              }
            }

            // 更新配置状态
            const serviceObj = services.value.find(s => s.id === item.service)
            if (serviceObj) {
              serviceObj.configured = item.configured
            }
          }
        }
      }
    } catch (error) {
      console.error('加载API配置失败:', error)
      ElMessage.error('加载API配置失败')
    }
  }

  /**
   * 测试连接
   */
  const testConnection = async (serviceId) => {
    // 检查配置是否已保存
    const serviceObj = services.value.find(s => s.id === serviceId)
    if (!serviceObj || !serviceObj.configured) {
      ElMessage.warning('请先保存配置后再测试')
      return
    }

    testing[serviceId] = true

    try {
      const response = await service.post(`/api/api-config/test/${serviceId}`)

      if (response && response.status === 'success' && response.data && response.data.valid) {
        ElMessage.success(`${serviceObj.name} API连接测试成功`)
        return { success: true, message: 'API连接测试成功' }
      } else {
        ElMessage.error(response.message || `${serviceObj.name} API连接测试失败`)
        return { success: false, message: response.message || 'API连接测试失败' }
      }
    } catch (error) {
      console.error('测试连接失败:', error)
      const errorMsg = error.response?.data?.detail || error.message || '未知错误'
      ElMessage.error('测试连接失败: ' + errorMsg)
      return { success: false, message: errorMsg }
    } finally {
      testing[serviceId] = false
    }
  }

  /**
   * 保存单个配置
   */
  const saveConfig = async (serviceId) => {
    const serviceObj = services.value.find(s => s.id === serviceId)

    // Jina Reader 特殊处理：允许空配置（使用免费版）
    if (serviceId === 'jina') {
      if (!serviceObj.configured && !configs[serviceId].api_key) {
        ElMessage.info('将使用 Jina Reader 免费版（每天20次）')
      }
    } else {
      // 其他服务的验证逻辑
      if (serviceObj && serviceObj.configured && !configs[serviceId].api_key) {
        const hasOtherFields = configs[serviceId].agent_id || configs[serviceId].base_url
        if (!hasOtherFields) {
          ElMessage.info('没有需要更新的配置项')
          return
        }
      } else if (!isServiceConfigured(serviceId)) {
        ElMessage.warning('请先完成必填配置项')
        return
      }
    }

    saving.value = true

    try {
      const configData = {
        service: serviceId,
        ...configs[serviceId]
      }

      const response = await service.post('/api/api-config', configData)

      if (response && response.status === 'success') {
        ElMessage.success(response.message || '配置保存成功')

        // 重新加载配置状态
        await loadConfigs()

        // 确保服务状态已更新为已配置
        if (serviceObj) {
          serviceObj.configured = true
        }
      } else {
        ElMessage.error(response.message || '配置保存失败')
      }
    } catch (error) {
      console.error('保存配置失败:', error)
      ElMessage.error('保存配置失败: ' + (error.message || '未知错误'))
    } finally {
      saving.value = false
    }
  }

  /**
   * 保存所有配置
   */
  const saveAllConfigs = async () => {
    const configuredServices = services.value.filter(s => isServiceConfigured(s.id))

    if (configuredServices.length === 0) {
      ElMessage.warning('没有需要保存的配置')
      return
    }

    saving.value = true

    try {
      const promises = configuredServices.map(s => saveConfig(s.id))
      await Promise.all(promises)
      ElMessage.success('所有配置保存成功')
    } catch (error) {
      console.error('保存所有配置失败:', error)
      ElMessage.error('保存所有配置失败')
    } finally {
      saving.value = false
    }
  }

  /**
   * 切换服务展开状态(手风琴模式)
   */
  const toggleServiceExpand = (serviceId) => {
    const currentState = expandedServices[serviceId]

    // 关闭所有其他服务
    Object.keys(expandedServices).forEach(key => {
      expandedServices[key] = false
    })

    // 切换当前服务的状态
    expandedServices[serviceId] = !currentState
  }

  // 组件挂载时加载配置
  onMounted(() => {
    loadConfigs()
  })

  return {
    services,
    configs,
    testing,
    expandedServices,
    saving,
    configuredServicesCount,
    loadConfigs,
    saveConfig,
    saveAllConfigs,
    testConnection,
    toggleServiceExpand,
    isServiceConfigured,
    updateServiceStatus
  }
}
