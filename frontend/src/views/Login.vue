<template>
  <div class="future-login-root">
    <div class="future-bg"></div>

    <!-- Main Card -->
    <div class="glass-interface">
      <div class="interface-left">
        <div class="brand-display">
          <div class="logo-contain">
            <picture>
              <source srcset="/Autograph.ai.webp?v=2" type="image/webp" />
              <img src="/Autograph.ai.png?v=2" alt="Logo" class="brand-logo" />
            </picture>
            <div class="logo-mask"></div>
            <!-- Mask for small text -->
            <div class="logo-ring"></div>
          </div>

          <!-- Feature Badges -->
          <div class="brand-features">
            <div class="feature-tag">
              <span
                class="ti ti-seo feature-tag-icon"
                aria-hidden="true"
              ></span>
              <span>GEO/SEO 优化</span>
            </div>
            <div class="feature-tag">
              <span
                class="ti ti-sparkles feature-tag-icon"
                aria-hidden="true"
              ></span>
              <span>AI 内容生成</span>
            </div>
            <div class="feature-tag">
              <span
                class="ti ti-clipboard-check feature-tag-icon"
                aria-hidden="true"
              ></span>
              <span>网站审计</span>
            </div>
          </div>
        </div>

        <!-- System Status Footer -->
        <div class="system-status">
          <div class="status-item">
            <div class="status-indicator"></div>
            <span>系统运行中</span>
          </div>
          <div class="status-item">
            <span>Autograph.ai</span>
          </div>
        </div>

        <div class="visual-decor">
          <div class="floating-orb"></div>
        </div>
      </div>

      <div class="interface-right">
        <div class="auth-header">
          <h2>欢迎回来</h2>
          <p>登录以访问 GEO/SEO 内容优化平台</p>
        </div>

        <el-form
          ref="loginFormRef"
          :model="loginForm"
          :rules="loginRules"
          class="future-form"
          size="large"
          @submit.prevent
        >
          <el-form-item prop="username">
            <el-input
              v-model="loginForm.username"
              placeholder="请输入用户名或邮箱"
              class="future-input"
              autocomplete="username"
            >
              <template #prefix>
                <div class="icon-wrapper">
                  <span
                    class="ti ti-user input-icon user-icon"
                    aria-hidden="true"
                  ></span>
                </div>
              </template>
            </el-input>
          </el-form-item>

          <el-form-item prop="password">
            <el-input
              v-model="loginForm.password"
              type="password"
              placeholder="请输入密码"
              class="future-input"
              show-password
              autocomplete="current-password"
              @keyup.enter="handleLogin"
            >
              <template #prefix>
                <div class="icon-wrapper">
                  <span
                    class="ti ti-lock input-icon lock-icon"
                    aria-hidden="true"
                  ></span>
                </div>
              </template>
            </el-input>
          </el-form-item>

          <div class="form-actions">
            <el-checkbox v-model="loginForm.rememberMe" class="future-checkbox"
              >记住我</el-checkbox
            >
            <span class="future-link" @click="showForgotPassword"
              ><span class="ti ti-key" aria-hidden="true"></span>忘记密码？</span
            >
          </div>

          <button
            class="primary-btn"
            :class="{ loading: loading }"
            @click="handleLogin"
          >
            <template v-if="!loading">
              <span class="ti ti-login" aria-hidden="true"></span>
              <span>立即登录</span>
            </template>
            <div v-else class="spinner"></div>
          </button>
        </el-form>

        <div class="auth-footer">
          <span>还没有账号？</span>
          <span class="future-link bold" @click="showRegister"
            ><span class="ti ti-user-plus" aria-hidden="true"></span
            >注册新账户</span
          >
        </div>
      </div>
    </div>

    <!-- Dialogs -->
    <el-dialog
      v-model="forgotPasswordVisible"
      width="400px"
      class="future-dialog"
      append-to-body
      :show-close="false"
    >
      <div class="dialog-content">
        <h3>重置密码</h3>
        <p>我们将向您的邮箱发送恢复链接。</p>
        <el-input
          v-model="forgotForm.email"
          placeholder="请输入您的注册邮箱"
          class="future-input"
        >
          <template #prefix
            ><span
              class="ti ti-mail dialog-input-icon"
              aria-hidden="true"
            ></span
          ></template>
        </el-input>
        <div class="dialog-actions">
          <button class="text-btn" @click="forgotPasswordVisible = false">
            取消
          </button>
          <button
            class="primary-btn small"
            :loading="forgotLoading"
            @click="handleForgotPassword"
          >
            <span class="ti ti-send" aria-hidden="true"></span>发送链接
          </button>
        </div>
      </div>
    </el-dialog>

    <el-dialog
      v-model="registerVisible"
      width="450px"
      class="future-dialog"
      append-to-body
      :show-close="false"
    >
      <div class="dialog-content">
        <h3>创建账户</h3>
        <el-form
          ref="registerFormRef"
          :model="registerForm"
          :rules="registerRules"
          class="future-form compact"
        >
          <el-form-item prop="username">
            <el-input
              v-model="registerForm.username"
              placeholder="设置用户名"
              class="future-input"
            >
              <template #prefix
                ><span
                  class="ti ti-user dialog-input-icon"
                  aria-hidden="true"
                ></span
              ></template>
            </el-input>
          </el-form-item>
          <el-form-item prop="email">
            <el-input
              v-model="registerForm.email"
              placeholder="电子邮箱"
              class="future-input"
            >
              <template #prefix
                ><span
                  class="ti ti-mail dialog-input-icon"
                  aria-hidden="true"
                ></span
              ></template>
            </el-input>
          </el-form-item>
          <el-form-item prop="password">
            <el-input
              v-model="registerForm.password"
              type="password"
              placeholder="设置密码"
              class="future-input"
              show-password
            >
              <template #prefix
                ><span
                  class="ti ti-lock dialog-input-icon"
                  aria-hidden="true"
                ></span
              ></template>
            </el-input>
          </el-form-item>
          <el-form-item prop="confirmPassword">
            <el-input
              v-model="registerForm.confirmPassword"
              type="password"
              placeholder="确认密码"
              class="future-input"
              show-password
            >
              <template #prefix
                ><span
                  class="ti ti-lock-check dialog-input-icon"
                  aria-hidden="true"
                ></span
              ></template>
            </el-input>
          </el-form-item>
          <div class="terms-check">
            <el-checkbox v-model="registerForm.agreeTerms"
              >我已阅读并同意<span class="link" @click="showTerms"
                >用户协议</span
              >
              与
              <span class="link" @click="showPrivacy"
                >隐私政策</span
              ></el-checkbox
            >
          </div>
        </el-form>
        <div class="dialog-actions">
          <button class="text-btn" @click="registerVisible = false">
            放弃
          </button>
          <button
            class="primary-btn small"
            :loading="registerLoading"
            @click="handleRegister"
          >
            <span class="ti ti-user-plus" aria-hidden="true"></span>立即注册
          </button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("Login");
