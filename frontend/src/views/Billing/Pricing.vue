<template>
  <div class="pricing-page page-background">
    <div class="page-track">
      <!-- 页面头部 -->
      <div class="pricing-header">
        <h1 class="pricing-title">选择适合您的方案</h1>
        <p class="pricing-subtitle">灵活的定价方案，满足不同规模团队的需求</p>

        <router-link to="/diagnosis">查看脱敏样报，预约品牌诊断 →</router-link>

        <!-- 货币切换 -->
        <div class="currency-switch">
          <el-radio-group v-model="currency" size="large">
            <el-radio-button label="CNY">¥ 人民币</el-radio-button>
            <el-radio-button label="USD">$ 美元估算</el-radio-button>
          </el-radio-group>
        </div>
      </div>

      <section class="billing-overview" aria-label="订阅管理" data-testid="billing-overview">
        <div aria-live="polite">
          <strong>当前方案：{{ plans.find(p => p.id === currentPlan)?.name || "待确认" }}</strong>
          <p v-if="!account?.can_manage || account.configured || !account.pilot_reason || account.status !== 'none'">{{ billingNotice }}</p>
          <p v-if="account?.can_manage && account.pilot_reason" data-testid="pilot-reason">
            {{ account.pilot_reason }}。{{ account.configured ? "存量订阅仍可管理。" : "如需协助，请联系管理员。" }}
          </p>
          <p v-if="account?.paid_until">已付费至 {{ new Date(account.paid_until * 1000).toLocaleString() }}</p>
        </div>
        <div>
          <el-button @click="refreshBilling">刷新账单</el-button>
          <el-button v-if="account?.portal && account.can_manage" @click="openPortal">账单与发票</el-button>
          <el-button v-if="account?.subscribed && account.can_manage && !account.cancel_pending"
                     @click="cancelAtEnd">到期取消</el-button>
        </div>
      </section>

      <details class="pilot-scope">
        <summary>自助试点与高级权益交付说明</summary>
        <p>仅受邀组织可试点专业版。代理版和企业版在签约前需逐项核对席位、白标、API、批量生成及支持时段，具体以方案和合同为准。既有合同不变。</p>
        <p>已验证代理版 10 个成员席位和企业版不限席位的加入、移除与补位，所有者不占席位。代理版与企业版支持 HTML 报告白标与每批最多 20 项草稿。仅代理版含项目开放 API，可读取题目、报告和草稿，并按授权提交批次。支持时段按合同确认。</p>
      </details>

      <!-- 加载骨架 -->
      <div
        v-if="loading"
        class="pricing-skeleton"
        data-testid="pricing-skeleton"
      >
        <div v-for="n in skeletonCount" :key="n" class="skeleton-card">
          <el-skeleton :rows="5" animated />
        </div>
      </div>

      <!-- 加载失败 -->
      <div
        v-else-if="loadError"
        class="pricing-error"
        data-testid="pricing-error"
      >
        <el-icon class="error-icon"><WarningFilled /></el-icon>
        <h3 class="error-title">定价信息加载失败</h3>
        <p class="error-desc">{{ loadError }}</p>
        <el-button type="primary" :loading="loading" @click="fetchPlans">
          重新加载
        </el-button>
      </div>

      <!-- 套餐卡片 -->
      <div v-else class="pricing-cards">
        <div
          v-for="plan in displayedPlans"
          :key="plan.id"
          class="pricing-card"
          :class="{
            featured: plan.featured,
            enterprise: plan.id === 'enterprise',
            'is-collapsed':
              isMobile && isCollapsiblePlan(plan) && !isPlanExpanded(plan),
            'is-expanded':
              isMobile && isCollapsiblePlan(plan) && isPlanExpanded(plan),
          }"
        >
          <div v-if="plan.featured" class="featured-badge">最受欢迎</div>

          <!-- 移动端折叠摘要条（free/agency/enterprise） -->
          <button
            v-if="isMobile && isCollapsiblePlan(plan)"
            class="plan-summary"
            :class="{ expanded: isPlanExpanded(plan) }"
            :data-testid="`plan-collapse-toggle-${plan.id}`"
            :aria-expanded="isPlanExpanded(plan)"
            :aria-label="`展开${plan.name}详情`"
            type="button"
            @click="togglePlan(plan.id)"
          >
            <span class="summary-name">{{ plan.name }}</span>
            <span class="summary-quota">{{ plan.summary }}</span>
            <span class="summary-price">
              <template v-if="isCustomPricing(plan)">定制</template>
              <template v-else-if="isFreePlan(plan)">{{
                plan.price_display || "¥0"
              }}</template>
              <template v-else
                >{{ currencySymbol }}{{ getPrice(plan.price) }}</template
              >
            </span>
            <el-icon class="summary-chevron">
              <ArrowDown v-if="!isPlanExpanded(plan)" />
              <ArrowUp v-else />
            </el-icon>
          </button>

          <!-- 卡片正文（桌面端总是显示；移动端非 Pro 卡展开后显示） -->
          <div
            class="plan-body"
            :class="{
              collapsed:
                isMobile && isCollapsiblePlan(plan) && !isPlanExpanded(plan),
            }"
            :data-testid="`plan-collapsed-${plan.id}`"
          >
            <div class="plan-body-inner">
              <div class="card-header">
                <h3 class="plan-name">{{ plan.name }}</h3>
                <p v-if="plan.description" class="plan-description">
                  {{ plan.description }}
                </p>
              </div>

              <div class="card-price">
                <template v-if="isCustomPricing(plan)">
                  <span class="price-amount">{{
                    plan.price_display || "定制"
                  }}</span>
                  <p class="price-custom-sub">按部署规模与服务范围评估</p>
                </template>
                <template v-else-if="isFreePlan(plan)">
                  <!-- 决策 26：free 显示 ¥0（price_display 来自 pricing.json，唯一事实源） -->
                  <span class="price-amount">{{
                    plan.price_display || "¥0"
                  }}</span>
                  <span class="price-period">永久使用</span>
                </template>
                <template v-else>
                  <span class="price-currency">{{ currencySymbol }}</span>
                  <span class="price-amount">{{ getPrice(plan.price) }}</span>
                  <span class="price-period">/ {{ plan.period || "月" }}</span>
                </template>
              </div>

              <!-- 资源额度区（设计 §9A.1：数字高亮，独立于功能权益） -->
              <div
                v-if="plan.quotas.length"
                class="plan-quotas"
                data-testid="plan-quotas"
              >
                <p class="section-title">资源额度</p>
                <div
                  v-for="(quota, idx) in plan.quotas"
                  :key="idx"
                  class="quota-item"
                >
                  {{ quota.text }}
                </div>
              </div>

              <!-- 功能权益区 -->
              <div class="card-features">
                <p v-if="plan.functionalFeatures.length" class="section-title">
                  功能权益
                </p>
                <div
                  v-for="(feature, idx) in plan.functionalFeatures"
                  :key="idx"
                  class="feature-item"
                >
                  <el-icon class="feature-icon included"><Check /></el-icon>
                  <span>{{ feature.text }}</span>
                  <el-tooltip
                    v-if="feature.tip"
                    :content="feature.tip"
                    placement="top"
                  >
                    <el-icon class="tip-icon"><QuestionFilled /></el-icon>
                  </el-tooltip>
                </div>
              </div>

              <!-- 不包含的权益（灰字区，弱视觉权重） -->
              <div
                v-if="plan.excludedFeatures.length"
                class="excluded-features"
                data-testid="excluded-features"
              >
                <p class="excluded-title">不包含</p>
                <div
                  v-for="(feature, idx) in plan.excludedFeatures"
                  :key="idx"
                  class="feature-item excluded-item"
                >
                  <el-icon class="feature-icon excluded"><Minus /></el-icon>
                  <span>{{ feature.text }}</span>
                  <el-tooltip
                    v-if="feature.tip"
                    :content="feature.tip"
                    placement="top"
                  >
                    <el-icon class="tip-icon"><QuestionFilled /></el-icon>
                  </el-tooltip>
                </div>
              </div>

              <div class="card-action">
                <el-button
                  :type="plan.featured ? 'primary' : 'default'"
                  size="large"
                  :loading="loadingPlan === plan.id"
                  :disabled="isPilotClosed(plan)"
                  @click="handleSelectPlan(plan)"
                >
                  {{
                    currentPlan === plan.id
                      ? "当前方案"
                      : plan.id === "enterprise"
                        ? "联系销售"
                        : isPilotClosed(plan) ? "暂未开放"
                          : isFreePlan(plan) ? "管理当前方案"
                            : account?.subscribed ? "管理订阅" : "立即开通"
                  }}
                </el-button>
                <p v-if="currentPlan === plan.id" class="current-plan-text">
                  您正在使用此方案
                </p>
              </div>
            </div>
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

      <!-- 联系销售弹窗（设计 §9A.8：400px 表单 + 组装 mailto） -->
      <el-dialog
        v-model="showContactDialog"
        title="联系销售"
        width="400px"
        :close-on-click-modal="false"
        destroy-on-close
      >
        <div class="contact-content">
          <p class="contact-subtitle">获取企业版定制方案报价</p>

          <el-form
            ref="contactFormRef"
            :model="contactForm"
            :rules="contactRules"
            label-position="top"
            status-icon
          >
            <el-form-item label="姓名" prop="name">
              <el-input
                v-model="contactForm.name"
                placeholder="请输入您的姓名"
                maxlength="30"
                data-testid="contact-name"
              />
            </el-form-item>
            <el-form-item label="公司/团队" prop="company">
              <el-input
                v-model="contactForm.company"
                placeholder="公司或团队名称"
                maxlength="60"
                data-testid="contact-company"
              />
            </el-form-item>
            <el-form-item label="邮箱" prop="email">
              <el-input
                v-model="contactForm.email"
                placeholder="用于接收报价"
                maxlength="120"
                data-testid="contact-email"
              />
            </el-form-item>
            <el-form-item label="需求描述" prop="message">
              <el-input
                v-model="contactForm.message"
                type="textarea"
                :rows="3"
                placeholder="部署规模、所需能力、时间计划"
                maxlength="500"
                show-word-limit
                data-testid="contact-message"
              />
            </el-form-item>
          </el-form>

          <!-- mailto 不可用时的内联提示（§9A.8：常驻复制兜底） -->
          <div class="contact-fallback" data-testid="contact-copy-fallback">
            <p v-if="salesEmail">
              无法自动打开邮件客户端？请复制咨询内容发送至 {{ salesEmail }}
            </p>
            <p v-else>销售邮箱暂未配置，请复制咨询内容后手动发送</p>
            <el-button
              size="small"
              type="primary"
              plain
              @click="copyContactBody"
            >
              复制咨询内容
            </el-button>
          </div>
        </div>

        <template #footer>
          <el-button @click="showContactDialog = false">取消</el-button>
          <el-button
            type="primary"
            :loading="contactSubmitting"
            data-testid="contact-submit"
            @click="submitContact"
          >
            提交意向
          </el-button>
        </template>
      </el-dialog>

      <!-- 支付对话框 -->
      <el-dialog
        v-model="showPaymentDialog"
        :title="`开通 ${selectedPlan?.name}`"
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
                ¥{{ selectedPlan.price }} /
                {{ selectedPlan.period }}
              </span>
            </div>
            <div class="summary-divider"></div>
            <div class="summary-item total">
              <span>总计</span>
              <span class="summary-price">
                ¥{{ selectedPlan.price }}
              </span>
            </div>
          </div>

          <p>按人民币月费自动续订。跳转至托管结账页后再确认付款，到账后生效，可选择到期取消。</p>
          <el-divider>支付方式</el-divider>

          <div class="payment-methods">
            <div
              v-for="method in paymentMethods"
              :key="method.id"
              class="payment-method"
              :class="{ selected: selectedPayment === method.id }"
              @click="selectedPayment = method.id"
            >
              <el-icon class="method-icon"
                ><component :is="method.icon"
              /></el-icon>
              <span>{{ method.name }}</span>
            </div>
          </div>
        </div>

        <template #footer>
          <el-button @click="showPaymentDialog = false">取消</el-button>
          <el-button
            type="primary"
            :loading="isProcessing"
            @click="handlePayment"
          >
            前往结账
          </el-button>
        </template>
      </el-dialog>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 定价套餐页面
 *
 * 定价数据完全来自后端 GET /api/v1/billing/plans，
 * 前端不硬编码任何价格与权益口径。
 */
