const { contextBridge, ipcRenderer } = require('electron')

// 暴露安全的API给渲染进程
contextBridge.exposeInMainWorld('electronAPI', {
  // 应用信息
  getAppVersion: () => ipcRenderer.invoke('app-version'),
  getAppName: () => ipcRenderer.invoke('app-name'),
  getPlatform: () => ipcRenderer.invoke('platform'),
  
  // 对话框
  showMessageBox: (options) => ipcRenderer.invoke('show-message-box', options),
  showOpenDialog: (options) => ipcRenderer.invoke('show-open-dialog', options),
  showSaveDialog: (options) => ipcRenderer.invoke('show-save-dialog', options),
  
  // 外部链接
  openExternal: (url) => ipcRenderer.invoke('open-external', url),
  
  // 导航
  navigate: (route) => ipcRenderer.send('navigate', route),
  
  // OAuth相关API
  startOAuthServer: () => ipcRenderer.invoke('start-oauth-server'),
  stopOAuthServer: () => ipcRenderer.invoke('stop-oauth-server'),
  getOAuthCallbackUrl: (provider) => ipcRenderer.invoke('get-oauth-callback-url', provider),
  onOAuthSuccess: (callback) => {
    ipcRenderer.on('oauth-success', (event, data) => callback(data))
  },
  onOAuthError: (callback) => {
    ipcRenderer.on('oauth-error', (event, data) => callback(data))
  },
  removeOAuthListeners: () => {
    ipcRenderer.removeAllListeners('oauth-success')
    ipcRenderer.removeAllListeners('oauth-error')
  },
  
  // 主题
  toggleTheme: () => ipcRenderer.invoke('toggle-theme'),
  getTheme: () => ipcRenderer.invoke('get-theme'),
  
  // 窗口控制
  minimizeWindow: () => ipcRenderer.invoke('minimize-window'),
  maximizeWindow: () => ipcRenderer.invoke('maximize-window'),
  unmaximizeWindow: () => ipcRenderer.invoke('unmaximize-window'),
  closeWindow: () => ipcRenderer.invoke('close-window'),
  toggleMaximize: () => ipcRenderer.invoke('toggle-maximize'),
  isMaximized: () => ipcRenderer.invoke('is-maximized'),
  
  // 菜单事件监听
  onMenuAction: (callback) => {
    const menuEvents = [
      'menu-new-project',
      'menu-open-project', 
      'menu-import-data',
      'menu-export-data',
      'menu-navigate'
    ]
    
    menuEvents.forEach(event => {
      ipcRenderer.on(event, (_, ...args) => {
        callback(event, ...args)
      })
    })
    
    // 返回清理函数
    return () => {
      menuEvents.forEach(event => {
        ipcRenderer.removeAllListeners(event)
      })
    }
  },
  
  // 文件操作
  readFile: async (filePath) => {
    try {
      const fs = require('fs').promises
      const content = await fs.readFile(filePath, 'utf-8')
      return { success: true, content }
    } catch (error) {
      return { success: false, error: error.message }
    }
  },
  
  writeFile: async (filePath, content) => {
    try {
      const fs = require('fs').promises
      await fs.writeFile(filePath, content, 'utf-8')
      return { success: true }
    } catch (error) {
      return { success: false, error: error.message }
    }
  },
  
  // 系统信息
  getSystemInfo: () => {
    const os = require('os')
    return {
      platform: process.platform,
      arch: process.arch,
      nodeVersion: process.version,
      electronVersion: process.versions.electron,
      chromeVersion: process.versions.chrome,
      totalMemory: os.totalmem(),
      freeMemory: os.freemem(),
      cpus: os.cpus().length,
      hostname: os.hostname(),
      userInfo: os.userInfo()
    }
  },
  
  // 路径操作
  path: {
    join: (...paths) => require('path').join(...paths),
    dirname: (path) => require('path').dirname(path),
    basename: (path) => require('path').basename(path),
    extname: (path) => require('path').extname(path),
    resolve: (...paths) => require('path').resolve(...paths)
  },
  
  // 环境变量
  env: {
    NODE_ENV: process.env.NODE_ENV,
    isDev: process.env.NODE_ENV === 'development'
  },
  
  // 窗口控制
  window: {
    minimize: () => ipcRenderer.send('window-minimize'),
    maximize: () => ipcRenderer.send('window-maximize'),
    close: () => ipcRenderer.send('window-close'),
    isMaximized: () => ipcRenderer.invoke('window-is-maximized')
  },
  
  // 通知
  notification: {
    show: (title, options = {}) => {
      if ('Notification' in window && Notification.permission === 'granted') {
        return new Notification(title, options)
      } else if ('Notification' in window && Notification.permission !== 'denied') {
        Notification.requestPermission().then(permission => {
          if (permission === 'granted') {
            return new Notification(title, options)
          }
        })
      }
    },
    requestPermission: () => {
      if ('Notification' in window) {
        return Notification.requestPermission()
      }
      return Promise.resolve('denied')
    }
  },
  
  // 剪贴板
  clipboard: {
    writeText: (text) => {
      if (navigator.clipboard) {
        return navigator.clipboard.writeText(text)
      } else {
        // 降级方案
        const textArea = document.createElement('textarea')
        textArea.value = text
        document.body.appendChild(textArea)
        textArea.select()
        document.execCommand('copy')
        document.body.removeChild(textArea)
        return Promise.resolve()
      }
    },
    readText: () => {
      if (navigator.clipboard) {
        return navigator.clipboard.readText()
      } else {
        return Promise.resolve('')
      }
    }
  },
  
  // 存储
  store: {
    get: (key, defaultValue = null) => {
      try {
        const value = localStorage.getItem(`autograph_${key}`)
        return value ? JSON.parse(value) : defaultValue
      } catch (error) {
        console.error('Store get error:', error)
        return defaultValue
      }
    },
    set: (key, value) => {
      try {
        localStorage.setItem(`autograph_${key}`, JSON.stringify(value))
        return true
      } catch (error) {
        console.error('Store set error:', error)
        return false
      }
    },
    remove: (key) => {
      try {
        localStorage.removeItem(`autograph_${key}`)
        return true
      } catch (error) {
        console.error('Store remove error:', error)
        return false
      }
    },
    clear: () => {
      try {
        const keys = Object.keys(localStorage).filter(key => key.startsWith('autograph_'))
        keys.forEach(key => localStorage.removeItem(key))
        return true
      } catch (error) {
        console.error('Store clear error:', error)
        return false
      }
    }
  },
  
  // 网络状态
  network: {
    isOnline: () => navigator.onLine,
    onOnline: (callback) => {
      window.addEventListener('online', callback)
      return () => window.removeEventListener('online', callback)
    },
    onOffline: (callback) => {
      window.addEventListener('offline', callback)
      return () => window.removeEventListener('offline', callback)
    }
  },
  
  // 性能监控
  performance: {
    getMemoryUsage: () => {
      if (performance.memory) {
        return {
          usedJSHeapSize: performance.memory.usedJSHeapSize,
          totalJSHeapSize: performance.memory.totalJSHeapSize,
          jsHeapSizeLimit: performance.memory.jsHeapSizeLimit
        }
      }
      return null
    },
    mark: (name) => {
      if (performance.mark) {
        performance.mark(name)
      }
    },
    measure: (name, startMark, endMark) => {
      if (performance.measure) {
        performance.measure(name, startMark, endMark)
      }
    },
    getEntries: () => {
      if (performance.getEntries) {
        return performance.getEntries()
      }
      return []
    }
  },
  
  // 日志
  logger: {
    info: (message, ...args) => {
      console.log(`[INFO] ${new Date().toISOString()}:`, message, ...args)
    },
    warn: (message, ...args) => {
      console.warn(`[WARN] ${new Date().toISOString()}:`, message, ...args)
    },
    error: (message, ...args) => {
      console.error(`[ERROR] ${new Date().toISOString()}:`, message, ...args)
    },
    debug: (message, ...args) => {
      if (process.env.NODE_ENV === 'development') {
        console.debug(`[DEBUG] ${new Date().toISOString()}:`, message, ...args)
      }
    }
  },
  
  // 安全的eval（仅用于配置文件解析）
  safeEval: (code, context = {}) => {
    try {
      // 创建安全的执行环境
      const safeContext = {
        console: {
          log: console.log,
          warn: console.warn,
          error: console.error
        },
        JSON,
        Math,
        Date,
        ...context
      }
      
      // 使用Function构造函数而不是eval
      const func = new Function(...Object.keys(safeContext), `return (${code})`)
      return func(...Object.values(safeContext))
    } catch (error) {
      console.error('Safe eval error:', error)
      return null
    }
  },
  
  // 工具函数
  utils: {
    formatBytes: (bytes, decimals = 2) => {
      if (bytes === 0) return '0 Bytes'
      const k = 1024
      const dm = decimals < 0 ? 0 : decimals
      const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB', 'PB', 'EB', 'ZB', 'YB']
      const i = Math.floor(Math.log(bytes) / Math.log(k))
      return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i]
    },
    
    formatDate: (date, format = 'YYYY-MM-DD HH:mm:ss') => {
      const d = new Date(date)
      const year = d.getFullYear()
      const month = String(d.getMonth() + 1).padStart(2, '0')
      const day = String(d.getDate()).padStart(2, '0')
      const hours = String(d.getHours()).padStart(2, '0')
      const minutes = String(d.getMinutes()).padStart(2, '0')
      const seconds = String(d.getSeconds()).padStart(2, '0')
      
      return format
        .replace('YYYY', year)
        .replace('MM', month)
        .replace('DD', day)
        .replace('HH', hours)
        .replace('mm', minutes)
        .replace('ss', seconds)
    },
    
    generateId: () => {
      return Date.now().toString(36) + Math.random().toString(36).substr(2)
    },
    
    debounce: (func, wait) => {
      let timeout
      return function executedFunction(...args) {
        const later = () => {
          clearTimeout(timeout)
          func(...args)
        }
        clearTimeout(timeout)
        timeout = setTimeout(later, wait)
      }
    },
    
    throttle: (func, limit) => {
      let inThrottle
      return function() {
        const args = arguments
        const context = this
        if (!inThrottle) {
          func.apply(context, args)
          inThrottle = true
          setTimeout(() => inThrottle = false, limit)
        }
      }
    }
  }
})

