<template>
  <div class="login-container">
    <!-- 窗口控制按钮 -->
    <div class="window-controls-bar">
      <div class="window-controls">
        <div class="window-control-btn" title="最小化" @click="minimizeWindow">
          <el-icon size="16"><Minus /></el-icon>
        </div>
        <div
          class="window-control-btn"
          title="最大化/还原"
          @click="toggleMaximize"
        >
          <el-icon v-if="!isMaximized" size="16"><FullScreen /></el-icon>
          <el-icon v-else size="16"><Aim /></el-icon>
        </div>
        <div
          class="window-control-btn close-btn"
          title="关闭"
          @click="closeWindow"
        >
          <el-icon size="16"><Close /></el-icon>
        </div>
      </div>
    </div>

    <div class="login-wrapper">
      <!-- 左侧品牌展示区域 -->
      <div class="brand-section">
        <div class="brand-content">
          <div class="logo-container">
            <div class="logo-glow"></div>
            <div class="logo-ring-outer"></div>
            <div class="logo-ring-inner"></div>
            <img
              src="/Autograph.ai.png?v=2"
              alt="Autograph.ai"
              class="app-logo"
            />
          </div>
          <div class="brand-text">
            <p class="brand-subtitle">智能内容创作与发布平台</p>
            <p class="brand-description">让创作更简单，让发布更高效</p>
          </div>
          <div class="brand-features">
            <div class="feature-item">
              <el-icon class="feature-icon"><Edit /></el-icon>
              <span>智能创作</span>
            </div>
            <div class="feature-item">
              <el-icon class="feature-icon"><Share /></el-icon>
              <span>一键发布</span>
            </div>
            <div class="feature-item">
              <el-icon class="feature-icon"><TrendCharts /></el-icon>
              <span>数据分析</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧登录表单区域 -->
      <div class="login-form-section">
        <div class="form-container">
          <div class="form-header">
            <h2>欢迎回来</h2>
            <p>请登录您的账户</p>
          </div>

          <el-form
            ref="loginFormRef"
            :model="loginForm"
            :rules="loginRules"
            class="login-form-content"
            size="large"
          >
            <el-form-item prop="username">
              <el-input
                v-model="loginForm.username"
                placeholder="请输入用户名或邮箱"
                prefix-icon="User"
                clearable
                aria-label="用户名或邮箱"
                autocomplete="username"
              />
            </el-form-item>

            <el-form-item prop="password">
              <el-input
                v-model="loginForm.password"
                type="password"
                placeholder="请输入密码"
                prefix-icon="Lock"
                show-password
                aria-label="密码"
                autocomplete="current-password"
                @keyup.enter="handleLogin"
              />
            </el-form-item>

            <el-form-item>
              <div class="form-options">
                <el-checkbox v-model="loginForm.rememberMe">
                  记住我
                </el-checkbox>
                <el-link type="primary" @click="showForgotPassword">
                  忘记密码？
                </el-link>
              </div>
            </el-form-item>

            <el-form-item>
              <el-button
                type="primary"
                class="login-button"
                :class="{ 'is-logging-in': loading }"
                :disabled="loading"
                @click="handleLogin"
              >
                <span class="login-button-content">
                  <span v-if="loading" class="login-loading-wrapper">
                    <span class="login-spinner"></span>
                    <span class="login-text-animated">登录中</span>
                    <span class="login-dots">
                      <span class="dot"></span>
                      <span class="dot"></span>
                      <span class="dot"></span>
                    </span>
                  </span>
                  <span v-else class="login-text">登录</span>
                </span>
              </el-button>
            </el-form-item>
          </el-form>

          <div class="form-footer">
            <p class="register-link">
              还没有账户？
              <el-link type="primary" @click="showRegister"> 立即注册 </el-link>
            </p>
          </div>
        </div>
      </div>
    </div>

    <!-- 忘记密码对话框 -->
    <el-dialog v-model="forgotPasswordVisible" title="重置密码" width="400px">
      <el-form
        ref="forgotFormRef"
        :model="forgotForm"
        :rules="forgotRules"
        label-width="80px"
      >
        <el-form-item label="邮箱" prop="email">
          <el-input
            v-model="forgotForm.email"
            placeholder="请输入注册邮箱"
            prefix-icon="Message"
            aria-label="注册邮箱"
            autocomplete="email"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="forgotPasswordVisible = false">取消</el-button>
        <el-button
          type="primary"
          :loading="forgotLoading"
          @click="handleForgotPassword"
        >
          发送重置邮件
        </el-button>
      </template>
    </el-dialog>

    <!-- 注册对话框 -->
    <el-dialog v-model="registerVisible" title="用户注册" width="500px">
      <el-form
        ref="registerFormRef"
        :model="registerForm"
        :rules="registerRules"
        label-width="80px"
      >
        <el-form-item label="用户名" prop="username">
          <el-input
            v-model="registerForm.username"
            placeholder="请输入用户名"
            prefix-icon="User"
            aria-label="注册用户名"
            autocomplete="username"
          />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input
            v-model="registerForm.email"
            placeholder="请输入邮箱"
            prefix-icon="Message"
            aria-label="注册邮箱"
            autocomplete="email"
          />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input
            v-model="registerForm.password"
            type="password"
            placeholder="请输入密码"
            prefix-icon="Lock"
            show-password
            aria-label="注册密码"
            autocomplete="new-password"
          />
        </el-form-item>
        <el-form-item label="确认密码" prop="confirmPassword">
          <el-input
            v-model="registerForm.confirmPassword"
            type="password"
            placeholder="请再次输入密码"
            prefix-icon="Lock"
            show-password
            aria-label="确认密码"
            autocomplete="new-password"
          />
        </el-form-item>
        <el-form-item>
          <el-checkbox v-model="registerForm.agreeTerms">
            我已阅读并同意
            <el-link type="primary" @click="showTerms">用户协议</el-link>
            和
            <el-link type="primary" @click="showPrivacy">隐私政策</el-link>
          </el-checkbox>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="registerVisible = false">取消</el-button>
        <el-button
          type="primary"
          :loading="registerLoading"
          @click="handleRegister"
        >
          注册
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  Minus,
  FullScreen,
  Aim,
  Close,
  Edit,
  Share,
  TrendCharts,
} from "@element-plus/icons-vue";
import { useUserStore } from "@/stores/user";
import { message } from "@/utils/message";
import axios from "axios";
import { apiConfig } from "@/config/api";
import { debugAnimations } from "@/utils/animation-debug";
import { initLoginAnimations } from "@/utils/login-animations";