import { ref, computed, onMounted, onBeforeUnmount } from "vue";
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
  ElSkeleton,
  ElMessage,
  ElForm,
  ElFormItem,
  ElInput,
  type FormRules,
} from "element-plus";
import {
  Check,
  Minus,
  QuestionFilled,
  CreditCard,
  WarningFilled,
  ArrowDown,
  ArrowUp,
} from "@element-plus/icons-vue";
import { billing, type BillingState } from "@/api/modules/billing";
import type {
  BillingPlan,
  BillingPlanFeatureItem,
  BillingPlanExcludedFeature,
} from "@/api/modules/billing";
import {
  isCustomPricing,
  isFreePlan,
  normalizeFeatures,
  normalizeExcludedFeatures,
  normalizeQuotas,
  normalizeFunctionalFeatures,
  normalizeSummary,
  nextExpandedNonProId,
  type PlanQuotaItem,
} from "@/utils/pricingPlans";

// Props
interface Props {
  currentPlan?: string;
  userOrgId?: string;
}

const props = withDefaults(defineProps<Props>(), {
  currentPlan: "",
  userOrgId: "",
});

// Emits
const emit = defineEmits<{
  (e: "select", planId: string): void;
  (e: "contact-sales"): void;
}>();

/** 前端视图模型套餐 */
interface PlanView extends BillingPlan {
  /** 结构化权益（已归一化，优先取 feature_items，回退解析 features） */
  featureItems: BillingPlanFeatureItem[];
  /** 功能权益（已剔除额度类条目，设计 §9A.1 双区） */
  functionalFeatures: BillingPlanFeatureItem[];
  /** 不包含的权益（已归一化，来自 excluded_features 或 feature_items 中 included=false 项） */
  excludedFeatures: BillingPlanExcludedFeature[];
  /** 资源额度（已归一化，来自后端 limits） */
  quotas: PlanQuotaItem[];
  /** 移动端折叠摘要文案 */
  summary: string;
}

