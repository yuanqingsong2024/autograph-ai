/**
 * 平板设备优化工具 - Tablet Optimization Utilities
 * 为发布页面提供平板设备专用的布局和交互优化
 */

import { globalDeviceDetector } from './mobile-optimization.js'

// 平板设备配置
const TABLET_CONFIG = {
  // 屏幕尺寸范围
  minWidth: 769,
  maxWidth: 1024,
  
  // 布局配置
  layout: {
    // 网格系统
    cardColumns: 2,
    statsColumns: 2,
    platformColumns: 2,
    
    // 间距设置
    padding: '20px',
    margin: '16px',
    gap: '20px',
    
    // 组件尺寸
    cardMinHeight: '200px',
    buttonHeight: '40px',
    inputHeight: '40px',
    
    // 字体大小
    fontSize: {
      xs: '12px',
      sm: '14px',
      md: '16px',
      lg: '18px',
      xl: '20px',
      xxl: '24px'
    }
  },
  
  // 交互配置
  interaction: {
    // 触摸目标大小
    touchTargetSize: 40,
    
    // 悬停效果
    enableHover: true,
    
    // 手势支持
    enableGestures: true,
    
    // 滚动优化
    enableSmoothScroll: true
  },
  
  // 导航配置
  navigation: {
    // 侧边栏模式
    sidebarMode: 'overlay', // 'overlay' | 'push' | 'fixed'
    
    // 底部导航
    bottomNavigation: false,
    
    // 标签页模式
    tabMode: 'horizontal' // 'horizontal' | 'vertical'
  }
}

// 平板设备管理器
export class TabletOptimizationManager {
  constructor() {
    this.isTabletDevice = false
    this.orientation = 'portrait'
    this.currentConfig = { ...TABLET_CONFIG }
    this.adaptiveElements = new Map()
    
    this.init()
  }
  
  // 初始化
  init() {
    this.detectTabletDevice()
    this.setupEventListeners()
    this.applyTabletOptimizations()
  }
  
  // 检测平板设备
  detectTabletDevice() {
    const screenWidth = window.innerWidth
    const screenHeight = window.innerHeight
    
    this.isTabletDevice = screenWidth >= TABLET_CONFIG.minWidth && 
                         screenWidth <= TABLET_CONFIG.maxWidth
    
    this.orientation = screenWidth > screenHeight ? 'landscape' : 'portrait'
    
    // 更新设备信息
    this.updateDeviceInfo()
  }
  
  // 设置事件监听器
  setupEventListeners() {
    // 窗口大小变化
    window.addEventListener('resize', this.handleResize.bind(this))
    
    // 设备方向变化
    window.addEventListener('orientationchange', this.handleOrientationChange.bind(this))
    
    // 设备变化事件
    window.addEventListener('devicechange', this.handleDeviceChange.bind(this))
  }
  
  // 处理窗口大小变化
  handleResize() {
    const wasTablet = this.isTabletDevice
    this.detectTabletDevice()
    
    if (wasTablet !== this.isTabletDevice) {
      this.applyTabletOptimizations()
    } else if (this.isTabletDevice) {
      this.adjustForOrientation()
    }
  }
  
  // 处理设备方向变化
  handleOrientationChange() {
    setTimeout(() => {
      this.detectTabletDevice()
      this.adjustForOrientation()
    }, 100)
  }
  
  // 处理设备变化
  handleDeviceChange(event) {
    if (event.detail.deviceType === 'tablet') {
      this.applyTabletOptimizations()
    }
  }
  
  // 应用平板优化
  applyTabletOptimizations() {
    if (!this.isTabletDevice) {
      this.removeTabletOptimizations()
      return
    }
    
    // 应用布局优化
    this.applyLayoutOptimizations()
    
    // 应用交互优化
    this.applyInteractionOptimizations()
    
    // 应用导航优化
    this.applyNavigationOptimizations()
    
    // 更新CSS变量
    this.updateCSSVariables()
    
    // 添加平板设备类名
    document.body.classList.add('tablet-device')
    document.body.classList.add(`tablet-${this.orientation}`)
  }
  
  // 移除平板优化
  removeTabletOptimizations() {
    document.body.classList.remove('tablet-device', 'tablet-portrait', 'tablet-landscape')
  }
  
