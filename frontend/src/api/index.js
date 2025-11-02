import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { useAppStore } from '@/stores/app'
import router from '@/router'
import { apiConfig } from '@/config/api'

// 全局认证状态管理
let isLoggingOut = false // 防止重复登出
let authErrorShown = false // 防止重复显示认证错误

// 创建axios实例
const service = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 🎯 为AI生成创建专用的长超时实例
const aiService = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 120000, // 2分钟超时，适合AI生成
  headers: {
    'Content-Type': 'application/json'
  }
})

// 为AI服务添加相同的拦截器
aiService.interceptors.request.use(
  config => {
    const userStore = useUserStore()
    const appStore = useAppStore()
    
    // 添加token
    if (userStore.token) {
      config.headers.Authorization = `Bearer ${userStore.token}`
    }
    
    // 显示加载状态
    if (config.showLoading !== false) {
      appStore.setGlobalLoading(true)
    }
    
    // 更新用户最后活跃时间
    userStore.updateLastActiveTime()
    
    return config
  },
  error => {
    const appStore = useAppStore()
    appStore.setGlobalLoading(false)
    console.error('AI服务请求错误:', error)
    return Promise.reject(error)
  }
)

aiService.interceptors.response.use(
  response => {
    const appStore = useAppStore()
    appStore.setGlobalLoading(false)
    
    const { data } = response
    
    // 检查响应状态
    if (data.success === false) {
      ElMessage.error(data.message || '请求失败')
      return Promise.reject(new Error(data.message || '请求失败'))
    }
    
    return data
  },
  error => {
    const appStore = useAppStore()
    const userStore = useUserStore()
    appStore.setGlobalLoading(false)
    
    let message = '网络错误'
    let shouldShowMessage = true
    
    if (error.response) {
      const { status, data } = error.response
      
      switch (status) {
        case 401:
          if (!isLoggingOut && !authErrorShown) {
            authErrorShown = true
            isLoggingOut = true
            
            message = '登录已过期，请重新登录'
            ElMessage.error(message)
            
            userStore.logout().finally(() => {
              router.push('/login')
              setTimeout(() => {
                isLoggingOut = false
                authErrorShown = false
              }, 1000)
            })
          }
          shouldShowMessage = false
          break
        case 403:
          message = '拒绝访问'
          break
        case 404:
          message = '请求的资源不存在'
          break
        case 422:
          if (data?.detail && Array.isArray(data.detail)) {
            const errorMessages = data.detail.map(err => {
              if (err.type === 'missing') {
                return `字段 ${err.loc?.join('.') || '未知'} 缺失`
              }
              return err.msg || '验证错误'
            })
            message = `数据验证失败: ${errorMessages.join(', ')}`
          } else if (data?.detail) {
            message = `数据验证失败: ${data.detail}`
          } else {
            message = '数据验证失败'
          }
          break
        case 500:
          message = '服务器内部错误'
          break
        default:
          message = data?.message || data?.detail || `请求失败 (${status})`
      }
    } else if (error.code === 'ECONNABORTED') {
      message = 'AI生成超时，请稍后重试'
    } else if (error.message === 'Network Error') {
      message = '网络连接失败'
    }
    
    if (shouldShowMessage) {
      ElMessage.error(message)
    }
    
    console.error('AI服务响应错误:', error)
    return Promise.reject(error)
  }
)

// 请求拦截器
service.interceptors.request.use(
  config => {
    const userStore = useUserStore()
    const appStore = useAppStore()
    
    // 添加token
    if (userStore.token) {
      config.headers.Authorization = `Bearer ${userStore.token}`
    }
    
    // 显示加载状态
    if (config.showLoading !== false) {
      appStore.setGlobalLoading(true)
    }
    
    // 更新用户最后活跃时间
    userStore.updateLastActiveTime()
    
    return config
  },
  error => {
    const appStore = useAppStore()
    appStore.setGlobalLoading(false)
    console.error('请求错误:', error)
    return Promise.reject(error)
  }
)