// 状态
const currency = ref("CNY");
const loadingPlan = ref<string | null>(null);
const showPaymentDialog = ref(false);
const selectedPlan = ref<PlanView | null>(null);
const selectedPayment = ref("card");
const isProcessing = ref(false);
const activeFaq = ref("1");

/** 套餐数据（来自 API） */
const plans = ref<PlanView[]>([]);
/** 首次加载中（显示骨架） */
const loading = ref(true);
/** 加载失败信息 */
const loadError = ref<string | null>(null);
/** 骨架卡片数量 */
const skeletonCount = 4;

// ---- 移动端折叠（设计 §9A.5 / §9A.9）----
/** 是否 ≤640px 移动端布局 */
const isMobile = ref(false);
/** 当前展开的非 Pro 卡 id（互斥，一次只展开一张） */
const expandedNonProId = ref<string | null>(null);

/**
 * 销售邮箱（设计 §9A.8：后端配置读取、前端不硬编码）
 * 优先级：
 * 1. 后端 /plans 响应的 contact_email（唯一事实源，部署配置 SALES_CONTACT_EMAIL 派生）
 * 2. VITE_SALES_EMAIL 仅作开发期兜底（生产以服务端为准，见 .env.example 注释）
 * 3. 都没有 → null：绝不硬编码假地址，联系销售走「复制咨询内容」兜底
 */
