<template>
  <div class="pricing-page page-background">
    <div class="page-track">
    <!-- 页面头部 -->
    <div class="pricing-header">
      <h1 class="pricing-title">选择适合您的方案</h1>
      <p class="pricing-subtitle">灵活的定价方案，满足不同规模团队的需求</p>
      
      <!-- 货币切换 -->
      <div class="currency-switch">
        <el-radio-group v-model="currency" size="large">
          <el-radio-button label="CNY">¥ 人民币</el-radio-button>
          <el-radio-button label="USD">$ 美元</el-radio-button>
        </el-radio-group>
      </div>
    </div>

    <!-- 套餐卡片 -->
    <div class="pricing-cards">
      <div
        v-for="plan in plans"
        :key="plan.id"
        class="pricing-card"
        :class="{ featured: plan.featured, enterprise: plan.id === 'enterprise' }"
      >
        <div v-if="plan.featured" class="featured-badge">最受欢迎</div>
        
        <div class="card-header">
          <h3 class="plan-name">{{ plan.name }}</h3>
          <p class="plan-description">{{ plan.description }}</p>
        </div>

        <div class="card-price">
          <template v-if="plan.price === 0">
            <span class="price-amount">免费</span>
            <span class="price-period">永久使用</span>
          </template>
          <template v-else>
            <span class="price-currency">{{ currencySymbol }}</span>
            <span class="price-amount">{{ getPrice(plan.price) }}</span>
            <span class="price-period">/ {{ plan.period }}</span>
          </template>
        </div>

        <div class="card-features">
          <div
            v-for="feature in plan.features"
            :key="feature.text"
            class="feature-item"
            :class="{ disabled: !feature.included }"
          >
            <el-icon v-if="feature.included" class="feature-icon included"><Check /></el-icon>
            <el-icon v-else class="feature-icon excluded"><Close /></el-icon>
            <span>{{ feature.text }}</span>
            <el-tooltip v-if="feature.tip" :content="feature.tip" placement="top">
              <el-icon class="tip-icon"><QuestionFilled /></el-icon>
            </el-tooltip>
          </div>
        </div>

        <div class="card-action">
          <el-button
            :type="plan.featured ? 'primary' : 'default'"
            size="large"
            :loading="loadingPlan === plan.id"
            @click="handleSelectPlan(plan)"
          >
            {{ currentPlan === plan.id ? '当前方案' : '立即开通' }}
          </el-button>
          <p v-if="currentPlan === plan.id" class="current-plan-text">您正在使用此方案</p>
        </div>
      </div>
    </div>

    <!-- 常见问题 -->
    <div class="pricing-faq">
      <h2 class="faq-title">常见问题</h2>
      
      <el-collapse v-model="activeFaq" accordion>
        <el-collapse-item
          v-for="faq in faqs"
          :key="faq.id"
          :title="faq.question"
          :name="faq.id"
        >
          <div class="faq-answer">{{ faq.answer }}</div>
        </el-collapse-item>
      </el-collapse>
    </div>

    <!-- 定制方案 -->
    <div class="enterprise-cta">
      <h2>需要更大规模？</h2>
      <p>我们提供定制化方案，支持私有部署和专属服务</p>
      <el-button type="primary" size="large" @click="handleContactSales">
        联系销售
      </el-button>
    </div>

    <!-- 支付对话框 -->
    <el-dialog
      v-model="showPaymentDialog"
      :title="`开通 ${selectedPlan?.name }`"
      width="500px"
      :close-on-click-modal="false"
    >
      <div v-if="selectedPlan" class="payment-content">
        <div class="payment-summary">
          <div class="summary-item">
            <span>方案</span>
            <span>{{ selectedPlan.name }}</span>
          </div>
          <div class="summary-item">
            <span>价格</span>
            <span class="summary-price">
              {{ currencySymbol }}{{ getPrice(selectedPlan.price) }} / {{ selectedPlan.period }}
            </span>
          </div>
          <div class="summary-divider"></div>
          <div class="summary-item total">
            <span>总计</span>
            <span class="summary-price">
              {{ currencySymbol }}{{ getPrice(selectedPlan.price) }}
            </span>
          </div>
        </div>

        <el-divider>支付方式</el-divider>

        <div class="payment-methods">
          <div
            v-for="method in paymentMethods"
            :key="method.id"
            class="payment-method"
            :class="{ selected: selectedPayment === method.id }"
            @click="selectedPayment = method.id"
          >
            <el-icon class="method-icon"><component :is="method.icon" /></el-icon>
            <span>{{ method.name }}</span>
          </div>
        </div>
      </div>

      <template #footer>
        <el-button @click="showPaymentDialog = false">取消</el-button>
        <el-button type="primary" :loading="isProcessing" @click="handlePayment">
          确认支付
        </el-button>
      </template>
    </el-dialog>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 定价套餐页面
 */
