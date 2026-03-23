<template>
  <div class="future-login-root">
    <div class="future-bg" :style="{ backgroundImage: `url(${bgImage})` }">
      <div class="tech-grid"></div>
      <div class="tech-glow"></div>
    </div>

    <!-- Window Controls -->
    <div class="window-controls">
      <div class="control-btn" @click="minimizeWindow">
        <el-icon><Minus /></el-icon>
      </div>
      <div class="control-btn" @click="toggleMaximize">
        <el-icon v-if="!isMaximized"><FullScreen /></el-icon>
        <el-icon v-else><Aim /></el-icon>
      </div>
      <div class="control-btn close" @click="closeWindow">
        <el-icon><Close /></el-icon>
      </div>
    </div>

    <!-- Main Card -->
    <div class="glass-interface">
      <div class="interface-left">
        <div class="brand-display">
          <div class="logo-contain">
            <img src="/Autograph.ai.png?v=2" alt="Logo" class="brand-logo" />
            <div class="logo-mask"></div>
            <!-- Mask for small text -->
            <div class="logo-ring"></div>
          </div>

          <!-- Enriched Content: Feature Badges -->
          <div class="brand-features">
            <div class="feature-tag">
              <div class="tag-dot"></div>
              <span>智能创作</span>
            </div>
            <div class="feature-tag">
              <div class="tag-dot"></div>
              <span>数据洞察</span>
            </div>
            <div class="feature-tag">
              <div class="tag-dot"></div>
              <span>自动发布</span>
            </div>
          </div>
        </div>

        <!-- System Status Footer -->
        <div class="system-status">
          <div class="status-item">
            <div class="status-indicator"></div>
            <span>System Online</span>
          </div>
          <div class="status-item">
            <span>v2.4.0 (Stable)</span>
          </div>
        </div>

        <div class="visual-decor">
          <div class="floating-orb"></div>
        </div>
      </div>

      <div class="interface-right">
        <div class="auth-header">
          <h2>欢迎回来</h2>
          <p>请输入您的凭证以访问工作区</p>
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
                  <el-icon class="input-icon user-icon"><User /></el-icon>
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
                  <el-icon class="input-icon lock-icon"><Lock /></el-icon>
                </div>
              </template>
            </el-input>
          </el-form-item>

          <div class="form-actions">
            <el-checkbox v-model="loginForm.rememberMe" class="future-checkbox"
              >记住我</el-checkbox
            >
            <span class="future-link" @click="showForgotPassword"
              >忘记密码？</span
            >
          </div>

          <button
            class="primary-btn"
            :class="{ loading: loading }"
            @click="handleLogin"
          >
            <span v-if="!loading">立即登录</span>
            <div v-else class="spinner"></div>
          </button>
        </el-form>

        <div class="auth-footer">
          <span>还没有账号？</span>
          <span class="future-link bold" @click="showRegister">注册新账户</span>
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
            ><el-icon><Message /></el-icon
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
            发送链接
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
              ><template #prefix
                ><el-icon><User /></el-icon></template
            ></el-input>
          </el-form-item>
          <el-form-item prop="email">
            <el-input
              v-model="registerForm.email"
              placeholder="电子邮箱"
              class="future-input"
              ><template #prefix
                ><el-icon><Message /></el-icon></template
            ></el-input>
          </el-form-item>
          <el-form-item prop="password">
            <el-input
              v-model="registerForm.password"
              type="password"
              placeholder="设置密码"
              class="future-input"
              show-password
              ><template #prefix
                ><el-icon><Lock /></el-icon></template
            ></el-input>
          </el-form-item>
          <el-form-item prop="confirmPassword">
            <el-input
              v-model="registerForm.confirmPassword"
              type="password"
              placeholder="确认密码"
              class="future-input"
              show-password
              ><template #prefix
                ><el-icon><Lock /></el-icon></template
            ></el-input>
          </el-form-item>
          <div class="terms-check">
            <el-checkbox v-model="registerForm.agreeTerms"
              >我已阅读并同意
              <span class="link" @click="showTerms">用户协议</span> 与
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
            立即注册
          </button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("Login");
import { ref, reactive } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import {
  Minus,
  FullScreen,
  Aim,
  Close,
  User,
  Lock,
  Message,
} from "@element-plus/icons-vue";
import { useUserStore } from "@/stores/user";
import bgImage from "@/assets/login-bg-creative.png";

const router = useRouter();
const userStore = useUserStore();
const loading = ref(false);
const forgotPasswordVisible = ref(false);
const registerVisible = ref(false);
const isMaximized = ref(false);
const forgotLoading = ref(false);
const registerLoading = ref(false);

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

