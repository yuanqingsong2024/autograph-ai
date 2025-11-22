import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import APIConfig from '@/components/APIConfig/index.vue'
import { ElMessage } from 'element-plus'
import service from '@/utils/request'

// Mock dependencies
vi.mock('element-plus', () => ({
  ElMessage: {
    success: vi.fn(),
    error: vi.fn(),
    warning: vi.fn(),
    info: vi.fn()
  },
  ElButton: { name: 'ElButton', template: '<button><slot /></button>' },
  ElTag: { name: 'ElTag', template: '<span><slot /></span>' },
  ElIcon: { name: 'ElIcon', template: '<i><slot /></i>' },
  ElForm: { name: 'ElForm', template: '<form><slot /></form>' },
  ElFormItem: { name: 'ElFormItem', template: '<div><slot /></div>' },
  ElInput: { 
    name: 'ElInput',
    props: ['modelValue'],
    template: '<input :value="modelValue" @input="$emit(\'update:modelValue\', $event.target.value)" />'
  }
}))

vi.mock('@element-plus/icons-vue', () => ({
  ArrowDown: { name: 'ArrowDown', template: '<i>↓</i>' },
  Connection: { name: 'Connection', template: '<i>🔗</i>' },
  Edit: { name: 'Edit', template: '<i>✏️</i>' },
  Check: { name: 'Check', template: '<i>✓</i>' },
  CircleCheck: { name: 'CircleCheck', template: '<i>✓</i>' },
  CircleClose: { name: 'CircleClose', template: '<i>✗</i>' }
}))

vi.mock('@/utils/request', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn()
  }
}))

describe('APIConfig Integration', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    // Mock successful config load
    service.get.mockResolvedValue({
      status: 'success',
      data: []
    })
  })

  it('应该渲染APIConfig组件', async () => {
    const wrapper = mount(APIConfig, {
      global: {
        stubs: {
          ServiceCard: true
        }
      }
    })

    await nextTick()

    expect(wrapper.find('.api-config-container').exists()).toBe(true)
    expect(wrapper.find('.enhanced-header').exists()).toBe(true)
  })

  it('应该显示所有服务卡片', async () => {
    const wrapper = mount(APIConfig, {
      global: {
        stubs: {
          ServiceCard: {
            name: 'ServiceCard',
            props: ['service'],
            template: '<div class="service-card">{{ service.name }}</div>'
          }
        }
      }
    })

    await nextTick()

    const serviceCards = wrapper.findAll('.service-card')
    expect(serviceCards.length).toBe(3)
    expect(serviceCards[0].text()).toContain('聚合数据')
    expect(serviceCards[1].text()).toContain('Jina Reader')
    expect(serviceCards[2].text()).toContain('Dify智能体')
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

    const wrapper = mount(APIConfig, {
      global: {
        stubs: {
          ServiceCard: true
        }
      }
    })

    await nextTick()
    await nextTick() // Wait for loadConfigs to complete

    expect(service.get).toHaveBeenCalledWith('/api/api-config')
  })

  it('应该处理保存配置', async () => {
    const mockSaveResponse = {
      status: 'success',
      message: '配置保存成功'
    }

    service.post.mockResolvedValueOnce(mockSaveResponse)
    service.get.mockResolvedValue({ status: 'success', data: [] })

    const wrapper = mount(APIConfig, {
      global: {
        stubs: {
          ServiceCard: true
        }
      }
    })

    await nextTick()

    // Set config data and call saveConfig directly
    const vm = wrapper.vm
    vm.configs.juhe.api_key = 'test-key'
    
    await vm.saveConfig('juhe')
    await nextTick()

    expect(service.post).toHaveBeenCalled()
  })

  it('应该处理测试连接', async () => {
    const mockTestResponse = {
      status: 'success',
      data: { valid: true }
    }

    service.post.mockResolvedValueOnce(mockTestResponse)

    const wrapper = mount(APIConfig, {
      global: {
        stubs: {
          ServiceCard: true
        }
      }
    })

    await nextTick()

    // Set service as configured
    const vm = wrapper.vm
    vm.services[0].configured = true

    // Call testConnection directly
    await vm.testConnection('juhe')
    await nextTick()

    expect(service.post).toHaveBeenCalledWith('/api/api-config/test/juhe')
  })

  it('应该显示批量操作按钮', async () => {
    const wrapper = mount(APIConfig, {
      global: {
        stubs: {
          ServiceCard: true
        }
      }
    })

    await nextTick()

    const batchActions = wrapper.find('.batch-actions')
    expect(batchActions.exists()).toBe(true)
    
    const buttons = batchActions.findAll('button')
    expect(buttons.length).toBeGreaterThanOrEqual(2)
  })

  it('应该切换服务展开状态', async () => {
    const wrapper = mount(APIConfig, {
      global: {
        stubs: {
          ServiceCard: true
        }
      }
    })

    await nextTick()

    const vm = wrapper.vm
    expect(vm.expandedServices.juhe).toBe(false)

    // Call toggleServiceExpand directly
    vm.toggleServiceExpand('juhe')
    await nextTick()

    expect(vm.expandedServices.juhe).toBe(true)
  })
})