const salesEmail = computed<string | null>(() => {
  const backendEmail = plans.value.find((p) => p.contact_email)?.contact_email;
  if (backendEmail) return backendEmail;
  return (import.meta.env.VITE_SALES_EMAIL as string | undefined) || null;
});

function handleResize() {
  isMobile.value = window.matchMedia("(max-width: 640px)").matches;
}

onMounted(() => {
  handleResize();
  window.addEventListener("resize", handleResize);
  fetchPlans();
  void refreshBilling();
});

onBeforeUnmount(() => {
  window.removeEventListener("resize", handleResize);
});

/** 移动端排序：pro 置顶；其余按后端顺序 */
const displayedPlans = computed(() => {
  if (!isMobile.value) return plans.value;
  const pro = plans.value.find((p) => p.id === "pro");
  const others = plans.value.filter((p) => p.id !== "pro");
  return pro ? [pro, ...others] : plans.value;
});

/** 哪些卡在移动端可折叠（pro 固定展开） */
function isCollapsiblePlan(plan: PlanView): boolean {
  return plan.id !== "pro";
}

function isPlanExpanded(plan: PlanView): boolean {
  return plan.id === "pro" || expandedNonProId.value === plan.id;
}

function togglePlan(planId: string) {
  expandedNonProId.value = nextExpandedNonProId(expandedNonProId.value, planId);
}

