<template>
  <div class="oauth-login">
    <div class="oauth-title">
      <h3>第三方登录</h3>
      <p>选择您喜欢的方式快速登录</p>
    </div>
    
    <div class="oauth-buttons">
      <!-- GitHub登录按钮 -->
      <button 
        class="oauth-btn github-btn"
        @click="loginWithGitHub"
        :disabled="loading"
      >
        <svg class="oauth-icon" viewBox="0 0 24 24">
          <path d="M12 0C5.37 0 0 5.37 0 12c0 5.31 3.435 9.795 8.205 11.385.6.105.825-.255.825-.57 0-.285-.015-1.23-.015-2.235-3.015.555-3.795-.735-4.035-1.41-.135-.345-.72-1.41-1.23-1.695-.42-.225-1.02-.78-.015-.795.945-.015 1.62.87 1.845 1.23 1.08 1.815 2.805 1.305 3.495.99.105-.78.42-1.305.765-1.605-2.67-.3-5.46-1.335-5.46-5.925 0-1.305.465-2.385 1.23-3.225-.12-.3-.54-1.53.12-3.18 0 0 1.005-.315 3.3 1.23.96-.27 1.98-.405 3-.405s2.04.135 3 .405c2.295-1.56 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18.765.84 1.23 1.905 1.23 3.225 0 4.605-2.805 5.625-5.475 5.925.435.375.81 1.095.81 2.22 0 1.605-.015 2.895-.015 3.3 0 .315.225.69.825.57A12.02 12.02 0 0024 12c0-6.63-5.37-12-12-12z"/>
        </svg>
        <span v-if="!loading">使用 GitHub 登录</span>
        <span v-else>登录中...</span>
      </button>
      
      <!-- Google登录按钮 -->
      <button 
        class="oauth-btn google-btn"
        @click="loginWithGoogle"
        :disabled="loading"
      >
        <svg class="oauth-icon" viewBox="0 0 24 24">
          <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/>
          <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
          <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" fill="#FBBC05"/>
          <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/>
        </svg>
        <span v-if="!loading">使用 Google 登录</span>
        <span v-else>登录中...</span>
      </button>
    </div>
    
    <div class="oauth-divider">
      <span>或</span>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useRouter } from 'vue-router'
import axios from 'axios'
import { apiConfig } from '@/config/api'

const router = useRouter()
const loading = ref(false)
const isElectron = ref(false)
const electronCallbackUrl = ref(null)

// 检查是否在Electron环境中
onMounted(() => {
  isElectron.value = !!(window.electronAPI || window.electron)
  
  if (isElectron.value) {
    // 设置OAuth事件监听器
    setupOAuthListeners()
  }
})

onUnmounted(() => {
  if (isElectron.value && window.electronAPI) {
    // 清理OAuth监听器
    window.electronAPI.removeOAuthListeners()
  }
})

// 设置OAuth事件监听器
const setupOAuthListeners = () => {
  if (!window.electronAPI) return
  
  // 监听OAuth成功事件
  window.electronAPI.onOAuthSuccess(async (data) => {
    console.log('OAuth success received:', data)
    try {
      // 使用授权码换取token
      await exchangeCodeForToken(data.provider, data.code)
    } catch (error) {
      console.error('Token exchange failed:', error)
      ElMessage.error('登录失败: ' + (error.message || '未知错误'))
      loading.value = false
    }
  })
  
  // 监听OAuth错误事件
  window.electronAPI.onOAuthError((data) => {
    console.error('OAuth error received:', data)
    ElMessage.error(`${data.provider} 登录失败: ${data.error_description || data.error}`)
    loading.value = false
  })
}

// 使用授权码换取token
const exchangeCodeForToken = async (provider, code) => {
  try {
    const payload = { code }
    // 在 Electron 环境下，为 Google 和 GitHub 都传递正确的 redirect_uri
    if (isElectron.value && electronCallbackUrl.value) {
      payload.redirect_uri = electronCallbackUrl.value
    }

    const response = await axios.post(provider === 'github' ? apiConfig.auth.github.callback : apiConfig.auth.google.callback, payload)
    
    const { access_token, user } = response.data
    
    // 保存token和用户信息
    localStorage.setItem('auth_token', access_token)
    localStorage.setItem('user_info', JSON.stringify(user))
    
    ElMessage.success('登录成功！')
    loading.value = false
    
    // 跳转到仪表板
    if (isElectron.value && window.electronAPI) {
      window.electronAPI.navigate('/dashboard')
    } else {
      router.push('/dashboard')
    }
    
  } catch (error) {
    console.error('Token exchange error:', error)
    throw new Error(error.response?.data?.detail || error.message)
  }
}

// GitHub登录
const loginWithGitHub = async () => {
  if (loading.value) return
  
  try {
    loading.value = true
    
    if (isElectron.value) {
      // Electron环境：使用本地OAuth服务器
      await startElectronOAuth('github')
    } else {
      // 浏览器环境：使用传统popup方式
      await startBrowserOAuth('github')
    }
    
  } catch (error) {
    loading.value = false
    ElMessage.error('GitHub登录失败: ' + (error.response?.data?.detail || error.message))
  }
}

