<template>
  <!--
    登录页根容器。
    注意：`future-login-root` 仅作为稳定钩子保留，本版已彻底移除旧的
    `overflow: hidden` + 固定 `height: 100vh` 组合（那是 P0 裁切的根因）。
    现在改为 `inset: 0` + `overflow-y: auto` + `min-height: 100dvh`：内容高于
    视口时纵向滚动而非裁切；卡片用 `margin: auto` 居中，负剩余空间下 auto
    归零 ⇒ 卡片顶边永远 ≥ 0。
    必须保留 position: fixed：#app 是 {height:100vh; overflow:hidden}，
    非 fixed 的根会被裁掉且无法滚动（同时满足 Electron 壳的 drag 区需求）。
  -->
  <div class="auth-page auth-tokens future-login-root">
    <div class="auth-shell">
      <!-- ── 品牌栏：桌面左栏 / ≤950px 收成顶部条 ── -->
      <aside class="auth-brand" aria-label="产品简介">
        <div class="brand-head">
          <div class="brand-lock">
            <img
              class="brand-lock-img"
              :src="LOGO_SRC"
              alt="Autograph.ai"
              width="740"
              height="126"
              decoding="async"
            />
          </div>
        </div>

        <div class="brand-copy">
          <h1 class="brand-h1">
            研究关键词，生产内容<br />让内容被搜索与 AI 引用
          </h1>
          <p class="brand-lead">
            面向 SEO / GEO 团队的内容优化平台，把四步工作放进同一个工作台。
          </p>
          <ol class="steps">
            <li class="step">
              <span class="step-n">01</span
              ><span class="step-t">关键词研究与选题聚类</span>
            </li>
            <li class="step">
              <span class="step-n">02</span
              ><span class="step-t">结构化内容生成与编辑</span>
            </li>
            <li class="step">
              <span class="step-n">03</span
              ><span class="step-t">可引用性审计与改写建议</span>
            </li>
            <li class="step">
              <span class="step-n">04</span
              ><span class="step-t">搜索与 AI 引用表现追踪</span>
            </li>
          </ol>
        </div>

        <div class="brand-chips">
          <span class="chip">
            <span class="ti ti-seo chip-ico" aria-hidden="true"></span>
            <span class="chip-t">GEO/SEO 优化</span>
          </span>
          <span class="chip">
            <span class="ti ti-sparkles chip-ico" aria-hidden="true"></span>
            <span class="chip-t">AI 内容生成</span>
          </span>
          <span class="chip">
            <span
              class="ti ti-clipboard-check chip-ico"
              aria-hidden="true"
            ></span>
            <span class="chip-t">网站审计</span>
          </span>
        </div>
      </aside>

      <!-- ── 表单栏 ── -->
      <main class="auth-panel">
        <div class="auth-col">
          <header class="auth-head">
            <h2>欢迎回来</h2>
            <p>登录以访问 GEO/SEO 内容优化平台</p>
          </header>

          <!--
            注册**成功**反馈（A2）：放在**弹窗外**的登录页上，
            因此注册弹窗关闭后提示仍然可见，并明确告知下一步（去登录）。
          -->
          <div
            v-if="registerSuccess"
            class="auth-alert auth-alert--success"
            role="status"
            data-testid="register-success"
          >
            <span class="ti ti-check auth-alert-ico" aria-hidden="true"></span>
            <span class="auth-alert-text">{{ registerSuccess }}</span>
          </div>

          <!--
            登录失败提示：**常驻横幅**（A3）。
            此前用 ElMessage.toast（duration 6000ms）承载错误，提交后读不完、
            且会被后一次提交顶掉；这里改成页面内横幅，错误出现后一直留在
            屏幕上，直到用户再次提交登录为止。
            文案一律走通用口径「用户名或密码错误」，不区分账号是否存在。
          -->
          <div
            v-if="loginError"
            class="auth-alert auth-alert--error"
            role="alert"
            data-testid="login-error"
          >
            <span
              class="ti ti-alert-triangle auth-alert-ico"
              aria-hidden="true"
            ></span>
            <span class="auth-alert-text">{{ loginError }}</span>
          </div>

          <el-form
            ref="loginFormRef"
            :model="loginForm"
            :rules="loginRules"
            class="auth-form"
            size="large"
            label-position="top"
            @submit.prevent
          >
            <el-form-item
              prop="username"
              label="用户名或邮箱"
              class="auth-field"
            >
              <el-input
                v-model="loginForm.username"
                placeholder="请输入用户名或邮箱"
                autocomplete="username"
              >
                <template #prefix>
                  <span class="ti ti-user auth-ico" aria-hidden="true"></span>
                </template>
              </el-input>
            </el-form-item>

            <el-form-item prop="password" label="密码" class="auth-field">
              <el-input
                v-model="loginForm.password"
                type="password"
                placeholder="请输入密码"
                show-password
                autocomplete="current-password"
                @keyup.enter="handleLogin"
              >
                <template #prefix>
                  <span class="ti ti-lock auth-ico" aria-hidden="true"></span>
                </template>
              </el-input>
            </el-form-item>

            <div class="form-row">
              <el-checkbox v-model="loginForm.rememberMe" class="auth-check"
                >记住我</el-checkbox
              >
              <button
                type="button"
                class="link auth-link-btn"
                @click="showForgotPassword"
              >
                忘记密码？
              </button>
            </div>

            <button
              type="button"
              class="btn-cta"
              :class="{ loading: loading }"
              @click="handleLogin"
            >
              <template v-if="!loading">
                <span class="ti ti-login btn-ico" aria-hidden="true"></span>
                <span>立即登录</span>
              </template>
              <span v-else class="spinner" aria-hidden="true"></span>
            </button>
          </el-form>

          <p class="auth-foot">
            还没有账号？<button
              type="button"
              class="link auth-link-btn"
              @click="showRegister"
            >
              注册新账户
            </button>
            <br />
            <a class="link" href="/diagnosis">看样报 · 预约诊断</a>
          </p>
        </div>
      </main>
    </div>

    <!-- Dialogs -->
    <el-dialog
      v-model="forgotPasswordVisible"
      width="440px"
      class="future-dialog auth-tokens"
      append-to-body
      :show-close="false"
    >
      <div class="dialog-content">
        <h3>重置密码</h3>
        <p>我们将向您的邮箱发送恢复链接。</p>
        <div class="dialog-field">
          <label class="field-label">注册邮箱</label>
          <el-input
            v-model="forgotForm.email"
            placeholder="请输入您的注册邮箱"
            aria-label="注册邮箱"
          >
            <template #prefix>
              <span class="ti ti-mail auth-ico" aria-hidden="true"></span>
            </template>
          </el-input>
        </div>
        <div class="dialog-actions">
          <button
            type="button"
            class="text-btn"
            @click="forgotPasswordVisible = false"
          >
            取消
          </button>
          <button
            type="button"
            class="btn-cta sm"
            :class="{ loading: forgotLoading }"
            @click="handleForgotPassword"
          >
            <template v-if="!forgotLoading">
              <span class="ti ti-send btn-ico" aria-hidden="true"></span
              >发送链接
            </template>
            <span v-else class="spinner" aria-hidden="true"></span>
          </button>
        </div>
      </div>
    </el-dialog>

    <el-dialog
      v-model="registerVisible"
      width="480px"
      class="future-dialog auth-tokens"
      append-to-body
      :show-close="false"
      :close-on-click-modal="true"
      :close-on-press-escape="true"
      @close="closeRegisterDialog"
    >
      <div class="dialog-content">
        <h3>创建账户</h3>
        <el-form
          ref="registerFormRef"
          :model="registerForm"
          :rules="registerRules"
          class="auth-form compact"
          label-position="top"
        >
          <el-form-item prop="username" label="用户名" class="auth-field">
            <el-input v-model="registerForm.username" placeholder="设置用户名">
              <template #prefix>
                <span class="ti ti-user auth-ico" aria-hidden="true"></span>
              </template>
            </el-input>
          </el-form-item>
          <el-form-item prop="email" label="电子邮箱" class="auth-field">
            <el-input v-model="registerForm.email" placeholder="电子邮箱">
              <template #prefix>
                <span class="ti ti-mail auth-ico" aria-hidden="true"></span>
              </template>
            </el-input>
          </el-form-item>
          <el-form-item prop="password" label="密码" class="auth-field">
            <el-input
              v-model="registerForm.password"
              type="password"
              placeholder="设置密码"
              show-password
            >
              <template #prefix>
                <span class="ti ti-lock auth-ico" aria-hidden="true"></span>
              </template>
            </el-input>
            <!--
              密码规则**常驻展示**（A6）：不等到提交失败才告诉用户要求。
              规则文案与 REGISTER_RULES 的实际校验逻辑同源（src/utils/auth-feedback.ts），
              避免"文案说 6 位、校验按别的来"这类漂移。
            -->
            <ul class="pwd-rules">
              <li
                v-for="rule in passwordRules"
                :key="rule.key"
                class="pwd-rule"
                :class="{ 'is-met': rule.met }"
              >
                <span
                  class="ti pwd-rule-ico"
                  :class="rule.met ? 'ti-check' : 'ti-info-circle'"
                  aria-hidden="true"
                ></span>
                <span>{{ rule.text }}</span>
              </li>
            </ul>
          </el-form-item>
          <el-form-item
            prop="confirmPassword"
            label="确认密码"
            class="auth-field"
          >
            <el-input
              v-model="registerForm.confirmPassword"
              type="password"
              placeholder="确认密码"
              show-password
            >
              <template #prefix>
                <span
                  class="ti ti-lock-check auth-ico"
                  aria-hidden="true"
                ></span>
              </template>
            </el-input>
          </el-form-item>
          <div class="terms-check">
            <!--
              协议 / 隐私政策入口（LEGAL-PAGE-01 · B-2）。
              为什么用 <a target="_blank"> 而不是 @click 里 router.push：
              1. 同页跳转会把用户从注册弹窗带走、已填表单全丢；
              2. 实测点击后 .el-checkbox 的 input.checked 会被打回未选
                 （点击落在 label 内会触发原生 label 激活），
                 `@click.stop` 阻断了冒泡到 label 的那一段，勾选态得以保留；
              3. 新标签页打开 = 用户始终留在注册流程里。
              rel="noopener noreferrer" 防反向 window.opener 劫持。
            -->
            <el-checkbox v-model="registerForm.agreeTerms" class="auth-check"
              >我已阅读并同意<a
                class="link"
                :href="LEGAL_PATHS.terms"
                target="_blank"
                rel="noopener noreferrer"
                data-testid="terms-link"
                @click.stop="openLegalDoc('terms')"
                >用户协议</a
              >
              与
              <a
                class="link"
                :href="LEGAL_PATHS.privacy"
                target="_blank"
                rel="noopener noreferrer"
                data-testid="privacy-link"
                @click.stop="openLegalDoc('privacy')"
                >隐私政策</a
              ></el-checkbox
            >
            <!--
              协议勾选框在 el-form **之外**，Element Plus 的表单校验管不到它
              （A1 硬要求：必须自己实现这条，不能指望 element-plus 校验）。
              因此这里用独立的 .terms-error 显示「请先同意用户协议」，
              位置紧贴勾选框下方，与其它字段级错误同处一个视觉层级。
            -->
            <p
              v-if="termsError"
              class="terms-error"
              :data-testid="TERMS_ERROR_TESTID"
            >
              {{ termsError }}
            </p>
            <!--
              B-4 · 提示去重（验收第 4 条）：协议相关提示用**页面内单条常驻元素**，
              不是 ElMessage toast。
              为什么不用 ElMessage.info：实测连点两次「用户协议」链接会堆叠出
              2 条完全相同的 .el-message（ElMessage 默认不合并），且 5 秒后消失读不完。
              幂等性由结构保证：状态只有一个 ref，重复触发只是覆盖同一个值，
              DOM 里始终只有 1 个节点 —— 这也是测试断言「数量 === 1」的依据。
            -->
            <p
              v-if="legalOpened"
              class="legal-hint"
              data-testid="legal-opened-hint"
              role="status"
            >
              <span class="legal-hint-ico" aria-hidden="true">↗</span>
              已在新标签页打开{{ legalOpenedLabel }}，本页已填内容不会丢失。
            </p>
          </div>
        </el-form>
        <!--
          注册**失败**反馈（A2）：常驻横幅，弹窗保持打开、已填内容不丢失。
          放在弹窗内部是因为失败时弹窗不关闭，提示与表单同屏可见。
        -->
        <div
          v-if="registerError"
          class="auth-alert auth-alert--error"
          role="alert"
          data-testid="register-error"
        >
          <span
            class="ti ti-alert-triangle auth-alert-ico"
            aria-hidden="true"
          ></span>
          <span class="auth-alert-text">{{ registerError }}</span>
        </div>
        <div class="dialog-actions">
          <button
            type="button"
            class="text-btn"
            data-testid="register-cancel"
            @click="closeRegisterDialog"
          >
            放弃
          </button>
          <button
            type="button"
            class="btn-cta sm"
            :class="{ loading: registerLoading }"
            @click="handleRegister"
          >
            <template v-if="!registerLoading">
              <span class="ti ti-user-plus btn-ico" aria-hidden="true"></span
              >立即注册
            </template>
            <span v-else class="spinner" aria-hidden="true"></span>
          </button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("Login");