// Window actions
const minimizeWindow = () => {
  log.debug("min");
  if (window.electronAPI) window.electronAPI.minimizeWindow();
};
const toggleMaximize = async () => {
  if (window.electronAPI) {
    try {
      isMaximized.value = await window.electronAPI.toggleMaximize();
    } catch (error) {
      log.error("Maximize error:", error);
    }
  } else {
    isMaximized.value = !isMaximized.value;
  }
};
const closeWindow = () => {
  log.debug("close");
  if (window.electronAPI) window.electronAPI.closeWindow();
};

// Login
const handleLogin = async () => {
  if (!loginFormRef.value) return;
  await loginFormRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true;
      try {
        await userStore.login(loginForm);
        setTimeout(() => router.push("/"), 500);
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
      } catch (e) {
      } finally {
        registerLoading.value = false;
      }
    }
  });
};
const showTerms = () => {};
const showPrivacy = () => {};
</script>

<style scoped>
@import url("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap");

.future-login-root {
  /* THEME VARIABLES - LIGHT FUTURE */
  --f-bg: #e0e7ff;
  --f-primary: #3b82f6;
  --f-primary-hover: #2563eb;
  --f-accent: #8b5cf6;
  --f-text-main: #0f172a;
  --f-text-light: #64748b;

  position: fixed !important;
  inset: 0 !important;
  width: 100vw !important;
  height: 100vh !important;
  overflow: hidden !important;
  font-family: "Inter", sans-serif;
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
  background-color: #1e293b;
  background-size: cover;
  background-repeat: no-repeat;
  background-position: center;
  z-index: 0;
  overflow: hidden;
}

/* Dynamic Circuit Overlay */
.tech-grid {
  position: absolute;
  inset: -50%;
  width: 200%;
  height: 200%;
  background-image:
    radial-gradient(
      circle at 50% 50%,
      transparent 60%,
      rgba(37, 99, 235, 0.05) 61%,
      transparent 62%
    ),
    radial-gradient(
      circle at 50% 50%,
      transparent 50%,
      rgba(37, 99, 235, 0.05) 51%,
      transparent 52%
    );
  background-size: 100% 100%;
  animation: pulse-ring 15s linear infinite;
  pointer-events: none;
}

@keyframes pulse-ring {
  0% {
    transform: scale(0.8);
    opacity: 0;
  }
  50% {
    opacity: 1;
  }
  100% {
    transform: scale(1.2);
    opacity: 0;
  }
}

.tech-glow {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 60vw;
  height: 60vw;
  background: radial-gradient(
    circle,
    rgba(59, 130, 246, 0.15) 0%,
    transparent 60%
  );
  animation: breathe 8s ease-in-out infinite;
  pointer-events: none;
}

@keyframes breathe {
  0%,
  100% {
    transform: translate(-50%, -50%) scale(1);
    opacity: 0.5;
  }
  50% {
    transform: translate(-50%, -50%) scale(1.1);
    opacity: 0.8;
  }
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

.tag-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #94a3b8;
}

.feature-tag:hover .tag-dot {
  background: #3b82f6;
  box-shadow: 0 0 5px #3b82f6;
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
  font-family: "Inter", monospace;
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

/* Button Gradient - Teal to Amber */
.primary-btn {
  width: 100%;
  height: 46px;
  font-size: 15px;
  font-weight: 600;
  border-radius: 10px;
  border: none;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
  letter-spacing: 0.5px;
  color: white;
  background: linear-gradient(
    135deg,
    #0d9488 0%,
    #d97706 100%
  ); /* Teal to Amber */
  box-shadow: 0 4px 15px rgba(13, 148, 136, 0.3);
}
.primary-btn:hover {
  filter: brightness(1.1);
  box-shadow: 0 8px 25px rgba(13, 148, 136, 0.4);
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
    0 0 0 2px #0d9488,
    0 4px 12px rgba(13, 148, 136, 0.15) !important;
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

:deep(.future-input .el-input__wrapper:focus-within .input-icon) {
  color: #0d9488 !important;
}
.future-link {
  color: #0d9488;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: color 0.2s;
}
.future-link:hover {
  color: #0f766e;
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
  background-color: #0d9488 !important;
  border-color: #0d9488 !important;
}

/* Header Text */
.auth-header {
  margin-bottom: 30px;
  text-align: center; /* Centered */
}
.auth-header h2 {
  color: #0d9488 !important; /* Changed to Teal */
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

/* Dialog */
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
</style>
