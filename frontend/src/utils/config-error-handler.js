/**
 * Config Error Handler
 * API配置模块统一错误处理系统
 * 
 * 提供错误分类、用户友好的错误消息和建议操作
 * Validates: Requirements 6.1, 6.3
 */

import { ElMessage, ElNotification } from 'element-plus'

/**
 * 错误码枚举 - 与后端 ErrorCode 保持一致
 */
export const ErrorCode = {
  // 配置相关错误
  CONFIG_NOT_FOUND: 'CONFIG_NOT_FOUND',
  CONFIG_VALIDATION_FAILED: 'CONFIG_VALIDATION_FAILED',
  CONFIG_SAVE_FAILED: 'CONFIG_SAVE_FAILED',
  CONFIG_DELETE_FAILED: 'CONFIG_DELETE_FAILED',
  
  // API密钥相关错误
  INVALID_API_KEY: 'INVALID_API_KEY',
  API_KEY_REQUIRED: 'API_KEY_REQUIRED',
  API_KEY_EXPIRED: 'API_KEY_EXPIRED',
  
  // 服务相关错误
  SERVICE_NOT_FOUND: 'SERVICE_NOT_FOUND',
  SERVICE_UNAVAILABLE: 'SERVICE_UNAVAILABLE',
  SERVICE_TIMEOUT: 'SERVICE_TIMEOUT',
  
  // 验证相关错误
  VALIDATION_FAILED: 'VALIDATION_FAILED',
  REQUIRED_FIELD_MISSING: 'REQUIRED_FIELD_MISSING',
  INVALID_FIELD_FORMAT: 'INVALID_FIELD_FORMAT',
  
  // 权限相关错误
  UNAUTHORIZED: 'UNAUTHORIZED',
  FORBIDDEN: 'FORBIDDEN',
  
  // 系统相关错误
  DATABASE_ERROR: 'DATABASE_ERROR',
  ENCRYPTION_ERROR: 'ENCRYPTION_ERROR',
  INTERNAL_ERROR: 'INTERNAL_ERROR',
  RATE_LIMIT_EXCEEDED: 'RATE_LIMIT_EXCEEDED',
  
  // 网络相关错误
  NETWORK_ERROR: 'NETWORK_ERROR',
  NETWORK_TIMEOUT: 'NETWORK_TIMEOUT'
}

/**
 * 错误配置映射
 * 每个错误码对应用户友好的消息和建议操作
 */