import {
  ref,
  reactive,
  computed,
  watch,
  onMounted,
  onUnmounted,
  nextTick,
} from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import axios from "axios";
import { apiConfig } from "@/config/api";
import { useUserStore } from "@/stores/user";
import { loadPreferences } from "@/composables/useExperience";
import { resolveRedirectTarget } from "@/utils/navigation";
import {
  PASSWORD_MIN_LENGTH,
  PASSWORD_RULE_ITEMS,
  REGISTER_RULES,
  TERMS_ERROR_TESTID,
  TERMS_REQUIRED,
  VALIDATE_TRIGGER,
  createConfirmPasswordValidator,
} from "@/utils/auth-feedback";
import {
  consumeSessionExpired,
  subscribeSessionExpired,
} from "@/utils/auth-expiry";
import LOGO_SRC from "@/assets/login-logo-ag-stacked.svg";

const route = useRoute();
const router = useRouter();
const userStore = useUserStore();
const loading = ref(false);
const forgotPasswordVisible = ref(false);
const registerVisible = ref(false);
const forgotLoading = ref(false);
const registerLoading = ref(false);

/** A4：会话过期提示的退订函数（onUnmounted 时调用，避免页面反复进出堆订阅） */
let unsubscribeSessionExpired = null;

// 登录页首屏 Logo：图片和预加载共用同一个构建产物 URL。
onMounted(() => {
  const link = document.createElement("link");
  link.rel = "preload";
  link.as = "image";
  link.type = "image/svg+xml";
  link.href = LOGO_SRC;
  document.head.appendChild(link);
});