// 响应拦截器
service.interceptors.response.use(
  response => {
    const appStore = useAppStore()
    appStore.setGlobalLoading(false)
    
    const { data } = response
    
    // 检查响应状态
    if (data.success === false) {
      ElMessage.error(data.message || '请求失败')
      return Promise.reject(new Error(data.message || '请求失败'))
    }
    
    return data
  },
  error => {
    const appStore = useAppStore()
    const userStore = useUserStore()
    appStore.setGlobalLoading(false)
    
    let message = '网络错误'
    let shouldShowMessage = true // 控制是否显示错误消息
    
    if (error.response) {
      const { status, data } = error.response
      
      switch (status) {
        case 401:
          // 处理认证失败，确保只提示一次
          if (!isLoggingOut && !authErrorShown) {
            authErrorShown = true
            isLoggingOut = true
            
            message = '登录已过期，请重新登录'
            ElMessage.error(message)
            
            // 执行登出操作
            userStore.logout().finally(() => {
              // 跳转到登录页面
              router.push('/login')
              
              // 重置状态，允许下次认证失败时再次提示
              setTimeout(() => {
                isLoggingOut = false
                authErrorShown = false
              }, 1000) // 1秒后重置状态
            })
          }
          // 如果已经在处理认证失败，不再显示错误消息
          shouldShowMessage = false
          break
        case 403:
          message = '拒绝访问'
          break
        case 404:
          message = '请求的资源不存在'
          break
        case 422:
          // Pydantic验证错误，提取详细错误信息
          if (data?.detail && Array.isArray(data.detail)) {
            const errorMessages = data.detail.map(err => {
              if (err.type === 'missing') {
                return `字段 ${err.loc?.join('.') || '未知'} 缺失`
              }
              return err.msg || '验证错误'
            })
            message = `数据验证失败: ${errorMessages.join(', ')}`
          } else if (data?.detail) {
            message = `数据验证失败: ${data.detail}`
          } else {
            message = '数据验证失败'
          }
          break
        case 500:
          message = '服务器内部错误'
          break
        default:
          message = data?.message || data?.detail || `请求失败 (${status})`
      }
    } else if (error.code === 'ECONNABORTED') {
      message = '请求超时'
    } else if (error.message === 'Network Error') {
      message = '网络连接失败'
    }
    
    // 只有在需要显示消息时才显示
    if (shouldShowMessage) {
      ElMessage.error(message)
    }
    
    console.error('响应错误:', error)
    return Promise.reject(error)
  }
)

// API方法
const api = {
  // 数据采集相关
  dataCollection: {
    // 健康检查
    health: () => service.get('/data-collection/health'),
    
    // 执行数据采集
    collect: (params) => {
      // 转换前端参数格式为后端期望的格式
      const backendParams = {
        platforms: params.platforms || ['weibo'], // 支持多平台
        keywords: params.keywords ? params.keywords.split(',').map(k => k.trim()).filter(k => k) : [], // 将字符串转为数组
        max_count: params.count || 20, // 重命名为max_count
        date_range: params.dateRange || null // 可选的日期范围
      }
      return service.post('/data-collection/collect', backendParams)
    },
    
    // 获取采集数据列表
    getList: (params) => service.get('/data-collection/list', { params }),
    
    // 获取数据详情
    getDetail: (id) => service.get(`/data-collection/${id}`),
    
    // 删除数据
    delete: (id) => service.delete(`/data-collection/${id}`),
    
    // 下载数据
    download: (id) => service.get(`/data-collection/${id}/download`, { responseType: 'blob' }),
    
    // 从自定义URL采集
    collectFromUrl: (params) => service.post('/data-collection/custom-url', params),
    
    // 获取支持的平台
    getPlatforms: () => service.get('/data-collection/platforms/list')
  },
  
  // 通知消息相关
  notification: {
    // 获取当前用户的通知消息列表
    getList: (params) => service.get('/notifications', { params }),
    
    // 获取通知消息详情
    getDetail: (id) => service.get(`/notifications/${id}`),
    
    // 标记消息为已读
    markAsRead: (id) => service.put(`/notifications/${id}/read`),
    
    // 标记所有消息为已读
    markAllAsRead: () => service.put('/notifications/read-all'),
    
    // 清空所有通知
    clearAll: () => service.delete('/notifications/clear-all'),
    
    // 删除消息
    delete: (id) => service.delete(`/notifications/${id}`)
  },
  
  // 用户统计数据相关
  statistics: {
    // 获取用户数据统计
    getUserStats: () => service.get('/statistics/user'),
    // 获取增长率统计
    getGrowthStats: () => service.get('/statistics/growth')
  },
  
  // AI生成相关
  aiGeneration: {
    // 健康检查
    health: () => service.get('/ai-generation/health'),
    
    // 生成标题
    generateTitle: (params) => aiService.post('/ai-generation/generate-title', params),
    
    // 🎯 关键修复：生成内容使用长超时服务
    generateContent: (params) => aiService.post('/ai-generation/generate-content', params),
    
    // 优化内容
    optimizeContent: (params) => aiService.post('/ai-generation/optimize-content', params),
    
    // 生成摘要
    generateSummary: (params) => aiService.post('/ai-generation/generate-summary', params),
    
    // 获取生成内容列表
    getList: (params) => service.get('/ai-generation/list', { params }),
    
    // 获取内容详情
    getDetail: (id) => service.get(`/ai-generation/${id}`),
    
    // 删除内容
    delete: (id) => service.delete(`/ai-generation/${id}`),
    
    // 获取写作风格
    getStyles: () => service.get('/ai-generation/config/styles'),
    
    // 获取内容类型
    getTypes: () => service.get('/ai-generation/config/types')
  },
  
  // 内容发布相关
  publishing: {
    // 健康检查
    health: () => service.get('/publishing/health'),
    
    // 发布内容
    publish: (params) => service.post('/publishing/publish', params),
    
    // 批量发布
    batchPublish: (params) => service.post('/publishing/batch-publish', params),
    
    // 获取发布记录列表
    getList: (params) => service.get('/publishing/list', { params }),
    
    // 获取发布记录详情
    getDetail: (id) => service.get(`/publishing/${id}`),
    
    // 删除发布记录
    delete: (id) => service.delete(`/publishing/delete/${id}`),
    
    // 删除发布记录（别名方法）
    deleteRecord: (id) => service.delete(`/publishing/delete/${id}`),
    
    // 获取支持的平台
    getPlatforms: () => service.get('/publishing/platforms/list'),
    
    // 获取发布统计
    getStats: () => service.get('/publishing/stats/overview')
  },
  
  // 系统配置相关
  config: {
    // 健康检查
    health: () => service.get('/configs/health'),
    
    // 获取配置列表
    getList: (params) => service.get('/configs', { params }),
    
    // 获取指定类型的配置
    get: (configType) => service.get(`/configs/${configType}`),
    
    // 创建/更新配置
    save: (params) => service.post('/configs', params),
    
    // 按类型保存配置
    saveByType: (configType, params) => service.post(`/configs/saveByType/${configType}`, params),
    
    // 测试配置
    test: (configType) => (params) => service.post(`/configs/test/${configType}`, params),
    
    // 删除配置
    delete: (configType) => service.delete(`/configs/${configType}`),
    
    // 获取系统信息
    getSystemInfo: () => service.get('/configs/system-info'),
    
    // 获取数据库统计
    getDbStats: () => service.get('/configs/db-stats'),
    
    // 获取配置类型
    getTypes: () => service.get('/configs/types'),
    
    // 备份配置
    backup: () => service.post('/configs/backup'),
    
    // 恢复配置
    restore: (params) => service.post('/configs/restore', params),
    
    // 获取版本信息
    getVersion: () => service.get('/configs/version')
  },
  
  // 用户相关（如果需要）
  user: {
    // 登录
    login: (params) => service.post('/auth/login', params),
    
    // 登出
    logout: () => service.post('/auth/logout'),
    
    // 获取用户信息
    getInfo: () => service.get('/auth/user-info'),
    
    // 更新用户信息
    updateInfo: (params) => service.put('/auth/user-info', params),
    
    // 修改密码
    changePassword: (params) => service.post('/auth/change-password', params),
    
    // 验证token
    verifyToken: () => service.get('/auth/verify-token')
  }
}

