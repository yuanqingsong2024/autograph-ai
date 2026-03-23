<template>
  <div class="auth-success">
    <div class="auth-container">
      <div class="auth-content">
        <div v-if="loading" class="loading-state">
          <div class="spinner"></div>
          <h2>正在处理登录信息...</h2>
          <p>请稍候，我们正在验证您的身份</p>
        </div>

        <div v-else-if="success" class="success-state">
          <div class="success-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width="2"
                d="M5 13l4 4L19 7"
              ></path>
            </svg>
          </div>
          <h2>登录成功！</h2>
          <p>欢迎回来，{{ userName }}！</p>
          <p class="redirect-info">{{ countdown }}秒后自动跳转到主页...</p>
          <button class="btn-primary" @click="goToDashboard">立即进入</button>
        </div>

        <div v-else class="error-state">
          <div class="error-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width="2"
                d="M6 18L18 6M6 6l12 12"
              ></path>
            </svg>
          </div>
          <h2>登录失败</h2>
          <p>{{ errorMessage }}</p>
          <button class="btn-secondary" @click="goToLogin">返回登录</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("AuthSuccess");
import { ref, onMounted, computed } from "vue";
import { useRouter, useRoute } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import { ElMessage } from "element-plus";

const router = useRouter();
const route = useRoute();
const authStore = useAuthStore();

const loading = ref(true);
const success = ref(false);
const errorMessage = ref("");
const countdown = ref(3);

const userName = computed(() => authStore.userName);

// 处理认证回调
const handleAuthCallback = async () => {
  try {
    // 从URL参数中获取token
    const token = route.query.token;

    if (!token) {
      throw new Error("未获取到认证令牌");
    }

    // 设置认证信息
    const result = await authStore.setAuth(token);

    if (result) {
      success.value = true;
      startCountdown();
    } else {
      throw new Error("认证令牌验证失败");
    }
  } catch (error) {
    log.error("认证回调处理失败:", error);
    errorMessage.value = error.message || "登录过程中发生未知错误";
    success.value = false;
  } finally {
    loading.value = false;
  }
};

// 开始倒计时
const startCountdown = () => {
  const timer = setInterval(() => {
    countdown.value--;
    if (countdown.value <= 0) {
      clearInterval(timer);
      goToDashboard();
    }
  }, 1000);
};

// 跳转到主页
const goToDashboard = () => {
  // 检查是否在Electron环境中
  if (window.electronAPI) {
    // 使用Electron的IPC通信来处理导航
    window.electronAPI.navigate("/dashboard");
  } else {
    // 浏览器环境中使用Vue Router
    router.push("/dashboard");
  }
};

// 返回登录页
const goToLogin = () => {
  router.push("/login");
};

// 组件挂载时处理认证回调
onMounted(() => {
  handleAuthCallback();
});
</script>

<style scoped>
.auth-success {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 20px;
}

.auth-container {
  background: white;
  border-radius: 16px;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1);
  overflow: hidden;
  max-width: 480px;
  width: 100%;
}

.auth-content {
  padding: 48px 32px;
  text-align: center;
}

.loading-state,
.success-state,
.error-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
}

.spinner {
  width: 48px;
  height: 48px;
  border: 4px solid #f3f4f6;
  border-top: 4px solid #667eea;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  0% {
    transform: rotate(0deg);
  }
  100% {
    transform: rotate(360deg);
  }
}

.success-icon,
.error-icon {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.success-icon {
  background: #10b981;
  color: white;
}

.error-icon {
  background: #ef4444;
  color: white;
}

.success-icon svg,
.error-icon svg {
  width: 32px;
  height: 32px;
}

h2 {
  margin: 0;
  font-size: 24px;
  font-weight: 600;
  color: #1f2937;
}

p {
  margin: 0;
  font-size: 16px;
  color: #6b7280;
  line-height: 1.5;
}

.redirect-info {
  font-size: 14px;
  color: #9ca3af;
  margin-top: 8px;
}

.btn-primary,
.btn-secondary {
  padding: 12px 24px;
  border: none;
  border-radius: 8px;
  font-size: 16px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s ease;
  margin-top: 16px;
}

.btn-primary {
  background: #667eea;
  color: white;
}

.btn-primary:hover {
  background: #5a67d8;
  transform: translateY(-1px);
}

.btn-secondary {
  background: #f3f4f6;
  color: #374151;
}

.btn-secondary:hover {
  background: #e5e7eb;
  transform: translateY(-1px);
}

/* 响应式设计 */
@media (max-width: 480px) {
  .auth-content {
    padding: 32px 24px;
  }

  h2 {
    font-size: 20px;
  }

  p {
    font-size: 14px;
  }

  .btn-primary,
  .btn-secondary {
    width: 100%;
    padding: 14px 24px;
  }
}
</style>
