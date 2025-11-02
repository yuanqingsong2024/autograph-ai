<template>
  <div class="login-container">
    <!-- 窗口控制按钮 -->
    <div class="window-controls-bar">
      <div class="window-controls">
        <div class="window-control-btn" @click="minimizeWindow" title="最小化">
          <el-icon size="16"><Minus /></el-icon>
        </div>
        <div class="window-control-btn" @click="toggleMaximize" title="最大化/还原">
          <el-icon size="16" v-if="!isMaximized"><FullScreen /></el-icon>
          <el-icon size="16" v-else><Aim /></el-icon>
        </div>
        <div class="window-control-btn close-btn" @click="closeWindow" title="关闭">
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
            <img src="/Autograph.ai.png?v=2" alt="Autograph.ai" class="app-logo" />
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
                @keyup.enter="handleLogin"
                aria-label="密码"
                autocomplete="current-password"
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
                :loading="loading"
                @click="handleLogin"
              >
                {{ loading ? '登录中...' : '登录' }}
              </el-button>
            </el-form-item>
          </el-form>

          <div class="form-footer">
            <p class="register-link">
              还没有账户？
              <el-link type="primary" @click="showRegister">
                立即注册
              </el-link>
            </p>
          </div>
        </div>
      </div>
    </div>

    <!-- 忘记密码对话框 -->
    <el-dialog v-model="forgotPasswordVisible" title="重置密码" width="400px">
      <el-form ref="forgotFormRef" :model="forgotForm" :rules="forgotRules" label-width="80px">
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
        <el-button type="primary" @click="handleForgotPassword" :loading="forgotLoading">
          发送重置邮件
        </el-button>
      </template>
    </el-dialog>

    <!-- 注册对话框 -->
    <el-dialog v-model="registerVisible" title="用户注册" width="500px">
      <el-form ref="registerFormRef" :model="registerForm" :rules="registerRules" label-width="80px">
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
        <el-button type="primary" @click="handleRegister" :loading="registerLoading">
          注册
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Minus, FullScreen, Aim, Close, Edit, Share, TrendCharts } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import { message } from '@/utils/message'
import axios from 'axios'
import { apiConfig } from '@/config/api'

const router = useRouter()
const userStore = useUserStore()

// 响应式数据
const loading = ref(false)
const forgotLoading = ref(false)
const registerLoading = ref(false)
const forgotPasswordVisible = ref(false)
const registerVisible = ref(false)
const isMaximized = ref(false)

// 登录表单
const loginForm = reactive({
  username: '',
  password: '',
  rememberMe: false
})

const loginRules = {
  username: [
    { required: true, message: '请输入用户名或邮箱', trigger: 'blur' },
    { min: 3, max: 50, message: '长度在 3 到 50 个字符', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 20, message: '长度在 6 到 20 个字符', trigger: 'blur' }
  ]
}

const loginFormRef = ref()

// 忘记密码表单
const forgotForm = reactive({
  email: ''
})

const forgotRules = {
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ]
}

const forgotFormRef = ref()

// 注册表单
const registerForm = reactive({
  username: '',
  email: '',
  password: '',
  confirmPassword: '',
  agreeTerms: false
})

const validateConfirmPassword = (rule, value, callback) => {
  if (value !== registerForm.password) {
    callback(new Error('两次输入密码不一致'))
  } else {
    callback()
  }
}

const registerRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 20, message: '长度在 3 到 20 个字符', trigger: 'blur' },
    { pattern: /^[a-zA-Z0-9_]+$/, message: '用户名只能包含字母、数字和下划线', trigger: 'blur' }
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 20, message: '长度在 6 到 20 个字符', trigger: 'blur' },
    { pattern: /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[a-zA-Z\d@$!%*?&]{6,}$/, message: '密码必须包含大小写字母和数字', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    { validator: validateConfirmPassword, trigger: 'blur' }
  ]
}

const registerFormRef = ref()

// 方法
const handleLogin = async () => {
  try {
    await loginFormRef.value.validate()
    
    loading.value = true
    
    await userStore.login({
      username: loginForm.username,
      password: loginForm.password,
      rememberMe: loginForm.rememberMe
    })
    
    console.log('登录成功，准备跳转')
    await nextTick()
    
    const redirect = router.currentRoute.value.query.redirect || '/dashboard'
    console.log('跳转目标:', redirect)
    
    window.location.href = redirect
    console.log('跳转完成')
  } catch (error) {
    console.error('登录错误:', error)
    let errorMessage = '登录失败，请重试'
    
    if (error.response?.data?.detail) {
      errorMessage = error.response.data.detail
    } else if (error.response?.data?.message) {
      errorMessage = error.response.data.message
    } else if (error.message) {
      errorMessage = error.message
    }
    
    message.error(errorMessage)
  } finally {
    loading.value = false
  }
}