import { ref, computed, onMounted } from 'vue'
import {
  ElRadioGroup,
  ElRadioButton,
  ElButton,
  ElIcon,
  ElCollapse,
  ElCollapseItem,
  ElTooltip,
  ElDialog,
  ElDivider,
  ElMessage
} from 'element-plus'
import {
  Check,
  Close,
  QuestionFilled,
  CreditCard,
  Wallet,
  Goods,
  Shop
} from '@element-plus/icons-vue'
import { billing } from '@/api/modules/billing'

// Props
interface Props {
  currentPlan?: string
  userOrgId?: string
}

const props = withDefaults(defineProps<Props>(), {
  currentPlan: 'free',
  userOrgId: ''
})

// Emits
const emit = defineEmits<{
  (e: 'select', planId: string): void
  (e: 'contact-sales'): void
}>()

// 状态
const currency = ref('CNY')
const loadingPlan = ref<string | null>(null)
const showPaymentDialog = ref(false)
const selectedPlan = ref<any>(null)
const selectedPayment = ref('card')
const isProcessing = ref(false)
const activeFaq = ref('1')

// 套餐数据
const plans = ref([
  {
    id: 'free',
    name: '免费版',
    description: '适合个人博主入门',
    price: 0,
    period: '永久',
    featured: false,
    features: [
      { text: '5 个网站', included: true },
      { text: '100 次/月 AI 生成', included: true },
      { text: '基础 SEO 分析', included: true },
      { text: '5 个关键词追踪', included: true },
      { text: 'GEO 评分', included: true },
      { text: '高级 SEO 分析', included: false },
      { text: 'Answer Block 优化', included: false },
      { text: '团队协作', included: false },
      { text: 'API 访问', included: false },
      { text: '优先支持', included: false }
    ]
  },
  {
    id: 'pro',
    name: '专业版',
    description: '适合专业内容创作者',
    price: 99,
    period: '月',
    featured: true,
    features: [
      { text: '无限网站', included: true },
      { text: '1000 次/月 AI 生成', included: true },
      { text: '高级 SEO 分析', included: true },
      { text: '50 个关键词追踪', included: true },
      { text: 'GEO 评分 + 优化', included: true },
      { text: 'Answer Block 优化', included: true, tip: '自动生成 FAQ 和 HowTo Schema' },
      { text: '团队协作（3 人）', included: false, tip: '规划中：持久化未落地，暂未开放' },
      { text: '基础 API 访问', included: false, tip: 'Open API 仍为实验（仅 health），未正式交付' },
      { text: '优先邮件支持', included: false },
      { text: '私有部署', included: false }
    ]
  },
  {
    id: 'agency',
    name: '代理版',
    description: '适合代理机构和团队',
    price: 299,
    period: '月',
    featured: false,
    features: [
      { text: '无限网站', included: true },
      { text: '5000 次/月 AI 生成', included: true },
      { text: '高级 SEO 分析', included: true },
      { text: '200 个关键词追踪', included: true },
      { text: 'GEO 评分 + 优化', included: true },
      { text: 'Answer Block 优化', included: true },
      { text: '团队协作（10 人）', included: false, tip: '规划中：持久化未落地，暂未开放' },
      { text: '完整 API 访问', included: false, tip: 'Open API 仍为实验（仅 health），未正式交付' },
      { text: '优先支持', included: true },
      { text: '私有部署', included: false }
    ]
  },
  {
    id: 'enterprise',
    name: '企业版',
    description: '适合大型企业',
    price: 0,
    period: '定制',
    featured: false,
    features: [
      { text: '无限网站', included: true },
      { text: '无限 AI 生成', included: true },
      { text: '高级 SEO 分析', included: true },
      { text: '无限关键词追踪', included: true },
      { text: 'GEO 评分 + 优化', included: true },
      { text: 'Answer Block 优化', included: true },
      { text: '无限团队成员', included: true },
      { text: '完整 API 访问', included: false, tip: 'Open API 仍为实验（仅 health），未正式交付' },
      { text: '7x24 专属支持', included: true },
      { text: '私有部署', included: true, tip: '支持本地部署和定制开发' }
    ]
  }
])