const ERROR_CONFIG = {
  // 配置相关错误
  [ErrorCode.CONFIG_NOT_FOUND]: {
    title: '配置不存在',
    message: '请求的API配置未找到',
    type: 'warning',
    actions: [
      '检查服务是否已配置',
      '前往设置页面添加配置',
      '刷新页面重试'
    ]
  },
  [ErrorCode.CONFIG_VALIDATION_FAILED]: {
    title: '配置验证失败',
    message: '提交的配置数据不符合要求',
    type: 'warning',
    actions: [
      '检查必填字段是否已填写',
      '确认API密钥格式正确',
      '查看表单中的错误提示'
    ]
  },
  [ErrorCode.CONFIG_SAVE_FAILED]: {
    title: '配置保存失败',
    message: '无法保存API配置',
    type: 'error',
    actions: [
      '检查网络连接',
      '确认输入数据正确',
      '稍后重试',
      '如果问题持续，请联系技术支持'
    ]
  },
  [ErrorCode.CONFIG_DELETE_FAILED]: {
    title: '配置删除失败',
    message: '无法删除API配置',
    type: 'error',
    actions: [
      '检查网络连接',
      '稍后重试',
      '如果问题持续，请联系技术支持'
    ]
  },
  
  // API密钥相关错误
  [ErrorCode.INVALID_API_KEY]: {
    title: 'API密钥无效',
    message: 'API密钥验证失败或格式不正确',
    type: 'error',
    actions: [
      '检查API密钥是否正确',
      '确认API密钥是否已过期',
      '重新从服务提供商获取密钥',
      '更新配置后重试'
    ]
  },
  [ErrorCode.API_KEY_REQUIRED]: {
    title: '缺少API密钥',
    message: '此服务需要提供API密钥',
    type: 'warning',
    actions: [
      '填写API密钥字段',
      '从服务提供商获取API密钥',
      '查看服务配置文档'
    ]
  },
  [ErrorCode.API_KEY_EXPIRED]: {
    title: 'API密钥已过期',
    message: 'API密钥已过期，需要更新',
    type: 'warning',
    actions: [
      '从服务提供商获取新的API密钥',
      '更新配置中的API密钥',
      '检查账户状态'
    ]
  },
  
  // 服务相关错误
  [ErrorCode.SERVICE_NOT_FOUND]: {
    title: '服务不存在',
    message: '请求的服务类型不受支持',
    type: 'error',
    actions: [
      '检查服务名称是否正确',
      '查看支持的服务列表',
      '联系技术支持'
    ]
  },
  [ErrorCode.SERVICE_UNAVAILABLE]: {
    title: '服务不可用',
    message: 'API服务暂时不可用',
    type: 'error',
    actions: [
      '稍后重试',
      '检查服务提供商状态页面',
      '尝试使用其他服务',
      '联系技术支持'
    ]
  },
  [ErrorCode.SERVICE_TIMEOUT]: {
    title: '服务响应超时',
    message: 'API服务响应时间过长',
    type: 'warning',
    actions: [
      '检查网络连接',
      '稍后重试',
      '如果问题持续，可能是服务端问题'
    ]
  },
  
  // 验证相关错误
  [ErrorCode.VALIDATION_FAILED]: {
    title: '验证失败',
    message: '输入数据验证未通过',
    type: 'warning',
    actions: [
      '检查输入数据格式',
      '确认必填字段已填写',
      '查看具体的验证错误信息'
    ]
  },
  [ErrorCode.REQUIRED_FIELD_MISSING]: {
    title: '缺少必填字段',
    message: '请填写所有必填字段',
    type: 'warning',
    actions: [
      '检查表单中标记为必填的字段',
      '填写所有必要信息',
      '确认数据完整性'
    ]
  },
  [ErrorCode.INVALID_FIELD_FORMAT]: {
    title: '字段格式错误',
    message: '输入的数据格式不正确',
    type: 'warning',
    actions: [
      '检查字段格式要求',
      '参考示例格式',
      '修正格式后重试'
    ]
  },
  
  // 权限相关错误
  [ErrorCode.UNAUTHORIZED]: {
    title: '未授权',
    message: '您需要登录才能执行此操作',
    type: 'warning',
    actions: [
      '请先登录',
      '检查登录状态是否过期',
      '刷新页面重新登录'
    ]
  },
  [ErrorCode.FORBIDDEN]: {
    title: '权限不足',
    message: '您没有权限执行此操作',
    type: 'error',
    actions: [
      '联系管理员申请权限',
      '确认账户角色',
      '检查账户状态'
    ]
  },
  
  // 系统相关错误
  [ErrorCode.DATABASE_ERROR]: {
    title: '数据库错误',
    message: '数据库操作失败',
    type: 'error',
    actions: [
      '稍后重试',
      '如果问题持续，请联系技术支持',
      '检查系统状态'
    ]
  },
  [ErrorCode.ENCRYPTION_ERROR]: {
    title: '加密错误',
    message: '数据加密/解密失败',
    type: 'error',
    actions: [
      '稍后重试',
      '如果问题持续，请联系技术支持'
    ]
  },
  [ErrorCode.INTERNAL_ERROR]: {
    title: '系统错误',
    message: '服务器内部错误',
    type: 'error',
    actions: [
      '稍后重试',
      '刷新页面',
      '如果问题持续，请联系技术支持'
    ]
  },
  [ErrorCode.RATE_LIMIT_EXCEEDED]: {
    title: '请求过于频繁',
    message: '请求频率超出限制',
    type: 'warning',
    actions: [
      '等待一段时间后重试',
      '减少请求频率',
      '升级服务套餐'
    ]
  },
  
  // 网络相关错误
  [ErrorCode.NETWORK_ERROR]: {
    title: '网络错误',
    message: '网络连接失败',
    type: 'error',
    actions: [
      '检查网络连接',
      '确认服务器地址正确',
      '稍后重试'
    ]
  },
  [ErrorCode.NETWORK_TIMEOUT]: {
    title: '网络超时',
    message: '网络请求超时',
    type: 'warning',
    actions: [
      '检查网络连接',
      '稍后重试',
      '如果问题持续，可能是服务端问题'
    ]
  }
}

/**
 * 默认错误配置
 */
const DEFAULT_ERROR_CONFIG = {
  title: '操作失败',
  message: '发生未知错误',
  type: 'error',
  actions: [
    '稍后重试',
    '刷新页面',
    '如果问题持续，请联系技术支持'
  ]
}

/**
 * ConfigErrorHandler 类
 * API配置错误处理器
 */
export class ConfigErrorHandler {
  constructor(options = {}) {
    this.debug = options.debug || false
    this.onRetry = options.onRetry || null
  }

