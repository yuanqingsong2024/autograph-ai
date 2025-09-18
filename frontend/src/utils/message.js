/**
 * 统一消息提示工具
 */
import { ElMessage, ElMessageBox, ElNotification } from 'element-plus'

// 消息类型枚举
export const MessageType = {
  SUCCESS: 'success',
  WARNING: 'warning',
  INFO: 'info',
  ERROR: 'error'
}

// 基础消息提示
export const message = {
  success: (msg, duration = 3000) => {
    ElMessage({
      message: msg,
      type: MessageType.SUCCESS,
      duration,
      showClose: true
    })
  },
  
  error: (msg, duration = 3000) => {
    ElMessage({
      message: msg,
      type: MessageType.ERROR,
      duration,
      showClose: true
    })
  },
  
  warning: (msg, duration = 3000) => {
    ElMessage({
      message: msg,
      type: MessageType.WARNING,
      duration,
      showClose: true
    })
  },
  
  info: (msg, duration = 3000) => {
    ElMessage({
      message: msg,
      type: MessageType.INFO,
      duration,
      showClose: true
    })
  }
}

// 通知提示
export const notification = {
  success: (title, message, duration = 4500) => {
    ElNotification({
      title,
      message,
      type: MessageType.SUCCESS,
      duration,
      position: 'top-right'
    })
  },
  
  error: (title, message, duration = 4500) => {
    ElNotification({
      title,
      message,
      type: MessageType.ERROR,
      duration,
      position: 'top-right'
    })
  },
  
  warning: (title, message, duration = 4500) => {
    ElNotification({
      title,
      message,
      type: MessageType.WARNING,
      duration,
      position: 'top-right'
    })
  },
  
  info: (title, message, duration = 4500) => {
    ElNotification({
      title,
      message,
      type: MessageType.INFO,
      duration,
      position: 'top-right'
    })
  }
}

// 确认对话框
export const confirm = {
  delete: (message = '确定要删除吗？', title = '删除确认') => {
    return ElMessageBox.confirm(
      message,
      title,
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: MessageType.WARNING,
        center: true
      }
    )
  },
  
  save: (message = '确定要保存吗？', title = '保存确认') => {
    return ElMessageBox.confirm(
      message,
      title,
      {
        confirmButtonText: '保存',
        cancelButtonText: '取消',
        type: MessageType.INFO,
        center: true
      }
    )
  },
  
  custom: (message, title, options = {}) => {
    const defaultOptions = {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: MessageType.WARNING,
      center: true
    }
    
    return ElMessageBox.confirm(
      message,
      title,
      { ...defaultOptions, ...options }
    )
  }
}

// 常用业务消息
export const businessMessage = {
  // 登录相关
  login: {
    success: () => message.success('登录成功'),
    failed: (error = '用户名或密码错误') => message.error(error),
    expired: () => message.warning('登录已过期，请重新登录')
  },
  
  // 保存相关
  save: {
    success: () => message.success('保存成功'),
    failed: (error = '保存失败，请重试') => message.error(error)
  },
  
  // 删除相关
  delete: {
    success: () => message.success('删除成功'),
    failed: (error = '删除失败，请重试') => message.error(error),
    confirm: (name = '此项') => confirm.delete(`确定要删除${name}吗？此操作不可恢复`)
  },
  
  // 网络请求相关
  request: {
    loading: () => message.info('请求中...'),
    success: (msg = '操作成功') => message.success(msg),
    failed: (error = '请求失败，请重试') => message.error(error),
    timeout: () => message.error('请求超时，请检查网络连接')
  },
  
  // 文件操作相关
  file: {
    uploadSuccess: () => message.success('文件上传成功'),
    uploadFailed: (error = '文件上传失败') => message.error(error),
    downloadSuccess: () => message.success('文件下载成功'),
    downloadFailed: (error = '文件下载失败') => message.error(error),
    formatError: () => message.error('文件格式不支持'),
    sizeError: (maxSize = '10MB') => message.error(`文件大小不能超过${maxSize}`)
  },
  
  // 表单验证相关
  form: {
    validateFailed: () => message.error('请检查表单填写是否正确'),
    required: (field) => message.error(`请填写${field}`),
    formatError: (field) => message.error(`${field}格式不正确`)
  },
  
  // 数据操作相关
  data: {
    loadSuccess: () => message.success('数据加载成功'),
    loadFailed: (error = '数据加载失败') => message.error(error),
    noData: () => message.info('暂无数据'),
    refreshSuccess: () => message.success('刷新成功'),
    refreshFailed: (error = '刷新失败') => message.error(error)
  },
  
  // AI生成相关
  ai: {
    generating: () => message.info('AI正在生成内容，请稍候...'),
    generateSuccess: () => message.success('内容生成成功'),
    generateFailed: (error = '生成失败，请重试') => message.error(error),
    optimizing: () => message.info('正在优化内容...'),
    optimizeSuccess: () => message.success('内容优化成功'),
    optimizeFailed: (error = '优化失败，请重试') => message.error(error)
  },
  
  // 发布相关
  publish: {
    success: () => message.success('发布成功'),
    failed: (error = '发布失败，请重试') => message.error(error),
    scheduled: () => message.success('定时发布设置成功'),
    cancelled: () => message.info('发布已取消')
  },
  
  // 连接测试相关
  connection: {
    testing: () => message.info('正在测试连接...'),
    success: () => message.success('连接测试成功'),
    failed: (error = '连接测试失败') => message.error(error)
  }
}

// 错误处理工具
export const handleError = (error, defaultMessage = '操作失败') => {
  console.error('Error:', error)
  
  let errorMessage = defaultMessage
  
  if (error.response) {
    // HTTP错误
    const { status, data } = error.response
    if (data && data.message) {
      errorMessage = data.message
    } else if (data && data.detail) {
      errorMessage = data.detail
    } else {
      switch (status) {
        case 400:
          errorMessage = '请求参数错误'
          break
        case 401:
          errorMessage = '未授权，请重新登录'
          break
        case 403:
          errorMessage = '权限不足'
          break
        case 404:
          errorMessage = '请求的资源不存在'
          break
        case 500:
          errorMessage = '服务器内部错误'
          break
        default:
          errorMessage = `请求失败 (${status})`
      }
    }
  } else if (error.message) {
    errorMessage = error.message
  }
  
  message.error(errorMessage)
  return errorMessage
}

export default {
  message,
  notification,
  confirm,
  businessMessage,
  handleError,
  MessageType
}