  // 应用布局优化
  applyLayoutOptimizations() {
    // 卡片网格布局
    this.optimizeCardGrids()
    
    // 统计卡片布局
    this.optimizeStatsCards()
    
    // 平台卡片布局
    this.optimizePlatformCards()
    
    // 表格布局
    this.optimizeTableLayout()
    
    // 表单布局
    this.optimizeFormLayout()
  }
  
  // 优化卡片网格
  optimizeCardGrids() {
    const cardGrids = document.querySelectorAll('.card-grid, .content-grid')
    
    cardGrids.forEach(grid => {
      grid.style.gridTemplateColumns = `repeat(${this.currentConfig.layout.cardColumns}, 1fr)`
      grid.style.gap = this.currentConfig.layout.gap
      grid.style.padding = this.currentConfig.layout.padding
    })
  }
  
  // 优化统计卡片
  optimizeStatsCards() {
    const statsGrid = document.querySelector('.publishing-stats-grid')
    if (statsGrid) {
      if (this.orientation === 'landscape') {
        statsGrid.style.gridTemplateColumns = 'repeat(4, 1fr)'
      } else {
        statsGrid.style.gridTemplateColumns = `repeat(${this.currentConfig.layout.statsColumns}, 1fr)`
      }
      statsGrid.style.gap = this.currentConfig.layout.gap
    }
    
    // 调整统计卡片内部布局
    const statCards = document.querySelectorAll('.publishing-stat-card')
    statCards.forEach(card => {
      card.style.minHeight = this.currentConfig.layout.cardMinHeight
      card.style.padding = this.currentConfig.layout.padding
    })
  }
  
  // 优化平台卡片
  optimizePlatformCards() {
    const platformGrid = document.querySelector('.publishing-platforms-grid')
    if (platformGrid) {
      platformGrid.style.gridTemplateColumns = `repeat(${this.currentConfig.layout.platformColumns}, 1fr)`
      platformGrid.style.gap = this.currentConfig.layout.gap
      platformGrid.style.padding = this.currentConfig.layout.padding
    }
    
    // 调整平台卡片内部布局
    const platformCards = document.querySelectorAll('.publishing-platform-card')
    platformCards.forEach(card => {
      card.style.minHeight = this.currentConfig.layout.cardMinHeight
      card.style.padding = this.currentConfig.layout.padding
      
      // 调整图标大小
      const icon = card.querySelector('.publishing-platform-icon')
      if (icon) {
        icon.style.fontSize = this.currentConfig.layout.fontSize.xl
      }
    })
  }
  
  // 优化表格布局
  optimizeTableLayout() {
    const tables = document.querySelectorAll('.el-table')
    
    tables.forEach(table => {
      // 平板设备通常不需要横向滚动
      table.style.overflowX = 'visible'
      table.classList.remove('mobile-scrollable')
      
      // 调整表格单元格大小
      const cells = table.querySelectorAll('.el-table__cell')
      cells.forEach(cell => {
        cell.style.padding = '12px 16px'
        cell.style.fontSize = this.currentConfig.layout.fontSize.sm
      })
    })
  }
  
  // 优化表单布局
  optimizeFormLayout() {
    const forms = document.querySelectorAll('.el-form')
    
    forms.forEach(form => {
      const formItems = form.querySelectorAll('.el-form-item')
      
      formItems.forEach(item => {
        // 平板设备使用水平布局
        item.classList.remove('stack-labels')
        
        // 调整标签宽度
        const label = item.querySelector('.el-form-item__label')
        if (label) {
          label.style.width = '140px'
        }
        
        // 调整输入框大小
        const inputs = item.querySelectorAll('.el-input, .el-select, .el-textarea')
        inputs.forEach(input => {
          input.style.minHeight = this.currentConfig.layout.inputHeight
          input.classList.remove('large-input')
        })
      })
    })
  }
  
  // 应用交互优化
  applyInteractionOptimizations() {
    // 设置触摸目标大小
    this.optimizeTouchTargets()
    
    // 启用悬停效果
    this.enableHoverEffects()
    
    // 优化手势支持
    this.optimizeGestureSupport()
    
    // 优化滚动体验
    this.optimizeScrolling()
  }
  