// A4：会话确实过期（带 token 的请求返回 401）时，拦截器把提示投递到这里，
// 用与登录失败**同一个常驻横幅**渲染（不自动消失，读得完）。
// 为什么不用 ElMessage：toast 5 秒消失读不完；而未登录访客的假阳性已在拦截器侧修掉。
// 用订阅而不是「挂载时取一次」：过期可能在登录页渲染完之后才被异步发现。
onMounted(() => {
  unsubscribeSessionExpired = subscribeSessionExpired((message) => {
    loginError.value = message;
  });

  // A4：**消费**掉待展示的过期提示（一次性事件，不是持久状态）。
  // subscribeSessionExpired 只在「标记晚于挂载」时才会补发；
  // 若过期是「先标记、后挂载」（拦截器先跑，登录页后渲染），标记会一直留在
  // 模块里 ⇒ 用户下一次打开登录页时又看到一条陈旧的过期提示。
  // 这里主动取走并清空，保证「一次过期 = 一次提示」。
  const pending = consumeSessionExpired();
  if (pending) {
    loginError.value = pending;
  }
});

onUnmounted(() => {
  unsubscribeSessionExpired?.();
});

const loginFormRef = ref(null);
const registerFormRef = ref(null);

// Forms
const loginForm = reactive({ username: "", password: "", rememberMe: false });
const forgotForm = reactive({ email: "" });
const registerForm = reactive({
  username: "",
  email: "",
  password: "",
  confirmPassword: "",
  agreeTerms: false,
});

// ── 反馈状态（A1/A2/A3）──
// 全部用**常驻横幅**而非 ElMessage.toast：toast 会自动消失、会被下一次
// 提交顶掉，且读不完就消失（A3 明确要求「下一次操作前不消失」）。
const loginError = ref("");
const registerError = ref("");
const registerSuccess = ref("");
const termsError = ref("");

/**
 * 用户协议 / 隐私政策的线上路径。
 * 与 `src/router/index.ts` 中注册的 `/terms`、`/privacy` 必须同源
 * （legalDocs.spec.ts 里有一条用例直接比对两者，防止改一处忘另一处）。
 */
const LEGAL_PATHS = { terms: "/terms", privacy: "/privacy" };

/**
 * 协议链接点击后的**页面内**提示状态（B-3 / B-4）。
 *
 * 为什么不是 ElMessage：toast 会堆叠（实测连点两次出现两条同文案）、
 * 会自动消失读不完，也无法做到「同一页面只出现一次」；
 * 而 A3 已确立的反馈模式就是页面内常驻元素，这里沿用同一套。
 * 取值为 ""（无提示）| "terms" | "privacy"。
 */
const legalOpened = ref("");
const legalOpenedLabel = computed(() =>
  legalOpened.value === "terms" ? "《用户协议》" : "《隐私政策》",
);

/**
 * 点击「用户协议 / 隐私政策」。
 *
 * B-1：不再有任何「文档尚未就绪」类提示（原 ElMessage 提示已彻底移除）。
 * B-2：跳转动作由 <a target="_blank"> 的原生行为完成（新标签页），
 *      这里**不** preventDefault、不 router.push —— 保证注册弹窗不关闭、
 *      已填表单不丢失。
 * B-3：本函数不产生任何 toast / ElMessage。
 * B-4：重复点击只是把同一个 ref 覆盖成同一个值 ⇒ 页面上始终只有 1 条提示。
 *
 * @param {"terms" | "privacy"} kind
 */
const openLegalDoc = (kind) => {
  legalOpened.value = kind;
};

/**
 * B-4：登录页仅剩的一处 toast（忘记密码「重置链接已发送」）也必须幂等。
 * ElMessage 默认堆叠 —— 先 closeAll 再弹，保证同一提示在页面上最多 1 条。
 * 为什么保留 toast 而不改成横幅：该提示出现在**另一个**弹窗（忘记密码）里，
 * 提交后弹窗关闭，没有可承载常驻横幅的宿主元素；closeAll 已足够消除叠加。
 *
 * @param {string} message
 */
const notifyOnce = (message) => {
  ElMessage.closeAll();
  ElMessage.success(message);
};

// 登录失败横幅在**下一次提交**时清空（见 handleLogin/handleRegister）：
// 语义是"上一次提交的结果"，而不是"永远显示的残留"。
// 不清空的话，用户修好密码后会一直看着上一次的红色横幅。

// Rules (Chinese)
// 登录页口径：必填项文案必须**带字段名**（"请输入用户名"），
// 与 A1 要求的注册页口径保持一致。
const loginRules = {
  username: [{ required: true, message: "请输入用户名", trigger: "blur" }],
  password: [{ required: true, message: "请输入密码", trigger: "blur" }],
};

// 注册规则：与 src/utils/auth-feedback.ts 的 REGISTER_RULES 同源，
// 避免"文案说 6 位、校验按别的来"这类漂移。
const registerRules = {
  ...REGISTER_RULES,
  confirmPassword: [
    ...REGISTER_RULES.confirmPassword,
    {
      validator: createConfirmPasswordValidator(() => registerForm.password),
      trigger: VALIDATE_TRIGGER,
    },
  ],
};