// 导出api对象作为默认导出
export default api

// 同时也导出service供其他地方使用
export { service }

// 导出常用方法
export const request = {
  get: (url, config) => service.get(url, config),
  post: (url, data, config) => service.post(url, data, config),
  put: (url, data, config) => service.put(url, data, config),
  delete: (url, config) => service.delete(url, config),
  patch: (url, data, config) => service.patch(url, data, config)
}

// 文件上传方法
export const uploadFile = (file, folder = null, onProgress) => {
  const formData = new FormData()
  formData.append('file', file)
  if (folder) {
    formData.append('folder', folder)
  }
  
  return service.post(apiConfig.file.upload, formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    onUploadProgress: (progressEvent) => {
      if (onProgress && progressEvent.total) {
        const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total)
        onProgress(progress)
      }
    }
  })
}

// 批量文件上传方法
export const uploadMultipleFiles = (files, folder = null, onProgress) => {
  const formData = new FormData()
  files.forEach(file => {
    formData.append('files', file)
  })
  if (folder) {
    formData.append('folder', folder)
  }
  
  return service.post(apiConfig.file.uploadMultiple, formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    onUploadProgress: (progressEvent) => {
      if (onProgress && progressEvent.total) {
        const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total)
        onProgress(progress)
      }
    }
  })
}

// 下载文件方法
export const downloadFile = (objectName, filename) => {
  return service.get(`${apiConfig.file.download}/${objectName}`, {
    responseType: 'blob'
  }).then(response => {
    const blob = new Blob([response.data])
    const downloadUrl = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = downloadUrl
    link.download = filename || objectName.split('/').pop() || 'download'
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(downloadUrl)
  })
}

// 删除文件方法
export const deleteFile = (objectName) => {
  return service.delete(`${apiConfig.file.delete}/${objectName}`)
}

// 获取文件列表方法
export const getFileList = (prefix = '', limit = 100, offset = 0) => {
  return service.get(apiConfig.file.list, {
    params: { prefix, limit, offset }
  })
}

// 获取文件信息方法
export const getFileInfo = (objectName) => {
  return service.get(`${apiConfig.file.info}/${objectName}`)
}

// 生成预签名URL方法
export const generatePresignedUrl = (objectName, expires = 3600) => {
  return service.get(`${apiConfig.file.presignedUrl}/${objectName}`, {
    params: { expires }
  })
}