  /**
   * 从错误对象中提取错误码
   * @param {Error|Object} error - 错误对象
   * @returns {string|null} 错误码
   */
  extractErrorCode(error) {
    // 从响应数据中提取
    if (error.response?.data?.error_code) {
      return error.response.data.error_code
    }
    
    // 从错误对象直接提取
    if (error.error_code) {
      return error.error_code
    }
    
    // 根据HTTP状态码推断
    if (error.response?.status) {
      const status = error.response.status
      switch (status) {
        case 400:
          return ErrorCode.VALIDATION_FAILED
        case 401:
          return ErrorCode.UNAUTHORIZED
        case 403:
          return ErrorCode.FORBIDDEN
        case 404:
          return ErrorCode.CONFIG_NOT_FOUND
        case 429:
          return ErrorCode.RATE_LIMIT_EXCEEDED
        case 500:
        case 502:
        case 503:
          return ErrorCode.INTERNAL_ERROR
        case 504:
          return ErrorCode.SERVICE_TIMEOUT
      }
    }
    
    // 检查网络错误
    if (this.isNetworkError(error)) {
      if (error.code === 'ECONNABORTED' || error.message?.includes('timeout')) {
        return ErrorCode.NETWORK_TIMEOUT
      }
      return ErrorCode.NETWORK_ERROR
    }
    
    return null
  }

  /**
   * 判断是否是网络错误
   * @param {Error} error - 错误对象
   * @returns {boolean}
   */
  isNetworkError(error) {
    return (
      !error.response &&
      (error.code === 'ERR_NETWORK' ||
        error.code === 'ECONNABORTED' ||
        error.message?.includes('Network Error') ||
        error.message?.includes('network'))
    )
  }

  /**
   * 获取错误配置
   * @param {string} errorCode - 错误码
   * @returns {Object} 错误配置
   */
  getErrorConfig(errorCode) {
    return ERROR_CONFIG[errorCode] || DEFAULT_ERROR_CONFIG
  }

  /**
   * 获取用户友好的错误消息
   * @param {string} errorCode - 错误码
   * @returns {string} 错误消息
   */
  static getAPIErrorMessage(code) {
    const config = ERROR_CONFIG[code]
    return config ? config.message : '未知错误'
  }

  /**
   * 处理错误并显示通知
   * @param {Error|Object} error - 错误对象
   * @param {string} context - 错误上下文
   * @param {Object} options - 选项
   */
  handle(error, context = '', options = {}) {
    const {
      showNotification = true,
      showActions = true,
      onRetry = null,
      silent = false
    } = options

    // 提取错误码
    const errorCode = this.extractErrorCode(error)
    const errorConfig = this.getErrorConfig(errorCode)
    
    // 获取服务端返回的详细消息
    const serverMessage = error.response?.data?.message || error.message
    
    // 构建完整消息
    let fullMessage = errorConfig.message
    if (context) {
      fullMessage = `${context}：${fullMessage}`
    }
    if (serverMessage && serverMessage !== errorConfig.message) {
      fullMessage = serverMessage
    }

    // 记录错误日志
    if (this.debug) {
      console.group(`[ConfigError] ${errorCode || 'UNKNOWN'}`)
      console.error('Error:', error)
      console.error('Context:', context)
      console.error('Config:', errorConfig)
      console.groupEnd()
    }

    // 静默模式不显示通知
    if (silent) {
      return { errorCode, errorConfig, message: fullMessage }
    }

    // 显示错误通知
    if (showNotification) {
      this.showNotification(errorConfig, fullMessage, {
        showActions,
        onRetry: onRetry || this.onRetry
      })
    }

    return { errorCode, errorConfig, message: fullMessage }
  }

  /**
   * 显示错误通知
   * @param {Object} errorConfig - 错误配置
   * @param {string} message - 错误消息
   * @param {Object} options - 选项
   */
  showNotification(errorConfig, message, options = {}) {
    const { showActions = true, onRetry = null } = options

    if (showActions && errorConfig.actions?.length > 0) {
      // 使用通知显示，包含操作建议
      const actionsHtml = errorConfig.actions
        .map((action, index) => `${index + 1}. ${action}`)
        .join('<br>')

      ElNotification({
        title: errorConfig.title,
        dangerouslyUseHTMLString: true,
        message: `
          <div style="margin-bottom: 10px;">${message}</div>
          <div style="margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--el-border-color-lighter);">
            <strong>建议操作：</strong><br>
            <div style="margin-top: 5px; font-size: 12px; line-height: 1.6; color: var(--el-text-color-secondary);">
              ${actionsHtml}
            </div>
          </div>
          ${onRetry ? `
            <div style="margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--el-border-color-lighter);">
              <button 
                class="el-button el-button--primary el-button--small" 
                onclick="window.__configErrorRetry && window.__configErrorRetry()"
                style="width: 100%;"
              >
                重试
              </button>
            </div>
          ` : ''}
        `,
        type: errorConfig.type,
        duration: this.getDuration(errorConfig.type),
        position: 'top-right',
        customClass: 'config-error-notification'
      })

      // 设置重试回调
      if (onRetry) {
        window.__configErrorRetry = onRetry
      }
    } else {
      // 简单消息提示
      ElMessage({
        message,
        type: errorConfig.type,
        duration: this.getDuration(errorConfig.type),
        showClose: true
      })
    }
  }