const router = useRouter();
const userStore = useUserStore();

// 响应式数据
const loading = ref(false);
const forgotLoading = ref(false);
const registerLoading = ref(false);
const forgotPasswordVisible = ref(false);
const registerVisible = ref(false);
const isMaximized = ref(false);

// 登录表单
const loginForm = reactive({
  username: "",
  password: "",
  rememberMe: false,
});

const loginRules = {
  username: [
    { required: true, message: "请输入用户名或邮箱", trigger: "blur" },
    { min: 3, max: 50, message: "长度在 3 到 50 个字符", trigger: "blur" },
  ],
  password: [
    { required: true, message: "请输入密码", trigger: "blur" },
    { min: 6, max: 20, message: "长度在 6 到 20 个字符", trigger: "blur" },
  ],
};

const loginFormRef = ref();

// 忘记密码表单
const forgotForm = reactive({
  email: "",
});

const forgotRules = {
  email: [
    { required: true, message: "请输入邮箱", trigger: "blur" },
    { type: "email", message: "请输入正确的邮箱格式", trigger: "blur" },
  ],
};

const forgotFormRef = ref();

// 注册表单
const registerForm = reactive({
  username: "",
  email: "",
  password: "",
  confirmPassword: "",
  agreeTerms: false,
});

const validateConfirmPassword = (rule, value, callback) => {
  if (value !== registerForm.password) {
    callback(new Error("两次输入密码不一致"));
  } else {
    callback();
  }
};