// Google登录
const loginWithGoogle = async () => {
  if (loading.value) return
  
  try {
    loading.value = true
    
    if (isElectron.value) {
      // Electron环境：使用本地OAuth服务器
      await startElectronOAuth('google')
    } else {
      // 浏览器环境：使用传统popup方式
      await startBrowserOAuth('google')
    }
    
  } catch (error) {
    loading.value = false
    ElMessage.error('Google登录失败: ' + (error.response?.data?.detail || error.message))
  }
}

// Electron环境的OAuth流程
const startElectronOAuth = async (provider) => {
  if (!window.electronAPI) {
    throw new Error('Electron API not available')
  }
  
  try {
    // 启动OAuth服务器
    const serverResult = await window.electronAPI.startOAuthServer()
    if (!serverResult.success) {
      throw new Error(serverResult.error)
    }
    
    // 获取回调URL
    const callbackResult = await window.electronAPI.getOAuthCallbackUrl(provider)
    if (!callbackResult.success) {
      throw new Error(callbackResult.error)
    }
    
    // 记录本次Electron回调URL，供token交换使用
    electronCallbackUrl.value = callbackResult.callbackUrl
    
    // 构建授权URL
    const authUrl = await buildAuthUrl(provider, callbackResult.callbackUrl)
    
    // 在系统默认浏览器中打开授权URL
    await window.electronAPI.openExternal(authUrl)
    
    console.log(`${provider} OAuth started, waiting for callback...`)
    
  } catch (error) {
    console.error('Electron OAuth error:', error)
    throw error
  }
}

// 浏览器环境的OAuth流程（保持原有逻辑）
const startBrowserOAuth = async (provider) => {
  // 获取授权URL
  const response = await axios.get(provider === 'github' ? apiConfig.auth.github.login : apiConfig.auth.google.login)
  const { auth_url } = response.data
  
  // 打开新窗口进行OAuth授权
  const popup = window.open(
    auth_url,
    `${provider}-oauth`,
    'width=600,height=700,scrollbars=yes,resizable=yes'
  )
  
  // 监听授权完成
  const checkClosed = setInterval(() => {
    if (!popup || popup.closed) {
      clearInterval(checkClosed)
      loading.value = false
      // 检查是否有token返回
      checkAuthSuccess()
    }
  }, 1000)
}

// 构建授权URL
const buildAuthUrl = async (provider, callbackUrl) => {
  const response = await axios.get(provider === 'github' ? apiConfig.auth.github.login : apiConfig.auth.google.login, {
    params: {
      redirect_uri: callbackUrl
    }
  })
  return response.data.auth_url
}

// 检查认证是否成功（浏览器环境）
const checkAuthSuccess = () => {
  const token = localStorage.getItem('auth_token')
  if (token) {
    ElMessage.success('登录成功！')
    router.push('/dashboard')
  }
}
</script>

<style scoped>
.oauth-login {
  width: 100%;
  max-width: 400px;
  margin: 0 auto;
}

.oauth-title {
  text-align: center;
  margin-bottom: 24px;
}

.oauth-title h3 {
  margin: 0 0 8px 0;
  font-size: 18px;
  font-weight: 600;
  color: #1f2937;
}

.oauth-title p {
  margin: 0;
  font-size: 14px;
  color: #6b7280;
}

.oauth-buttons {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 24px;
}

.oauth-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  width: 100%;
  height: 48px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  background: white;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s ease;
  position: relative;
  overflow: hidden;
}

.oauth-btn:hover:not(:disabled) {
  border-color: #d1d5db;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  transform: translateY(-1px);
}

.oauth-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.github-btn {
  color: #1f2937;
}

.github-btn:hover:not(:disabled) {
  background: #f9fafb;
}

.google-btn {
  color: #1f2937;
}

.google-btn:hover:not(:disabled) {
  background: #f9fafb;
}

.oauth-icon {
  width: 20px;
  height: 20px;
  fill: currentColor;
}

.oauth-divider {
  position: relative;
  text-align: center;
  margin: 24px 0;
}

.oauth-divider::before {
  content: '';
  position: absolute;
  top: 50%;
  left: 0;
  right: 0;
  height: 1px;
  background: #e5e7eb;
  z-index: 1;
}

.oauth-divider span {
  display: inline-block;
  padding: 0 16px;
  background: white;
  color: #6b7280;
  font-size: 14px;
  position: relative;
  z-index: 2;
}

/* 响应式设计 */
@media (max-width: 480px) {
  .oauth-login {
    max-width: 100%;
    padding: 0 16px;
  }
  
  .oauth-btn {
    height: 44px;
    font-size: 13px;
  }
  
  .oauth-icon {
    width: 18px;
    height: 18px;
  }
}
</style>