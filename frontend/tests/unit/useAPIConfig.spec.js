import { describe, it, expect, vi, beforeEach } from 'vitest'
import { nextTick } from 'vue'
import { useAPIConfig } from '@/composables/useAPIConfig'
import { ElMessage } from 'element-plus'
import service from '@/utils/request'

// Mock dependencies
vi.mock('element-plus', () => ({
  ElMessage: {
    success: vi.fn(),
    error: vi.fn(),
    warning: vi.fn(),
    info: vi.fn()
  }
}))

vi.mock('@/utils/request', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn()
  }
}))

describe('useAPIConfig', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('应该初始化默认状态', () => {
    const { services, configs, saving, configuredServicesCount } = useAPIConfig()

    expect(services.value).toHaveLength(3)
    expect(services.value[0].id).toBe('juhe')
    expect(services.value[1].id).toBe('jina')
    expect(services.value[2].id).toBe('dify')
    expect(configs.juhe).toBeDefined()
    expect(configs.jina).toBeDefined()
    expect(configs.dify).toBeDefined()
    expect(saving.value).toBe(false)
    expect(configuredServicesCount.value).toBe(0)
  })

  it('应该正确判断服务是否已配置', () => {
    const { isServiceConfigured, configs } = useAPIConfig()

    // 未配置
    expect(isServiceConfigured('juhe')).toBe(false)

    // 配置后
    configs.juhe.api_key = 'test-key'
    expect(isServiceConfigured('juhe')).toBe(true)
  })

  it('应该正确计算已配置服务数量', async () => {
    const { configuredServicesCount, services } = useAPIConfig()

    expect(configuredServicesCount.value).toBe(0)

    // 模拟配置一个服务
    services.value[0].configured = true
    await nextTick()
    expect(configuredServicesCount.value).toBe(1)

    // 模拟配置另一个服务
    services.value[1].configured = true
    await nextTick()
    expect(configuredServicesCount.value).toBe(2)
  })

  it('应该加载配置', async () => {
    const mockResponse = {
      status: 'success',
      data: [
        { service: 'juhe', configured: true },
        { service: 'jina', configured: false }
      ]
    }

    service.get.mockResolvedValueOnce(mockResponse)
    service.get.mockResolvedValueOnce({
      status: 'success',
      data: { agent_id: 'test-agent', base_url: 'https://test.com' }
    })

    const { loadConfigs, services: servicesList } = useAPIConfig()
    await loadConfigs()

    expect(service.get).toHaveBeenCalledWith('/api/api-config')
    expect(servicesList.value[0].configured).toBe(true)
    expect(servicesList.value[1].configured).toBe(false)
  })

  it('应该测试连接', async () => {
    const mockResponse = {
      status: 'success',
      data: { valid: true }
    }

    service.post.mockResolvedValueOnce(mockResponse)

    const { testConnection, services: servicesList } = useAPIConfig()
    
    // 设置服务为已配置
    servicesList.value[0].configured = true
    
    const result = await testConnection('juhe')

    expect(service.post).toHaveBeenCalledWith('/api/api-config/test/juhe')
    expect(result.success).toBe(true)
    expect(ElMessage.success).toHaveBeenCalled()
  })

  it('应该在未配置时警告不能测试', async () => {
    const { testConnection, services: servicesList } = useAPIConfig()
    
    // 确保服务未配置
    servicesList.value[0].configured = false
    
    await testConnection('juhe')

    expect(ElMessage.warning).toHaveBeenCalledWith('请先保存配置后再测试')
    expect(service.post).not.toHaveBeenCalled()
  })

  it('应该保存配置', async () => {
    const mockResponse = {
      status: 'success',
      message: '配置保存成功'
    }

    service.post.mockResolvedValueOnce(mockResponse)
    service.get.mockResolvedValueOnce({ status: 'success', data: [] })

    const { saveConfig, configs } = useAPIConfig()
    
    // 设置配置数据
    configs.juhe.api_key = 'test-key'
    
    await saveConfig('juhe')

    expect(service.post).toHaveBeenCalledWith('/api/api-config', {
      service: 'juhe',
      api_key: 'test-key',
      api_secret: ''
    })
    expect(ElMessage.success).toHaveBeenCalled()
  })

  it('应该在未填写必填项时警告', async () => {
    const { saveConfig, configs } = useAPIConfig()
    
    // 不设置必填的api_key
    configs.juhe.api_key = ''
    
    await saveConfig('juhe')

    expect(ElMessage.warning).toHaveBeenCalledWith('请先完成必填配置项')
    expect(service.post).not.toHaveBeenCalled()
  })

  it('应该切换服务展开状态', () => {
    const { toggleServiceExpand, expandedServices } = useAPIConfig()

    // 初始状态都是关闭的
    expect(expandedServices.juhe).toBe(false)
    expect(expandedServices.jina).toBe(false)

    // 展开juhe
    toggleServiceExpand('juhe')
    expect(expandedServices.juhe).toBe(true)
    expect(expandedServices.jina).toBe(false)

    // 展开jina，juhe应该关闭（手风琴模式）
    toggleServiceExpand('jina')
    expect(expandedServices.juhe).toBe(false)
    expect(expandedServices.jina).toBe(true)
  })

  it('应该处理Jina免费版配置', async () => {
    const mockResponse = {
      status: 'success',
      message: '配置保存成功'
    }

    service.post.mockResolvedValueOnce(mockResponse)
    service.get.mockResolvedValueOnce({ status: 'success', data: [] })

    const { saveConfig, configs } = useAPIConfig()
    
    // Jina不设置api_key（使用免费版）
    configs.jina.api_key = ''
    
    await saveConfig('jina')

    expect(ElMessage.info).toHaveBeenCalledWith('将使用 Jina Reader 免费版（每天20次）')
    expect(service.post).toHaveBeenCalled()
  })
})
