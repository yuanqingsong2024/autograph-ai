<template>
  <div class="login-container">
    <!-- 窗口控制按钮 -->
    <div class="window-controls-bar" style="-webkit-app-region: drag; position: fixed; top: 0; left: 0; right: 0; width: 100%; z-index: 9999; display: flex; align-items: center; justify-content: flex-end; height: 40px; padding: 0 10px; background: linear-gradient(135deg, rgba(102, 126, 234, 0.9) 0%, rgba(118, 75, 162, 0.9) 100%); backdrop-filter: blur(10px);">
      <div class="window-controls" style="-webkit-app-region: no-drag; display: flex; gap: 8px;">
        <div class="window-control-btn" @click="minimizeWindow" title="最小化" style="min-width: 35px; height: 35px; display: flex; align-items: center; justify-content: center; background: linear-gradient(135deg, rgba(102, 126, 234, 0.7) 0%, rgba(118, 75, 162, 0.8) 100%); color: white; border-radius: 8px; cursor: pointer; transition: all 0.3s ease; border: 1px solid rgba(255,255,255,0.3); backdrop-filter: blur(8px); box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
          <el-icon size="16"><Minus /></el-icon>
        </div>
        <div class="window-control-btn" @click="toggleMaximize" title="最大化/还原" style="min-width: 35px; height: 35px; display: flex; align-items: center; justify-content: center; background: linear-gradient(135deg, rgba(102, 126, 234, 0.7) 0%, rgba(118, 75, 162, 0.8) 100%); color: white; border-radius: 8px; cursor: pointer; transition: all 0.3s ease; border: 1px solid rgba(255,255,255,0.3); backdrop-filter: blur(8px); box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
          <el-icon size="16" v-if="!isMaximized"><FullScreen /></el-icon>
          <el-icon size="16" v-else><Aim /></el-icon>
        </div>
        <div class="window-control-btn close-btn" @click="closeWindow" title="关闭" style="min-width: 35px; height: 35px; display: flex; align-items: center; justify-content: center; background: linear-gradient(135deg, rgba(102, 126, 234, 0.7) 0%, rgba(118, 75, 162, 0.8) 100%); color: white; border-radius: 8px; cursor: pointer; transition: all 0.3s ease; border: 1px solid rgba(255,255,255,0.3); backdrop-filter: blur(8px); box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
          <el-icon size="16"><Close /></el-icon>
        </div>
      </div>
    </div>
    
    <div class="login-wrapper">
      <!-- 左侧背景 -->
      <div class="login-bg">
        <div class="bg-content">
          <h1 class="app-title">Autograph.ai</h1>
          <p class="app-subtitle">智能内容创作与发布平台</p>
          <div class="feature-list">
            <div class="feature-item">
              <el-icon class="feature-icon"><DataAnalysis /></el-icon>
              <span>智能数据采集</span>
            </div>
            <div class="feature-item">
              <el-icon class="feature-icon"><MagicStick /></el-icon>
              <span>AI内容生成</span>
            </div>
            <div class="feature-item">
              <el-icon class="feature-icon"><Share /></el-icon>
              <span>多平台发布</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧登录表单 -->
      <div class="login-form">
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
            <!-- OAuth登录组件 -->
            <OAuthLogin />
            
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

<style scoped>
.window-control-btn:hover {
  transform: scale(1.08);
  box-shadow: 0 4px 16px rgba(0,0,0,0.25) !important;
  filter: brightness(1.1);
}

.close-btn:hover {
  background: linear-gradient(135deg, rgba(231, 76, 60, 1) 0%, rgba(192, 57, 43, 1) 100%) !important;
  transform: scale(1.08);
  box-shadow: 0 4px 16px rgba(231, 76, 60, 0.5) !important;
}
</style>