import { ref, reactive, onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { useUserStore } from "@/stores/user";
import { resolveRedirectTarget } from "@/utils/navigation";

const route = useRoute();
const router = useRouter();
const userStore = useUserStore();
const loading = ref(false);
const forgotPasswordVisible = ref(false);
const registerVisible = ref(false);
const forgotLoading = ref(false);
const registerLoading = ref(false);

// 登录页首屏 LCP 优化：页面挂载后立即预加载 Logo
onMounted(() => {
  const link = document.createElement("link");
  link.rel = "preload";
  link.as = "image";
  link.type = "image/webp";
  link.href = "/Autograph.ai.webp?v=2";
  document.head.appendChild(link);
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

// Rules (Chinese)
const loginRules = {
  username: [{ required: true, message: "请输入用户名", trigger: "blur" }],
  password: [{ required: true, message: "请输入密码", trigger: "blur" }],
};

const registerRules = {
  username: [{ required: true, message: "必填项", trigger: "blur" }],
  email: [
    {
      required: true,
      type: "email",
      message: "邮箱格式不正确",
      trigger: "blur",
    },
  ],
  password: [
    { required: true, min: 6, message: "至少 6 个字符", trigger: "blur" },
  ],
  confirmPassword: [
    { required: true, message: "必填项", trigger: "blur" },
    {
      validator: (r, v, c) =>
        v !== registerForm.password ? c(new Error("密码不一致")) : c(),
      trigger: "blur",
    },
  ],
};

// Login
const handleLogin = async () => {
  if (!loginFormRef.value) return;
  await loginFormRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true;
      try {
        await userStore.login(loginForm);
        // 登录成功后回跳 redirect（守卫/拦截器在未登录时已把目标路径放入 query）；
        // resolveRedirectTarget 仅接受站内绝对路径（防开放重定向），无 redirect 回首页
        const redirectTarget = route.query.redirect;
        setTimeout(() => {
          router.push(resolveRedirectTarget(redirectTarget));
        }, 500);
      } catch (e) {
        log.error("Login Error:", e);
        ElMessage.error(e.message || "登录失败，请检查用户名和密码");
      } finally {
        loading.value = false;
      }
    }
  });
};

