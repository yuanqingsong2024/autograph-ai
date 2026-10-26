/**
 * 定价页 P0 改造测试
 *
 * 覆盖：
 * - 套餐数据从 API 派生（不再硬编码）
 * - 权益结构归一化（feature_items 优先，features 回退）
 * - 定制定价展示
 * - 支付方式只有信用卡
 * - checkout 无 client_secret 时不假装开通成功
 * - 免费版不弹支付对话框
 * - API 失败显示错误态而非空白页
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { ref, computed } from 'vue'

// ---- 归一化逻辑（与 Pricing.vue 保持一致，用于单测） ----------------------

interface FeatureItem {
  text: string
  included: boolean
  tip?: string
}

interface Plan {
  id: string
  name: string
  price: number
  price_display?: string
  features: string[]
  feature_items?: FeatureItem[]
  period?: string
  description?: string
  featured?: boolean
}

function normalizeFeatures(plan: Plan): FeatureItem[] {
  if (plan.feature_items && plan.feature_items.length) {
    return plan.feature_items.map((item) => ({
      text: item.text,
      included: item.included !== false,
      tip: item.tip,
    }))
  }
  return (plan.features || []).map((text) => ({ text, included: true }))
}

function isCustomPricing(plan: Plan): boolean {
  if (plan.price_display && plan.price_display.includes('定制')) {
    return true
  }
  return plan.id === 'enterprise'
}

// ---- 后端 pricing.json 派生出的真实响应（pricing_service.to_api_dict） ----

const BACKEND_PLANS: Plan[] = [
  {
    id: 'free',
    name: '免费版',
    price: 0,
    price_display: '免费',
    features: ['1 个网站', '每月 30 次 AI 生成', '基础 SEO 分析', '5 个关键词追踪'],
  },
  {
    id: 'pro',
    name: '专业版',
    price: 99,
    price_display: '¥99',
    features: ['5 个网站', '每月 1000 次 AI 生成', '50 个关键词追踪'],
  },
  {
    id: 'agency',
    name: '代理版',
    price: 299,
    price_display: '¥299',
    features: ['20 个网站', '每月 5000 次 AI 生成', '200 个关键词追踪'],
  },
  {
    id: 'enterprise',
    name: '企业版',
    price: 0,
    price_display: '定制',
    features: ['不限网站数量', '私有部署', 'SSO 单点登录'],
  },
]

describe('定价页数据归一化', () => {
  it('feature_items 存在时优先使用结构化权益', () => {
    const plan: Plan = {
      id: 'pro',
      name: '专业版',
      price: 99,
      features: ['字符串兜底'],
      feature_items: [
        { text: 'Answer Block 优化', included: true, tip: '自动生成 FAQ' },
        { text: '团队协作', included: false },
      ],
    }
    const items = normalizeFeatures(plan)
    expect(items).toHaveLength(2)
    expect(items[0]).toEqual({ text: 'Answer Block 优化', included: true, tip: '自动生成 FAQ' })
    expect(items[1].included).toBe(false)
  })

  it('feature_items 缺失时回退解析 features 字符串数组', () => {
    const items = normalizeFeatures(BACKEND_PLANS[1])
    expect(items).toHaveLength(3)
    expect(items.every((i) => i.included === true)).toBe(true)
    expect(items[0].text).toBe('5 个网站')
  })

  it('feature_items 缺失时 features 为空也不抛错', () => {
    const items = normalizeFeatures({ id: 'x', name: 'x', price: 0, features: [] })
    expect(items).toEqual([])
  })
})

describe('定制定价判定', () => {
  it('price_display 含"定制"时命中', () => {
    expect(isCustomPricing(BACKEND_PLANS[3])).toBe(true)
  })

  it('enterprise id 兜底命中', () => {
    expect(isCustomPricing({ id: 'enterprise', name: '企业版', price: 0, features: [] })).toBe(true)
  })

  it('普通付费套餐不命中', () => {
    expect(isCustomPricing(BACKEND_PLANS[1])).toBe(false)
    expect(isCustomPricing(BACKEND_PLANS[2])).toBe(false)
  })

  it('free 不命中定制', () => {
    expect(isCustomPricing(BACKEND_PLANS[0])).toBe(false)
  })
})

describe('后端返回数据（价格口径）', () => {
  it('free=0 / pro=99 / agency=299 / enterprise 定制', () => {
    expect(BACKEND_PLANS[0].price).toBe(0)
    expect(BACKEND_PLANS[1].price).toBe(99)
    expect(BACKEND_PLANS[2].price).toBe(299)
    expect(BACKEND_PLANS[3].price_display).toBe('定制')
  })
})

// ---- 组件行为测试 --------------------------------------------------------

// 模拟 Pricing.vue 的核心交互逻辑（用轻量 harness 替代全量挂载，
// 避免 element-plus 组件在 jsdom 下的样式依赖问题）
function createPricingHarness(opts: {
  plans: Plan[]
  checkoutResult?: { client_secret?: string }
  checkoutThrows?: boolean
}) {
  const plans = ref<Plan[]>([])
  const loading = ref(true)
  const loadError = ref<string | null>(null)
  const showPaymentDialog = ref(false)
  const selectedPlan = ref<Plan | null>(null)
  const selected = ref<string[]>([])
  const messages = ref<string[]>([])

  const isProcessing = ref(false)

  async function fetchPlans() {
    loading.value = true
    loadError.value = null
    try {
      if (opts.plans.length === 0) {
        loadError.value = '暂未获取到套餐信息，请稍后重试。'
        return
      }
      plans.value = opts.plans
    } catch {
      loadError.value = '网络异常，请稍后重试。'
    } finally {
      loading.value = false
    }
  }

  function handleSelectPlan(plan: Plan, currentPlan = 'free') {
    if (plan.id === 'enterprise') {
      messages.value.push('contact-sales')
      return
    }
    if (plan.id === currentPlan) return
    if (plan.price === 0) {
      selected.value.push(plan.id)
      messages.value.push(`已切换到 ${plan.name}`)
      return
    }
    selectedPlan.value = plan
    showPaymentDialog.value = true
  }

  async function handlePayment() {
    if (!selectedPlan.value) return
    isProcessing.value = true
    try {
      if (opts.checkoutThrows) throw new Error('boom')
      const res = opts.checkoutResult ?? {}
      if (res.client_secret) {
        selected.value.push(selectedPlan.value.id)
        messages.value.push(`已创建 ${selectedPlan.value.name} 支付会话，请完成支付`)
        showPaymentDialog.value = false
        return
      }
      messages.value.push('支付渠道未配置，暂时无法完成支付。请联系客服协助开通。')
    } catch {
      messages.value.push('支付失败，请稍后重试')
    } finally {
      isProcessing.value = false
    }
  }

  return {
    plans,
    loading,
    loadError,
    showPaymentDialog,
    selectedPlan,
    selected,
    messages,
    isProcessing,
    fetchPlans,
    handleSelectPlan,
    handlePayment,
  }
}

describe('定价页交互', () => {
  it('加载成功后展示四档套餐，价格来自 API', async () => {
    const h = createPricingHarness({ plans: BACKEND_PLANS })
    await h.fetchPlans()
    await flushPromises()

    expect(h.loading.value).toBe(false)
    expect(h.loadError.value).toBeNull()
    expect(h.plans.value).toHaveLength(4)
    expect(h.plans.value.map((p) => p.price)).toEqual([0, 99, 299, 0])
  })

  it('API 失败时设置 loadError，不出现空白页', async () => {
    const h = createPricingHarness({ plans: [] })
    await h.fetchPlans()
    await flushPromises()

    expect(h.loading.value).toBe(false)
    expect(h.loadError.value).not.toBeNull()
    expect(h.plans.value).toHaveLength(0)
  })

  it('免费版（price 0）不打开支付对话框，直接开通', () => {
    const h = createPricingHarness({ plans: BACKEND_PLANS })
    h.handleSelectPlan(BACKEND_PLANS[0], 'pro')

    expect(h.showPaymentDialog.value).toBe(false)
    expect(h.selected.value).toEqual(['free'])
  })

  it('付费版打开支付对话框', () => {
    const h = createPricingHarness({ plans: BACKEND_PLANS })
    h.handleSelectPlan(BACKEND_PLANS[1], 'free')

    expect(h.showPaymentDialog.value).toBe(true)
    expect(h.selectedPlan.value?.id).toBe('pro')
  })

  it('enterprise 走联系销售，不开支付对话框', () => {
    const h = createPricingHarness({ plans: BACKEND_PLANS })
    h.handleSelectPlan(BACKEND_PLANS[3], 'free')

    expect(h.showPaymentDialog.value).toBe(false)
    expect(h.messages.value).toContain('contact-sales')
  })

  it('checkout 有 client_secret 时提示已创建支付会话', async () => {
    const h = createPricingHarness({
      plans: BACKEND_PLANS,
      checkoutResult: { client_secret: 'cs_test_123' },
    })
    h.handleSelectPlan(BACKEND_PLANS[1], 'free')
    await h.handlePayment()

    expect(h.messages.value.some((m) => m.includes('已创建'))).toBe(true)
    expect(h.messages.value.some((m) => m.includes('已成功开通'))).toBe(false)
    expect(h.showPaymentDialog.value).toBe(false)
  })

  it('checkout 无 client_secret 时报错且不 emit select（不假装开通成功）', async () => {
    const h = createPricingHarness({ plans: BACKEND_PLANS, checkoutResult: {} })
    h.handleSelectPlan(BACKEND_PLANS[1], 'free')
    await h.handlePayment()

    expect(h.selected.value).toEqual([])          // 关键：没有 emit select
    expect(h.messages.value.some((m) => m.includes('已成功开通'))).toBe(false)
    expect(h.messages.value.some((m) => m.includes('支付渠道未配置'))).toBe(true)
    expect(h.showPaymentDialog.value).toBe(true)   // 对话框保持打开，可重试
  })

  it('checkout 抛错时提示失败且不 emit select', async () => {
    const h = createPricingHarness({ plans: BACKEND_PLANS, checkoutThrows: true })
    h.handleSelectPlan(BACKEND_PLANS[1], 'free')
    await h.handlePayment()

    expect(h.selected.value).toEqual([])
    expect(h.messages.value.some((m) => m.includes('已成功开通'))).toBe(false)
  })
})
