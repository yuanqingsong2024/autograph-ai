// Dashboard错误处理器
export class DashboardErrorHandler {
  
  // 安全的Object.assign替代方案
  static safeAssign(target, source) {
    try {
      if (!target || !source) {
        console.warn('safeAssign: target或source为空')
        return target || {}
      }
      
      // 验证source对象的完整性
      if (typeof source !== 'object' || source === null) {
        console.warn('safeAssign: source不是有效对象')
        return target
      }
      
      // 逐个复制属性，避免原型链问题
      for (const [key, value] of Object.entries(source)) {
        if (value !== undefined && value !== null) {
          target[key] = value
        }
      }
      
      return target
    } catch (error) {
      console.error('safeAssign失败:', error)
      return target || {}
    }
  }
  
  // 安全的响应式数据更新
  static safeUpdateReactive(reactiveObj, newData) {
    try {
      if (!reactiveObj || !newData) {
        console.warn('safeUpdateReactive: 参数为空')
        return
      }
      
      // 验证新数据的类型
      const validatedData = this.validateDataTypes(newData)
      
      // 安全地更新每个属性
      for (const [key, value] of Object.entries(validatedData)) {
        if (key in reactiveObj) {
          reactiveObj[key] = value
        }
      }
    } catch (error) {
      console.error('safeUpdateReactive失败:', error)
    }
  }
  
  // 验证数据类型
  static validateDataTypes(data) {
    const validated = {}
    
    for (const [key, value] of Object.entries(data)) {
      try {
        // 处理数字类型
        if (typeof value === 'number' && !isNaN(value)) {
          validated[key] = value
        }
        // 处理字符串数字
        else if (typeof value === 'string' && !isNaN(parseFloat(value))) {
          validated[key] = parseFloat(value)
        }
        // 处理其他有效值
        else if (value !== null && value !== undefined) {
          validated[key] = value
        }
        // 跳过无效值
        else {
          console.warn(`跳过无效值: ${key} = ${value}`)
        }
      } catch (error) {
        console.warn(`验证数据类型失败 (${key}):`, error)
      }
    }
    
    return validated
  }
  
  // 安全的消息显示
  static safeShowMessage(messageApi, type, content) {
    try {
      if (messageApi && typeof messageApi[type] === 'function') {
        messageApi[type](content)
      } else {
        console.log(`[${type.toUpperCase()}] ${content}`)
      }
    } catch (error) {
      console.error('显示消息失败:', error)
      console.log(`[${type.toUpperCase()}] ${content}`)
    }
  }
  
  // 错误边界处理
  static handleError(error, context = '未知') {
    console.error(`[${context}] 错误:`, error)
    
    // 检查是否是Object.create相关错误
    if (error.message && error.message.includes('Object prototype may only be an Object or null')) {
      console.error('检测到Object.create错误，可能的原因:')
      console.error('1. 传递了undefined给Object.create()')
      console.error('2. Vue响应式系统接收到了无效的原型对象')
      console.error('3. 组件实例化过程中的原型链问题')
    }
    
    return {
      error: true,
      message: error.message || '未知错误',
      context
    }
  }
}