// 密码规则清单（常驻展示）+ 实时达成状态
const passwordRules = computed(() =>
  PASSWORD_RULE_ITEMS.map((rule) => ({
    ...rule,
    met:
      rule.key === "length"
        ? registerForm.password.length >= PASSWORD_MIN_LENGTH
        : registerForm.password.length > 0 &&
          registerForm.confirmPassword === registerForm.password,
  })),
);

// 协议勾选框在 el-form 之外，EP 不会因为勾选而重跑校验 ⇒ 提示不会自己消失。
// 用户勾上后必须立刻撤掉红字（A1 验收：逐项补填后对应提示消失）。
watch(
  () => registerForm.agreeTerms,
  (agreed) => {
    if (agreed) termsError.value = "";
  },
);

// Login
const handleLogin = async () => {
  if (!loginFormRef.value) return;
  // 每次提交先清掉上一次的失败横幅：新结果会立刻覆盖它，
  // 避免"旧错误还挂着"与"新错误"同时出现造成误读。
  loginError.value = "";
  await loginFormRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true;
      try {
        await userStore.login(loginForm);
        // 登录成功后回跳 redirect（守卫/拦截器在未登录时已把目标路径放入 query）；
        // resolveRedirectTarget 仅接受站内绝对路径（防开放重定向），无 redirect 回首页
        const redirectTarget = route.query.redirect;
        const target = resolveRedirectTarget(redirectTarget, "");
        const home =
          target ||
          (await Promise.race([
            loadPreferences(),
            new Promise((resolve) =>
              setTimeout(() => resolve("/dashboard"), 1800),
            ),
          ]));
        setTimeout(() => router.push(home), 500);
      } catch (e) {
        log.error("Login Error:", e);
        // A3：**常驻横幅**，不是 toast。
        // 文案来自 store 的 resolveLoginErrorMessage：401 一律「用户名或密码错误」，
        // 不区分账号是否存在（后端两者返回同一句，前端也不得细分）。
        loginError.value = e?.message || "登录失败，请重试";
      } finally {
        loading.value = false;
      }
    }
  });
};

const showForgotPassword = () => (forgotPasswordVisible.value = true);
// OBS-1：真实调用后端 /auth/forgot-password。
// 后端对「存在/不存在的邮箱」返回**相同的成功响应**（不泄露账号是否存在），
// 因此前端 200 时统一提示「如已注册将收到邮件」；非 200（网络/限流）如实报错。
// ⛔ 不再无脑 toast「重置链接已发送」——提示必须如实反映后端结果。
const handleForgotPassword = async () => {
  const email = (forgotForm.email || "").trim();
  if (!email) {
    ElMessage.closeAll();
    ElMessage.error("请输入您的注册邮箱");
    return;
  }
  forgotLoading.value = true;
  try {
    const resp = await axios.post(apiConfig.auth.forgotPassword, { email });
    forgotPasswordVisible.value = false;
    notifyOnce(
      resp?.data?.message || "如果该邮箱已注册，重置链接已发送，请查收邮件",
    );
  } catch (e) {
    // 失败如实反映：网络异常 / 服务不可用 / 参数错误
    const detail =
      e?.response?.data?.detail ||
      (e?.response?.status ? `请求失败（${e.response.status}）` : "") ||
      e?.message ||
      "发送失败，请稍后重试";
    ElMessage.closeAll();
    ElMessage.error(detail);
  } finally {
    forgotLoading.value = false;
  }
};

const showRegister = () => {
  // 打开弹窗时清掉上一次的失败横幅：否则用户关掉再打开会看到「上一次的
  // 用户名已存在」，而他这次根本还没提交。成功横幅在登录页上，不在此清理。
  registerError.value = "";
  termsError.value = "";
  // 协议提示属于「上一次交互的残留」，重开弹窗时一并清掉，
  // 保证每次进入注册流程都从干净状态开始（同一条提示不会跨会话攒着）。
  legalOpened.value = "";
  registerVisible.value = true;
};

/**
 * 注册提交（A1 + A2 + A6）。
 *
 * A1：提交前做**前端**校验。Element Plus 的 validate 会对全部字段跑一遍并
 *     逐项标红（不是 validateFirst），因此空表单提交会**同时**出现
 *     用户名 / 邮箱 / 密码 / 确认密码 四条字段级红字。协议勾选框在 el-form
 *     **之外**，EP 管不到，必须自己判断（termsError）。
 * A2：失败时给出**具体原因**（优先后端 message，如「用户名已存在」/
 *     「邮箱已被注册」），弹窗**不关闭**、已填内容不丢失；成功时关闭弹窗，
 *     但成功横幅在**弹窗外**的登录页上，仍然可见并告知下一步。
 */
const handleRegister = async () => {
  if (!registerFormRef.value) return;
  registerError.value = "";
  registerSuccess.value = "";
  termsError.value = "";

  // 先跑字段校验；不合法直接返回，不发请求。
  // 用 validate 的 Promise 形式拿到布尔结果（不传 callback 时失败会 reject，
  // 这里统一 catch 掉，避免未捕获的 rejection）。
  let valid = false;
  try {
    valid = await registerFormRef.value.validate();
  } catch {
    valid = false;
  }

  // 协议勾选：EP 校验不到，自己实现（硬要求）。
  if (!registerForm.agreeTerms) {
    termsError.value = TERMS_REQUIRED;
  }

  if (!valid || !registerForm.agreeTerms) {
    // 校验未通过 ⇒ 不发请求、弹窗保持打开。
    return;
  }

  registerLoading.value = true;
  try {
    await userStore.register(registerForm);
    // 成功：走**统一关闭入口**（关闭 + 清空 + 清校验态），
    // 再在登录页上留成功横幅（明确告知下一步）。
    closeRegisterDialog();
    registerSuccess.value = "注册成功，请使用新账号登录";
  } catch (err) {
    // 失败：具体原因（store 已优先取后端 message / detail）。
    // 弹窗保持打开、已填内容保留，用户可直接改用户名/邮箱再提交。
    registerError.value = err?.message || "注册失败，请重试";
  } finally {
    registerLoading.value = false;
  }
};

/** 清空注册表单的字段与协议提示（成功后 / 关闭弹窗时调用；失败时**不**调用，避免丢失已填内容） */
const resetRegisterForm = () => {
  registerForm.username = "";
  registerForm.email = "";
  registerForm.password = "";
  registerForm.confirmPassword = "";
  registerForm.agreeTerms = false;
  termsError.value = "";
};