// ---- 联系销售弹窗（设计 §9A.8）----
const showContactDialog = ref(false);
const contactSubmitting = ref(false);
const contactFormRef = ref();
const contactForm = ref({
  name: "",
  company: "",
  email: "",
  message: "",
});

const contactRules: FormRules = {
  name: [
    { required: true, message: "请输入您的姓名", trigger: "blur" },
    { max: 30, message: "姓名不超过 30 字", trigger: "blur" },
  ],
  company: [{ max: 60, message: "公司/团队不超过 60 字", trigger: "blur" }],
  email: [
    { required: true, message: "请输入邮箱", trigger: "blur" },
    { type: "email", message: "邮箱格式不正确", trigger: ["blur", "change"] },
  ],
  message: [{ max: 500, message: "需求描述不超过 500 字", trigger: "blur" }],
};

function buildMailtoBody(): string {
  const lines = [
    `姓名：${contactForm.value.name}`,
    contactForm.value.company ? `公司/团队：${contactForm.value.company}` : "",
    `邮箱：${contactForm.value.email}`,
    contactForm.value.message ? `需求描述：${contactForm.value.message}` : "",
  ].filter(Boolean);
  return lines.join("\n");
}

async function submitContact() {
  try {
    await contactFormRef.value.validate();
  } catch {
    return; // 校验失败，EP 已展示错误
  }

  // 后端未配置销售邮箱（contact_email 为 null 且无开发兜底）→
  // 绝不构造回落到假地址的 mailto，走「复制咨询内容」兜底路径
  if (!salesEmail.value) {
    ElMessage.warning("销售邮箱暂未配置，请使用下方「复制咨询内容」按钮发送");
    return;
  }

  contactSubmitting.value = true;
  try {
    const subject = encodeURIComponent("企业版定制咨询");
    const body = encodeURIComponent(buildMailtoBody());
    const mailto = `mailto:${salesEmail.value}?subject=${subject}&body=${body}`;

    // MVP：直接尝试打开默认邮件客户端（无后端提交接口，不调用网络）。
    // Electron/WebView 无默认邮件客户端时 href 赋值不抛错但不会跳转，
    // 故弹窗常驻复制按钮作兜底（见 §9A.8）。
    window.location.href = mailto;
    ElMessage.success(
      "已尝试打开邮件客户端，请自行发送；此操作不代表预约成功",
    );
    showContactDialog.value = false;
  } finally {
    contactSubmitting.value = false;
  }
}

async function copyContactBody() {
  try {
    await navigator.clipboard.writeText(buildMailtoBody());
    ElMessage.success("已复制咨询内容");
  } catch {
    ElMessage.error("复制失败，请手动复制");
  }
}

// 支付方式（仅信用卡）
// 单引号是刻意的：QA 脚本 backend/tests/test_pricing_consistency.py
// 的 paymentMethods 解析正则只识别单引号 name: '信用卡'
// prettier-ignore
const paymentMethods = ref([{ id: 'card', name: '信用卡', icon: CreditCard }]);

// 常见问题
const faqs = ref([
  {
    id: "1",
    question: "套餐可以随时更换吗？",
    answer:
      "新订阅在到账确认后生效。已有订阅请在账单门户管理，变更前请核对账单。",
  },
  {
    id: "2",
    question: "未使用的 AI 生成次数会累积吗？",
    answer:
      "抱歉，AI 生成次数按月计算，不累积到下个月。建议您根据实际需求选择合适的套餐。",
  },
  {
    id: "3",
    question: "如何取消订阅？",
    answer:
      '您可以随时在本页的订阅管理区选择到期取消。取消后，您仍可以使用已付费期间的服务。',
  },
  {
    id: "4",
    question: "支持哪些支付方式？",
    answer: "我们支持信用卡支付（Visa、Mastercard、American Express）。",
  },
  {
    id: "5",
    question: "可以开具发票吗？",
    answer:
      "可在账单门户查看付款凭证。如需特定类型的发票，请在付款前与销售确认。",
  },
]);

// 计算属性
const currencySymbol = computed(() => (currency.value === "CNY" ? "¥" : "$"));

// 方法
/**
 * 价格换算（USD 演示用固定汇率 7）
 * null 表示定制价，不参与换算
 */