const showForgotPassword = () => (forgotPasswordVisible.value = true);
const handleForgotPassword = () => {
  forgotLoading.value = true;
  setTimeout(() => {
    forgotLoading.value = false;
    forgotPasswordVisible.value = false;
    ElMessage.success("重置链接已发送");
  }, 1000);
};

const showRegister = () => (registerVisible.value = true);
const handleRegister = async () => {
  if (!registerFormRef.value) return;
  await registerFormRef.value.validate(async (valid) => {
    if (valid) {
      if (!registerForm.agreeTerms)
        return ElMessage.warning("请先同意用户协议");
      registerLoading.value = true;
      try {
        await userStore.register(registerForm);
        ElMessage.success("注册成功，欢迎！");
        registerVisible.value = false;
      } catch (err) {
        ElMessage.error((err && String(err.message)) || "注册失败，请重试");
      } finally {
        registerLoading.value = false;
      }
    }
  });
};
</script>

<style scoped>
.future-login-root {
  /* THEME VARIABLES - LIGHT FUTURE */
  --f-bg: #eef0fd;
  --f-primary: #667eea;
  --f-primary-hover: #5a67d8;
  --f-accent: #764ba2;
  --f-text-main: #0f172a;
  --f-text-light: #64748b;

  position: fixed !important;
  inset: 0 !important;
  width: 100vw !important;
  height: 100vh !important;
  overflow: hidden !important;
  font-family:
    -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  display: flex !important;
  align-items: center;
  justify-content: center;
  background-color: #0f172a !important;
  z-index: 10000 !important;
  -webkit-app-region: drag; /* 允许拖拽登录页面背景 */
}

/* AI Core Background */
.future-bg {
  position: absolute;
  inset: 0;
  background: url("/login-bg.png") center/cover no-repeat;
  background-image: image-set(
    url("/login-bg.webp") type("image/webp"),
    url("/login-bg.png") type("image/png")
  );
  z-index: 0;
  overflow: hidden;
}

/* Geometric Pattern Overlay */
.tech-grid {
  display: none;
}

/* Ambient Glow Effects */
.tech-glow {
  display: none;
}

.tech-glow-2 {
  display: none;
}

/* Interface Container */
.glass-interface {
  position: relative;
  width: 900px;
  height: 550px;
  /* Darker/More Transparent Main Container */
  background: rgba(15, 23, 42, 0.3);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-radius: 30px;
  border: 1px solid rgba(255, 255, 255, 0.15);
  box-shadow:
    0 40px 80px -20px rgba(0, 0, 0, 0.6),
    0 0 0 1px rgba(255, 255, 255, 0.1);
  display: flex;
  overflow: hidden;
  z-index: 10;
  animation: scale-up 0.6s cubic-bezier(0.16, 1, 0.3, 1);
  -webkit-app-region: no-drag; /* 交互元素不可拖拽 */
}