const registerRules = {
  username: [
    { required: true, message: "请输入用户名", trigger: "blur" },
    { min: 3, max: 20, message: "长度在 3 到 20 个字符", trigger: "blur" },
    {
      pattern: /^[a-zA-Z0-9_]+$/,
      message: "用户名只能包含字母、数字和下划线",
      trigger: "blur",
    },
  ],
  email: [
    { required: true, message: "请输入邮箱", trigger: "blur" },
    { type: "email", message: "请输入正确的邮箱格式", trigger: "blur" },
  ],
  password: [
    { required: true, message: "请输入密码", trigger: "blur" },
    { min: 6, max: 20, message: "长度在 6 到 20 个字符", trigger: "blur" },
    {
      pattern: /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[a-zA-Z\d@$!%*?&]{6,}$/,
      message: "密码必须包含大小写字母和数字",
      trigger: "blur",
    },
  ],
  confirmPassword: [
    { required: true, message: "请确认密码", trigger: "blur" },
    { validator: validateConfirmPassword, trigger: "blur" },
  ],
};

const registerFormRef = ref();

// 方法
const handleLogin = async () => {
  try {
    await loginFormRef.value.validate();

    loading.value = true;

    await userStore.login({
      username: loginForm.username,
      password: loginForm.password,
      rememberMe: loginForm.rememberMe,
    });

    // 显示成功消息
    message.success("登录成功！");

    await nextTick();

    const redirect = router.currentRoute.value.query.redirect || "/dashboard";

    // 使用 router.push 而不是 window.location.href
    await router.push(redirect);
  } catch (error) {
    console.error("登录错误:", error);
    let errorMessage = "登录失败，请重试";

    if (error.response?.data?.detail) {
      errorMessage = error.response.data.detail;
    } else if (error.response?.data?.message) {
      errorMessage = error.response.data.message;
    } else if (error.message) {
      errorMessage = error.message;
    }

    message.error(errorMessage);
  } finally {
    loading.value = false;
  }
};

const showForgotPassword = () => {
  forgotPasswordVisible.value = true;
  forgotForm.email = "";
};

const handleForgotPassword = async () => {
  try {
    await forgotFormRef.value.validate();

    forgotLoading.value = true;

    await new Promise((resolve) => setTimeout(resolve, 2000));

    ElMessage.success("重置邮件已发送，请查收");
    forgotPasswordVisible.value = false;
  } catch (error) {
    ElMessage.error("发送失败，请重试");
  } finally {
    forgotLoading.value = false;
  }
};

const showRegister = () => {
  registerVisible.value = true;
  Object.assign(registerForm, {
    username: "",
    email: "",
    password: "",
    confirmPassword: "",
    agreeTerms: false,
  });
};

const handleRegister = async () => {
  try {
    await registerFormRef.value.validate();

    if (!registerForm.agreeTerms) {
      ElMessage.warning("请先同意用户协议和隐私政策");
      return;
    }

    registerLoading.value = true;

    const requestData = {
      username: registerForm.username,
      email: registerForm.email,
      password: registerForm.password,
      confirm_password: registerForm.confirmPassword,
    };

    const response = await axios.post(apiConfig.auth.register, requestData);
    ElMessage.success("注册成功，请登录");

    registerVisible.value = false;

    Object.assign(registerForm, {
      username: "",
      email: "",
      password: "",
      confirmPassword: "",
      agreeTerms: false,
    });
  } catch (error) {
    console.error("注册失败:", error);

    let errorMessage = "注册失败，请重试";
    if (error.response?.data?.detail) {
      errorMessage = error.response.data.detail;
    } else if (error.message) {
      errorMessage = error.message;
    }
  } finally {
    registerLoading.value = false;
  }
};

const showTerms = () => {
  ElMessageBox.alert("这里是用户协议的内容...", "用户协议", {
    confirmButtonText: "我知道了",
    type: "info",
  });
};

const showPrivacy = () => {
  ElMessageBox.alert("这里是隐私政策的内容...", "隐私政策", {
    confirmButtonText: "我知道了",
    type: "info",
  });
};

// 窗口控制方法
const minimizeWindow = () => {
  if (window.electronAPI) {
    window.electronAPI.minimizeWindow();
  }
};

const toggleMaximize = async () => {
  if (window.electronAPI) {
    const newMaximizedState = await window.electronAPI.toggleMaximize();
    isMaximized.value = newMaximizedState;
  }
};