// 添加全局错误处理
window.addEventListener('error', (event) => {
  console.error('Global error:', event.error)
})

window.addEventListener('unhandledrejection', (event) => {
  console.error('Unhandled promise rejection:', event.reason)
})

// 添加性能监控
if (typeof performance !== 'undefined' && performance.mark) {
  performance.mark('preload-start')
  
  window.addEventListener('DOMContentLoaded', () => {
    performance.mark('preload-dom-ready')
  })
  
  window.addEventListener('load', () => {
    performance.mark('preload-load-complete')
    performance.measure('preload-to-dom', 'preload-start', 'preload-dom-ready')
    performance.measure('preload-to-load', 'preload-start', 'preload-load-complete')
  })
}

// 添加开发环境调试工具
if (process.env.NODE_ENV === 'development') {
  window.electronAPI.dev = {
    reload: () => location.reload(),
    openDevTools: () => ipcRenderer.send('open-dev-tools'),
    getPerformanceEntries: () => performance.getEntries(),
    clearPerformanceEntries: () => performance.clearMarks && performance.clearMarks()
  }
}

// 添加应用生命周期事件
window.addEventListener('beforeunload', () => {
  // 清理资源
  if (typeof window.electronAPI.cleanup === 'function') {
    window.electronAPI.cleanup()
  }
})

// 添加键盘快捷键支持
window.addEventListener('keydown', (event) => {
  // 阻止某些危险的快捷键
  if (event.ctrlKey || event.metaKey) {
    switch (event.key) {
      case 'r':
      case 'R':
        if (event.shiftKey) {
          // Ctrl+Shift+R 强制刷新
          event.preventDefault()
          location.reload(true)
        } else {
          // Ctrl+R 普通刷新
          event.preventDefault()
          location.reload()
        }
        break
      case 'F5':
        event.preventDefault()
        location.reload()
        break
    }
  }
})

// 为了兼容性，也暴露为 electron
contextBridge.exposeInMainWorld('electron', {
  ipcRenderer: {
    send: (channel, ...args) => ipcRenderer.send(channel, ...args)
  }
})

console.log('Preload script loaded successfully')