@keyframes scale-up {
  from {
    opacity: 0;
    transform: scale(0.9) translateY(40px);
  }
  to {
    opacity: 1;
    transform: scale(1) translateY(0);
  }
}

/* Left Side - Brand */
.interface-left {
  flex: 1; /* Balanced width */
  background: rgba(15, 23, 42, 0.6);
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 40px;
  position: relative;
  overflow: hidden;
  border-right: 1px solid rgba(255, 255, 255, 0.1);
}

.brand-display {
  position: relative;
  z-index: 2;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.logo-contain {
  position: relative;
  width: 280px; /* Wider container */
  height: 280px;
  margin: 0 auto 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  /* Ensure mask is contained */
  overflow: hidden;
  border-radius: 50%; /* Optional: if we want to clip strictly to circle, but mask works better absolutely */
  overflow: visible; /* Need visible to let glow out, mask will be inside */
}

.brand-logo {
  width: 260px; /* INCREASED SIZE */
  height: auto;
  filter: drop-shadow(0 20px 40px rgba(0, 0, 0, 0.4));
  position: relative;
  z-index: 2;
  animation: logo-hover 6s ease-in-out infinite;
}

/* LOGO MASK DIV */
.logo-mask {
  position: absolute;
  bottom: 60px; /* Adjust based on image layout */
  right: 50px; /* Adjust based on image layout */
  width: 60px;
  height: 20px;
  background: #343a46; /* Matching Approx Mix of Dark Blue/Black from panel */
  background-color: transparent;
  z-index: 3;
  display: block;
}

.logo-mask {
  position: absolute;
  bottom: 25%; /* Approximate location relative to container */
  right: 15%;
  width: 50px;
  height: 15px;
  background: #0f172a; /* Fallback dark */
  opacity: 0.8;
  filter: blur(2px);
  display: block;
  background: #252e3e; /* Approximation of glass color */
  border-radius: 4px;
}

/* Ring behind logo */
.logo-ring {
  position: absolute;
  inset: 10px;
  border: 1px dashed rgba(255, 255, 255, 0.2); /* Lighter for dark bg */
  border-radius: 50%;
  animation: rotate-slow 60s linear infinite;
  opacity: 0.4;
}

@keyframes logo-hover {
  0%,
  100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-8px);
  }
}

@keyframes rotate-slow {
  0% {
    transform: rotate(0deg);
  }
  100% {
    transform: rotate(360deg);
  }
}

/* Feature Badges */
.brand-features {
  display: flex;
  gap: 10px;
  margin-top: 10px;
}

.feature-tag {
  background: rgba(255, 255, 255, 0.1); /* Dark mode tag */
  border: 1px solid rgba(255, 255, 255, 0.2);
  padding: 6px 14px;
  border-radius: 16px;
  font-size: 12px;
  font-weight: 500;
  color: #e2e8f0; /* Light text */
  backdrop-filter: blur(4px);
  transition: all 0.3s;
  display: flex;
  align-items: center;
  gap: 6px;
}

.feature-tag:hover {
  background: rgba(255, 255, 255, 0.2);
  transform: translateY(-2px);
  color: #fff;
  border-color: rgba(255, 255, 255, 0.4);
}

.feature-tag .feature-tag-icon {
  font-size: 14px;
  color: #e2e8f0;
}
.feature-tag .feature-tag-icon.ti-seo {
  font-size: 20px;
}

.feature-tag:hover .feature-tag-icon {
  color: var(--f-primary);
}

/* System Status Footer */
.system-status {
  position: absolute;
  bottom: 30px;
  left: 0;
  right: 0;
  display: flex;
  justify-content: center;
  gap: 24px;
}

.status-item {
  font-size: 12px;
  color: #94a3b8; /* Light text */
  font-family: "SF Mono", "Fira Code", "Cascadia Code", Consolas, monospace;
  display: flex;
  align-items: center;
  gap: 6px;
  opacity: 0.8;
}

.status-indicator {
  width: 6px;
  height: 6px;
  background: #10b981;
  border-radius: 50%;
  box-shadow: 0 0 8px #10b981;
  animation: blink 2s infinite;
}

