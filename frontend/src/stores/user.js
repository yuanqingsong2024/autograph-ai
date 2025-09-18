import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import Cookies from 'js-cookie'
import { ElMessage } from 'element-plus'
import axios from 'axios'

export const useUserStore = defineStore('user', () => {
  // 状态
  const token = ref(Cookies.get('token') || '')
  const userInfo = ref({
    id: null,
    username: '',
    email: '',
    avatar: '',
    role: 'user',
    permissions: []
  })
  
  const loginTime = ref(Cookies.get('loginTime') || '')
  const lastActiveTime = ref(Date.now())
  
  // 计算属性
  const isLoggedIn = computed(() => !!token.value)
  const isAdmin = computed(() => userInfo.value.role === 'admin')
  const hasPermission = computed(() => (permission) => {
    return userInfo.value.permissions.includes(permission)
  })
  
  // 方法
  const setToken = (newToken) => {
    token.value = newToken
    if (newToken) {
      Cookies.set('token', newToken, { expires: 7 }) // 7天过期
    } else {
      Cookies.remove('token')
    }
  }
  
  const setUserInfo = (info) => {
    userInfo.value = { ...userInfo.value, ...info }
  }
  
  const setLoginTime = (time) => {
    loginTime.value = time
    Cookies.set('loginTime', time, { expires: 7 })
  }
  
  const updateLastActiveTime = () => {
    lastActiveTime.value = Date.now()
  }
  
  // 登录
  const login = async (credentials) => {
    try {
      // 调用后端登录API
      const response = await axios.post('http://localhost:8000/api/auth/login', {
        username: credentials.username,
        password: credentials.password,
        remember_me: credentials.rememberMe || false
      })
      
      const { access_token, user } = response.data
      
      // 保存token和用户信息
      setToken(access_token)
      setUserInfo(user)
      setLoginTime(new Date().toISOString())
      updateLastActiveTime()
      
      ElMessage.success('登录成功')
      return { success: true, data: response.data }
      
    } catch (error) {
      console.error('登录失败:', error)
      
      // 处理不同类型的错误
      let errorMessage = '登录失败，请重试'
      if (error.response) {
        // 服务器返回错误状态码
        if (error.response.status === 401) {
          errorMessage = '用户名或密码错误'
        } else if (error.response.data?.detail) {
          errorMessage = error.response.data.detail
        }
      } else if (error.request) {
        // 网络错误
        errorMessage = '网络连接失败，请检查网络设置'
      }
      
      ElMessage.error(errorMessage)
      return { success: false, error: errorMessage }
    }
  }
  
  // 登出
  const logout = async () => {
    try {
      // 这里可以调用登出API
      // await api.logout()
      
      // 清除本地数据
      setToken('')
      setUserInfo({
        id: null,
        username: '',
        email: '',
        avatar: '',
        role: 'user',
        permissions: []
      })
      
      Cookies.remove('loginTime')
      
      ElMessage.success('已退出登录')
      return { success: true }
      
    } catch (error) {
      console.error('登出失败:', error)
      // 即使API调用失败，也要清除本地数据
      setToken('')
      setUserInfo({
        id: null,
        username: '',
        email: '',
        avatar: '',
        role: 'user',
        permissions: []
      })
      return { success: false, error: error.message }
    }
  }
  
  // 检查用户状态
  const checkUserStatus = async () => {
    if (!token.value) {
      return { success: false, message: '未登录' }
    }
    
    try {
      // 这里应该调用验证token的API
      // const response = await api.verifyToken()
      
      // 模拟token验证
      if (token.value.startsWith('mock-jwt-token-')) {
        // 检查token是否过期（这里简单检查7天）
        const loginTimeStamp = new Date(loginTime.value).getTime()
        const now = Date.now()
        const sevenDays = 7 * 24 * 60 * 60 * 1000
        
        if (now - loginTimeStamp > sevenDays) {
          // Token过期
          await logout()
          return { success: false, message: 'Token已过期' }
        }
        
        // Token有效，更新最后活跃时间
        updateLastActiveTime()
        return { success: true, message: '用户状态正常' }
      } else {
        // 无效token
        await logout()
        return { success: false, message: '无效的Token' }
      }
      
    } catch (error) {
      console.error('检查用户状态失败:', error)
      await logout()
      return { success: false, error: error.message }
    }
  }
  
  // 更新用户信息
  const updateUserInfo = async (newInfo) => {
    try {
      // 这里应该调用更新用户信息的API
      // const response = await api.updateUserInfo(newInfo)
      
      // 模拟更新成功
      setUserInfo(newInfo)
      ElMessage.success('用户信息更新成功')
      return { success: true, data: userInfo.value }
      
    } catch (error) {
      console.error('更新用户信息失败:', error)
      ElMessage.error('更新用户信息失败')
      return { success: false, error: error.message }
    }
  }
  
  // 修改密码
  const changePassword = async (passwordData) => {
    try {
      // 这里应该调用修改密码的API
      // const response = await api.changePassword(passwordData)
      
      // 模拟修改成功
      ElMessage.success('密码修改成功')
      return { success: true }
      
    } catch (error) {
      console.error('修改密码失败:', error)
      ElMessage.error('修改密码失败')
      return { success: false, error: error.message }
    }
  }
  
  // 重置用户状态
  const resetUser = () => {
    setToken('')
    setUserInfo({
      id: null,
      username: '',
      email: '',
      avatar: '',
      role: 'user',
      permissions: []
    })
    Cookies.remove('loginTime')
    lastActiveTime.value = Date.now()
  }
  
  // 获取用户统计信息
  const getUserStats = async () => {
    try {
      // 这里应该调用获取用户统计的API
      // const response = await api.getUserStats()
      
      // 模拟统计数据
      const mockStats = {
        totalCollectedData: 156,
        totalGeneratedContent: 89,
        totalPublishedContent: 67,
        successRate: 85.2,
        lastLoginTime: loginTime.value,
        accountAge: '30天'
      }
      
      return { success: true, data: mockStats }
      
    } catch (error) {
      console.error('获取用户统计失败:', error)
      return { success: false, error: error.message }
    }
  }
  
  return {
    // 状态
    token,
    userInfo,
    loginTime,
    lastActiveTime,
    
    // 计算属性
    isLoggedIn,
    isAdmin,
    hasPermission,
    
    // 方法
    setToken,
    setUserInfo,
    setLoginTime,
    updateLastActiveTime,
    login,
    logout,
    checkUserStatus,
    updateUserInfo,
    changePassword,
    resetUser,
    getUserStats
  }
})