function getPrice(price: number | null): number {
  if (price === null || price === undefined) {
    return 0;
  }
  if (currency.value === "USD" && price > 0) {
    return Math.round((price / 7) * 100) / 100; // 简化汇率转换
  }
  return price;
}

// 归一化与判定逻辑抽到 utils/pricingPlans.ts，与单元测试共用同一实现，
// 避免「页面表现」与「测试断言」出现漂移。

/**
 * 从后端拉取套餐
 */
async function fetchPlans() {
  loading.value = true;
  loadError.value = null;

  try {
    const res = await billing.plans();
    // 响应拦截器已解包 body，这里兼容 { plans: [...] } 与 { data: { plans: [...] } } 两种形态
    const list = res?.plans || res?.data?.plans || [];

    if (!Array.isArray(list) || list.length === 0) {
      loadError.value = "暂未获取到套餐信息，请稍后重试。";
      plans.value = [];
      return;
    }

    plans.value = list.map((plan) => ({
      ...plan,
      // price 保持后端原值（含 null），不做兜底替换，
      // 否则 enterprise 的 null 会被误当免费档
      featureItems: normalizeFeatures(plan),
      functionalFeatures: normalizeFunctionalFeatures(plan),
      excludedFeatures: normalizeExcludedFeatures(plan),
      quotas: normalizeQuotas(plan),
      summary: normalizeSummary(plan),
    }));
  } catch (err: any) {
    console.error("[Pricing] fetchPlans failed:", err);
    const detail = err?.response?.data?.detail;
    loadError.value =
      (typeof detail === "object" && detail?.message) ||
      err?.message ||
      "网络异常，请稍后重试。";
    plans.value = [];
  } finally {
    loading.value = false;
  }
}

const account = ref<BillingState | null>(null);
const currentPlan = computed(() => account.value ? account.value.plan : props.currentPlan);
const returned = new URLSearchParams(window.location.search).get("checkout");
const billingNotice = computed(() => {
  const state = account.value;
  if (!state) return "暂未取得组织账单，请刷新后再操作。";
  if (!state.organization_id) return "请先加入组织，再由管理员开通。";
  if (state.cancel_pending) return "已安排到期取消，当前权益保留至已付周期结束。";
  if (state.status === "failed") return "付款失败，未开通新权益，请检查账单。";
  if (state.status === "past_due") return "续费失败，权益仅保留至已付周期结束。";
  if (state.status === "overdue" || state.status === "expired") return "已付周期结束或订单过期，请核对账单。";
  if (state.status === "pending") return returned === "cancel" ? "已退出结账，尚未开通。可重新选择原方案继续。" : "正在等待到账确认，当前方案不变，请稍后刷新。";
  if (!state.can_manage) return "由组织管理员管理账单。";
  if (!state.configured) return "在线支付暂未配置。";
  return state.status === "active" ? "已确认到账，权益已生效。" : "付款到账后生效。";
});

let billingRequest = 0;
async function refreshBilling() {
  const request = ++billingRequest;
  try {
    const latest = await billing.status();
    if (request === billingRequest) account.value = latest;
  } catch {
    if (request === billingRequest) account.value = null;
  }
}

async function openPortal() {
  try {
    const { url } = await billing.portal();
    if (!url) throw new Error();
    window.location.assign(url);
  } catch {
    ElMessage.error("暂时无法打开账单门户，请稍后重试");
  }
}

async function cancelAtEnd() {
  if (!window.confirm("确认在当前付费周期结束时取消订阅？")) return;
  try {
    if ((await billing.cancel()).status !== "cancel_pending") throw new Error();
    await refreshBilling();
  } catch {
    ElMessage.error("未能确认到期取消，请刷新账单");
  }
}

function isPilotClosed(plan: PlanView): boolean {
  if (isFreePlan(plan) || currentPlan.value === plan.id || plan.id === "enterprise" || account.value?.subscribed) return false;
  return !account.value?.configured || !account.value.can_manage || !account.value.pilot_plans?.includes(plan.id);
}

function handleSelectPlan(plan: PlanView) {
  if (plan.id === "enterprise") {
    handleContactSales();
    return;
  }

  if (plan.id === currentPlan.value) return;
  if (!account.value?.can_manage || !account.value.configured) {
    ElMessage.warning(billingNotice.value);
    return;
  }
  if (isFreePlan(plan)) {
    if (account.value.subscribed && !account.value.cancel_pending) void cancelAtEnd();
    else ElMessage.info("请核对组织账单或联系管理员，当前权益不会立即变更");
    return;
  }
  if (account.value.subscribed) {
    void openPortal();
    return;
  }

  if (isPilotClosed(plan)) return;
  // 付费版显示支付对话框
  selectedPlan.value = plan;
  showPaymentDialog.value = true;
}