@keyframes blink {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.4;
  }
}

/* Decor */
.visual-decor {
  position: absolute;
  inset: 0;
  pointer-events: none;
}
.floating-orb {
  position: absolute;
  width: 600px;
  height: 600px;
  background: radial-gradient(
    circle,
    rgba(59, 130, 246, 0.2) 0%,
    transparent 70%
  );
  top: -300px;
  left: -300px;
  mix-blend-mode: overlay; /* Changed blending */
}

/* Right Side Styles */
.interface-right {
  flex: 1; /* Balanced width */
  padding: 60px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  background: rgba(255, 255, 255, 0.65);
  backdrop-filter: blur(25px);
  -webkit-backdrop-filter: blur(25px);
  box-shadow: inset 1px 0 0 rgba(255, 255, 255, 0.2);
}

/* Button Gradient - Brand indigo-violet per design spec */
.primary-btn {
  width: 100%;
  height: 46px;
  font-size: 15px;
  font-weight: 600;
  border-radius: var(--radius-md, 12px);
  border: none;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
  letter-spacing: 0.5px;
  color: white;
  background: linear-gradient(
    135deg,
    var(--color-primary-500, #667eea) 0%,
    var(--color-secondary-500, #764ba2) 100%
  );
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.35);
  gap: 8px;
}
.primary-btn .ti {
  font-size: 16px;
}
.primary-btn.small .ti {
  font-size: 14px;
}
.primary-btn:hover {
  filter: brightness(1.08);
  box-shadow: 0 8px 25px rgba(102, 126, 234, 0.45);
  transform: translateY(-2px);
}
.primary-btn:active {
  transform: translateY(1px);
}

/* Input Focus Color -> Teal */
:deep(.future-input .el-input__wrapper) {
  background-color: rgba(255, 255, 255, 0.5) !important;
  box-shadow: 0 0 0 1px rgba(203, 213, 225, 0.6) !important;
  border: none !important;
  border-radius: 10px;
  padding: 10px 14px;
  transition: all 0.2s;
  height: 42px;
}

:deep(.future-input .el-input__wrapper:hover) {
  background-color: rgba(255, 255, 255, 0.8) !important;
  box-shadow: 0 0 0 1px #94a3b8 !important;
}

:deep(.future-input .el-input__wrapper.is-focus) {
  background-color: #ffffff !important;
  box-shadow:
    0 0 0 2px var(--action-primary),
    0 4px 12px rgba(102, 126, 234, 0.15) !important;
}

/* Input Text Color */
:deep(.future-input .el-input__inner) {
  color: #0f172a !important;
  font-weight: 600;
  font-size: 15px;
}
:deep(.future-input .el-input__inner::placeholder) {
  color: #64748b !important;
}

/* Icons */
.icon-wrapper {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  margin-right: 10px;
}

.input-icon {
  font-size: 20px !important;
  color: #64748b !important;
}

.dialog-input-icon {
  font-size: 20px;
  color: #7b8798;
  margin-right: 8px;
}

:deep(.future-input .el-input__wrapper:focus-within .input-icon) {
  color: var(--action-primary) !important;
}
.future-link {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--action-primary);
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: color 0.2s;
}
.future-link .ti {
  font-size: 13px;
}
.future-link:hover {
  color: var(--color-primary-600);
}

:deep(.future-input .el-input__prefix-inner) {
  margin-right: 5px;
}

/* Checkbox */
:deep(.el-checkbox) {
  color: #475569 !important;
  height: auto;
}
:deep(.el-checkbox__label) {
  color: #475569 !important;
  font-weight: 500;
  font-size: 14px;
}
:deep(.el-checkbox__inner) {
  background-color: rgba(255, 255, 255, 0.6) !important;
  border-color: #94a3b8 !important;
  width: 18px;
  height: 18px;
}
:deep(.el-checkbox__inner::after) {
  left: 5px;
  top: 2px;
}
:deep(.el-checkbox__input.is-checked .el-checkbox__inner) {
  background-color: var(--action-primary) !important;
  border-color: var(--action-primary) !important;
}