// 支付方式
const paymentMethods = ref([
  { id: 'card', name: '信用卡', icon: CreditCard },
  { id: 'wallet', name: '钱包', icon: Wallet },
  { id: 'wechat', name: '微信支付', icon: Goods },
  { id: 'alipay', name: '支付宝', icon: Shop }
])

// 常见问题
const faqs = ref([
  {
    id: '1',
    question: '套餐可以随时更换吗？',
    answer: '是的，您可以随时升级或降级套餐。升级立即生效，降级将在当前计费周期结束后生效。'
  },
  {
    id: '2',
    question: '未使用的 AI 生成次数会累积吗？',
    answer: '抱歉，AI 生成次数按月计算，不累积到下个月。建议您根据实际需求选择合适的套餐。'
  },
  {
    id: '3',
    question: '如何取消订阅？',
    answer: '您可以随时在"设置 > 订阅管理"中取消订阅。取消后，您仍可以使用已付费期间的服务。'
  },
  {
    id: '4',
    question: '支持哪些支付方式？',
    answer: '我们支持信用卡（Visa、Mastercard、American Express）、微信支付、支付宝以及银行转账。'
  },
  {
    id: '5',
    question: '可以开具发票吗？',
    answer: '是的，我们支持开具增值税普通发票和专用发票。请在支付后联系客服申请。'
  }
])

// 计算属性
const currencySymbol = computed(() => currency.value === 'CNY' ? '¥' : '$')

// 方法
function getPrice(price: number): number {
  if (currency.value === 'USD' && price > 0) {
    return Math.round(price / 7 * 100) / 100 // 简化汇率转换
  }
  return price
}

function handleSelectPlan(plan: any) {
  if (plan.id === 'enterprise') {
    handleContactSales()
    return
  }
  
  if (plan.id === props.currentPlan) {
    return
  }

  if (plan.price === 0) {
    // 免费版直接切换
    loadingPlan.value = plan.id
    setTimeout(() => {
      emit('select', plan.id)
      ElMessage.success(`已切换到 ${plan.name}`)
      loadingPlan.value = null
    }, 500)
    return
  }

  // 付费版显示支付对话框
  selectedPlan.value = plan
  showPaymentDialog.value = true
}

async function handlePayment() {
  isProcessing.value = true
  
  try {
    const res = await billing.checkout(selectedPlan.value.id)
    // 支付会话已创建，跳转到 Stripe 支付页
    if (res?.client_secret) {
      emit('select', selectedPlan.value.id)
      ElMessage.success(`已创建 ${selectedPlan.value.name} 支付会话，请完成支付`)
      showPaymentDialog.value = false
    } else {
      emit('select', selectedPlan.value.id)
      ElMessage.success(`已成功开通 ${selectedPlan.value.name}`)
      showPaymentDialog.value = false
    }
  } catch (err: any) {
    const detail = err?.response?.data?.detail
    const message = typeof detail === 'object' && detail
      ? (detail.message || '支付功能未配置')
      : (err?.message || '支付失败，请稍后重试')
    ElMessage.error(message)
  } finally {
    isProcessing.value = false
  }
}

function handleContactSales() {
  emit('contact-sales')
  // TODO: 打开销售联系表单或跳转
  ElMessage.info('请联系我们获取企业版报价')
}

// 挂载时从后端获取套餐价格，覆盖硬编码（后端未配置时保持默认）
onMounted(async () => {
  try {
    const res = await billing.plans()
    if (res?.plans?.length) {
      const priceMap = Object.fromEntries(res.plans.map((p: { id: string; price: number }) => [p.id, p.price]))
      plans.value.forEach((p) => {
        if (priceMap[p.id] !== undefined && p.id !== 'enterprise') {
          p.price = priceMap[p.id]
        }
      })
    }
  } catch {
    // 后端不可用时保留本地套餐数据
  }
})
</script>

<style scoped>
.pricing-page {
  width: 100%;
  /* width/padding owned by .page-track */
}

/* 头部 */
.pricing-header {
  text-align: center;
  margin-bottom: 48px;
}

.pricing-title {
  font-size: 36px;
  font-weight: 700;
  color: var(--text-strong);
  margin-bottom: 12px;
}