const showForgotPassword = () => {
  forgotPasswordVisible.value = true
  forgotForm.email = ''
}

const handleForgotPassword = async () => {
  try {
    await forgotFormRef.value.validate()
    
    forgotLoading.value = true
    
    await new Promise(resolve => setTimeout(resolve, 2000))
    
    ElMessage.success('重置邮件已发送，请查收')
    forgotPasswordVisible.value = false
  } catch (error) {
    ElMessage.error('发送失败，请重试')
  } finally {
    forgotLoading.value = false
  }
}

const showRegister = () => {
  registerVisible.value = true
  Object.assign(registerForm, {
    username: '',
    email: '',
    password: '',
    confirmPassword: '',
    agreeTerms: false
  })
}

const handleRegister = async () => {
  try {
    await registerFormRef.value.validate()
    
    if (!registerForm.agreeTerms) {
      ElMessage.warning('请先同意用户协议和隐私政策')
      return
    }
    
    registerLoading.value = true
    
    const requestData = {
      username: registerForm.username,
      email: registerForm.email,
      password: registerForm.password,
      confirm_password: registerForm.confirmPassword
    }
    
    console.log('=== 注册请求开始 ===')
    console.log('请求数据:', requestData)
    console.log('请求URL:', apiConfig.auth.register)
    
    const response = await axios.post(apiConfig.auth.register, requestData)
    
    console.log('注册成功响应:', response.data)
    ElMessage.success('注册成功，请登录')
    
    registerVisible.value = false
    
    Object.assign(registerForm, {
      username: '',
      email: '',
      password: '',
      confirmPassword: '',
      agreeTerms: false
    })
  } catch (error) {
    console.error('注册失败:', error)
    
    let errorMessage = '注册失败，请重试'
    if (error.response?.data?.detail) {
      errorMessage = error.response.data.detail
    } else if (error.message) {
      errorMessage = error.message
    }
  } finally {
    registerLoading.value = false
  }
}

const showTerms = () => {
  ElMessageBox.alert(
    '这里是用户协议的内容...',
    '用户协议',
    {
      confirmButtonText: '我知道了',
      type: 'info'
    }
  )
}

const showPrivacy = () => {
  ElMessageBox.alert(
    '这里是隐私政策的内容...',
    '隐私政策',
    {
      confirmButtonText: '我知道了',
      type: 'info'
    }
  )
}

// 窗口控制方法
const minimizeWindow = () => {
  if (window.electronAPI) {
    window.electronAPI.minimizeWindow()
  }
}

const toggleMaximize = async () => {
  if (window.electronAPI) {
    const newMaximizedState = await window.electronAPI.toggleMaximize()
    isMaximized.value = newMaximizedState
  }
}

const closeWindow = () => {
  if (window.electronAPI) {
    window.electronAPI.closeWindow()
  }
}

// 生命周期
onMounted(async () => {
  if (userStore.isLoggedIn) {
    router.push('/dashboard')
  }
  
  document.title = 'Autograph.ai - 登录'
  
  if (window.electronAPI) {
    window.electronAPI.onWindowStateChange((maximized) => {
      isMaximized.value = maximized
    })
  }
})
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

/* 添加动态背景效果 */
.brand-section::before {
  content: '';
  position: absolute;
  top: -50%;
  left: -50%;
  width: 200%;
  height: 200%;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.1) 0%, transparent 70%);
  animation: rotate 20s linear infinite;
}

@keyframes rotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

.brand-content {
  text-align: center;
  position: relative;
  z-index: 1;
  animation: fadeInScale 1s ease-out;
}

@keyframes fadeInScale {
  from {
    opacity: 0;
    transform: scale(0.9) translateY(20px);
  }
  to {
    opacity: 1;
    transform: scale(1) translateY(0);
  }
}

.logo-container {
  position: relative;
  display: inline-block;
  margin-bottom: 40px;
}

/* Logo最外层光晕效果 */
.logo-glow {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 400px;
  height: 400px;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.3) 0%, rgba(255, 255, 255, 0.1) 40%, transparent 70%);
  border-radius: 50%;
  animation: pulseGlow 5s ease-in-out infinite;
}

@keyframes pulseGlow {
  0%, 100% {
    transform: translate(-50%, -50%) scale(1);
    opacity: 0.5;
  }
  50% {
    transform: translate(-50%, -50%) scale(1.2);
    opacity: 0.8;
  }
}

/* Logo外层旋转光环 */
.logo-ring-outer {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 340px;
  height: 340px;
  border: 2px solid transparent;
  border-radius: 50%;
  border-top-color: rgba(255, 255, 255, 0.6);
  border-right-color: rgba(255, 255, 255, 0.3);
  animation: rotateClockwise 10s linear infinite;
}