  /**
   * 获取通知显示时长
   * @param {string} type - 通知类型
   * @returns {number} 显示时长（毫秒）
   */
  getDuration(type) {
    const durationMap = {
      success: 3000,
      warning: 6000,
      error: 8000,
      info: 4000
    }
    return durationMap[type] || 5000
  }

  /**
   * 显示成功消息
   * @param {string} message - 成功消息
   * @param {Object} options - 选项
   */
  static showSuccess(message, options = {}) {
    const { duration = 3000, showClose = true } = options
    ElMessage({
      message,
      type: 'success',
      duration,
      showClose
    })
  }

  /**
   * 显示警告消息
   * @param {string} message - 警告消息
   * @param {Array} actions - 建议操作
   */
  static showWarning(message, actions = []) {
    if (actions.length > 0) {
      const actionsHtml = actions
        .map((action, index) => `${index + 1}. ${action}`)
        .join('<br>')

      ElNotification({
        title: '注意',
        dangerouslyUseHTMLString: true,
        message: `
          <div style="margin-bottom: 10px;">${message}</div>
          <div style="margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--el-border-color-lighter);">
            <strong>建议：</strong><br>
            <div style="margin-top: 5px; font-size: 12px; line-height: 1.6;">
              ${actionsHtml}
            </div>
          </div>
        `,
        type: 'warning',
        duration: 6000,
        position: 'top-right'
      })
    } else {
      ElMessage({
        message,
        type: 'warning',
        duration: 4000,
        showClose: true
      })
    }
  }

  /**
   * 高亮显示表单错误字段
   * @param {Object} errors - 错误对象 { field: message }
   * @param {Object} formRef - 表单引用
   */
  static highlightFormErrors(errors, formRef = null) {
    if (!errors || Object.keys(errors).length === 0) {
      return
    }

    // 构建错误消息
    const errorMessages = Object.entries(errors)
      .map(([field, message]) => `• ${field}: ${message}`)
      .join('<br>')

    ElNotification({
      title: '表单验证失败',
      dangerouslyUseHTMLString: true,
      message: `
        <div style="margin-bottom: 10px;">请检查以下字段：</div>
        <div style="font-size: 12px; line-height: 1.6; color: var(--el-color-danger);">
          ${errorMessages}
        </div>
      `,
      type: 'warning',
      duration: 8000,
      position: 'top-right'
    })

    // 如果提供了表单引用，滚动到第一个错误字段
    if (formRef && typeof formRef.scrollToField === 'function') {
      const firstErrorField = Object.keys(errors)[0]
      formRef.scrollToField(firstErrorField)
    }
  }
}

/**
 * 创建默认错误处理器实例
 */
export const configErrorHandler = new ConfigErrorHandler({
  debug: import.meta.env.DEV
})

/**
 * 便捷方法：处理配置错误
 * @param {Error} error - 错误对象
 * @param {string} context - 上下文
 * @param {Object} options - 选项
 */
export function handleConfigError(error, context = '', options = {}) {
  return configErrorHandler.handle(error, context, options)
}

/**
 * 便捷方法：显示配置成功消息
 * @param {string} message - 成功消息
 * @param {Object} options - 选项
 */
export function showConfigSuccess(message, options = {}) {
  ConfigErrorHandler.showSuccess(message, options)
}

/**
 * 便捷方法：显示配置警告消息
 * @param {string} message - 警告消息
 * @param {Array} actions - 建议操作
 */
export function showConfigWarning(message, actions = []) {
  ConfigErrorHandler.showWarning(message, actions)
}

/**
 * 便捷方法：高亮表单错误
 * @param {Object} errors - 错误对象
 * @param {Object} formRef - 表单引用
 */
export function highlightFormErrors(errors, formRef = null) {
  ConfigErrorHandler.highlightFormErrors(errors, formRef)
}

export default {
  ErrorCode,
  ConfigErrorHandler,
  configErrorHandler,
  handleConfigError,
  showConfigSuccess,
  showConfigWarning,
  highlightFormErrors
}