const closeWindow = () => {
  if (window.electronAPI) {
    window.electronAPI.closeWindow();
  }
};

// 生命周期
onMounted(() => {
  // 快速检查登录状态，已登录则立即跳转
  if (userStore.isLoggedIn) {
    router.push("/dashboard");
    return;
  }

  document.title = "Autograph.ai - 登录";

  if (window.electronAPI) {
    window.electronAPI.onWindowStateChange((maximized) => {
      isMaximized.value = maximized;
    });
  }

  // 延迟启动动画，优先渲染页面内容
  requestAnimationFrame(() => {
    initLoginAnimations();
  });
});
</script>

<style scoped>
.login-container {
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  position: relative;
}

.login-wrapper {
  width: 100%;
  max-width: 1000px;
  min-height: 600px;
  background: white;
  border-radius: 16px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2);
  display: flex;
  overflow: hidden;
  margin-top: 40px;
}

/* 左侧品牌展示区域 */
.brand-section {
  flex: 1;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 60px 40px;
  color: white;
  position: relative;
  overflow: hidden;
}

/* 简化背景效果，减少性能开销 */
.brand-section::before {
  content: "";
  position: absolute;
  top: -50%;
  left: -50%;
  width: 200%;
  height: 200%;
  background: radial-gradient(
    circle,
    rgba(255, 255, 255, 0.1) 0%,
    transparent 70%
  );
  /* 移除持续旋转动画，改为静态背景 */
}

.brand-content {
  text-align: center;
  position: relative;
  z-index: 1;
  animation: fadeInScale 0.4s ease-out;
}