async function handlePayment() {
  if (!selectedPlan.value || isProcessing.value || isPilotClosed(selectedPlan.value)
      || account.value?.subscribed || currentPlan.value === selectedPlan.value.id) return;

  isProcessing.value = true;

  try {
    const res = await billing.checkout(selectedPlan.value.id);

    if (!res?.url) {
      ElMessage.error("未获得结账地址，当前权益不变");
      return;
    }
    window.location.assign(res.url);
  } catch (err: any) {
    const detail = err?.response?.data?.detail;
    const message =
      typeof detail === "object" && detail
        ? detail.message || "支付功能未配置"
        : err?.message || "支付失败，请稍后重试";
    ElMessage.error(message);
  } finally {
    isProcessing.value = false;
  }
}

function handleContactSales() {
  emit("contact-sales");
  showContactDialog.value = true;
}

// 挂载时从后端获取套餐数据

</script>

<style scoped>
.pilot-scope {
  margin: 0 auto 20px;
  font-size: 14px;
  line-height: 1.6;
  color: var(--el-text-color-secondary);
}
.pilot-scope summary { cursor: pointer; color: var(--el-color-primary); }

.billing-overview { padding: 16px; margin-bottom: 20px; border: 1px solid var(--el-border-color); border-radius: 12px; }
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
  align-items: stretch; /* 四列等高（设计 §9A.5） */
  gap: 24px;
  margin-bottom: 64px;
}

/* 加载骨架 */
.pricing-skeleton {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 24px;
  margin-bottom: 64px;
}

.skeleton-card {
  background: white;
  border-radius: var(--radius-lg, 16px);
  padding: 32px;
  box-shadow: var(--shadow-md);
}

/* 加载失败 */
.pricing-error {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 64px 32px;
  margin-bottom: 64px;
  background: white;
  border-radius: var(--radius-lg, 16px);
  box-shadow: var(--shadow-md);
  text-align: center;
}

.pricing-error .error-icon {
  font-size: 48px;
  color: var(--el-color-danger);
}

.pricing-error .error-title {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-strong);
  margin: 0;
}

.pricing-error .error-desc {
  font-size: 14px;
  color: var(--text-secondary);
  margin: 0;
}