/* Header Text */
.auth-header {
  margin-bottom: 30px;
  text-align: center; /* Centered */
}
.auth-header h2 {
  color: var(--action-primary) !important;
  font-size: 30px;
  font-weight: 700;
  margin: 0 0 6px;
}
.auth-header p {
  color: #475569 !important; /* Darker for better contrast on glass */
  font-size: 14px;
}

.form-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.auth-footer {
  text-align: center;
  font-size: 13px;
  color: #64748b;
  margin-top: 24px;
}
.auth-footer .future-link {
  margin-left: 6px;
}

/* Dialog must sit above the full-screen login root stacking context. */
:global(.el-overlay:has(.future-dialog)) {
  z-index: 10001 !important;
}

:global(.future-dialog) {
  border-radius: 16px !important;
  overflow: hidden;
  background: rgba(255, 255, 255, 0.95) !important;
  backdrop-filter: blur(15px) !important;
  box-shadow: 0 30px 60px rgba(15, 23, 42, 0.2) !important;
}
:global(.future-dialog .el-dialog__header) {
  display: none;
}
:global(.future-dialog .el-dialog__body) {
  padding: 0 !important;
}

.dialog-content {
  padding: 30px;
}
.dialog-content h3 {
  margin: 0 0 10px;
  font-size: 20px;
  color: var(--f-text-main);
  font-weight: 700;
}
.dialog-content p {
  margin: 0 0 24px;
  color: var(--f-text-light);
  font-size: 14px;
}
.dialog-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 24px;
}

.text-btn {
  background: transparent;
  border: none;
  color: var(--f-text-light);
  font-weight: 600;
  cursor: pointer;
  padding: 0 15px;
}
.text-btn:hover {
  color: var(--f-text-main);
  background: #f1f5f9;
  border-radius: 8px;
}
.primary-btn.small {
  width: auto;
  height: 36px;
  padding: 0 20px;
  font-size: 14px;
}

/* Spinner */
.spinner {
  width: 20px;
  height: 20px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

/* Window Controls */
.window-controls {
  position: absolute;
  top: 20px;
  right: 20px;
  display: flex;
  gap: 8px;
  z-index: 100;
  -webkit-app-region: no-drag;
}
.control-btn {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.1); /* Transparent on dark */
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: #e2e8f0;
  transition: all 0.2s;
  border: 1px solid rgba(255, 255, 255, 0.1);
}
.control-btn:hover {
  background: rgba(255, 255, 255, 0.2);
  color: #fff;
  box-shadow: 0 0 12px rgba(255, 255, 255, 0.2);
}
.control-btn.close:hover {
  background: rgba(239, 68, 68, 0.2);
  border-color: rgba(239, 68, 68, 0.4);
  color: #f87171;
}

/* Responsive */
@media (max-width: 950px) {
  .glass-interface {
    width: 90%;
    height: auto;
    flex-direction: column;
  }
  .interface-left {
    padding: 30px;
    text-align: center;
  }
  .brand-logo {
    margin-bottom: 16px;
    width: 60px;
  }
  .floating-orb {
    display: none;
  }
}

/* P2: 小屏幕优化（<=480px）——保证首屏可见 */
@media (max-width: 480px) {
  .glass-interface {
    width: 100%;
    height: 100vh;
    border-radius: 0;
  }

  .interface-left {
    display: none; /* 隐藏装饰区，全屏表单 */
  }

  .interface-right {
    padding: 24px 16px;
    height: 100vh;
    justify-content: flex-start;
    padding-top: 48px;
  }

  .auth-header {
    margin-bottom: 20px;
  }

  .auth-header h2 {
    font-size: 24px;
  }

  .primary-btn {
    height: 44px;
    font-size: 15px;
  }

  .auth-footer {
    margin-top: 16px;
  }

  /* 保证错误提示可见 */
  :deep(.el-form-item__error) {
    font-size: 12px;
    padding-top: 4px;
  }
}
</style>