/**
 * 清掉字段下方的红色错误提示（A7）。
 *
 * ⚠️ 不能只用 `clearValidate()`：清空字段值本身会触发 el-input 的
 * `watch(modelValue)` → `formItem.validate("change")`，而这条校验是**异步**的，
 * 会在我们的 clearValidate 之后才把红字重新写回 ⇒ 红字复现。
 *
 * 用 EP 的 `resetFields()`：它把字段重置回 `initialValue`（挂载时的空值）并在
 * `isResettingField` 守卫下 clearValidate —— 该守卫会让上述异步 change 校验
 * **提前 return**，彻底消除竞态。`await nextTick()` 保证表单实例仍在（v-show /
 * destroy-on-close:false 时）。
 */
const clearRegisterValidation = async () => {
  await nextTick();
  registerFormRef.value?.resetFields();
};

/**
 * 注册弹窗的**唯一关闭入口**（A7）。
 *
 * 三条关闭路径全部收敛到这里：
 * 1. 「放弃」按钮 —— `@click="closeRegisterDialog"`；
 * 2. 点遮罩层 —— EP 默认 `close-on-click-modal=true`，它把 `registerVisible`
 *    置 false（v-model）后触发 `@close`，这里正是 `@close` 的处理器；
 * 3. ESC —— 同上（`close-on-press-escape` 默认 true）。
 *
 * 为什么挂在 `@close` 而不是只改按钮：用 `v-model` 时 EP 直接改 ref，绕过任何
 * 我们自己的函数；`@close` 是 EP 对**所有**关闭来源都会发出的唯一信号。
 *
 * 刻意**不**在 `showRegister()` 里清空：清空必须发生在「关闭」而非「打开」，
 * 否则「失败后重开还能看到上次填的内容」这类回归会被掩盖（关闭路径坏了也看不出来）。
 */
const closeRegisterDialog = () => {
  registerVisible.value = false;
  // 失败横幅属于「上一次提交的结果」，关闭即失效（重开时 showRegister 也会清）。
  registerError.value = "";
  resetRegisterForm();
  clearRegisterValidation();
};
</script>

<style scoped>
/* ==========================================================================
   令牌：品牌紫体系。
   定义在 `:global(.auth-tokens)` 上而非仅根容器——因为 el-dialog 使用了
   `append-to-body`，挂到 body 下后不再继承根容器的自定义属性，模板给
   `<el-dialog class="future-dialog auth-tokens">` 一并带上该 class。
   作用域类名在全局唯一（全仓 grep 无同名规则），不会污染业务页。
   ========================================================================== */
:global(.auth-tokens) {
  /* 表面 */
  --auth-canvas: #f7f8fa;
  --auth-surface: #ffffff;
  --auth-tint-a: #f2f4fe;
  --auth-tint-b: #eef0fd;
  --auth-tint-c: #f8f5fd;

  /* 品牌紫（浅 → 深） */
  --auth-brand-100: #e6e9fd;
  --auth-brand-200: #cbd2fb;
  --auth-brand-400: #8b9cf7;
  --auth-brand-500: #667eea;
  --auth-brand-600: #5a67d8;
  --auth-brand-700: #4c63d2;
  --auth-brand-900: #4349a8;
  --auth-violet: #764ba2;

  /* 文字 */
  --auth-ink: #111827;
  --auth-text: #1f2937;
  --auth-text-2: #475569;
  --auth-text-3: #64748b;
  --auth-label: #374151;

  /* 线与态 */
  --auth-line: #e6ebf3;
  --auth-field-line: #8892a4; /* 3.14:1 on #fff —— 满足非文本 3:1 */
  --auth-danger: #b91c1c;
  --auth-danger-bg: #fef2f2;
  --auth-ring: 0 0 0 3px rgba(90, 103, 216, 0.2);

  /* Element Plus 组件令牌收敛到品牌紫：禁止 #409eff（EP 默认蓝）出现 */
  --el-color-primary: #5a67d8;
  --el-color-primary-light-3: #8b9cf7;
  --el-color-primary-light-5: #cbd2fb;
  --el-color-primary-light-7: #e6e9fd;
  --el-color-danger: #b91c1c;
  --el-checkbox-checked-bg-color: #5a67d8;
  --el-checkbox-checked-input-border-color: #5a67d8;
  --el-checkbox-input-border-color-hover: #5a67d8;
  --el-input-border-color: #8892a4;
  --el-input-hover-border-color: #667eea;
  --el-input-focus-border-color: #5a67d8;
  --el-input-text-color: #111827;
  --el-input-placeholder-color: #64748b;
  --el-form-label-font-size: 13px;
  --el-text-color-regular: #1f2937;

  /* 形状与阴影 */
  --auth-r-card: 16px;
  --auth-r-field: 10px;
  --auth-shadow-card:
    0 24px 60px -40px rgba(60, 54, 107, 0.38), 0 2px 8px rgba(60, 54, 107, 0.05);
  --auth-shadow-cta: 0 10px 22px -12px rgba(90, 103, 216, 0.55);

  /* 动效 */
  --auth-ease: cubic-bezier(0.16, 1, 0.3, 1);
}

/* ==========================================================================
   根容器：P0 裁切根治。
   旧版是 `position: fixed; inset: 0; height: 100vh; overflow: hidden` ——
   内容高于视口时直接把卡片顶边推到负值（实测 756×413 时卡片 y=-249，logo
   出屏）。现在：不裁剪、纵向可滚动、卡片 margin:auto ⇒ 顶边永远 ≥ 0。
   ========================================================================== */
.auth-page {
  box-sizing: border-box;
  position: fixed;
  inset: 0;
  z-index: 10000;
  display: flex;
  min-height: 100dvh;
  padding: 32px;
  overflow-y: auto;
  overflow-x: auto;
  background: var(--auth-canvas);
  color: var(--auth-text);
  font-family:
    -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC",
    "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans SC", sans-serif;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
  -webkit-app-region: drag; /* Electron 壳：允许拖拽登录页背景 */
}

.auth-page *,
.auth-page *::before,
.auth-page *::after {
  box-sizing: border-box;
}

/* 窄窗口沿用纯色底：单列卡片会遮住插画的两侧叙事。 */
@media (min-width: 1024px) {
  .auth-page {
    background-image: url("../assets/login-bg-content-discovery.webp");
    background-position: center;
    background-repeat: no-repeat;
    background-size: cover;
  }
}

/* 常见桌面比例下保留画面四边，避免 cover 裁掉右侧的引用角标。 */
@media (min-width: 1024px) and (min-aspect-ratio: 3/2) and (max-aspect-ratio: 2/1) {
  .auth-page {
    background-size: 100% 100%;
  }
}

/* ==========================================================================
   外壳：margin:auto 居中 —— 内容高于视口时 auto 归零，顶边 ≥ 0
   ========================================================================== */