  // 优化触摸目标
  optimizeTouchTargets() {
    const touchTargets = document.querySelectorAll('.el-button, .touch-target')
    
    touchTargets.forEach(target => {
      target.style.minHeight = `${this.currentConfig.interaction.touchTargetSize}px`
      target.style.minWidth = `${this.currentConfig.interaction.touchTargetSize}px`
    })
  }
  
  // 启用悬停效果
  enableHoverEffects() {
    if (this.currentConfig.interaction.enableHover) {
      document.body.classList.add('enable-hover-effects')
    } else {
      document.body.classList.remove('enable-hover-effects')
    }
  }
  
  // 优化手势支持
  optimizeGestureSupport() {
    if (this.currentConfig.interaction.enableGestures) {
      this.setupTabletGestures()
    }
  }
  
  // 设置平板手势
  setupTabletGestures() {
    // 双指缩放支持
    this.setupPinchZoom()
    
    // 三指滑动支持
    this.setupThreeFingerSwipe()
    
    // 长按支持
    this.setupLongPress()
  }
  
  // 设置双指缩放
  setupPinchZoom() {
    let initialDistance = 0
    let initialScale = 1
    
    document.addEventListener('touchstart', (e) => {
      if (e.touches.length === 2) {
        initialDistance = this.getDistance(e.touches[0], e.touches[1])
        initialScale = this.getCurrentScale()
      }
    })
    
    document.addEventListener('touchmove', (e) => {
      if (e.touches.length === 2) {
        e.preventDefault()
        const currentDistance = this.getDistance(e.touches[0], e.touches[1])
        const scale = (currentDistance / initialDistance) * initialScale
        
        // 限制缩放范围
        const clampedScale = Math.max(0.8, Math.min(1.5, scale))
        this.applyScale(clampedScale)
      }
    })
  }
  
  // 设置三指滑动
  setupThreeFingerSwipe() {
    let startY = 0
    
    document.addEventListener('touchstart', (e) => {
      if (e.touches.length === 3) {
        startY = e.touches[0].clientY
      }
    })
    
    document.addEventListener('touchend', (e) => {
      if (e.changedTouches.length === 3) {
        const endY = e.changedTouches[0].clientY
        const deltaY = endY - startY
        
        if (Math.abs(deltaY) > 50) {
          if (deltaY > 0) {
            this.handleThreeFingerSwipeDown()
          } else {
            this.handleThreeFingerSwipeUp()
          }
        }
      }
    })
  }
  
  // 设置长按
  setupLongPress() {
    let longPressTimer = null
    let startPos = { x: 0, y: 0 }
    
    document.addEventListener('touchstart', (e) => {
      if (e.touches.length === 1) {
        startPos = { x: e.touches[0].clientX, y: e.touches[0].clientY }
        
        longPressTimer = setTimeout(() => {
          this.handleLongPress(e.target, e.touches[0])
        }, 500)
      }
    })
    
    document.addEventListener('touchmove', (e) => {
      if (longPressTimer) {
        const currentPos = { x: e.touches[0].clientX, y: e.touches[0].clientY }
        const distance = Math.sqrt(
          Math.pow(currentPos.x - startPos.x, 2) + 
          Math.pow(currentPos.y - startPos.y, 2)
        )
        
        if (distance > 10) {
          clearTimeout(longPressTimer)
          longPressTimer = null
        }
      }
    })
    
    document.addEventListener('touchend', () => {
      if (longPressTimer) {
        clearTimeout(longPressTimer)
        longPressTimer = null
      }
    })
  }
  
  // 优化滚动
  optimizeScrolling() {
    if (this.currentConfig.interaction.enableSmoothScroll) {
      document.documentElement.style.scrollBehavior = 'smooth'
      
      // 优化滚动性能
      const scrollableElements = document.querySelectorAll('.scrollable, .el-table__body-wrapper')
      scrollableElements.forEach(element => {
        element.style.webkitOverflowScrolling = 'touch'
        element.style.overscrollBehavior = 'contain'
      })
    }
  }
  
  // 应用导航优化
  applyNavigationOptimizations() {
    // 根据方向调整导航
    if (this.orientation === 'landscape') {
      this.setupLandscapeNavigation()
    } else {
      this.setupPortraitNavigation()
    }
  }
  
  // 设置横屏导航
  setupLandscapeNavigation() {
    // 横屏时可以使用侧边栏
    const sidebar = document.querySelector('.sidebar')
    if (sidebar) {
      sidebar.classList.add('tablet-landscape-sidebar')
    }
  }
  