<script setup>
import { ref, reactive, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { DataAnalysis, MagicStick, Share, Platform, ChromeFilled, Minus, FullScreen, Aim, Close } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import { useAppStore } from '@/stores/app'
import { message } from '@/utils/message'
import OAuthLogin from '@/layout/components/OAuthLogin.vue'
import axios from 'axios'
import { apiConfig } from '@/config/api'

const router = useRouter()
const userStore = useUserStore()
const appStore = useAppStore()

// 响应式数据
const loading = ref(false)
const forgotLoading = ref(false)
const registerLoading = ref(false)
const forgotPasswordVisible = ref(false)
const registerVisible = ref(false)

// 窗口控制相关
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
    
    // 调用登录接口
    const result = await userStore.login({
      username: loginForm.username,
      password: loginForm.password,
      rememberMe: loginForm.rememberMe
    })
    
    if (result.success) {
      console.log('登录成功，准备跳转')
      // 等待一个tick确保状态更新完成
      await nextTick()
      
      // 跳转到首页或之前访问的页面
      const redirect = router.currentRoute.value.query.redirect || '/dashboard'
      console.log('跳转目标:', redirect)
      
      // 使用replace而不是push，避免路由守卫干扰
      // 强制刷新页面以确保状态完全更新
      window.location.href = redirect
      console.log('跳转完成')
    }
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

const handleSocialLogin = (provider) => {
  ElMessage.info(`${provider}登录功能开发中...`)
}

const showForgotPassword = () => {
  forgotPasswordVisible.value = true
  forgotForm.email = ''
}

const handleForgotPassword = async () => {
  try {
    await forgotFormRef.value.validate()
    
    forgotLoading.value = true
    
    // 模拟发送重置邮件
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
    
    // 准备请求数据
    const requestData = {
      username: registerForm.username,
      email: registerForm.email,
      password: registerForm.password,
      confirm_password: registerForm.confirmPassword
    }
    
    console.log('=== 注册请求开始 ===')
    console.log('请求数据:', requestData)
    console.log('请求URL:', apiConfig.auth.register)
    
    // 调用后端注册API
    const response = await axios.post(apiConfig.auth.register, requestData)
    
    console.log('注册成功响应:', response.data)
    // 注册成功，显示成功消息
    ElMessage.success('注册成功，请登录')
    
    // 切换到登录模式
    isRegisterMode.value = false
    
    // 清空表单
    registerForm.value = {
      username: '',
      email: '',
      password: '',
      confirmPassword: ''
    }
    
    } catch (error) {
    console.error('注册失败:', error)
    
    // 处理注册错误
    let errorMessage = '注册失败，请重试'
    if (error.response?.data?.detail) {
      errorMessage = error.response.data.detail
    } else if (error.message) {
      errorMessage = error.message
    }
    
    // ElMessage.error(errorMessage) // 移除重复的错误提示，让API拦截器处理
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
onMounted(() => {
  // 如果已经登录，直接跳转
  if (userStore.isLoggedIn) {
    router.push('/dashboard')
  }
  
  // 设置页面标题
  document.title = 'Autograph.ai - 登录'
  
  // 监听窗口状态变化
  if (window.electronAPI) {
    window.electronAPI.onWindowStateChange((isMaximized) => {
      isMaximized.value = isMaximized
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
}

.login-wrapper {
  width: 100%;
  max-width: 1000px;
  background: white;
  border-radius: 20px;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1);
  overflow: hidden;
  display: flex;
  min-height: auto;
  height: auto;
}

.login-bg {
  flex: 1;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px;
  color: white;
}

.bg-content {
  text-align: center;
}

.app-title {
  font-size: 48px;
  font-weight: 700;
  margin: 0 0 10px 0;
  background: linear-gradient(45deg, #fff, #e0e7ff);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.app-subtitle {
  font-size: 18px;
  margin: 0 0 40px 0;
  opacity: 0.9;
}

.feature-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.feature-item {
  display: flex;
  align-items: center;
  gap: 15px;
  font-size: 16px;
  opacity: 0.9;
}

.feature-icon {
  font-size: 24px;
  background: rgba(255, 255, 255, 0.2);
  padding: 10px;
  border-radius: 50%;
}

.login-form {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px;
}

.form-container {
  width: 100%;
  max-width: 400px;
}

.form-header {
  text-align: center;
  margin-bottom: 40px;
}

.form-header h2 {
  font-size: 32px;
  font-weight: 600;
  margin: 0 0 10px 0;
  color: #303133;
}

.form-header p {
  font-size: 16px;
  color: #606266;
  margin: 0;
}

.login-form-content {
  margin-bottom: 30px;
}

.form-options {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.login-button {
  width: 100%;
  height: 50px;
  font-size: 16px;
  font-weight: 600;
}

.form-footer {
  text-align: center;
}

.social-login {
  display: flex;
  gap: 10px;
  margin: 20px 0;
}

.social-button {
  flex: 1;
  height: 45px;
  border: 1px solid #dcdfe6;
  background: white;
  color: #606266;
}

.social-button:hover {
  border-color: #409eff;
  color: #409eff;
}

.register-link {
  margin: 20px 0 0 0;
  color: #606266;
  font-size: 14px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .login-container {
    padding: 10px;
  }
  
  .login-wrapper {
    flex-direction: column;
    max-width: 400px;
    min-height: auto;
  }
  
  .login-bg {
    padding: 30px 20px;
  }
  
  .app-title {
    font-size: 36px;
  }
  
  .app-subtitle {
    font-size: 16px;
  }
  
  .feature-list {
    flex-direction: row;
    justify-content: center;
    flex-wrap: wrap;
  }
  
  .feature-item {
    flex-direction: column;
    text-align: center;
    font-size: 14px;
  }
  
  .login-form {
    padding: 30px 20px;
  }
  
  .form-header h2 {
    font-size: 28px;
  }
  
  .social-login {
    flex-direction: column;
  }
}

@media (max-width: 480px) {
  .app-title {
    font-size: 28px;
  }
  
  .form-header h2 {
    font-size: 24px;
  }
  
  .form-options {
    flex-direction: column;
    gap: 10px;
    align-items: flex-start;
  }
}

/* 动画效果 */
.login-wrapper {
  animation: slideUp 0.6s ease-out;
}

@keyframes slideUp {
  from {
    opacity: 0;
    transform: translateY(30px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.feature-item {
  animation: fadeInLeft 0.8s ease-out;
  animation-fill-mode: both;
}

.feature-item:nth-child(1) { animation-delay: 0.2s; }
.feature-item:nth-child(2) { animation-delay: 0.4s; }
.feature-item:nth-child(3) { animation-delay: 0.6s; }

@keyframes fadeInLeft {
  from {
    opacity: 0;
    transform: translateX(-20px);
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
}

/* 窗口控制按钮样式 */
.window-controls-bar {
  backdrop-filter: blur(10px);
}

.window-control-btn:hover {
  transform: scale(1.1);
  box-shadow: 0 4px 12px rgba(0,0,0,0.3);
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.9) 0%, rgba(118, 75, 162, 0.95) 100%) !important;
}

.window-control-btn.close-btn:hover {
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.9) 0%, rgba(118, 75, 162, 0.95) 100%) !important;
}

.window-control-btn:active {
  transform: scale(0.95);
}
</style>