.auth-shell {
  margin: auto;
  width: 100%;
  max-width: 1040px;
  display: flex;
  background: var(--auth-surface);
  border: 1px solid var(--auth-line);
  border-radius: var(--auth-r-card);
  box-shadow: var(--auth-shadow-card);
  overflow: hidden;
  -webkit-app-region: no-drag; /* 交互元素不可拖拽 */
}

/* ==========================================================================
   品牌栏
   ========================================================================== */
.auth-brand {
  flex: 0 0 452px;
  display: flex;
  flex-direction: column;
  padding: 52px 48px 44px;
  background: linear-gradient(
    158deg,
    var(--auth-tint-a) 0%,
    var(--auth-tint-b) 48%,
    var(--auth-tint-c) 100%
  );
  border-right: 1px solid var(--auth-line);
}

/* 双层铅字 SVG 自带紧凑画板，框内居中，不再裁切位图。 */
.brand-head {
  flex: 0 0 auto;
}

.brand-lock {
  width: 152px;
  height: 52px;
  display: flex;
  align-items: center;
}

.brand-lock-img {
  display: block;
  width: 100%;
  height: auto;
}

.brand-copy {
  margin-top: 34px;
}

.brand-h1 {
  margin: 0;
  font-size: 26px;
  line-height: 35px;
  font-weight: 700;
  letter-spacing: -0.012em;
  color: var(--auth-ink);
}

.brand-lead {
  margin: 12px 0 0;
  font-size: 14px;
  line-height: 22px;
  color: var(--auth-text-2);
}

.steps {
  margin: 28px 0 0;
  padding: 0;
  list-style: none;
  display: grid;
  gap: 10px;
}

.step {
  display: grid;
  grid-template-columns: 26px minmax(0, 1fr);
  gap: 10px;
  align-items: center;
  font-size: 14px;
  line-height: 22px;
  color: var(--auth-text-2);
}

.step-n {
  width: 26px;
  height: 22px;
  border-radius: 6px;
  background: var(--auth-brand-100);
  color: var(--auth-brand-900); /* 6.32:1 on #e6e9fd */
  font-size: 11px;
  font-weight: 700;
  display: grid;
  place-items: center;
  font-variant-numeric: tabular-nums;
  letter-spacing: 0.01em;
}

.step-t {
  min-width: 0;
}

/* 徽章：整枚可换行，枚内文案永不折行 */
.brand-chips {
  margin-top: auto;
  padding-top: 32px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 30px;
  padding: 0 12px;
  border-radius: 999px;
  background: var(--auth-surface);
  border: 1px solid var(--auth-brand-200);
  color: #3f3d84;
  font-size: 12px;
  font-weight: 600;
  line-height: 1;
  white-space: nowrap;
  flex: 0 0 auto;
  min-width: max-content;
}

.chip-ico {
  font-size: 14px;
  width: 14px;
  flex: 0 0 14px;
  color: var(--auth-brand-600);
  line-height: 1;
}

.chip-t {
  white-space: nowrap;
}

/* ==========================================================================
   表单栏
   ========================================================================== */
.auth-panel {
  flex: 1 1 auto;
  min-width: 0;
  padding: 52px 48px;
  display: flex;
  align-items: center;
  background: var(--auth-surface);
}

.auth-col {
  width: 100%;
  max-width: 384px;
  margin-inline: auto;
}

.auth-head h2 {
  margin: 0 0 8px;
  font-size: 28px;
  line-height: 36px;
  font-weight: 700;
  letter-spacing: -0.012em;
  color: var(
    --auth-brand-700
  ); /* 5.22:1 on #fff，品牌紫，非 --action-primary */
}

.auth-head p {
  margin: 0;
  font-size: 14px;
  line-height: 22px;
  color: var(--auth-text-2);
}

/* ==========================================================================
   反馈横幅（A1/A2/A3）
   --------------------------------------------------------------------------
   为什么用页面内横幅而不是 ElMessage.toast：
   - toast 默认 3s（本项目曾配 6s）自动消失，读不完就没了；
   - toast 会被下一次 toast 顶掉，且会挤在页面顶部，读错误信息时眼睛要来回找；
   - A3 明确要求「提示在下一次操作前不消失」⇒ 必须是页面内常驻元素。
   横幅用「图标 + 文字 + 左侧色条 + 浅底色」三重编码，不靠颜色单独表意。
   ========================================================================== */
.auth-alert {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-top: 16px;
  padding: 10px 12px;
  border: 1px solid transparent;
  border-radius: var(--auth-r-field);
  font-size: 13.5px;
  line-height: 20px;
}

.auth-alert-ico {
  flex: none;
  font-size: 16px;
  line-height: 20px;
}

.auth-alert-text {
  flex: 1;
  min-width: 0;
  word-break: break-word;
}

.auth-alert--error {
  border-color: var(--auth-danger);
  border-left-width: 3px;
  background: var(--auth-danger-bg);
  color: var(--auth-danger);
}

.auth-alert--success {
  border-color: #15803d;
  border-left-width: 3px;
  background: #f0fdf4;
  color: #15803d;
}

/* ==========================================================================
   密码规则（A6）：常驻展示在注册弹窗的密码字段下方
   ========================================================================== */
.pwd-rules {
  margin: 8px 0 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.pwd-rule {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  line-height: 18px;
  color: var(--auth-text-3);
}

.pwd-rule-ico {
  font-size: 13px;
  line-height: 18px;
}

.pwd-rule.is-met {
  color: #15803d;
}

/* 协议未勾选提示：紧贴勾选框下方，与其它字段级错误同一视觉层级 */
.terms-error {
  margin: 6px 0 0;
  padding-left: 24px;
  font-size: 12px;
  line-height: 18px;
  color: var(--auth-danger);
}

/* 协议链接点击后的页面内常驻提示（B-4）：与 .terms-error 同处勾选框下方，
   不自动消失、不会叠加 —— 因为它本来就只有一个节点。 */
.legal-hint {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin: 8px 0 0;
  padding: 7px 10px;
  border-left: 3px solid var(--auth-brand-600);
  border-radius: 0 8px 8px 0;
  background: var(--auth-tint-a);
  font-size: 12px;
  line-height: 18px;
  color: var(--auth-text-2);
}

.legal-hint-ico {
  flex: none;
  color: var(--auth-brand-600);
  font-weight: 700;
}

/* ---- 表单字段（Element Plus 覆写） ---- */
.auth-form :deep(.el-form-item) {
  margin-bottom: 0;
  display: block;
}

.auth-form .auth-field {
  margin-top: 16px;
}

.auth-form .auth-field:first-child {
  margin-top: 28px;
}

.auth-form :deep(.el-form-item__label) {
  display: block;
  height: auto;
  line-height: 18px;
  margin: 0;
  padding: 0 0 6px;
  font-size: 13px;
  font-weight: 600;
  color: var(--auth-label);
  white-space: nowrap;
}

.auth-form :deep(.el-form-item__content) {
  line-height: 1;
}

.auth-form :deep(.el-input__wrapper),
.dialog-content :deep(.el-input__wrapper) {
  min-height: 44px;
  padding: 0 12px;
  border-radius: var(--auth-r-field);
  background: var(--auth-surface);
  box-shadow: 0 0 0 1px var(--auth-field-line) inset;
  transition:
    box-shadow 0.16s ease,
    border-color 0.16s ease;
}

.auth-form :deep(.el-input__wrapper:hover),
.dialog-content :deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px var(--auth-brand-500) inset;
}