@keyframes rotateClockwise {
  from {
    transform: translate(-50%, -50%) rotate(0deg);
  }
  to {
    transform: translate(-50%, -50%) rotate(360deg);
  }
}

/* Logo内层反向旋转光环 */
.logo-ring-inner {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 300px;
  height: 300px;
  border: 2px solid transparent;
  border-radius: 50%;
  border-bottom-color: rgba(255, 255, 255, 0.5);
  border-left-color: rgba(255, 255, 255, 0.25);
  animation: rotateCounterClockwise 8s linear infinite;
}

@keyframes rotateCounterClockwise {
  from {
    transform: translate(-50%, -50%) rotate(360deg);
  }
  to {
    transform: translate(-50%, -50%) rotate(0deg);
  }
}

.app-logo {
  width: 260px;
  height: 260px;
  transition: all 0.6s cubic-bezier(0.68, -0.55, 0.265, 1.55);
  filter: drop-shadow(0 15px 40px rgba(0, 0, 0, 0.4));
  position: relative;
  z-index: 2;
  animation: floatLogo 5s ease-in-out infinite;
}

@keyframes floatLogo {
  0%, 100% {
    transform: translateY(0px) scale(1);
  }
  25% {
    transform: translateY(-12px) scale(1.02);
  }
  50% {
    transform: translateY(-18px) scale(1.03);
  }
  75% {
    transform: translateY(-12px) scale(1.02);
  }
}

.app-logo:hover {
  transform: scale(1.12) rotate(8deg);
  filter: drop-shadow(0 20px 60px rgba(0, 0, 0, 0.5));
  animation-play-state: paused;
}

.brand-text {
  margin-bottom: 36px;
  animation: fadeInUp 0.8s ease-out 0.3s both;
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.brand-subtitle {
  font-size: 20px;
  color: rgba(255, 255, 255, 0.95);
  margin: 0 0 12px 0;
  line-height: 1.6;
  font-weight: 600;
  letter-spacing: 0.5px;
}

.brand-description {
  font-size: 15px;
  color: rgba(255, 255, 255, 0.85);
  margin: 0;
  line-height: 1.6;
  font-weight: 400;
}

/* 特性展示 */
.brand-features {
  display: flex;
  justify-content: center;
  gap: 40px;
  animation: fadeInUp 0.8s ease-out 0.5s both;
}

.feature-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  color: rgba(255, 255, 255, 0.9);
  transition: all 0.4s cubic-bezier(0.68, -0.55, 0.265, 1.55);
  cursor: default;
  padding: 12px;
  border-radius: 12px;
}

.feature-item:hover {
  transform: translateY(-8px) scale(1.05);
  color: white;
  background: rgba(255, 255, 255, 0.1);
}

.feature-icon {
  font-size: 36px;
  margin-bottom: 4px;
  transition: all 0.4s cubic-bezier(0.68, -0.55, 0.265, 1.55);
}

.feature-item:hover .feature-icon {
  transform: scale(1.2) rotate(5deg);
}

.feature-item span {
  font-size: 14px;
  font-weight: 500;
  letter-spacing: 0.3px;
}

/* 右侧登录表单区域 */
.login-form-section {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 60px 40px;
  background: #faf9f7;
  animation: fadeIn 0.8s ease-out;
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
  animation: slideInRight 0.8s ease-out;
}

@keyframes slideInRight {
  from {
    opacity: 0;
    transform: translateX(30px);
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
  margin: 0 0 12px 0;
  color: #2c3e50;
  letter-spacing: -0.5px;
}

.form-header p {
  font-size: 15px;
  color: #7f8c8d;
  margin: 0;
  font-weight: 400;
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
  transition: all 0.3s ease;
}

.login-form-content :deep(.el-input__wrapper:hover) {
  border-color: #667eea;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.1);
}

.login-form-content :deep(.el-input__wrapper.is-focus) {
  border-color: #667eea;
  box-shadow: 0 4px 16px rgba(102, 126, 234, 0.2);
  background: white;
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
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  border-radius: 12px;
  transition: all 0.3s cubic-bezier(0.68, -0.55, 0.265, 1.55);
  box-shadow: 0 4px 16px rgba(102, 126, 234, 0.3);
  letter-spacing: 0.5px;
}

.login-button:hover {
  transform: translateY(-3px);
  box-shadow: 0 8px 24px rgba(102, 126, 234, 0.4);
  background: linear-gradient(135deg, #7b8ff7 0%, #8b5fb7 100%);
}

.login-button:active {
  transform: translateY(-1px);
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
  z-index: 9999;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  height: 40px;
  padding: 0 12px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.window-controls {
  -webkit-app-region: no-drag;
  display: flex;
  gap: 8px;
}

.window-control-btn {
  width: 35px;
  height: 35px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.2);
  color: white;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s ease;
  border: 1px solid rgba(255, 255, 255, 0.3);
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
</style>