@keyframes fadeInScale {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.logo-container {
  position: relative;
  display: inline-block;
  margin-bottom: 40px;
}

/* Logo最外层光晕效果 - 增强版 */
.logo-glow {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 400px;
  height: 400px;
  background: radial-gradient(
    circle,
    rgba(255, 255, 255, 0.4) 0%,
    rgba(255, 255, 255, 0.2) 30%,
    rgba(102, 126, 234, 0.3) 50%,
    transparent 70%
  );
  border-radius: 50%;
  animation:
    pulseGlow 5s ease-in-out infinite,
    colorShift 8s ease-in-out infinite !important;
  will-change: transform, opacity;
}

@keyframes pulseGlow {
  0% {
    transform: translate(-50%, -50%) scale(1);
    opacity: 0.6;
  }
  50% {
    transform: translate(-50%, -50%) scale(1.3);
    opacity: 0.9;
  }
  100% {
    transform: translate(-50%, -50%) scale(1);
    opacity: 0.6;
  }
}

@keyframes colorShift {
  0% {
    background: radial-gradient(
      circle,
      rgba(255, 255, 255, 0.4) 0%,
      rgba(255, 255, 255, 0.2) 30%,
      rgba(102, 126, 234, 0.3) 50%,
      transparent 70%
    );
  }
  33% {
    background: radial-gradient(
      circle,
      rgba(255, 255, 255, 0.4) 0%,
      rgba(255, 255, 255, 0.2) 30%,
      rgba(118, 75, 162, 0.3) 50%,
      transparent 70%
    );
  }
  66% {
    background: radial-gradient(
      circle,
      rgba(255, 255, 255, 0.4) 0%,
      rgba(255, 255, 255, 0.2) 30%,
      rgba(139, 95, 183, 0.3) 50%,
      transparent 70%
    );
  }
  100% {
    background: radial-gradient(
      circle,
      rgba(255, 255, 255, 0.4) 0%,
      rgba(255, 255, 255, 0.2) 30%,
      rgba(102, 126, 234, 0.3) 50%,
      transparent 70%
    );
  }
}

/* Logo外层旋转光环 - 增强版 */
.logo-ring-outer {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 340px;
  height: 340px;
  border: 3px solid transparent;
  border-radius: 50%;
  border-top-color: rgba(255, 255, 255, 0.8);
  border-right-color: rgba(255, 255, 255, 0.5);
  animation:
    rotateClockwise 10s linear infinite,
    ringPulse 3s ease-in-out infinite !important;
  box-shadow: 0 0 20px rgba(255, 255, 255, 0.3);
  will-change: transform, border-width, opacity;
}

@keyframes rotateClockwise {
  from {
    transform: translate(-50%, -50%) rotate(0deg);
  }
  to {
    transform: translate(-50%, -50%) rotate(360deg);
  }
}

@keyframes ringPulse {
  0% {
    border-width: 3px;
    opacity: 0.8;
  }
  50% {
    border-width: 4px;
    opacity: 1;
  }
  100% {
    border-width: 3px;
    opacity: 0.8;
  }
}

/* Logo内层反向旋转光环 - 增强版 */
.logo-ring-inner {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 300px;
  height: 300px;
  border: 3px solid transparent;
  border-radius: 50%;
  border-bottom-color: rgba(255, 255, 255, 0.7);
  border-left-color: rgba(255, 255, 255, 0.4);
  animation:
    rotateCounterClockwise 8s linear infinite,
    ringPulseInner 4s ease-in-out infinite !important;
  box-shadow: 0 0 15px rgba(255, 255, 255, 0.2);
  will-change: transform, border-width, opacity;
}

@keyframes rotateCounterClockwise {
  from {
    transform: translate(-50%, -50%) rotate(360deg);
  }
  to {
    transform: translate(-50%, -50%) rotate(0deg);
  }
}

@keyframes ringPulseInner {
  0% {
    border-width: 3px;
    opacity: 0.7;
  }
  50% {
    border-width: 4px;
    opacity: 1;
  }
  100% {
    border-width: 3px;
    opacity: 0.7;
  }
}

.app-logo {
  width: 260px;
  height: 260px;
  transition: all 0.6s cubic-bezier(0.68, -0.55, 0.265, 1.55) !important;
  filter: drop-shadow(0 15px 40px rgba(0, 0, 0, 0.4));
  position: relative;
  z-index: 2;
  animation:
    floatLogo 5s ease-in-out infinite,
    logoGlow 3s ease-in-out infinite alternate !important;
  border-radius: 50%;
  will-change: transform, filter;
}

@keyframes floatLogo {
  0% {
    transform: translateY(0px) scale(1) rotate(0deg);
  }
  25% {
    transform: translateY(-12px) scale(1.02) rotate(2deg);
  }
  50% {
    transform: translateY(-18px) scale(1.03) rotate(-2deg);
  }
  75% {
    transform: translateY(-12px) scale(1.02) rotate(1deg);
  }
  100% {
    transform: translateY(0px) scale(1) rotate(0deg);
  }
}

@keyframes logoGlow {
  0% {
    filter: drop-shadow(0 15px 40px rgba(0, 0, 0, 0.4)) brightness(1);
  }
  100% {
    filter: drop-shadow(0 20px 50px rgba(255, 255, 255, 0.6)) brightness(1.15);
  }
}

.app-logo:hover {
  transform: scale(1.15) rotate(360deg);
  filter: drop-shadow(0 25px 70px rgba(255, 255, 255, 0.8)) brightness(1.2);
  animation-play-state: paused;
}

.brand-text {
  margin-bottom: 36px;
  margin-top: 20px;
  animation: fadeInUp 0.3s ease-out 0.1s both;
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* 使用更高优先级的选择器覆盖全局样式 */
.login-container .brand-section .brand-text .brand-subtitle {
  font-size: 20px;
  color: #f5f5f5 !important;
  margin: 0 0 12px 0;
  line-height: 1.6;
  font-weight: 600;
  letter-spacing: 0.5px;
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
}

.login-container .brand-section .brand-text .brand-description {
  font-size: 15px;
  color: #e8e8e8 !important;
  margin: 0;
  line-height: 1.6;
  font-weight: 400;
  text-shadow: 0 1px 3px rgba(0, 0, 0, 0.2);
}

/* 特性展示 */
.brand-features {
  display: flex;
  justify-content: center;
  gap: 40px;
  animation: fadeInUp 0.3s ease-out 0.15s both;
}

.feature-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  color: #ffffff;
  transition: all 0.4s cubic-bezier(0.68, -0.55, 0.265, 1.55);
  cursor: default;
  padding: 16px;
  border-radius: 16px;
  position: relative;
  overflow: hidden;
  background: rgba(255, 255, 255, 0.08);
  border: 2px solid rgba(255, 255, 255, 0.15);
  backdrop-filter: blur(10px);
}

.feature-item::before {
  content: "";
  position: absolute;
  top: 50%;
  left: 50%;
  width: 0;
  height: 0;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.2);
  transform: translate(-50%, -50%);
  transition:
    width 0.6s ease,
    height 0.6s ease;
}