.auth-form :deep(.el-input__wrapper.is-focus),
.auth-form :deep(.el-input__wrapper:focus-within),
.dialog-content :deep(.el-input__wrapper.is-focus),
.dialog-content :deep(.el-input__wrapper:focus-within) {
  box-shadow:
    0 0 0 1px var(--auth-brand-600) inset,
    var(--auth-ring);
}

.auth-form :deep(.el-input__inner),
.dialog-content :deep(.el-input__inner) {
  height: 42px;
  line-height: 22px;
  font-size: 15px;
  color: var(--auth-ink);
}

.auth-form :deep(.el-input__inner::placeholder),
.dialog-content :deep(.el-input__inner::placeholder) {
  color: var(--auth-text-3);
}

.auth-ico {
  font-size: 18px;
  width: 18px;
  height: 18px;
  color: #7b8798;
  line-height: 1;
  transition: color 0.16s ease;
}

.auth-form :deep(.el-form-item__content .el-input__prefix) .auth-ico,
.dialog-content :deep(.el-input__prefix) .auth-ico {
  color: #7b8798;
}

.auth-form :deep(.el-input__wrapper.is-focus .el-input__prefix) .auth-ico,
.dialog-content :deep(.el-input__wrapper.is-focus .el-input__prefix) .auth-ico {
  color: var(--auth-brand-600);
}

/* 密码可见开关（EP 内建 show-password） */
.auth-form :deep(.el-input__password),
.dialog-content :deep(.el-input__password),
.auth-form :deep(.el-input__suffix) .el-input__icon,
.dialog-content :deep(.el-input__suffix) .el-input__icon {
  font-size: 17px;
  color: #7b8798;
  cursor: pointer;
  transition: color 0.16s ease;
}

.auth-form :deep(.el-input__password:hover),
.dialog-content :deep(.el-input__password:hover) {
  color: var(--auth-brand-600);
}

.auth-form :deep(.el-input__prefix),
.dialog-content :deep(.el-input__prefix) {
  color: #7b8798;
  margin-right: 8px;
}

/* 错误态：红描边 + 3px 红环 + 文字说明（三重编码，不靠颜色单独表意） */
.auth-form :deep(.el-form-item.is-error .el-input__wrapper),
.dialog-content :deep(.el-form-item.is-error .el-input__wrapper) {
  box-shadow:
    0 0 0 1px var(--auth-danger) inset,
    0 0 0 3px rgba(185, 28, 28, 0.12);
}

.auth-form :deep(.el-form-item__error),
.dialog-content :deep(.el-form-item__error) {
  position: static;
  padding: 6px 0 0;
  font-size: 12px;
  line-height: 18px;
  color: var(--auth-danger);
}

/* ---- 行：记住我 + 忘记密码 ---- */
.form-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 14px;
  min-height: 22px;
}

.auth-check {
  height: auto;
}

.auth-form :deep(.auth-check.el-checkbox) {
  height: 20px;
  margin-right: 0;
}

.auth-form :deep(.el-checkbox__label) {
  font-size: 13px;
  line-height: 20px;
  color: var(--auth-text-2);
  padding-left: 8px;
}

.auth-form :deep(.el-checkbox__inner) {
  width: 16px;
  height: 16px;
  border-radius: 4px;
  border-color: #8892a4;
}

.auth-form :deep(.el-checkbox__inner::after) {
  left: 4px;
  top: 1px;
  height: 8px;
}

/* ---- 文字链接 ---- */
.link {
  color: var(--auth-brand-600); /* 4.81:1 */
  font-size: 13px;
  font-weight: 600;
  text-decoration: none;
  white-space: nowrap;
  border-radius: 4px;
  background: transparent;
  border: 0;
  padding: 0;
  font-family: inherit;
  cursor: pointer;
  line-height: 20px;
}

.link:hover {
  color: var(--auth-brand-700);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.link:focus-visible {
  outline: 2px solid var(--auth-brand-600);
  outline-offset: 2px;
}

/* ---- 主按钮：渐变两端白字均 ≥ AA（#5a67d8 = 4.81 / #764ba2 = 6.37） ---- */
.btn-cta {
  margin-top: 22px;
  width: 100%;
  height: 48px;
  border: 0;
  border-radius: var(--auth-r-field);
  background: linear-gradient(
    135deg,
    var(--auth-brand-600) 0%,
    var(--auth-violet) 100%
  );
  color: #fff;
  font-family: inherit;
  font-size: 15px;
  font-weight: 600;
  letter-spacing: 0.02em;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  cursor: pointer;
  box-shadow: var(--auth-shadow-cta);
  transition:
    filter 0.16s ease,
    box-shadow 0.16s ease,
    transform 0.12s ease;
}

.btn-ico {
  font-size: 16px;
  line-height: 1;
}

.btn-cta:hover {
  filter: brightness(1.06);
  box-shadow: 0 12px 26px -12px rgba(90, 103, 216, 0.62);
}

.btn-cta:active {
  transform: translateY(1px);
  box-shadow: 0 4px 12px -6px rgba(90, 103, 216, 0.5);
}

.btn-cta:focus-visible {
  outline: 0;
  box-shadow:
    var(--auth-shadow-cta),
    0 0 0 3px rgba(90, 103, 216, 0.45);
}

.btn-cta.loading {
  cursor: default;
  filter: grayscale(0.16) brightness(0.96);
  box-shadow: none;
}

.auth-foot {
  margin: 22px 0 0;
  text-align: center;
  font-size: 13px;
  line-height: 20px;
  color: var(--auth-text-2);
}

.auth-foot .link {
  margin-left: 2px;
}

/* ---- 加载态：只留 spinner，宽度不变，避免布局跳动 ---- */
.spinner {
  width: 18px;
  height: 18px;
  border: 2px solid rgba(255, 255, 255, 0.45);
  border-top-color: #fff;
  border-radius: 50%;
  display: block;
  animation: auth-spin 0.75s linear infinite;
}

@keyframes auth-spin {
  to {
    transform: rotate(360deg);
  }
}

/* ==========================================================================
   弹窗：el-dialog 是 EP 生成的元素（append-to-body），必须用 :global 命中
   ========================================================================== */
:global(.el-overlay:has(.future-dialog)) {
  z-index: 10001 !important; /* 必须盖住 z-index:10000 的登录根容器 */
}

/* 选择器用 `.el-overlay .future-dialog`（0,2,0）而不是 `.future-dialog`：
   全局 `unified-large-border-radius.css` 的 `div.el-dialog { border-radius:24px!important }`
   为 0,1,1，同 !important 下需更高特异性才能压住。 */
:global(.el-overlay .future-dialog) {
  /* 宽度由 :width prop 决定（440 / 480，EP 写成行内 style），
     这里只兜住窄屏溢出，保证 100% 不超出视口 */
  max-width: calc(100vw - 32px);
  border-radius: 14px !important;
  border: 1px solid #e6ebf3 !important;
  background: #ffffff !important;
  box-shadow: 0 24px 56px -20px rgba(16, 24, 40, 0.32) !important;
}

:global(.el-overlay .future-dialog .el-dialog__header) {
  display: none;
}

:global(.el-overlay .future-dialog .el-dialog__body) {
  padding: 0 !important;
}

.dialog-content {
  padding: 28px;
}

.dialog-content h3 {
  margin: 0 0 6px;
  font-size: 20px;
  line-height: 28px;
  font-weight: 700;
  color: var(--auth-brand-700);
}

.dialog-content p {
  margin: 0 0 18px;
  font-size: 13.5px;
  line-height: 21px;
  color: var(--auth-text-2);
}

.dialog-field {
  margin-top: 14px;
}

.field-label {
  display: block;
  margin-bottom: 6px;
  font-size: 13px;
  line-height: 18px;
  font-weight: 600;
  color: var(--auth-label);
}

.dialog-content .auth-form .auth-field:first-child,
.auth-form.compact .auth-field:first-child {
  margin-top: 0;
}

.auth-form.compact .auth-field {
  margin-top: 14px;
}

.terms-check {
  margin-top: 14px;
}

.dialog-content :deep(.el-checkbox__label) {
  font-size: 13px;
  line-height: 20px;
  color: var(--auth-text-2);
  white-space: normal;
}

.dialog-content .link {
  margin: 0 2px;
}

.dialog-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 22px;
}