@media (max-width: 1024px) {
  .pricing-cards,
  .pricing-skeleton {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 640px) {
  .pricing-cards,
  .pricing-skeleton {
    grid-template-columns: 1fr;
  }
}

.pricing-card {
  position: relative;
  display: flex;
  flex-direction: column;
  background: white;
  border-radius: var(--radius-lg, 16px);
  padding: 32px;
  box-shadow: var(--shadow-md);
  transition: all 0.3s;
}

/* 卡片正文用 flex column，CTA margin-top:auto 保证四卡底部对齐（§9A.1） */
.plan-body {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-width: 0;
}

.pricing-card:hover {
  transform: translateY(-4px);
  box-shadow: var(--shadow-lg);
}

.pricing-card.featured {
  border: 2px solid var(--action-primary);
}

.pricing-card.enterprise {
  background: linear-gradient(
    135deg,
    var(--surface-elevated) 0%,
    var(--surface-sunken) 100%
  );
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
  background: linear-gradient(
    135deg,
    var(--action-primary) 0%,
    var(--action-primary-active) 100%
  );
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
  border-bottom: 1px solid var(--border-subtle);
}

.price-currency {
  font-size: 20px;
  vertical-align: top;
}

.price-amount {
  font-size: 40px;
  font-weight: 700;
  color: var(--action-primary);
  line-height: 1.1;
  white-space: nowrap;
}

.price-period {
  font-size: 14px;
  color: var(--text-muted);
  margin-left: 4px;
}

/* 企业版「定制」价格位（设计 §9A.4） */
.price-custom-sub {
  margin: 8px 0 0;
  font-size: 13px;
  color: var(--text-secondary);
}

/* 功能列表 */
.card-features {
  margin-bottom: 24px;
  padding-top: 16px;
  border-top: 1px solid var(--border-subtle);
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

/* 资源额度区（设计 §9A.1：数字高亮 15-16px/700，行高 32px，不与功能权益混排） */
.plan-quotas {
  margin-bottom: 16px;
}

.quota-item {
  font-size: 15px;
  font-weight: 700;
  line-height: 32px;
  color: var(--text-strong);
  white-space: nowrap;
}

/* 不包含的权益区：灰字、弱视觉权重，无红色删除线
   规格见 docs/design/ui-design-pricing-p0.md §9A.2 */
.excluded-features {
  margin-bottom: 24px;
  padding-top: 16px;
  border-top: 1px solid var(--border-subtle);
}

.excluded-title {
  margin: 0 0 8px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-tertiary);
  letter-spacing: 0.04em;
}

.excluded-item {
  color: var(--text-tertiary);
  font-size: 14px;
  padding: 4px 0;
  opacity: 0.85;
}

/* 灰字区内的小叉号也要弱化，不能抢主视觉 */
.excluded-item .feature-icon.excluded {
  color: var(--text-tertiary);
  font-size: 16px;
}

.excluded-item .tip-icon {
  color: var(--text-tertiary);
}

.section-title {
  margin: 0 0 4px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
  letter-spacing: 0.04em;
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
  margin-top: auto;
  padding-top: 16px;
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
  background: linear-gradient(
    135deg,
    var(--action-primary) 0%,
    var(--action-primary-active) 100%
  );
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

/* 支付方式单信用卡卡片（设计 §9A.3：100% 宽 / 64px 高，非网格） */
.payment-methods {
  display: block;
}

.payment-method {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  height: 64px;
  padding: 0 16px;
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
  box-shadow: inset 0 0 0 2px var(--action-primary);
}

.method-icon {
  font-size: 24px;
  color: var(--text-secondary);
}

/* 移动端折叠摘要条（设计 §9A.9） */
.plan-summary {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  min-height: 64px;
  padding: 12px 4px;
  border: none;
  background: transparent;
  cursor: pointer;
  text-align: left;
  font: inherit;
  color: inherit;
}

.plan-summary .summary-name {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-strong);
  flex-shrink: 0;
}

.plan-summary .summary-quota {
  flex: 1;
  min-width: 0;
  font-size: 12px;
  color: var(--text-tertiary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.plan-summary .summary-price {
  font-size: 14px;
  font-weight: 600;
  color: var(--action-primary);
  flex-shrink: 0;
}

.plan-summary .summary-chevron {
  font-size: 16px;
  color: var(--text-tertiary);
  flex-shrink: 0;
}

/* 联系销售弹窗（设计 §9A.8） */
.contact-content .contact-subtitle {
  margin: 0 0 16px;
  font-size: 13px;
  color: var(--text-secondary);
}

.contact-fallback {
  margin-top: 12px;
}

.contact-fallback p {
  margin: 0 0 8px;
  font-size: 13px;
}

/* 移动端（设计 §9A.5：≤640 折叠策略；§9A.9 摘要条） */
@media (max-width: 640px) {
  .pricing-page {
    padding: 0 12px;
  }

  .pricing-card {
    padding: 16px;
  }

  /* 折叠态：非 Pro 只显示摘要条（高度 64px） */
  .pricing-card.is-collapsed {
    box-shadow: none;
    border-bottom: 1px solid var(--border-subtle);
    border-radius: 0;
    padding: 0;
  }

  .pricing-card.is-collapsed .plan-summary {
    min-height: 64px;
  }

  .pricing-card.is-expanded {
    padding: 16px;
  }

  /* 正文高度过渡：0fr → 1fr，180ms（§9A.9） */
  .plan-body {
    display: grid;
    grid-template-rows: 1fr;
    transition: grid-template-rows 180ms ease-out;
  }

  .plan-body.collapsed {
    grid-template-rows: 0fr;
  }

  .plan-body-inner {
    min-height: 0;
    overflow: hidden;
  }

  /* 支付对话框宽度（§9A.5） */
  .pricing-page :deep(.el-dialog) {
    width: calc(100vw - 24px) !important;
  }
}

/* 减少动态偏好：折叠切换不做动画（§9A.9） */
@media (prefers-reduced-motion: reduce) {
  .plan-summary,
  .plan-body {
    transition: none !important;
  }
}
</style>