.feature-item:hover::before {
  width: 200%;
  height: 200%;
}

.feature-item:hover {
  transform: translateY(-10px) scale(1.08);
  color: #ffffff;
  background: rgba(255, 255, 255, 0.2);
  border-color: rgba(255, 255, 255, 0.4);
  box-shadow:
    0 10px 30px rgba(0, 0, 0, 0.2),
    0 0 20px rgba(255, 255, 255, 0.3),
    inset 0 0 20px rgba(255, 255, 255, 0.1);
}

.feature-icon {
  font-size: 42px;
  margin-bottom: 4px;
  transition: all 0.4s cubic-bezier(0.68, -0.55, 0.265, 1.55) !important;
  position: relative;
  z-index: 1;
  animation: iconFloat 3s ease-in-out infinite !important;
  will-change: transform;
  color: #ffffff;
  filter: drop-shadow(0 2px 8px rgba(255, 255, 255, 0.3));
}

@keyframes iconFloat {
  0% {
    transform: translateY(0px);
  }
  50% {
    transform: translateY(-5px);
  }
  100% {
    transform: translateY(0px);
  }
}

.feature-item:hover .feature-icon {
  transform: scale(1.3) rotate(360deg);
  animation-play-state: paused;
  filter: drop-shadow(0 4px 12px rgba(255, 255, 255, 0.5));
  color: #ffffff;
}

.feature-item span {
  font-size: 15px;
  font-weight: 600;
  letter-spacing: 0.5px;
  color: #f0f0f0 !important;
  text-shadow: 0 2px 6px rgba(0, 0, 0, 0.3);
  position: relative;
  z-index: 1;
}

/* 右侧登录表单区域 */
.login-form-section {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 60px 40px;
  background: #faf9f7;
  animation: fadeIn 0.3s ease-out;
}