  // 设置竖屏导航
  setupPortraitNavigation() {
    // 竖屏时使用顶部导航
    const sidebar = document.querySelector('.sidebar')
    if (sidebar) {
      sidebar.classList.remove('tablet-landscape-sidebar')
    }
  }
  
  // 根据方向调整
  adjustForOrientation() {
    document.body.classList.remove('tablet-portrait', 'tablet-landscape')
    document.body.classList.add(`tablet-${this.orientation}`)
    
    // 重新应用布局
    this.applyLayoutOptimizations()
    this.applyNavigationOptimizations()
  }
  
  // 更新CSS变量
  updateCSSVariables() {
    const root = document.documentElement
    const config = this.currentConfig.layout
    
    // 布局变量
    root.style.setProperty('--tablet-padding', config.padding)
    root.style.setProperty('--tablet-margin', config.margin)
    root.style.setProperty('--tablet-gap', config.gap)
    
    // 组件尺寸变量
    root.style.setProperty('--tablet-card-min-height', config.cardMinHeight)
    root.style.setProperty('--tablet-button-height', config.buttonHeight)
    root.style.setProperty('--tablet-input-height', config.inputHeight)
    
    // 字体大小变量
    Object.keys(config.fontSize).forEach(size => {
      root.style.setProperty(`--tablet-font-${size}`, config.fontSize[size])
    })
    
    // 交互变量
    root.style.setProperty('--tablet-touch-target-size', `${this.currentConfig.interaction.touchTargetSize}px`)
  }
  
  // 更新设备信息
  updateDeviceInfo() {
    const root = document.documentElement
    root.style.setProperty('--is-tablet', this.isTabletDevice ? '1' : '0')
    root.style.setProperty('--tablet-orientation', this.orientation)
  }
  
  // 工具方法
  getDistance(touch1, touch2) {
    const dx = touch1.clientX - touch2.clientX
    const dy = touch1.clientY - touch2.clientY
    return Math.sqrt(dx * dx + dy * dy)
  }
  
  getCurrentScale() {
    const transform = document.body.style.transform
    const match = transform.match(/scale\(([^)]+)\)/)
    return match ? parseFloat(match[1]) : 1
  }
  
  applyScale(scale) {
    document.body.style.transform = `scale(${scale})`
  }
  
  handleThreeFingerSwipeUp() {
    // 三指上滑，可以实现特定功能
    console.log('Three finger swipe up')
  }
  
  handleThreeFingerSwipeDown() {
    // 三指下滑，可以实现特定功能
    console.log('Three finger swipe down')
  }
  
  handleLongPress(target, touch) {
    // 长按处理
    target.dispatchEvent(new CustomEvent('longpress', {
      detail: { x: touch.clientX, y: touch.clientY }
    }))
  }
  
  // 获取当前配置
  getConfig() {
    return { ...this.currentConfig }
  }
  
  // 更新配置
  updateConfig(newConfig) {
    this.currentConfig = { ...this.currentConfig, ...newConfig }
    this.updateCSSVariables()
  }
  
  // 是否为平板设备
  isTablet() {
    return this.isTabletDevice
  }
  
  // 获取方向
  getOrientation() {
    return this.orientation
  }
}

// 创建全局平板优化管理器实例
export const globalTabletOptimizationManager = new TabletOptimizationManager()

// 便捷函数
export const tabletUtils = {
  // 设备检测
  isTablet: () => globalTabletOptimizationManager.isTablet(),
  getOrientation: () => globalTabletOptimizationManager.getOrientation(),
  
  // 配置管理
  getConfig: () => globalTabletOptimizationManager.getConfig(),
  updateConfig: (config) => globalTabletOptimizationManager.updateConfig(config),
  
  // 布局控制
  applyOptimizations: () => globalTabletOptimizationManager.applyTabletOptimizations(),
  removeOptimizations: () => globalTabletOptimizationManager.removeTabletOptimizations()
}

// Vue 3 组合式 API 支持
export function useTabletOptimization() {
  return {
    tabletUtils,
    globalTabletOptimizationManager,
    TABLET_CONFIG
  }
}

export default {
  TabletOptimizationManager,
  globalTabletOptimizationManager,
  tabletUtils,
  useTabletOptimization,
  TABLET_CONFIG
}