.text-btn {
  height: 40px;
  padding: 0 14px;
  border: 1px solid transparent;
  border-radius: 8px;
  background: transparent;
  color: var(--auth-text-2);
  font-family: inherit;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
}

.text-btn:hover {
  background: #f4f6f9;
  color: var(--auth-text);
}

.btn-cta.sm {
  width: auto;
  height: 40px;
  margin-top: 0;
  padding: 0 18px;
  font-size: 14px;
}

.btn-cta.sm .spinner {
  width: 16px;
  height: 16px;
}

/* ==========================================================================
   响应式四档
   ========================================================================== */
@media (max-width: 1279px) {
  .auth-page {
    padding: 24px;
  }

  .auth-shell {
    max-width: 960px;
  }

  .auth-brand {
    flex-basis: 412px;
    padding: 44px 40px 36px;
  }

  .auth-panel {
    padding: 44px 40px;
  }

  .auth-col {
    max-width: 352px;
  }

  .brand-h1 {
    font-size: 24px;
    line-height: 33px;
  }

  .auth-head h2 {
    font-size: 26px;
    line-height: 34px;
  }
}

@media (max-width: 1023px) {
  .auth-shell {
    max-width: 880px;
  }

  .auth-brand {
    flex-basis: 368px;
    padding: 40px 32px 32px;
  }

  .brand-copy {
    margin-top: 28px;
  }

  .auth-panel {
    padding: 40px 32px;
  }

  .auth-col {
    max-width: 336px;
  }

  .step {
    font-size: 13.5px;
  }
}

/* ≤950：单列；品牌栏收成顶部条，保留 logo 与三枚徽章（价值陈述收起） */
@media (max-width: 950px) {
  .auth-page {
    padding: 24px;
  }

  .auth-shell {
    flex-direction: column;
    max-width: 560px;
  }

  .auth-brand {
    flex: 0 0 auto;
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    padding: 20px 24px;
    border-right: 0;
    border-bottom: 1px solid var(--auth-line);
  }

  .brand-copy {
    display: none; /* 首屏留给表单 */
  }

  .brand-chips {
    margin-top: 0;
    padding-top: 0;
    gap: 6px;
  }

  .brand-lock {
    width: 104px;
    height: 41px;
  }

  .auth-panel {
    padding: 32px 24px 40px;
  }

  .auth-col {
    max-width: 400px;
  }
}

/* ≤600：顶部条转竖向堆叠 */
@media (max-width: 600px) {
  .auth-brand {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
    padding: 20px;
  }

  .brand-chips {
    width: 100%;
  }
}

/* ≤480：铺满屏幕，去掉外壳装饰（圆角/阴影/边框），首屏必须完整 */
@media (max-width: 480px) {
  .auth-page {
    padding: 0;
    background: var(--auth-surface);
  }

  .auth-shell {
    max-width: none;
    min-height: 100dvh;
    border: 0;
    border-radius: 0;
    box-shadow: none;
  }

  .auth-brand {
    padding: 18px 16px 16px;
  }

  .brand-lock {
    width: 116px;
    height: 38px;
  }

  .chip {
    height: 28px;
    padding: 0 10px;
    font-size: 11.5px;
    gap: 5px;
  }

  .chip-ico {
    font-size: 13px;
    width: 13px;
    flex-basis: 13px;
  }

  .auth-panel {
    padding: 24px 16px 32px;
    align-items: flex-start;
  }

  .auth-col {
    max-width: none;
  }

  .auth-head h2 {
    font-size: 24px;
    line-height: 32px;
  }

  .auth-head p {
    font-size: 13px;
    line-height: 20px;
  }

  .auth-form .auth-field:first-child {
    margin-top: 24px;
  }

  .btn-cta {
    height: 48px;
  }

  .dialog-content {
    padding: 22px;
  }

  .dialog-actions {
    flex-direction: column-reverse;
  }

  .dialog-actions > * {
    width: 100%;
  }

  .btn-cta.sm {
    width: 100%;
  }
}

/* ==========================================================================
   动效：一次性入场，尊重系统「减弱动效」
   ========================================================================== */
@media (prefers-reduced-motion: no-preference) {
  .auth-shell {
    animation: auth-in 0.28s var(--auth-ease) both;
  }

  @keyframes auth-in {
    from {
      opacity: 0;
      transform: translateY(10px);
    }

    to {
      opacity: 1;
      transform: none;
    }
  }
}

@media (prefers-reduced-motion: reduce) {
  .auth-page *,
  .auth-page *::before,
  .auth-page *::after {
    animation: none !important;
    transition: none !important;
  }
}
</style>