.pricing-subtitle {
  font-size: 18px;
  color: var(--text-secondary);
  margin-bottom: 24px;
}

.currency-switch {
  display: flex;
  justify-content: center;
}

/* 套餐卡片 */
.pricing-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 24px;
  margin-bottom: 64px;
}

@media (max-width: 1024px) {
  .pricing-cards {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 640px) {
  .pricing-cards {
    grid-template-columns: 1fr;
  }
}

.pricing-card {
  position: relative;
  background: white;
  border-radius: var(--radius-lg, 16px);
  padding: 32px;
  box-shadow: var(--shadow-md);
  transition: all 0.3s;
}

.pricing-card:hover {
  transform: translateY(-4px);
  box-shadow: var(--shadow-lg);
}

.pricing-card.featured {
  border: 2px solid var(--action-primary);
}

.pricing-card.enterprise {
  background: linear-gradient(135deg, var(--surface-elevated) 0%, var(--surface-sunken) 100%);
  color: var(--text-strong);
}

.pricing-card.enterprise .plan-name,
.pricing-card.enterprise .plan-description,
.pricing-card.enterprise .feature-item {
  color: inherit;
}

.featured-badge {
  position: absolute;
  top: -12px;
  left: 50%;
  transform: translateX(-50%);
  background: linear-gradient(135deg, var(--action-primary) 0%, var(--action-primary-active) 100%);
  color: white;
  padding: 4px 16px;
  border-radius: var(--radius-lg, 16px);
  font-size: 12px;
  font-weight: 600;
}

.card-header {
  margin-bottom: 24px;
}

.plan-name {
  font-size: 24px;
  font-weight: 700;
  margin-bottom: 8px;
}

.plan-description {
  font-size: 14px;
  color: var(--text-muted);
}

.card-price {
  margin-bottom: 24px;
  padding-bottom: 24px;
  border-bottom: 1px solid var(--el-border-color-light);
}

.price-currency {
  font-size: 20px;
  vertical-align: top;
}

.price-amount {
  font-size: 48px;
  font-weight: 700;
  color: var(--action-primary);
}

.price-period {
  font-size: 14px;
  color: var(--text-muted);
  margin-left: 4px;
}

/* 功能列表 */
.card-features {
  margin-bottom: 24px;
}

.feature-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 0;
  font-size: 14px;
}

.feature-item.disabled {
  color: var(--text-placeholder);
}

.feature-icon {
  font-size: 16px;
}

.feature-icon.included {
  color: var(--el-color-success);
}

.feature-icon.excluded {
  color: var(--border-subtle);
}

.tip-icon {
  font-size: 14px;
  color: var(--el-color-info);
  cursor: help;
}

/* 操作按钮 */
.card-action {
  text-align: center;
}

.card-action .el-button {
  width: 100%;
}

.current-plan-text {
  margin-top: 8px;
  font-size: 12px;
  color: var(--el-color-success);
}

/* FAQ */
.pricing-faq {
  margin-bottom: 64px;
}

.faq-title {
  text-align: center;
  font-size: 28px;
  font-weight: 700;
  margin-bottom: 32px;
}

.faq-answer {
  color: var(--text-secondary);
  line-height: 1.8;
}

/* 企业 CTA */
.enterprise-cta {
  text-align: center;
  padding: 48px;
  background: linear-gradient(135deg, var(--action-primary) 0%, var(--action-primary-active) 100%);
  border-radius: var(--radius-lg, 16px);
  color: white;
}

.enterprise-cta h2 {
  font-size: 28px;
  margin-bottom: 12px;
}

.enterprise-cta p {
  font-size: 16px;
  opacity: 0.9;
  margin-bottom: 24px;
}

/* 支付对话框 */
.payment-summary {
  margin-bottom: 24px;
}

.summary-item {
  display: flex;
  justify-content: space-between;
  padding: 12px 0;
}

.summary-price {
  font-weight: 600;
  color: var(--action-primary);
}

.summary-divider {
  height: 1px;
  background: var(--el-border-color-light);
  margin: 12px 0;
}

.summary-item.total {
  font-size: 18px;
}

.payment-methods {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.payment-method {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 16px;
  border: 1px solid var(--border-default);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.payment-method:hover {
  border-color: var(--action-primary);
}

.payment-method.selected {
  border-color: var(--action-primary);
  background: var(--surface-sunken);
}

.method-icon {
  font-size: 24px;
  color: var(--text-secondary);
}
</style>