@keyframes fadeIn {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

.form-container {
  width: 100%;
  max-width: 400px;
  animation: slideInRight 0.3s ease-out;
}

@keyframes slideInRight {
  from {
    opacity: 0;
    transform: translateX(15px);
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
}

.form-header {
  text-align: center;
  margin-bottom: 40px;
}

.form-header h2 {
  font-size: 32px;
  font-weight: 700;
  margin: 0 0 40px 0;
  color: #17a2b8 !important;
  letter-spacing: 18px;
  text-indent: 18px;
}

.form-header p {
  font-size: 15px;
  color: #17a2b8 !important;
  margin: 0;
  font-weight: 400;
  letter-spacing: 2px;
  text-indent: 2px;
}

.login-form-content {
  margin-bottom: 24px;
}

/* 美化输入框 */
.login-form-content :deep(.el-form-item) {
  margin-bottom: 24px;
}

.login-form-content :deep(.el-input__wrapper) {
  background: white;
  border: 2px solid #e8e6e3;
  border-radius: 12px;
  padding: 12px 16px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  overflow: hidden;
}

.login-form-content :deep(.el-input__wrapper::before) {
  content: "";
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(
    90deg,
    transparent,
    rgba(102, 126, 234, 0.1),
    transparent
  );
  transition: left 0.6s ease;
}

.login-form-content :deep(.el-input__wrapper:hover) {
  border-color: #667eea;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.15);
  transform: translateY(-2px);
}

.login-form-content :deep(.el-input__wrapper.is-focus) {
  border-color: #667eea;
  box-shadow: 0 6px 20px rgba(102, 126, 234, 0.25);
  background: white;
  transform: translateY(-2px);
}

.login-form-content :deep(.el-input__wrapper.is-focus::before) {
  left: 100%;
}

.login-form-content :deep(.el-input__inner) {
  font-size: 15px;
  color: #2c3e50;
}

.form-options {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.form-options :deep(.el-checkbox__label) {
  color: #5a6c7d;
  font-size: 14px;
}

.form-options :deep(.el-link) {
  font-size: 14px;
  color: #667eea;
  font-weight: 500;
}

.form-options :deep(.el-link:hover) {
  color: #764ba2;
}

.login-button {
  width: 100%;
  height: 52px;
  font-size: 16px;
  font-weight: 600;
  color: #ffffff;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  border-radius: 12px;
  transition: all 0.3s cubic-bezier(0.68, -0.55, 0.265, 1.55);
  box-shadow: 0 4px 16px rgba(102, 126, 234, 0.3);
  letter-spacing: 24px;
  text-indent: 24px;
  position: relative;
  overflow: hidden;
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
}

.login-button::before {
  content: "";
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(
    90deg,
    transparent,
    rgba(255, 255, 255, 0.3),
    transparent
  );
  transition: left 0.5s ease;
}

.login-button:hover::before {
  left: 100%;
}

.login-button:hover {
  transform: translateY(-4px) scale(1.02);
  box-shadow: 0 12px 32px rgba(102, 126, 234, 0.5);
  background: linear-gradient(135deg, #7b8ff7 0%, #8b5fb7 100%);
  color: #ffffff;
  text-shadow: 0 2px 6px rgba(0, 0, 0, 0.3);
}

.login-button:active {
  transform: translateY(-2px) scale(0.98);
}

/* 登录按钮加载状态样式 */
.login-button-content {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
}

.login-text {
  letter-spacing: 24px;
  text-indent: 24px;
}

.login-loading-wrapper {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.login-spinner {
  width: 18px;
  height: 18px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: #ffffff;
  border-radius: 50%;
  animation: loginSpin 0.8s linear infinite;
}

@keyframes loginSpin {
  to {
    transform: rotate(360deg);
  }
}

.login-text-animated {
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 2px;
  animation: loginTextPulse 1.5s ease-in-out infinite;
}

@keyframes loginTextPulse {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.7;
  }
}

.login-dots {
  display: flex;
  gap: 3px;
  margin-left: 2px;
}

.login-dots .dot {
  width: 4px;
  height: 4px;
  background: #ffffff;
  border-radius: 50%;
  animation: loginDotBounce 1.4s ease-in-out infinite;
}

.login-dots .dot:nth-child(1) {
  animation-delay: 0s;
}

.login-dots .dot:nth-child(2) {
  animation-delay: 0.2s;
}

.login-dots .dot:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes loginDotBounce {
  0%, 60%, 100% {
    transform: translateY(0);
    opacity: 0.4;
  }
  30% {
    transform: translateY(-4px);
    opacity: 1;
  }
}

/* 登录中按钮状态 */
.login-button.is-logging-in {
  background: linear-gradient(135deg, #7b8ff7 0%, #8b5fb7 100%);
  cursor: wait;
  letter-spacing: normal;
  text-indent: 0;
}

.login-button.is-logging-in::before {
  animation: loginShimmer 2s linear infinite;
  left: -100%;
}

@keyframes loginShimmer {
  0% {
    left: -100%;
  }
  100% {
    left: 100%;
  }
}

.login-button.is-logging-in:hover {
  transform: none;
  box-shadow: 0 4px 16px rgba(102, 126, 234, 0.3);
}

.form-footer {
  text-align: center;
  margin-top: 32px;
}

.register-link {
  margin: 0;
  color: #7f8c8d;
  font-size: 14px;
  line-height: 1.6;
}

.register-link :deep(.el-link) {
  color: #667eea;
  font-weight: 600;
  margin-left: 4px;
}

.register-link :deep(.el-link:hover) {
  color: #764ba2;
}

/* 窗口控制栏 */
.window-controls-bar {
  -webkit-app-region: drag;
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  width: 100%;
  z-index: 100;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  height: 32px;
  padding: 0 8px;
  background: transparent;
  pointer-events: none;
}

.window-controls {
  -webkit-app-region: no-drag;
  display: flex;
  gap: 6px;
  pointer-events: auto;
}

.window-control-btn {
  width: 28px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(102, 126, 234, 0.9);
  color: white;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s ease;
  border: 1px solid rgba(255, 255, 255, 0.3);
  backdrop-filter: blur(10px);
}

.window-control-btn :deep(.el-icon) {
  font-size: 14px;
}

.window-control-btn:hover {
  background: rgba(255, 255, 255, 0.3);
  transform: scale(1.05);
}

.close-btn:hover {
  background: #e74c3c !important;
}

/* 响应式设计 */
@media (max-width: 968px) {
  .login-wrapper {
    flex-direction: column;
    max-width: 500px;
  }

  .brand-section {
    padding: 60px 30px;
  }

  .logo-container {
    margin-bottom: 32px;
  }

  .logo-glow {
    width: 300px;
    height: 300px;
  }

  .logo-ring-outer {
    width: 250px;
    height: 250px;
  }

  .logo-ring-inner {
    width: 220px;
    height: 220px;
  }

  .app-logo {
    width: 180px;
    height: 180px;
  }

  .brand-subtitle {
    font-size: 18px;
  }

  .brand-description {
    font-size: 14px;
  }

  .brand-features {
    gap: 32px;
  }

  .feature-icon {
    font-size: 32px;
  }

  .login-form-section {
    padding: 50px 30px;
  }

  .form-header h2 {
    font-size: 28px;
  }
}

@media (max-width: 480px) {
  .login-container {
    padding: 10px;
  }

  .login-wrapper {
    min-height: auto;
  }

  .brand-section {
    padding: 50px 20px;
  }

  .logo-container {
    margin-bottom: 28px;
  }

  .logo-glow {
    width: 220px;
    height: 220px;
  }

  .logo-ring-outer {
    width: 180px;
    height: 180px;
    border-width: 1.5px;
  }

  .logo-ring-inner {
    width: 160px;
    height: 160px;
    border-width: 1.5px;
  }

  .app-logo {
    width: 140px;
    height: 140px;
  }

  .brand-text {
    margin-bottom: 28px;
  }

  .brand-subtitle {
    font-size: 16px;
    margin-bottom: 8px;
  }

  .brand-description {
    font-size: 13px;
  }

  .brand-features {
    gap: 24px;
  }

  .feature-item {
    padding: 8px;
  }

  .feature-icon {
    font-size: 28px;
  }

  .feature-item span {
    font-size: 12px;
  }

  .login-form-section {
    padding: 40px 20px;
  }

  .form-container {
    max-width: 100%;
  }

  .form-header {
    margin-bottom: 32px;
  }

  .form-header h2 {
    font-size: 24px;
  }

  .form-header p {
    font-size: 14px;
  }

  .login-button {
    height: 48px;
    font-size: 15px;
  }
}

/* ===== 测试：简单的动画效果 ===== */
/* 如果这个动画能工作，logo会上下浮动 */
.app-logo {
  animation: simpleFloat 3s ease-in-out infinite !important;
}

@keyframes simpleFloat {
  0%,
  100% {
    transform: translateY(0px);
  }
  50% {
    transform: translateY(-20px);
  }
}

/* 光环旋转测试 */
.logo-ring-outer {
  animation: simpleRotate 4s linear infinite !important;
}

@keyframes simpleRotate {
  from {
    transform: translate(-50%, -50%) rotate(0deg);
  }
  to {
    transform: translate(-50%, -50%) rotate(360deg);
  }
}

/* 强制启用登录页面动画，覆盖全局的 prefers-reduced-motion 设置 */
@media (prefers-reduced-motion: reduce) {
  .login-container .logo-glow,
  .login-container .logo-ring-outer,
  .login-container .logo-ring-inner,
  .login-container .app-logo,
  .login-container .feature-icon,
  .login-container .brand-content,
  .login-container .brand-text,
  .login-container .brand-features,
  .login-container .form-container {
    animation: revert !important;
    transition: revert !important;
  }
}

/* 确保动画不被禁用 */
.login-container * {
  animation-play-state: running !important;
}
</style>
